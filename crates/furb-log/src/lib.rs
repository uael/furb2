//! The log of an agent: the one place that says what happened to it.
//!
//! An *agent* is one model with its living Python. What reaches it is an *event*, such as a message or the end of a command. What it asks for
//! in answer is a *call*, such as a command to run. The log is a SQLite file of that one agent, with one row for each event and each call.
//! Everything that it must know after a restart comes from this file, and the file needs no other one.
//!
//! # From an event to its calls
//!
//! 1. An agent hears an event and answers with its calls. That is one *step*.
//! 2. [`Log::record`] keeps the event and the calls together. A kill leaves both in the log or neither.
//! 3. [`Log::sync`] brings that onto the disk itself. Only then something outside does what the calls ask. Each of them is *open* until a later event names it in [`Event::settles`].
//! 4. After a restart, [`Log::begins`] gives those that are still open, and the work goes on with them.
//!
//! # Rows and names
//!
//! `row` numbers the events and the calls in the order in which they came. A call is named by its kind and its row, such as `bash12`, so no
//! two calls share a name.
//!
//! # Going back
//!
//! An agent can go back to the moment before any event that it heard. That is an event too, `["back", row, ...]`, and it takes the next row as
//! each event does. From there on the agent is what it was before `row`, and then heard this. The rows between the two stay in the log
//! and are no part of its past any more, until it goes back to a moment among them. So nothing that happened is lost, and to undo a going
//! back is to go back once more.
//!
//! # A copy
//!
//! [`Log::copy`] gives a whole file that stands at the end of an earlier step. It owes nothing to the file that it came from, so either of
//! them can go.
//!
//! # When a log is lost
//!
//! A log can be written over, cut or deleted by another program, and a disk can damage it. So [`Log::spare`] copies it from time to time, and
//! [`Log::open`] puts the last whole copy where a log is gone. The agent goes on from there. It hears what happened in the event of
//! [`Log::lost`], whose row is [`Log::gap`] after the last one, so nothing takes the name of a call that was lost. What people say stands a second
//! time in `words.jsonl` beside the log, from before the log holds it.
//!
//! # What is kept for speed alone
//!
//! A second file beside the log holds the [`Memory`] of the agent. Without it a start would play every event again from the first one. With
//! it, it plays only those after the last [`Memory::save`]. That file says nothing that the rows do not say, so it can go at any time.
//!
//! One process at a time may write a log. The daemon of a session holds a lock for that, and this crate does not check it.

pub use furb_machine::{Fault, Result};

use furb_machine::files::Kept;
use memmap2::MmapMut;
use rusqlite::Connection;
use serde::{Deserialize, Serialize};
use serde_json::{Value, value::RawValue};
use std::{cell::OnceCell, collections::{BTreeMap, HashSet}, fs::File, path::{Path, PathBuf}, result, sync::{Arc, Weak}};

mod begins;
mod calls;
mod entries;
mod events;
mod life;
mod memory;
mod spares;
mod tables;
mod words;

/// The size of a page of the memory of an agent, in bytes.
pub const PAGE: usize = 4096;

/// The state of a call that was told to stop.
pub const STOP: &str = "stop";

/// The log of one agent, open for reading and writing.
///
/// When a process closes a file, it loses each lock that it holds there, those of SQLite too, and SQLite names that as a way to corrupt a
/// database. So the log is copied from the file in `db`, which closes after the connection, and nothing opens its path a second time while it is open.
pub struct Log {
  db: OnceCell<(Connection, File)>,
  path: PathBuf,
  /// When its last spare was taken.
  spared: f64,
  /// Whether somebody still holds that one, since the next copy goes into the same folder.
  proof: Weak<()>,
  /// How many changes it had when [`Log::unsynced`] named it last.
  synced: Option<u64>,
  /// How large its past was each time that the agent let go of it, by its row.
  cut: BTreeMap<i64, i64>,
}

/// A copy of a log that nobody has read yet.
pub struct Spare {
  log: PathBuf,
  time: i64,
  _proof: Arc<()>,
}

/// What a copy showed of a log that is damaged.
#[derive(Debug)]
pub struct Damage {
  /// The log, and what is wrong with it.
  pub why: String,
  /// Whether an earlier copy is whole, so that [`Log::mend`] sets the log aside and the next [`Log::open`] goes on from there.
  pub spare: bool,
}

