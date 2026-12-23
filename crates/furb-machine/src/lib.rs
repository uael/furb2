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
  pub fn at<E: fmt::Display>(place: impl AsRef<Path>) -> impl Fn(E) -> Self { move |why| base::at(place.as_ref(), why) }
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

/// The seconds since 1970.
pub fn now() -> f64 { base::now() }

/// Takes the lock of the file at `path`, which is made when it is missing. It gives nothing while another process holds it.
///
/// The lock ends with the last copy of the file that this gives, so also with each process that got one.
pub fn held(path: &Path) -> io::Result<Option<File>> { base::held(path) }
