//! The log of a session: the one place that says what happened in it.
//!
//! A *mind* is one model with its living Python. What reaches a mind is an *event*, such as a message or the end of a command. What the
//! mind asks for in answer is an *act*, such as a command to run. The log is a SQLite file with one row for each event and each act.
//! Everything that a session must know after a restart comes from this file.
//!
//! # From an event to its acts
//!
//! 1. A mind hears an event and answers with its acts. That is one *step*.
//! 2. [`Log::took`] keeps the event and the acts together. A kill leaves both in the log or neither.
//! 3. Only then does the session do what the acts ask. Each of them is *open* until a later event names it in [`Event::settles`].
//! 4. After a restart, [`Log::open_acts`] gives those that are still open, and the session goes on with them.
//!
//! # Rows and names
//!
//! `n` numbers all rows of a session, in the order in which they came. `row` numbers those of one mind. An act is named by its kind and
//! its row, such as `bash12`, so no two acts of a mind share a name.
//!
//! # What is kept for speed alone
//!
//! The file also holds the memory of each mind, in pages. Without them a start would play every event again from the first one. With them
//! it plays only those after the last [`Log::save`]. They say nothing that the rows do not say.
//!
//! One process at a time may write a log. The daemon of a session holds a lock for that, and this crate does not check it.

use rusqlite::Connection;
use serde_json::value::RawValue;
use std::{path::Path, result};

mod acts;
mod events;
mod facts;
mod fault;
mod minds;
mod people;
mod tables;

/// The size of a page of the memory of a mind, in bytes.
pub const PAGE: usize = 4096;

/// The state of an act that was told to stop.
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

/// Something on its way into a mind.
#[derive(Clone, Debug, Default)]
pub struct Event {
  /// The mind that must hear it.
  pub mind: String,
  /// What it brings, such as `done bash12`. That of a person begins with his name, as [`who`] reads it. The log takes each key of a mind
  /// once.
  pub key: Option<String>,
  /// The event itself, a JSON array that begins with its kind.
  pub said: String,
  /// The acts that end with this event, each by its mind and its name.
  pub settles: Vec<(String, String)>,
  /// The connection that waits to hear that the event is kept, with the key that it used. The log does not keep it.
  pub client: Option<(u64, String)>,
}

/// An event with the row and the time that it takes in its mind.
#[derive(Clone, Debug)]
pub struct Step {
  /// The event.
  pub event: Event,
  /// Its row, one after the last row of its mind.
  pub row: i64,
  /// The time in seconds since 1970. It is never before that of the event before it, also when the clock was set back.
  pub at: f64,
}

/// An act that something outside must still do.
#[derive(Clone, Debug)]
pub struct Open {
  /// The mind that asks for it.
  pub mind: String,
  /// Its name, such as `bash12`.
  pub name: String,
  /// The act itself, a JSON array that begins with its kind.
  pub said: String,
  /// What [`Log::state`] kept of it last.
  pub state: Option<String>,
}

/// One row, as each client reads it.
#[derive(Debug, serde::Serialize)]
pub struct Fact {
  /// Its number in the session.
  pub n: i64,
  /// The mind that heard the event or asked for the act.
  pub mind: String,
  /// Its number in that mind.
  pub row: i64,
  /// The row of the event that caused this act, or 0 when this is an event.
  pub cause: i64,
  /// The time in seconds since 1970.
  pub at: f64,
  /// The event or the act itself.
  pub said: Box<RawValue>,
  /// Why the step of this event was undone, when it was.
  pub cut: Option<String>,
  /// The person who said this event, from the key that his login gave it.
  #[serde(skip_serializing_if = "Option::is_none")]
  pub who: Option<String>,
}

/// An event of the past with the acts that it caused.
#[derive(Debug)]
pub struct Past {
  /// The row of the event.
  pub row: i64,
  /// Its time in seconds since 1970.
  pub at: f64,
  /// The event itself.
  pub said: String,
  /// Its acts, in order.
  pub acts: Vec<String>,
}

/// A mind, as the log knows it.
pub struct Mind {
  /// Its name in the session.
  pub name: String,
  /// The digest of the texts that it began with: the engine, and each kit.
  pub base: String,
  /// How far its saved pages go.
  pub saved: Saved,
  /// A number of its own, from which its chance comes beside the row and the time. So two sessions with the same events draw other
  /// numbers. It is 0 for a mind of an older furb, whose chance came from the row alone.
  pub chance: i64,
}

/// Where a mind comes from.
pub struct Kin {
  /// The mind that it is a copy of, or nothing when it began fresh.
  pub source: Option<String>,
  /// The mind that asked for it, or nothing for the one that each session begins with.
  pub by: Option<String>,
}

/// How far the saved pages of a mind go.
#[derive(Debug)]
pub struct Saved {
  /// The last row whose step they hold.
  pub row: i64,
  /// The size of the memory, in bytes.
  pub size: i64,
  /// When its next timer is due, in seconds since 1970.
  pub clock: Option<f64>,
}