/// Something on its way into the agent.
#[derive(Clone, Debug, Default)]
pub struct Event {
  /// What it brings, such as `done bash12`. The log takes each key once.
  pub key: Option<String>,
  /// The event itself, a JSON array that begins with its kind.
  pub said: String,
  /// The calls that end with this event, by their names.
  pub settles: Vec<String>,
  /// The files whose text it brings whole, each by its path and its digest. The agent knows them once this event is kept, and not before.
  pub saw: Vec<(String, String)>,
  /// The client that waits to hear that the event is kept, with the key that it used. The log does not keep it.
  pub client: Option<(u64, String)>,
}

/// An event with the row and the time that it takes.
#[derive(Clone, Debug)]
pub struct Step {
  /// What happened, before the log holds it.
  pub event: Event,
  /// Its row, one after the last one.
  pub row: i64,
  /// The time in seconds since 1970. It is never before that of the event before it, also when the clock was set back.
  pub at: f64,
}

/// What an agent is left with after a step.
#[derive(Clone, Copy, Debug)]
pub struct Rest<'a> {
  /// What each open ask waits for from now on, as JSON.
  pub waits: &'a str,
  /// When its next timer is due, in seconds since 1970.
  pub clock: Option<f64>,
}

/// A call on its way into the log.
#[derive(Clone, Copy, Debug)]
pub struct Call<'a> {
  /// The call itself, a JSON array that begins with its kind.
  pub said: &'a str,
  /// The program and its line that asked for it, such as `reply3:12`, when a program did.
  pub line: Option<&'a str>,
}

/// A call that something outside must still do. Only a log gives one, once the call is kept, so nothing starts that a kill could forget:
///
/// ```compile_fail,E0639
/// let made_up = furb_log::Open { name: "bash1".to_owned(), said: r#"["bash","ls"]"#.to_owned(), state: None };
/// ```
#[derive(Debug, Serialize, Deserialize)]
#[must_use = "a call that nobody starts stays open for ever"]
#[non_exhaustive]
pub struct Open {
  /// Its name, such as `bash12`.
  pub name: String,
  /// The call itself, a JSON array that begins with its kind.
  pub said: String,
  /// What [`Log::state`] kept of it last.
  pub state: Option<String>,
}

/// An event of the past with the calls that it caused.
#[derive(Debug)]
pub struct Past {
  /// The row of the event.
  pub row: i64,
  /// Its time in seconds since 1970.
  pub at: f64,
  /// The event itself.
  pub said: String,
  /// Its calls, in order.
  pub calls: Vec<String>,
}

/// With what an agent begins.
#[derive(Clone, Copy, Debug)]
pub struct Birth<'a> {
  /// The key of its first event.
  pub made: &'a str,
  /// That event, a JSON array.
  pub first: &'a str,
  /// What the file that it is a copy of is called, or nothing.
  pub source: &'a str,
}

/// An agent, as its log knows it.
#[derive(Serialize, Deserialize)]
pub struct Life {
  /// The digest of the texts that it began with.
  pub base: String,
  /// Those texts: the engine, and each kit. None in what [`Log::leaves`] left.
  #[serde(skip)]
  pub texts: String,
  /// When its next timer is due, in seconds since 1970.
  pub clock: Option<f64>,
  /// What each open ask waits for, as JSON.
  pub waits: String,
  /// A number of its own, from which its chance comes beside the row and the time. A copy keeps it, since its past must play again.
  pub chance: i64,
  /// The key of the event that it begins with.
  pub made: String,
  /// That event.
  pub first: String,
  /// The row of that event, once the agent heard it.
  pub born: Option<i64>,
  /// Whether it has ended, so that it only stands to be read.
  pub ended: bool,
  /// When it began, in milliseconds since 1970, or now when it heard nothing yet.
  pub since: i64,
}

