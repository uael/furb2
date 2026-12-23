//! The log of a session: the one place that says what happened in it.
//!
//! An *agent* is one model with its living Python. What reaches an agent is an *event*, such as a message or the end of a command. What the
//! agent asks for in answer is a *call*, such as a command to run. The log is a SQLite file with one row for each event and each call.
//! Everything that a session must know after a restart comes from this file.
//!
//! # From an event to its calls
//!
//! 1. An agent hears an event and answers with its calls. That is one *step*.
//! 2. [`Log::record`] keeps the event and the calls together. A kill leaves both in the log or neither.
//! 3. Only then does the session do what the calls ask. Each of them is *open* until a later event names it in [`Event::settles`].
//! 4. After a restart, [`Log::open_calls`] gives those that are still open, and the session goes on with them.
//!
//! # Rows and names
//!
//! `n` numbers all rows of a session, in the order in which they came. `row` numbers those of one agent. A call is named by its kind and
//! its row, such as `bash12`, so no two calls of an agent share a name.
//!
//! # Going back
//!
//! An agent can go back to the moment before any event that it heard. That is an event too, `["back", row, ...]`, and it takes the next row as
//! each event does. From there on the agent is what it was before `row`, and then heard this. The rows between the two stay in the log
//! and are no part of its past any more, until it goes back to a moment among them. So nothing that happened is lost, and to undo a going
//! back is to go back once more.
//!
//! # What is kept for speed alone
//!
//! The file also holds the memory of each agent, in pages. Without them a start would play every event again from the first one. With them
//! it plays only those after the last [`Log::save`]. They say nothing that the rows do not say.
//!
//! One process at a time may write a log. The daemon of a session holds a lock for that, and this crate does not check it.

use rusqlite::Connection;
use serde_json::value::RawValue;
use std::{path::Path, result};

mod calls;
mod events;
mod entries;
mod fault;
mod agents;
mod people;
mod tables;

/// The size of a page of the memory of an agent, in bytes.
pub const PAGE: usize = 4096;

/// The state of a call that was told to stop.
pub const STOP: &str = "stop";

/// The log of one session, open for reading and writing.
pub struct Log {
  db: Connection,
}

/// Why the log cannot be read or written, in words for a person. No session goes on without its log.
#[derive(Debug, thiserror::Error)]
#[error("{0}")]
pub struct Fault(String);

/// What the log gives, or why it cannot.
pub type Result<T> = result::Result<T, Fault>;

/// Something on its way into an agent.
#[derive(Clone, Debug, Default)]
pub struct Event {
  /// The agent that must hear it.
  pub agent: String,
  /// What it brings, such as `done bash12`. That of a person begins with his name, as [`who`] reads it. The log takes each key of an agent
  /// once.
  pub key: Option<String>,
  /// The event itself, a JSON array that begins with its kind.
  pub said: String,
  /// The calls that end with this event, each by its agent and its name.
  pub settles: Vec<(String, String)>,
  /// The files whose text it brings whole, each by its path and its digest. The agent knows them once this event is kept, and not before.
  pub saw: Vec<(String, String)>,
  /// The connection that waits to hear that the event is kept, with the key that it used. The log does not keep it.
  pub client: Option<(u64, String)>,
}

/// An event with the row and the time that it takes in its agent.
#[derive(Clone, Debug)]
pub struct Step {
  /// The event.
  pub event: Event,
  /// Its row, one after the last row of its agent.
  pub row: i64,
  /// The time in seconds since 1970. It is never before that of the event before it, also when the clock was set back.
  pub at: f64,
}

/// A call on its way into the log.
#[derive(Clone, Copy, Debug)]
pub struct Call<'a> {
  /// The call itself, a JSON array that begins with its kind.
  pub said: &'a str,
  /// The program and its line that asked for it, such as `reply3:12`, when a program did.
  pub line: Option<&'a str>,
}