/// The kind of an event or of an act, which is its first word: `bash` for `["bash", "ls"]`.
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

/// Events, and the acts that they cause.
impl Log {
  /// Keeps an event and the acts that it caused in one transaction, and gives the acts that something outside must now do.
  ///
  /// The event takes the row of `step`, and its acts take the rows after it, in their order. Each of `acts` is a JSON array that begins
  /// with its kind. `waits` is JSON too, and says what each open prompt of the mind waits for from now on. The acts that the event
  /// settles end with it.
  ///
  /// Nothing may do an act before this returned, so whatever happens outside has its reason in the log.
  pub fn took(&mut self, step: &Step, acts: &[Box<RawValue>], waits: &str) -> Result<Vec<Open>> {
    events::took(&mut self.db, step, acts, waits)
  }

  /// Keeps an event whose step was cut, and why. It changed nothing in its mind, so [`Log::past`] leaves it out.
  pub fn cut(&mut self, step: &Step, why: &str) -> Result<()> {
    events::cut(&mut self.db, step, why)
  }

  /// Whether the log holds an event with this key. So a thing that comes twice counts once.
  pub fn knows(&self, mind: &str, key: &str) -> Result<bool> {
    events::knows(&self.db, mind, key)
  }

  /// The number, the row and the text of the event with this key.
  pub fn place(&self, mind: &str, key: &str) -> Result<Option<(i64, i64, String)>> {
    events::place(&self.db, mind, key)
  }

  /// What a row of a mind says.
  pub fn said(&self, mind: &str, row: i64) -> Result<String> {
    events::said(&self.db, mind, row)
  }

  /// The last row and the last time of a mind. A copy goes on from those of its source.
  pub fn last(&self, mind: &str) -> Result<(i64, f64)> {
    events::last(&self.db, mind)
  }
}

/// Acts that something outside must do.
impl Log {
  /// Each act that is still open, the oldest first. Each start goes through them, so what a kill cut off is taken up again.
  pub fn open_acts(&self) -> Result<Vec<Open>> {
    acts::open_acts(&self.db)
  }

  /// Keeps what the next start must know of an act. It comes before anything outside changes.
  pub fn state(&self, mind: &str, name: &str, state: &str) -> Result<()> {
    acts::state(&self.db, mind, name, state)
  }

  /// Whether an act was told to stop, which its state [`STOP`] says. It stays open until nothing of it runs, and its mind does not
  /// hear of that end.
  pub fn stopped(&self, mind: &str, name: &str) -> Result<bool> {
    acts::stopped(&self.db, mind, name)
  }

  /// Ends acts of which no mind must hear.
  pub fn settle(&mut self, settles: &[(String, String)]) -> Result<()> {
    acts::settle(&mut self.db, settles)
  }

  /// The text of a prompt by its name, such as `prompt7`, whether it is open or has its answer.
  pub fn question(&self, mind: &str, name: &str) -> Result<Option<String>> {
    acts::question(&self.db, mind, name)
  }

  /// The act that asked for a mind which is not born yet, as its mind and its name. Its state is the name that the new mind gets.
  pub fn maker(&self, name: &str) -> Result<Option<(String, String)>> {
    acts::maker(&self.db, name)
  }

  /// The person who gave the command in this row.
  pub fn author(&self, mind: &str, row: i64) -> Result<Option<String>> {
    acts::author(&self.db, mind, row)
  }
}

/// The people of a session: what each of them may do, and what goes on for them.
///
/// What changes among them is a row of no mind, so no mind hears it and [`Log::past`] never meets it.
impl Log {
  /// Keeps a change among the people, and gives its number and its row. `said` is a JSON array: `["right", who, may, by]` gives a right,
  /// `["came", who]` and `["gone", who, at]` say where somebody is. The log takes each key once, so a change that comes twice fails here:
  /// ask [`Log::place`] with an empty mind first.
  pub fn note(&mut self, at: f64, key: Option<&str>, said: &str) -> Result<(i64, i64)> {
    people::note(&mut self.db, at, key, said)
  }

  /// Each change among the people, the oldest first, and the time of the last row of the session, or 0.
  pub fn people(&self) -> Result<(Vec<String>, f64)> {
    people::people(&self.db)
  }

  /// The commands and the prompts of a person that have no answer yet, each as its mind, its name and its event.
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
    facts::glance(path)
  }
}

/// Minds, and what brings one back after a restart.
impl Log {
  /// Each mind that lives, by its name.
  pub fn minds(&self) -> Result<Vec<Mind>> {
    minds::minds(&self.db)
  }

  /// One mind. It must stand in the log.
  pub fn mind(&self, name: &str) -> Result<Mind> {
    minds::mind(&self.db, name)
  }

  /// Keeps a new mind that runs on the texts of `base`. A mind that stands already is left as it is.
  pub fn birth(&self, name: &str, base: &str) -> Result<()> {
    minds::birth(&self.db, name, base)
  }