/// All that a start asks of a log, in one go. Many a field is what the function of [`Log`] with its name gives.
#[derive(Serialize, Deserialize)]
pub struct Begins {
  /// The last row, and its time.
  pub last: (i64, f64),
  /// Its texts are mostly missing.
  pub life: Life,
  /// At the last row.
  pub called: Option<(String, Option<i64>)>,
  /// Each one that somebody gave it, the oldest first, also one that a step back undid.
  pub names: Vec<String>,
  /// Its model, its folder and what its replies cost, as JSON.
  pub works: String,
  /// Each change of one that the agent heard, the oldest first.
  pub settings: Vec<String>,
  /// When it came to rest.
  pub rests: Option<f64>,
  /// The way back that it is on.
  pub returned: Option<(i64, String)>,
  /// The oldest first, so what a kill cut off is taken up again.
  pub open_calls: Vec<Open>,
  /// What the list of agents shows of it.
  pub about: Value,
  /// Since the birth of the agent.
  pub first: Option<(String, Option<String>)>,
  /// Empty for one that lives.
  pub people: HashSet<String>,
}

/// The memory of an agent after a step, or the part of it that changed since the last save.
#[derive(Debug)]
pub struct Memory {
  /// The last row of that step.
  pub row: i64,
  /// The time of that step.
  pub at: f64,
  /// The name of the interpreter whose memory it is. No other one can go on from it.
  pub by: String,
  /// The size of the whole memory, in bytes.
  pub size: usize,
  /// How all pages were summed, and their sum. Both stand in the file behind the name `by`, so whoever maps it can see that a disk changed one.
  pub sum: [u64; 2],
  /// The place of each page that is here, counted in [`PAGE`], in order.
  pub places: Vec<usize>,
  /// Their bytes, one page after the other in the same order. They are mapped, since macOS counts a large buffer that was freed as held for good.
  pub bytes: MmapMut,
}

/// Where entries are written.
pub struct Out<'a> {
  /// The fields with which each of them begins, each with a comma after it.
  pub also: &'a str,
  /// The bytes to whose end they go.
  pub to: &'a mut Vec<u8>,
}

/// What [`Log::page`] shows of one agent.
pub struct Side {
  /// How the page names it.
  pub id: String,
  /// The file in which its rows stand. One that is gone shows nothing.
  pub log: PathBuf,
  /// What [`Out::also`] is for its entries.
  pub also: String,
  /// The time of its last row.
  pub at: f64,
  /// From the first of these rows to before the second.
  pub span: (i64, i64),
  /// Whether it shows only what the agent and people said.
  pub talk: bool,
}

/// The kind of an event or of a call, which is its first word: `bash` for `["bash", "ls"]`.
pub fn kind(said: &str) -> &str { events::kind(said) }

/// Files.
impl Log {
  /// The log in this file with what its agent begins with. Where [`Log::leaves`] left that beside it and nothing changed since, the log stays closed until the
  /// next word to it, and nobody looked whether it can be read. So a start takes as long as the work since the last one, and not as the whole past.
  pub fn begins(path: &Path) -> Result<(Self, Begins)> { begins::begins(path) }

  /// Leaves what its agent begins with in a file beside the log, for the next start, unless one stands there that still fits. All of the log must be on
  /// the disk: after a loss of power that file would else tell of rows that are gone.
  pub fn leaves(&self) -> Result<()> { begins::leaves(self) }

  /// Closes the files of a log that only stands to be read, and the next word to it opens them again. No sync of it may be under way.
  pub fn close(&mut self) -> Result<()> { tables::close(self) }

  /// Whether its files are open.
  pub fn is_open(&self) -> bool { self.db.get().is_some() }

  /// Where it stands.
  pub fn path(&self) -> &Path { &self.path }

  /// Whether a log is at this place, or a spare from which [`Log::open`] brings it back. It says yes too when nobody can read whether a spare
  /// stands, and the open then fails with the reason.
  pub fn stands(path: &Path) -> bool { spares::log_or_spare(path) }

  /// Opens the log in this file. One of another version than this furb writes is refused and stays as it is. Where
  /// it is gone, its newest whole spare takes its place first.
  pub fn open(path: &Path) -> Result<Self> { tables::open(path) }

  /// Makes the log of an agent that runs on `texts`. A kill leaves a whole file at `path` or none.
  pub fn begin(path: &Path, birth: Birth, texts: &str) -> Result<()> { tables::begin(path, birth, texts) }

