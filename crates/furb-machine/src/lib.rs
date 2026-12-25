//! What furb does on the machine for an agent: it reads and writes files, and it runs commands. Both hold when furb is killed.
//!
//! - [`files`] reads and changes files. A kill leaves each of them whole, and no text is written over one that the agent never read.
//! - [`job`] runs commands that go on without furb, so a restart finds them running or finds how they ended.
//!
//! Nothing here knows what a session is or keeps a state in memory. All that must outlive a kill stands in files, and the caller says where.

use std::{error::Error, fmt, fs::File, io, path::Path, result};

pub mod files;
pub mod job;
mod base;

/// What went wrong, in words for a person: what failed, where, and why. Each crate of furb gives this one.
///
/// It is no [`Error`] itself, so `?` takes each error into it, with the name of the crate that it comes from. The error of a file says no
/// path, so give it one by [`Fault::at`].
pub struct Fault(pub String);

/// What a function of furb gives, or why not.
pub type Result<T, E = Fault> = result::Result<T, E>;

impl Fault {
  /// Says where an error came about, such as `fs::read(&path).map_err(Fault::at(&path))` or `map_err(Fault::at("the terminal"))`.
  pub fn at<E: fmt::Display>(place: impl AsRef<Path>) -> impl Fn(E) -> Self { base::at(place) }
}

impl<E: Error + 'static> From<E> for Fault {
  fn from(why: E) -> Self { base::from(&why) }
}

impl fmt::Display for Fault {
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result { f.write_str(&self.0) }
}

/// A program that ends with it prints it so.
impl fmt::Debug for Fault {
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result { f.write_str(&self.0) }
}

/// A text for a person, with `~` in the place of his home at the head of each path. Give a program the text as it was: to a shell `~` inside
/// of quotes is no folder.
///
/// ```
/// let text = "/home/ada: no /home/ada/a.rs, and FURB=/home/ada/b. /home/adam and /mnt/home/ada stay";
/// assert_eq!(furb_machine::homed("/home/ada".as_ref(), text), "~: no ~/a.rs, and FURB=~/b. /home/adam and /mnt/home/ada stay");
/// assert_eq!(furb_machine::homed("/".as_ref(), "/etc"), "/etc");
/// ```
pub fn homed(home: &Path, text: &str) -> String { base::homed(home, text) }

/// The seconds since 1970.
pub fn now() -> f64 { base::now() }

/// How many seconds the clock on the wall is ahead of UTC at a moment.
pub fn zone(at: f64) -> i32 { base::zone(at) }

/// This share, from 0 to 1, of the memory of the machine, in bytes. Where the system does not tell that memory it is without a bound.
pub fn share(of: f64) -> u64 { job::processes::share(of) }

/// Gives the thread that calls it its turn before the other work of the machine, for one on which a person waits.
///
/// What it starts and each other thread keep the usual turn. A system that knows no such thing leaves all as it was.
pub fn goes_first() { base::goes_first() }

/// Lets this process, and what it starts, have 10,240 files open at once, or as many as the system allows it when that is less.
///
/// The usual bound is 256 on macOS and 1024 on Linux, and a session keeps some files open for each of its agents.
pub fn opens_many() -> io::Result<()> { base::opens_many() }

/// Takes the lock of the file at `path`, which is made when it is missing. It gives nothing while another process holds it.
///
/// Nor while the one that wrote itself last into it by [`sign`] still lives, since one that becomes another program lets go of it for a moment.
/// The lock ends with the last copy of the file that this gives, so also with each process that got one.
pub fn held(path: &Path) -> io::Result<Option<File>> { base::held(path) }

/// Writes who this process is into a file whose lock it holds, so that [`end_holder`] can end it.
///
/// Each one that takes the lock signs anew, since the file keeps the name of the one before.
pub fn sign(lock: &File) -> io::Result<()> { job::processes::sign(lock) }

/// Whether the process that wrote itself last into the file at `path` by [`sign`] still lives, also as another program since. It takes no lock,
/// so it never keeps one from who begins at this moment.
///
/// A new holder has the lock before it signs, so for a moment this speaks of the one before.
pub fn signer_lives(path: &Path) -> bool { job::processes::Leader::stands(path, 0) }

/// Ends the process that holds the lock of the file at `path`, as one that hangs, and says whether one was told to end. It hears no word before.
///
/// False says that nobody holds the lock, or that the holder did not [`sign`], also when it is about to: so look again before you believe it. True
/// says that the system was asked. One that waits for a disk can go on for as long as the disk does, and once it is gone anybody can take the lock.
pub fn end_holder(path: &Path) -> io::Result<bool> { job::processes::end_holder(path) }