  /// Keeps a new mind that begins as `source` stands now, also while that one takes a step. It gets the saved pages, and
  /// [`Log::past`] gives it the events of its source up to this moment. Its own rows go on from there, so no two acts that it knows
  /// share a name.
  pub fn copy(&mut self, name: &str, source: &str) -> Result<()> {
    minds::copy(&mut self.db, name, source)
  }

  /// Takes back a mind whose birth failed.
  pub fn unborn(&mut self, name: &str) -> Result<()> {
    minds::unborn(&mut self.db, name)
  }

  /// Whether a mind has this name or had it. The name of one that ended is never given again, since the rows go on naming it.
  pub fn named(&self, name: &str) -> Result<bool> {
    minds::named(&self.db, name)
  }

  /// Ends a mind. Its memory goes and its rows stay, so a person still reads what it did, and a copy of it keeps its past. It is not
  /// among [`Log::minds`] any more. Its open acts are not touched: settle them first.
  pub fn retire(&mut self, name: &str) -> Result<()> {
    minds::retire(&mut self.db, name)
  }

  /// Where a mind comes from, also one that has ended. It must stand in the log.
  pub fn kin(&self, name: &str) -> Result<Kin> {
    minds::kin(&self.db, name)
  }

  /// The events of a mind after a row, each with its acts. A step that was cut is not among them. A copy gets those of its source
  /// too, up to the moment of the copy.
  pub fn past(&self, mind: &str, after: i64) -> Result<Vec<Past>> {
    minds::past(&self.db, mind, after)
  }

  /// Each change of the engine or of a kit that a mind heard, the oldest first.
  pub fn changes(&self, mind: &str) -> Result<Vec<String>> {
    minds::changes(&self.db, mind)
  }

  /// The turns with which the model of a mind was last asked. The next request begins with the same ones, so its provider finds them
  /// in its cache.
  pub fn asked(&self, mind: &str) -> Result<Vec<Box<RawValue>>> {
    minds::asked(&self.db, mind)
  }

  /// The saved pages of a mind, each with its place in the memory, counted in [`PAGE`].
  pub fn pages(&self, mind: &str) -> Result<Vec<(usize, Vec<u8>)>> {
    minds::pages(&self.db, mind)
  }

  /// Keeps the pages that changed since the last save, and how far the saved memory goes with them.
  pub fn save<'a>(&mut self, mind: &str, saved: &Saved, pages: impl Iterator<Item = (usize, &'a [u8])>) -> Result<()> {
    minds::save(&mut self.db, mind, saved, pages)
  }

  /// Keeps which text of a file a mind knows, by its digest.
  pub fn saw(&self, mind: &str, path: &str, digest: &str) -> Result<()> {
    minds::saw(&self.db, mind, path, digest)
  }

  /// The digest of the text that a mind knows of a file.
  pub fn seen(&self, mind: &str, path: &str) -> Result<Option<String>> {
    minds::seen(&self.db, mind, path)
  }
}

/// What people look at.
impl Log {
  /// The rows after the number `after`, at most `most` of them, in order.
  pub fn facts(&self, after: i64, most: i64) -> Result<Vec<Fact>> {
    facts::facts(&self.db, after, most)
  }

  /// The last `most` rows before the number `before`, in order.
  pub fn older(&self, before: i64, most: i64) -> Result<Vec<Fact>> {
    facts::older(&self.db, before, most)
  }

  /// The row of each act that is still open, in order.
  pub fn open_facts(&self) -> Result<Vec<Fact>> {
    facts::open_facts(&self.db)
  }

  /// The text of a request that a mind heard. It stands under `key` when another mind asked, as `prompt main.prompt7`, else in the row
  /// that `name` gives, as `prompt7`.
  pub fn heard(&self, mind: &str, key: &str, name: &str) -> Result<Option<String>> {
    facts::heard(&self.db, mind, key, name)
  }

  /// What a mind heard and did since its model was last asked, which [`Log::asked`] does not hold yet, each with its row.
  pub fn since(&self, mind: &str) -> Result<Vec<(i64, String)>> {
    facts::since(&self.db, mind)
  }

  /// The number of the last row.
  pub fn head(&self) -> Result<i64> {
    facts::head(&self.db)
  }

  /// What each mind waits for, as [`Log::took`] last kept it.
  pub fn waits(&self) -> Result<Vec<(String, String)>> {
    facts::waits(&self.db)
  }

  /// What can be called in each mind as a command, as JSON that the mind last gave.
  pub fn commands(&self) -> Result<Vec<(String, String)>> {
    facts::commands(&self.db)
  }

  /// Each change of a setting with the mind that heard it, the oldest first.
  pub fn settings(&self) -> Result<Vec<(String, String)>> {
    facts::settings(&self.db)
  }

  /// The model of a mind as JSON: its name as `model`, the tokens that its last reply read as `used`, and the most that it can read as
  /// `window`.
  pub fn works(&self, mind: &str) -> Result<String> {
    facts::works(&self.db, mind)
  }

  /// What each mind spent on each model, in words for a person.
  pub fn cost(&self) -> Result<String> {
    facts::cost(&self.db)
  }
}