  /// Makes a log at `path` that holds this one up to the end of the step of the event `row`, or all of it with no row. The new agent hears
  /// `birth` next. What runs here and what was asked here stays here, and a key that was used here is free there. A kill leaves a whole file at
  /// `path` or none.
  pub fn copy(&self, path: &Path, birth: Birth, row: Option<i64>) -> Result<()> { tables::copy(self, path, birth, row) }

  /// Copies the log beside it when the last spare is ten minutes old, or older for a log above 60 MB, and nobody holds that [`Spare`] any more. The copy counts only once
  /// [`Log::prove`] has read it. One that fails, as on a full disk, is none, and the next one comes in its turn.
  pub fn spare(&mut self, now: f64) -> Result<Option<Spare>> { spares::take(self, now) }

  /// Reads a spare whole and keeps it, or says how the log that it came from is damaged. This takes long, so it is for another thread.
  pub fn prove(spare: &Spare) -> Result<Option<Damage>> { spares::prove(spare) }

  /// Sets a damaged log aside, and says whether it did. The next [`Log::open`] then goes on from a spare. It leaves a log
  /// alone that can be read, and one that has no whole spare. It reads the whole file, so it is for when something went wrong.
  pub fn mend(path: &Path) -> Result<bool> { spares::mend(path) }

  /// As [`Log::mend`], for a start that cannot open the log: it sets a damaged one aside also when no whole spare stands, and
  /// [`Log::stands`] then says no. A file that is no log of furb stays, and a read that fails for another reason than damage is the error of this.
  pub fn set_aside(path: &Path) -> Result<bool> { spares::set_aside(path) }

  /// What is left at the place of a log that is gone with each spare: the damaged file, its last commits, its jobs. A new log there would give
  /// their names again, so it takes [`Log::leave`] first. It is empty while the log or a spare stands, and where no log ever stood.
  pub fn remains(path: &Path) -> Result<Vec<PathBuf>> { spares::remains(path) }

  /// Gives a log that is gone, and what is left of it, the name `log.lost<time>`. A new one can then take its place with [`Log::begin`]: its
  /// first row is a [`Log::gap`] on, so no name of a call is given again.
  pub fn leave(path: &Path) -> Result<()> { spares::leave(path) }

  /// What the agent must hear first when its log came back from a spare or began anew, until the log holds it. Its key is the name that the lost log has
  /// now, `log.lost<time>`.
  pub fn lost(&self) -> Result<Option<Event>> { spares::lost(self) }

  /// How far the row of that event is after the last one: a million for each `log.lost<time>` that stands. An agent makes fewer rows from one
  /// spare to the next, and a second loss can go on from the same spare as the first.
  pub fn gap(&self) -> Result<i64> { spares::gap(&self.path) }
}

/// How it comes onto the disk.
impl Log {
  /// The path of this log for [`Log::sync`], when it changed since this was asked last. At first it always gives it, since an earlier process
  /// can have ended between a commit and its sync.
  pub fn unsynced(&mut self) -> Option<PathBuf> { tables::unsynced(self) }

  /// Brings each commit of a log onto the disk. It waits for the disk, so it is for another thread, and so is a write into the log meanwhile.
  pub fn sync(log: &Path) -> Result<()> { tables::sync(log) }

  /// Moves the last commits of a log from the file beside it into the log, once they are many. It waits for the disk too.
  pub fn fold(log: &Path) -> Result<()> { tables::fold(log) }
}