/// A call that something outside must still do.
#[derive(Clone, Debug)]
pub struct Open {
  /// The agent that asks for it.
  pub agent: String,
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

/// An agent, as the log knows it.
pub struct Agent {
  /// Its name in the session.
  pub name: String,
  /// The digest of the texts that it began with: the engine, and each kit.
  pub base: String,
  /// How far its saved pages go.
  pub saved: Saved,
  /// A number of its own, from which its chance comes beside the row and the time. So two sessions with the same events draw other
  /// numbers. It is 0 for an agent of an older furb, whose chance came from the row alone.
  pub chance: i64,
}

/// Where an agent comes from.
pub struct Kin {
  /// The agent that it is a copy of, or nothing when it began fresh.
  pub source: Option<String>,
  /// The agent that asked for it, or nothing for the one that each session begins with.
  pub by: Option<String>,
}

/// How far the saved pages of an agent go.
#[derive(Debug)]
pub struct Saved {
  /// The last row whose step they hold.
  pub row: i64,
  /// The size of the memory, in bytes.
  pub size: i64,
  /// When its next timer is due, in seconds since 1970.
  pub clock: Option<f64>,
}

/// The saved pages of an agent.
#[derive(Default)]
pub struct Pages {
  /// The place of each in the memory, counted in [`PAGE`].
  pub at: Vec<usize>,
  /// Their bytes, one page after the other in the same order.
  pub data: Vec<u8>,
}

/// The kind of an event or of a call, which is its first word: `bash` for `["bash", "ls"]`.
pub fn kind(said: &str) -> &str {
  events::kind(said)
}

/// The person who said what this key brings: `@bob` for `@bob k12`, and nobody for what furb itself brings, such as `done bash12`.
pub fn who(key: &str) -> Option<&str> {
  people::who(key)
}

impl Log {
  /// Opens the log in this file, and makes it when there is none. A log of an older furb gets what it lacks. One that a newer furb
  /// changed is refused and stays as it is.
  pub fn open(path: &Path) -> Result<Self> {
    tables::open(path)
  }
}

/// Events, and the calls that they cause.
impl Log {
  /// Keeps an event and the calls that it caused in one transaction, and gives the calls that something outside must now do.
  ///
  /// The event takes the row of `step`, and its calls take the rows after it, in their order. Each of `calls` is a JSON array that begins
  /// with its kind. `waits` is JSON too, and says what each open ask of the agent waits for from now on. The calls that the event
  /// settles end with it, and the agent knows the files that it brings.
  ///
  /// Nothing may do a call before this returned, so whatever happens outside has its reason in the log.
  pub fn record<'a>(&mut self, step: &Step, calls: impl Iterator<Item = Call<'a>>, waits: &str) -> Result<Vec<Open>> {
    events::record(&mut self.db, step, calls, waits)
  }

  /// Keeps an event whose step was cut, and why. It changed nothing in its agent, so [`Log::past`] leaves it out.
  pub fn record_undone(&mut self, step: &Step, why: &str) -> Result<()> {
    events::record_undone(&mut self.db, step, why)
  }

  /// Whether the log holds an event with this key. So a thing that comes twice counts once.
  pub fn knows(&self, agent: &str, key: &str) -> Result<bool> {
    events::knows(&self.db, agent, key)
  }

  /// What `look` makes of the number, the row and the text of the event with this key. The text is lent, so nothing copies it.
  pub fn place<T>(&self, agent: &str, key: &str, look: impl FnOnce(i64, i64, &str) -> T) -> Result<Option<T>> {
    events::place(&self.db, agent, key, look)
  }

  /// What a row of an agent says.
  pub fn said(&self, agent: &str, row: i64) -> Result<String> {
    events::said(&self.db, agent, row)
  }

  /// The last row and the last time of an agent. A copy goes on from those of its source.
  pub fn last(&self, agent: &str) -> Result<(i64, f64)> {
    events::last(&self.db, agent)
  }
}

/// Calls that something outside must do.
impl Log {
  /// Each call that is still open, the oldest first. Each start goes through them, so what a kill cut off is taken up again.
  pub fn open_calls(&self) -> Result<Vec<Open>> {
    calls::open_calls(&self.db)
  }

  /// Keeps what the next start must know of a call. It comes before anything outside changes.
  pub fn state(&self, agent: &str, name: &str, state: &str) -> Result<()> {
    calls::state(&self.db, agent, name, state)
  }

  /// Whether a call was told to stop, which its state [`STOP`] says. It stays open until nothing of it runs, or until the agent that it
  /// asked has heard of the stop. Its own agent does not hear of that end.
  pub fn stopped(&self, agent: &str, name: &str) -> Result<bool> {
    calls::stopped(&self.db, agent, name)
  }

  /// Ends calls of which no agent must hear.
  pub fn settle(&mut self, settles: &[(String, String)]) -> Result<()> {
    calls::settle(&mut self.db, settles)
  }

  /// Ends a call that was stopped, and counts what it spent when it is a reply. `said` is the event of its end, which no agent hears.
  pub fn stop(&mut self, call: &(String, String), said: &str) -> Result<()> {
    calls::stop(&mut self.db, call, said)
  }

  /// The text of an ask by its name, such as `ask7`, whether it is open or has its answer.
  pub fn question(&self, agent: &str, name: &str) -> Result<Option<String>> {
    calls::question(&self.db, agent, name)
  }

