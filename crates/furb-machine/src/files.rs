//! The files that an agent reads and writes, and how a kill leaves each of them whole.
//!
//! An *agent* is one model with its living Python. It names files by paths of its own, such as `~/notes.md` or `furb://kits/look.py`, and
//! [`Places`] says where they are on the disk.
//!
//! # How an agent changes a file
//!
//! 1. [`read`] or [`find`] gives the agent a text. [`Got::seen`] holds the digest of that text, which the caller keeps once the agent has it.
//! 2. [`plan`] takes the new text and its [`Basis`]. When another text stands there by now, or the agent never read the file, it refuses,
//!    so an agent never writes over what it does not know. Nothing is written yet.
//! 3. The caller keeps [`Change::before`] and [`Change::after`] where a kill does not reach them. Then it calls [`Change::make`].
//! 4. When furb was killed in step 3, [`stands`] tells from these two digests whether the change was made, and clears what the kill left.
//!
//! While a change of `name` is made, `.name.<mark>.part` or `.name.<mark>.new` stands beside it. A file that has such a name already is left alone,
//! and the change is refused. No text of someone else is ever removed: one that finds no way back to its place gets the name
//! `<name>.aside<n>`, and the refusal says so.
//!
//! furb can be killed at any moment, also in the middle of a write. So a file is never changed in place: a new one takes its place whole,
//! by [`replace`] for the files of furb and by [`Change::make`] for those that others write too.
//!
//! # The files of furb itself
//!
//! What furb keeps for itself alone goes through [`keep`] and [`kept`]. Its first line says that furb made it, its [`Kind`] and its length, and
//! its second one is a note of who keeps it.
//! Any other file in that place, and one that is torn, is set aside under another name. So nothing of another program is written over or
//! deleted, whatever stands where furb looks for its own.
//!
//! Each function here waits for the disk. A caller that must not wait runs it on another thread.

use serde_json::Value;
use std::{collections::HashMap, fs::File, io, path::{Path, PathBuf}};

mod kept;
mod place;
mod texts;
mod whole;
mod written;

/// What an agent gets, or why not, in words for the model that asked.
pub type Outcome<T> = Result<T, String>;

/// Where a path of an agent can begin.
#[derive(Clone, Debug)]
pub struct Places {
  /// The folder of the session. A path with no other beginning is under it.
  pub folder: PathBuf,
  /// The home of the person, for a path that begins with `~`.
  pub home: PathBuf,
  /// The folder of the texts that furb is made of, for a path that begins with `furb://` or `$FURB_ROOT/`.
  pub furb: PathBuf,
  /// The folder that furb keeps for the person, with his kits, for a path that begins with `$FURB_HOME/`, whether that variable is set or not.
  pub kept: PathBuf,
  /// The scratch folder of the agent that asks, which its commands get as `$TMPDIR`, for a path that begins so. A person has none.
  pub own: Option<PathBuf>,
}

/// Which files an agent looks for.
#[derive(Clone, Debug)]
pub struct Wanted {
  /// The paths. A star in one fits any part of one name, such as in `src/*.rs`. A name that begins with a dot must be asked for with that dot.
  pub patterns: Vec<String>,
  /// The digest of each text that the agent has already, by its path. A file that still holds this text is left out, and so is one whose first
  /// `most` characters are this text.
  pub known: HashMap<String, String>,
  /// The most characters to give of each file, or 0 for all.
  pub most: usize,
  /// The folder from which the paths go, itself a path of the agent.
  pub cwd: String,
}

/// What an agent gets, and what it knows from now on.
#[derive(Debug)]
pub struct Got {
  /// The value for its program.
  pub value: Value,
  /// Each file of which it now knows the whole text: the path on the disk and the digest.
  pub seen: Vec<(String, String)>,
}

/// What gives an agent the right to put a new text in the place of a file.
#[derive(Debug)]
pub enum Basis {
  /// The digest of the text that the new one was made from. That text must still stand there.
  Made(String),
  /// The digest that the agent last had of the file, or nothing when it never read it. A file that is gone by now is made anew.
  Seen(Option<String>),
}

/// A new text for one file, checked but not written.
#[derive(Debug)]
pub struct Change {
  path: PathBuf,
  before: Option<String>,
  after: String,
  text: String,
}

/// What a file of furb is for.
#[derive(Clone, Copy, Debug)]
pub struct Kind {
  /// One word, such as `snapshot`.
  pub name: &'static str,
  /// The version of its form. A furb that knows another one sets the file aside.
  pub version: u32,
}

/// How many bytes stand before the text of a file that furb keeps for itself. A file can be mapped only from a multiple of the page of the
/// machine, and this is one on each.
pub const FRONT: usize = 1 << 16;

/// A file that furb keeps for itself. No byte of it changes any more, since a new one takes its place whole. So it can be mapped.
///
/// Only [`kept`] makes one, so nobody maps another file for it.
#[derive(Debug)]
pub struct Kept {
  file: File,
  note: String,
  size: usize,
}

impl Kept {
  /// Open for reading, at the text. The text begins after [`FRONT`] bytes.
  pub fn file(&self) -> &File { &self.file }
  /// The line that was kept with the text.
  pub fn note(&self) -> &str { &self.note }
  /// How many bytes the text has.
  pub fn size(&self) -> usize { self.size }
}

/// Opens a file that furb keeps for itself, or gives nothing when none stands there. Something else, and a part of a text, gets another name.
pub fn kept(path: &Path, kind: Kind) -> io::Result<Option<Kept>> { kept::kept(path, kind) }

/// Whether this process wrote in each `part` bytes of a memory since a [`Kept`] was mapped to its begin.
///
/// Where it says no, the memory holds what the file gave, or zeros behind its end. It reads none of that memory, and says yes for all of it
/// where the system does not tell. It begins at a page of the machine, of which `part` is a whole one or a part.
pub fn written(memory: &[u8], part: usize) -> Vec<bool> { written::written(memory, part) }