/// Events, and the calls that they cause.
impl Log {
  /// Keeps an event and the calls that it caused in one transaction, and gives the calls that something outside must now do.
  ///
  /// The event takes the row of `step`, and its calls take the rows after it, in their order. Each of `calls` is a JSON array that begins
  /// with its kind. The calls that the event settles end with it, and the agent knows the files that it brings. A call that a later one of the
  /// same step stops is over, and nobody gets it to do.
  ///
  /// A kill takes nothing of it once this returned, and a loss of power can until [`Log::sync`]. So nothing may do a call or tell of the event
  /// before that, and whatever happens outside has its reason in the log.
  pub fn record<'a>(&mut self, step: &Step, calls: impl Iterator<Item = Call<'a>>, rest: Rest) -> Result<Vec<Open>> {
    events::record(self, step, calls, rest).map_err(Fault::at(&self.path))
  }

  /// Keeps an event whose step was cut, and why. It changed nothing in the agent, so [`Memory::load`] leaves it out.
  pub fn record_undone(&mut self, step: &Step, why: &str) -> Result<()> { events::record_undone(self, step, why) }

  /// What `look` makes of the row and the text of the event with this key, so a thing that comes twice counts once. The text is lent, so
  /// nothing copies it.
  pub fn place<T>(&self, key: &str, look: impl FnOnce(i64, &str) -> T) -> Result<Option<T>> { events::place(self.db()?, key, look) }

  /// The key of each event of a person, which begins with an `@`.
  pub fn people(&self) -> Result<HashSet<String>> { events::people(self.db()?) }

  /// The JSON of an event or a call as it was kept, or nothing when the log has no such row.
  pub fn said(&self, row: i64) -> Result<Option<String>> { events::said(self.db()?, row) }

  /// The last row and the last time.
  pub fn last(&self) -> Result<(i64, f64)> { events::last(self.db()?) }
}

/// Calls that something outside must do.
impl Log {
  /// Keeps what the next start must know of a call. It comes before anything outside changes.
  pub fn state(&self, name: &str, state: &str) -> Result<()> { calls::state(self.db()?, name, state) }

  /// Whether a call was told to stop. Its state says so by [`STOP`], and that of a write by a key of this name, which holds what it planned.
  /// It stays open until nothing of it runs any more. The agent does not hear of that end.
  pub fn stopped(&self, name: &str) -> Result<bool> { calls::stopped(self.db()?, name) }

  /// Ends a call of which the agent must not hear.
  pub fn settle(&self, name: &str) -> Result<()> { calls::settle(self.db()?, name) }

  /// Ends a call that was stopped, and counts what it spent when it is a reply. `said` is the event of its end, which the agent does not hear.
  pub fn stop(&mut self, name: &str, said: &str) -> Result<()> { calls::stop(self.db()?, name, said) }

  /// The text of a question that the agent asked, by its name, such as `ask7`, whether it is open or has its answer.
  pub fn question(&self, name: &str) -> Result<Option<String>> { calls::question(self.db()?, name) }

  /// What the agent answered to a question that it was asked, by its name, or why it has no answer.
  pub fn answer(&self, name: &str) -> Result<Option<result::Result<Value, String>>> { calls::answer(self.db()?, name) }

  /// What a command came to, by its name: the text of its answer, or why it failed.
  pub fn told(&self, name: &str) -> Result<Option<result::Result<Value, String>>> { calls::told(self.db()?, name) }

  /// Whether the agent went back to before a question or a command that it was given, by its name. The command that asked for that is still to end.
  pub fn left(&self, name: &str) -> Result<bool> { calls::left(self.db()?, name) }

  /// The person who spoke last to the agent in the room, for whom it works there.
  pub fn speaker(&self) -> Result<Option<String>> { calls::speaker(self.db()?) }

  /// The person who gave the command in this row.
  pub fn author(&self, row: i64) -> Result<Option<String>> { calls::author(self.db()?, row) }
}

/// What brings the agent back after a restart.
impl Log {
  /// The agent itself.
  pub fn life(&self) -> Result<Life> { life::life(self.db()?) }

  /// Lets an agent that heard nothing yet run on other `texts`. It says whether that changed something, which it never does once a row
  /// stands here.
  pub fn renew(&self, texts: &str) -> Result<bool> { life::renew(self.db()?, texts) }

  /// Says since when the agent rests, or with nothing that somebody uses it again.
  pub fn rest(&self, since: Option<f64>) -> Result<()> { life::rest(self.db()?, since) }

  /// Lets go of the questions that it keeps ready, some 60 kB, for an agent that hears nothing for a while. Each comes again with its first use.
  pub fn idles(&self) { tables::idles(self) }

  /// Ends the agent. Its memory goes and its rows stay, so a person still reads what it did.
  pub fn end(&mut self) -> Result<()> { life::end(self.db()?) }