  /// The call that asked for an agent which is not created yet, as its agent and its name. Its state is the name that the new agent gets.
  pub fn maker(&self, name: &str) -> Result<Option<(String, String)>> {
    calls::maker(&self.db, name)
  }

  /// The person who gave the command in this row.
  pub fn author(&self, agent: &str, row: i64) -> Result<Option<String>> {
    calls::author(&self.db, agent, row)
  }
}

/// The people of a session: what each of them may do, and what goes on for them.
///
/// What changes among them is a row of no agent, so no agent hears it and [`Log::past`] never meets it.
impl Log {
  /// Keeps a change among the people, and gives its number and its row. `said` is a JSON array: `["right", who, may, by]` gives a right,
  /// `["came", who]` and `["gone", who, at]` say where somebody is. The log takes each key once, so a change that comes twice fails here:
  /// ask [`Log::place`] with an empty agent first.
  pub fn note(&mut self, at: f64, key: Option<&str>, said: &str) -> Result<(i64, i64)> {
    people::note(&mut self.db, at, key, said)
  }

  /// Each change among the people, the oldest first, and the time of the last row of the session, or 0.
  pub fn people(&self) -> Result<(Vec<String>, f64)> {
    people::people(&self.db)
  }

  /// The commands and the asks of a person that have no answer yet, each as its agent, its name and its event.
  pub fn unfinished(&self, who: &str) -> Result<Vec<(String, String, String)>> {
    people::unfinished(&self.db, who)
  }
}

/// A session that another daemon may serve now. Its file is only read.
impl Log {
  /// The right that a person has there, or none.
  pub fn right(path: &Path, who: &str) -> Result<Option<String>> {
    people::right(path, who)
  }

  /// When it last heard something, in seconds since 1970, and what a person said to it first.
  pub fn glance(path: &Path) -> Result<(f64, String)> {
    entries::glance(path)
  }
}

/// Agents, and what brings one back after a restart.
impl Log {
  /// Each agent that lives, by its name.
  pub fn agents(&self) -> Result<Vec<Agent>> {
    agents::agents(&self.db)
  }

  /// One agent. It must stand in the log.
  pub fn agent(&self, name: &str) -> Result<Agent> {
    agents::agent(&self.db, name)
  }

  /// Keeps a new agent, and the texts that it begins with under their digest `base`. An agent that stands already is left as it is.
  pub fn create(&mut self, name: &str, base: &str, texts: &str) -> Result<()> {
    agents::create(&mut self.db, name, base, texts)
  }

  /// The texts that an agent began with, by their digest. All that such an agent is comes from them and from its events.
  pub fn texts(&self, base: &str) -> Result<Option<String>> {
    agents::texts(&self.db, base)
  }

  /// Keeps a new agent that begins as `source` stands now, also while that one takes a step. It gets the saved pages, and
  /// [`Log::past`] gives it the events of its source up to this moment. Its own rows go on from there, so no two calls that it knows
  /// share a name. With `before` it begins as `source` was before the event in that row.
  pub fn copy(&mut self, name: &str, source: &str, before: Option<i64>) -> Result<()> {
    agents::copy(&mut self.db, name, source, before)
  }

  /// Takes back an agent whose creation failed.
  pub fn take_back(&mut self, name: &str) -> Result<()> {
    agents::take_back(&mut self.db, name)
  }

  /// The moment to which a row of an agent belongs, as the row of its event: the row itself, or that of the event which caused the call in it.
  /// It is none for a row that the agent does not have, and for its creation and what came before that.
  pub fn moment(&self, agent: &str, row: i64) -> Result<Option<i64>> {
    agents::moment(&self.db, agent, row)
  }

  /// Whether an agent has this name or had it. The name of one that ended is never given again, since the rows go on naming it.
  pub fn named(&self, name: &str) -> Result<bool> {
    agents::named(&self.db, name)
  }

  /// Ends an agent. Its memory goes and its rows stay, so a person still reads what it did, and a copy of it keeps its past. It is not
  /// among [`Log::agents`] any more. Its open calls are not touched: settle them first.
  pub fn retire(&mut self, name: &str) -> Result<()> {
    agents::retire(&mut self.db, name)
  }

  /// Where an agent comes from, also one that has ended. It must stand in the log.
  pub fn kin(&self, name: &str) -> Result<Kin> {
    agents::kin(&self.db, name)
  }