/// Keeps `text` and one line about it at `path` for furb itself, as [`replace`] does. Something else that stands there is set aside first.
pub fn keep(path: &Path, kind: Kind, note: &str, text: &[u8]) -> io::Result<()> { kept::keep(path, kind, note, text) }

/// The [`FRONT`] bytes that [`keep`] puts before a text of this size. Who writes only what changed in a clone of the file needs them.
///
/// # Panics
///
/// When `note` is more than one line, or does not fit in these bytes. So does [`keep`].
pub fn front(kind: Kind, note: &str, size: usize) -> Vec<u8> { kept::front(kind, note, size) }

/// Copies an open file to a place where nothing stands. On a disk that can, both share their blocks, so it takes no time.
///
/// It closes no handle of the source, as [`std::fs::copy`] does: a process that closes a file loses each lock that it holds there.
pub fn copy(from: &File, to: &Path) -> io::Result<()> { whole::copy(from, to) }

/// Brings all that was written to these files onto the disk itself, with one wait for the disk however many they are. One that is gone is
/// passed over.
pub fn sync(paths: &[PathBuf]) -> io::Result<()> { whole::sync(paths) }

/// What came of a look at a path, or nothing where nothing stands. Each other fault stays one, so a disk that fails never looks like an empty place.
pub fn there<T>(got: io::Result<T>) -> io::Result<Option<T>> { whole::there(got) }

/// Gives a file the name `<name>.aside<n>` beside its place, one that nothing has, and says which. So nothing in it is lost.
pub fn aside(path: &Path) -> io::Result<PathBuf> { whole::aside(path, path) }

/// Gives the text of a file, or the names in a folder, one on a line.
///
/// It refuses a file over 4 MiB, a file that is not UTF-8, and what is no file, such as a pipe.
pub fn read(places: &Places, path: &str, cwd: &str) -> Outcome<Got> { texts::read(places, path, cwd) }

/// Gives each file that is wanted, as pairs of path and text in the order of the patterns.
///
/// A file that cannot be read is left out. Of a longer file than [`Wanted::most`] the agent gets the beginning, and it does not count as
/// seen, so the agent cannot replace a text of which it knows a part. Past 64 MiB in all it refuses, since a list that lacks files looks whole.
pub fn find(places: &Places, wanted: &Wanted) -> Outcome<Got> { texts::find(places, wanted) }

/// Checks that an agent may put `new` in the place of the file at `real`, and writes nothing.
///
/// It refuses a file that nobody may write, as its permissions say. `path` is the name that the agent gave, for the words of a refusal.
pub fn plan(real: PathBuf, path: &str, new: String, basis: &Basis) -> Outcome<Change> { texts::plan(real, path, new, basis) }

/// Whether a change stands on the disk, for one that a kill may have cut off.
///
/// It fails when the file holds neither the old text nor the new one, since someone else wrote it then. A text of someone else that the
/// change had just replaced is put back first. Give it the `mark` of [`Change::make`].
pub fn stands(path: &Path, before: Option<&str>, after: &str, mark: &str) -> Outcome<bool> { texts::stands(path, before, after, mark) }

/// Puts `text` in the place of the file at `path`. A kill or a loss of power leaves the old text or the new one, never a part of it.
///
/// Once this returns, the new text is on the disk. A link is followed to the file that it names, and that file keeps its permissions. A folder
/// that is missing is an error: who still writes into a session that a person removed would make it anew.
///
/// The writes of furb in one folder take turns, also those of two sessions.
pub fn replace(path: &Path, text: &[u8]) -> io::Result<()> { whole::replace(path, text) }

/// As [`replace`], for what may be lost with the power: it waits for no disk. One process alone writes there.
pub fn lays(path: &Path, text: &[u8]) -> io::Result<()> { whole::lays(path, text) }

/// The bytes that are free for this person on the disk of `path`.
pub fn room(path: &Path) -> io::Result<u64> { whole::room(path) }

/// The digest of a text: its SHA-256 in hexadecimal digits. Two texts with the same digest are the same text.
pub fn digest(text: &[u8]) -> String { whole::digest(text) }

impl Places {
  /// Where a path of an agent is on the disk. `cwd` is the folder from which the agent counts, or `.` for the folder of the session.
  pub fn real(&self, cwd: &str, path: &str) -> PathBuf { place::real(self, cwd, path) }

  /// A path of the disk for a person and an agent: `~/src` for one under the home of the person, and else the whole of it.
  pub fn short(&self, path: &Path) -> String { place::short(&self.home, path) }
}

impl Change {
  /// The file on the disk.
  pub fn path(&self) -> &Path { &self.path }

  /// The digest of the text that stood there at [`plan`], or nothing when there was no file.
  pub fn before(&self) -> Option<&str> { self.before.as_deref() }

  /// The digest of the new text.
  pub fn after(&self) -> &str { &self.after }

  /// Writes the new text, and gives its length for the agent.
  ///
  /// `mark` names this one write among all that furb ever makes in that folder, and is the same again after a kill.
  /// `stopped` is asked once, while no other write of furb runs in the folder and right before the text takes its place. When it says yes,
  /// nothing changes and the change is refused. After a no the write goes through.
  ///
  /// It refuses when a command or a person changed the file after [`plan`], at any moment up to the end of the write, and their text
  /// stays. Of two sessions that change one text at once, one holds and the other is refused. A disk that cannot exchange two files in one
  /// step leaves a gap of some microseconds.
  pub fn make(self, mark: &str, stopped: impl FnOnce() -> bool) -> Outcome<Got> { texts::make(self, mark, stopped) }
}