  /// The row of the first word that people and other agents said to this one, and how many there are, on the line that it goes on from, or that
  /// it went on from before the event `before`. It is none when nobody said anything. What it asks itself, what furb tells and what people say to each other does not count.
  pub fn heard_since_birth(&self, before: Option<i64>) -> Result<Option<(i64, i64)>> { life::heard(self.db()?, before) }

  /// The row of the last event by which the agent went back, on the line that it goes on from. To go back to before that row undoes it.
  pub fn went_back(&self) -> Result<Option<i64>> { life::went_back(self.db()?) }

  /// The row and the key of the last event, when it is the one by which the agent came back to a moment of its past.
  pub fn returned(&self) -> Result<Option<(i64, String)>> { life::returned(self.db()?) }

  /// The moment to which a row belongs, as the row of its event: the row itself, or that of the event which caused the call in it. It is
  /// none for a row that does not stand here, and for the event with which the agent begins and what came before that.
  pub fn moment(&self, row: i64) -> Result<Option<i64>> { life::moment(self.db()?, row) }

  /// The texts that [`Log::keep_texts`] kept last, and each change of the engine or of a kit that the agent heard after them, the oldest first.
  /// With no texts they are all changes since [`Life::texts`]. What it left when it went back is not among them. With `before` it is
  /// what it had before the event in that row.
  pub fn changes(&self, before: Option<i64>) -> Result<(Option<String>, Vec<String>)> { life::changes(self.db()?, before) }

  /// Keeps the texts on which the agent runs after its last row, so [`Log::changes`] reads none of the changes before them again.
  pub fn keep_texts(&self, texts: &str) -> Result<()> { life::keep_texts(self.db()?, texts) }

  /// The turns with which its model was last asked. The next request begins with the same ones, so its provider finds them in its cache.
  /// `before` is as in [`Log::changes`].
  pub fn sent(&self, before: Option<i64>) -> Result<Vec<Box<RawValue>>> { life::sent(self.db()?, before) }

  /// [`Log::sent`] of the log at this path by a link of its own, for a thread that may wait: from a cold disk it takes up to half a second.
  pub fn sends(log: &Path, before: Option<i64>) -> Result<Vec<Box<RawValue>>> { life::sent(&memory::reads(log)?, before) }

  /// What the model of the agent reads before the turns, as it was last sent, or nothing since the agent forgot its past.
  pub fn system(&self) -> Result<Option<String>> { life::system(self.db()?) }

  /// Keeps what the model of the agent reads before the turns. It goes in the step in which the agent forgets its past.
  pub fn keep_system(&self, text: &str) -> Result<()> { life::keep_system(self.db()?, text) }

  /// The digest of the text that the agent knows of a file, which the last event that brought it gave in [`Event::saw`].
  pub fn seen(&self, path: &str) -> Result<Option<String>> { life::seen(self.db()?, path) }
}

/// The file of the memory. [`Memory::save`] and [`Memory::load`] wait for the disk, which can take seconds, so they run on a thread that
/// nothing else needs. `log` is the path of the log. One save at a time may run for an agent, and
/// nothing else has to wait for its end but [`Memory::remove`].
impl Memory {
  /// Keeps the pages that are here over those that stand there. The log must hold that step already. A kill leaves this save or the last one.
  pub fn save(&self, log: &Path) -> Result<()> { memory::save(self, log) }

  /// What was saved last, and the events after it, each with its calls. A step that was cut is not among them, and neither is what the agent
  /// left when it went back. `before` is as in [`Log::changes`].
  ///
  /// What another interpreter made, and what is of no moment that this log goes on from, is no memory of the agent. Then the events are all
  /// that there are. The interpreter is told by its name `by`.
  pub fn load(log: &Path, by: &str, before: Option<i64>) -> Result<(Option<Kept>, Vec<Past>)> { memory::load(log, by, before) }

  /// Gives a copy of the agent, whose log is `to`, what was saved last. The two share that file until one of them saves again.
  pub fn copy(log: &Path, to: &Path) -> Result<()> { memory::copy(log, to) }

  /// How many bytes the file of the memory takes that is saved beside this log, or 0 when there is none.
  pub fn size(log: &Path) -> u64 { memory::size(log) }

  /// Takes the file away.
  pub fn remove(log: &Path) -> Result<()> { memory::remove(log) }
}