  /// The events of an agent after a row, each with its calls. A step that was cut is not among them, and neither is what the agent left when
  /// it went back. A copy gets those of its source too, up to the moment of the copy. With `before` they are those that it had before the
  /// event in that row.
  pub fn past(&self, agent: &str, after: i64, before: Option<i64>) -> Result<Vec<Past>> {
    agents::past(&self.db, agent, after, before)
  }

  /// Each change of the engine or of a kit that an agent heard, the oldest first, `before` as in [`Log::past`].
  pub fn changes(&self, agent: &str, before: Option<i64>) -> Result<Vec<String>> {
    agents::changes(&self.db, agent, before)
  }

  /// The turns with which the model of an agent was last asked. The next request begins with the same ones, so its provider finds them
  /// in its cache. `before` is as in [`Log::past`].
  pub fn sent(&self, agent: &str, before: Option<i64>) -> Result<Vec<Box<RawValue>>> {
    agents::sent(&self.db, agent, before)
  }

  /// The saved pages of an agent.
  pub fn pages(&self, agent: &str) -> Result<Pages> {
    agents::pages(&self.db, agent)
  }

  /// Keeps the pages that changed since the last save, and how far the saved memory goes with them.
  pub fn save<'a>(&mut self, agent: &str, saved: &Saved, pages: impl Iterator<Item = (usize, &'a [u8])>) -> Result<()> {
    agents::save(&mut self.db, agent, saved, pages)
  }

  /// The digest of the text that an agent knows of a file, which the last event that brought it gave in [`Event::saw`].
  pub fn seen(&self, agent: &str, path: &str) -> Result<Option<String>> {
    agents::seen(&self.db, agent, path)
  }
}

/// What people look at.
///
/// A row goes to a client as an *entry*, a JSON object. `n`, `agent`, `row` and `at` are its numbers, its agent and its time. `cause` is the
/// row of the event that caused a call, and 0 for an event. `undone` says why the step of an event was undone, or null. `said` is the event
/// or the call itself. Entries are written to the end of `to`, straight from the file, so a long text is copied once.
impl Log {
  /// Writes the rows after the number `after`, at most `most` of them, in order, each as a line `{"entry": ...}`. It gives the number of
  /// the last one, or `after` when there is none. With 4 MiB in `to` it takes no more rows.
  pub fn entries(&self, after: i64, most: i64, to: &mut Vec<u8>) -> Result<i64> {
    entries::entries(&self.db, after, most, to)
  }

  /// Writes the last `most` rows before the number `before`, in order, as one line `{"older": [...]}`. Of long rows it takes fewer, about
  /// 4 MiB in sum and one at least.
  pub fn older(&self, before: i64, most: i64, to: &mut Vec<u8>) -> Result<()> {
    entries::older(&self.db, before, most, to)
  }

  /// Writes the row of each call that is still open, in order, as one line `{"open": [...]}`.
  pub fn open_entries(&self, to: &mut Vec<u8>) -> Result<()> {
    entries::open_entries(&self.db, to)
  }

  /// The text of a request that an agent heard. It stands under `key` when another agent asked, as `ask main.ask7`, else in the row
  /// that `name` gives, as `ask7`.
  pub fn heard(&self, agent: &str, key: &str, name: &str) -> Result<Option<String>> {
    entries::heard(&self.db, agent, key, name)
  }

  /// What an agent heard and did since its model was last asked, which [`Log::sent`] does not hold yet, each with its row.
  pub fn since(&self, agent: &str) -> Result<Vec<(i64, String)>> {
    entries::since(&self.db, agent)
  }

  /// The number of the last row.
  pub fn head(&self) -> Result<i64> {
    entries::head(&self.db)
  }

  /// What each agent waits for, as [`Log::record`] last kept it.
  pub fn waits(&self) -> Result<Vec<(String, String)>> {
    entries::waits(&self.db)
  }

  /// What can be called in each agent as a command, as JSON that the agent last gave.
  pub fn commands(&self) -> Result<Vec<(String, String)>> {
    entries::commands(&self.db)
  }

  /// Each change of a setting with the agent that heard it, the oldest first.
  pub fn settings(&self) -> Result<Vec<(String, String)>> {
    entries::settings(&self.db)
  }

  /// The model of an agent as JSON. `model` is the last that its creation, a setting, a person or a reply of it named. `used` is how many tokens
  /// its last reply read, and `window` the most that it can read. `usd` is what its replies cost at list price, or null when none told
  /// one, and `plan` says whether a subscription covers some of them.
  pub fn works(&self, agent: &str) -> Result<String> {
    entries::works(&self.db, agent)
  }

  /// What each agent spent on each model, in words for a person. A price that is unknown is said to be so.
  pub fn cost(&self) -> Result<String> {
    entries::cost(&self.db)
  }
}
