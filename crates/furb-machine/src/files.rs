//! The files that an agent reads and writes, and how a kill leaves each of them whole.
//!
//! An *agent* is one model with its living Python. It names files by paths of its own, such as `~/notes.md` or `furb:kits/look.py`, and
//! [`Places`] says where they are on the disk.
//!
//! # How an agent changes a file
//!
//! 1. [`read`] or [`find`] gives the agent a text. [`Got::seen`] holds the digest of that text, which the caller keeps for the agent.
//! 2. [`plan`] takes the new text and the digest that was kept. When another text stands there by now, or the agent never read the file,
//!    it refuses, so an agent never writes over what it does not know. Nothing is written yet.
//! 3. The caller keeps [`Change::before`] and [`Change::after`] where a kill does not reach them. Then it calls [`Change::make`].
//! 4. When furb was killed in step 3, [`stands`] tells from these two digests whether the change was made.
//!
//! furb can be killed at any moment, also in the middle of a write. So a file is never changed in place: [`replace`] is the one way to
//! write a file that something reads later, and [`Change::make`] uses it too.
//!
//! Each function here waits for the disk. A caller that must not wait runs it on another thread.

use serde_json::Value;
use std::{collections::HashMap, io, path::{Path, PathBuf}};

mod place;
mod texts;
mod whole;

/// What an agent gets, or why not, in words for the model that asked.
pub type Outcome<T> = Result<T, String>;

/// Where a path of an agent can begin.
#[derive(Clone, Debug)]
pub struct Places {
  /// The folder of the session. A path with no other beginning is under it.
  pub folder: PathBuf,
  /// The home of the person, for a path that begins with `~`.
  pub home: PathBuf,
  /// The folder of the texts that furb is made of, for a path that begins with `furb:`.
  pub furb: PathBuf,
  /// The folder that furb keeps for the person, with his kits, for a path that begins with `$FURB_HOME/`, whether that variable is set or not.
  pub kept: PathBuf,
}

/// Which files an agent looks for.
#[derive(Clone, Debug)]
pub struct Wanted {
  /// The paths. A star in one fits any part of one name, such as in `src/*.rs`. A name that begins with a dot must be asked for with that dot.
  pub patterns: Vec<String>,
  /// The digest of each text that the agent has already, by its path. A file that still holds this text is left out.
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

/// A new text for one file, checked but not written.
#[derive(Debug)]
pub struct Change {
  /// The file on the disk.
  pub path: PathBuf,
  /// The digest of the text that stands there now, or nothing when there is no file.
  pub before: Option<String>,
  /// The digest of the new text.
  pub after: String,
  text: String,
}

/// Gives the text of a file, or the names in a folder, one on a line.
///
/// It refuses a file over 4 MiB and a file that is not UTF-8.
pub fn read(places: &Places, path: &str, cwd: &str) -> Outcome<Got> {
  texts::read(places, path, cwd)
}

/// Gives each file that is wanted, as pairs of path and text in the order of the patterns.
///
/// A file that cannot be read is left out. Of a longer file than [`Wanted::most`] the agent gets the beginning, and it does not count as
/// seen, so the agent cannot replace a text of which it knows a part.
pub fn find(places: &Places, wanted: &Wanted) -> Got {
  texts::find(places, wanted)
}

/// Checks that an agent may put `new` in the place of the file at `real`, and writes nothing.
///
/// `seen` is the digest that the agent last had of this file. A file that is not there yet needs none. `path` is the name that the agent
/// gave, for the words of a refusal.
pub fn plan(real: PathBuf, path: &str, new: String, seen: Option<&str>) -> Outcome<Change> {
  texts::plan(real, path, new, seen)
}

/// Whether a change stands on the disk, for one that a kill may have cut off.
///
/// It fails when the file holds neither the old text nor the new one, since someone else wrote it then.
pub fn stands(path: &Path, before: Option<&str>, after: &str) -> Outcome<bool> {
  texts::stands(path, before, after)
}

/// The same words for each way to name a file: by a link, in capitals or by a longer path. Changes of the same file wait for each other
/// by it.
///
/// Two files whose names differ only in capitals get the same words too. They wait without need, which does no harm.
pub fn identity(real: &Path) -> String {
  place::identity(real)
}

/// Puts `text` in the place of the file at `path`. A kill or a loss of power leaves the old text or the new one, never a part of it.
///
/// Once this returns, the new text is on the disk. Missing folders are made, a link is followed to the file that it names, and that
/// file keeps its permissions.
///
/// Two writes of the same path in one process must not overlap, since both would use the same file beside it.
pub fn replace(path: &Path, text: &[u8]) -> io::Result<()> {
  whole::replace(path, text)
}

/// The digest of a text: its SHA-256 in hexadecimal digits. Two texts with the same digest are the same text.
pub fn digest(text: &[u8]) -> String {
  whole::digest(text)
}

impl Places {
  /// Where a path of an agent is on the disk. `cwd` is the folder from which the agent counts, or `.` for the folder of the session.
  pub fn real(&self, cwd: &str, path: &str) -> PathBuf {
    place::real(self, cwd, path)
  }
}

impl Change {
  /// Writes the new text, and gives its length for the agent.
  ///
  /// The file is read once more right before, since a command can have changed it after [`plan`]. Then this refuses.
  pub fn make(&self) -> Outcome<Got> {
    texts::make(self)
  }

  /// What [`Change::make`] gave, for a change that stands already.
  pub fn made(&self) -> Got {
    texts::made(self)
  }
}