/// What people look at.
///
/// A row goes to a client as an *entry*, a JSON object. It begins with the fields [`Out::also`]. `row` and `at` are its number and its
/// time. `cause` is the row of the event that caused a call, and 0 for an event. `undone` says why the step of an
/// event was undone, or null. `said` is the event or the call itself. A long look at files or at the settings comes with no text and without
/// what it found, and `left` says how many bytes it has: [`Log::said`] gives all of it. Entries come straight from the file, so a long text is
/// copied once.
impl Log {
  /// Writes the rows after the first of `span` up to the second, at most `most` of them, in order, each as a line `{"entry": ...}`. It gives the last one, or the first of `span`
  /// when there is none. With 4 MiB in `to` it takes no more rows.
  pub fn entries(&self, span: (i64, i64), most: i64, out: Out) -> Result<i64> { entries::entries(self.db()?, span, most, out) }


  /// The last rows of all these agents together that show something, the oldest first with commas between, and for each agent of which more stand before
  /// them the row before which they do. It takes at most the first of `most` as rows and the second as bytes, but at least one row. What a kit looked up for itself and
  /// what gives an agent its kits shows nothing. It opens each log by a link of its own and is for a thread that may wait: a log that lies cold on the disk
  /// takes up to a second. One that is gone holds nothing.
  pub fn page(sides: Vec<Side>, most: (usize, usize)) -> Result<(Vec<u8>, BTreeMap<String, i64>)> { entries::page(sides, most) }

  /// Writes the row of each call that is still open, and the reply that began it with its end, in order, with commas between.
  pub fn open_entries(&self, out: Out) -> Result<()> { entries::open_entries(self.db()?, out) }

  /// The text of a question that the agent was asked, by its name, and who asked it.
  pub fn heard(&self, name: &str) -> Result<Option<(String, String)>> { entries::heard(self.db()?, name) }

  /// What the agent heard and did since its model was last asked, which [`Log::sent`] does not hold yet, each with its row, and before them
  /// the row of that request, or 0. What [`Log::sent`] gives with no `before` changes only when that row does. With `kind` only the entries of that kind.
  pub fn since(&self, kind: Option<&str>) -> Result<(i64, Vec<(i64, String)>)> { entries::since(self.db()?, kind) }

  /// Each time that the agent let go of its past, the oldest first: the row, its time, and how many tokens the last reply that had ended had read,
  /// or 0 when the agent told none. What it left when it went back is not among them. [`Log::sent`] before such a row gives the past that it cut.
  pub fn cuts(&mut self) -> Result<Vec<(i64, f64, i64)>> { entries::cuts(&tables::both(&self.db, &self.path)?.0, &mut self.cut) }

  /// What can be called in the agent as a command: the list that it last gave.
  pub fn commands(&self) -> Result<Option<Value>> { entries::commands(self.db()?) }

  /// The name that people gave the agent last before a row, and the row by which it came back to an earlier moment since, where it did not have it.
  pub fn called(&self, row: i64) -> Result<Option<(String, Option<i64>)>> { entries::called(self.db()?, row) }

  /// Its model as JSON. `model` is the last that its creation, a setting, a person or a reply of it named. `used` is how many tokens its last
  /// reply read, and `window` the most that it can read. `usd` is what its replies cost at list price, or null when none told one, and
  /// `plan` says whether a subscription covers some of them. `rests` is when it came to rest.
  /// `folder` is where its last command ran, as the agent wrote it, or null before the first one. `errand` says that a kit made it for itself
  /// and it answers one question, so it is no agent that a person has.
  pub fn works(&self) -> Result<String> { entries::works(self.db()?) }

  /// More of the agent as JSON: of which one it is a copy as `source`, for whom it was made as `by`, the time of its last row as `at`, its
  /// size in bytes as `size`, how many calls are `open`, and whether it has `ended`.
  pub fn about(&self) -> Result<Value> { entries::about(self.db()?) }

  /// What a person said to the agent first after this row, or else anybody, and who that was. None while nobody said a word there.
  pub fn first(&self, after: i64) -> Result<Option<(String, Option<String>)>> { entries::first(self.db()?, after) }
}
