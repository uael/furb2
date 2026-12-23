//! What furb does on the machine for an agent: it reads and writes files, and it runs commands. Both hold when furb is killed.
//!
//! - [`files`] reads and changes files. A kill leaves each of them whole, and no text is written over one that the agent never read.
//! - [`job`] runs commands that go on without furb, so a restart finds them running or finds how they ended.
//!
//! Nothing here knows what a session is or keeps a state in memory. All that must outlive a kill stands in files, and the caller says where.

use std::{any::type_name, error::Error, fmt, fs::{self, File, TryLockError}, io, path::Path, result, time::{SystemTime, UNIX_EPOCH}};

pub mod files;
pub mod job;

/// What went wrong, in words for a person: what failed, where, and why. Each crate of furb gives this one.
///
/// It is no [`Error`] itself, so `?` takes each error into it, with the name of the crate that it comes from. The error of a file says no
/// path, so give it one by [`Fault::at`].
pub struct Fault(pub String);

/// What a function of furb gives, or why not.
pub type Result<T, E = Fault> = result::Result<T, E>;

impl Fault {
  /// Says where an error came about, such as `fs::read(&path).map_err(Fault::at(&path))` or `map_err(Fault::at("the terminal"))`.
  pub fn at<E: fmt::Display>(place: impl AsRef<Path>) -> impl Fn(E) -> Self {
    let place = place.as_ref().display().to_string();
    move |why| Self(format!("{place}: {why}"))
  }
}

impl<E: Error + 'static> From<E> for Fault {
  fn from(why: E) -> Self {
    let from = type_name::<E>();
    Self(format!("{}: {why}", from.split_once("::").map_or(from, |(from, _)| from)))
  }
}

impl fmt::Display for Fault {
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result { f.write_str(&self.0) }
}

/// A program that ends with it prints it so.
impl fmt::Debug for Fault {
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result { f.write_str(&self.0) }
}

/// The seconds since 1970.
#[expect(clippy::disallowed_methods, reason = "this is the one place that reads the clock")]
pub fn now() -> f64 { SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |since| since.as_secs_f64()) }

/// Takes the lock of the file at `path`, which is made when it is missing. It gives nothing while another process holds it.
///
/// The lock ends with the last copy of the file that this gives, so also with each process that got one.
pub fn held(path: &Path) -> io::Result<Option<File>> {
  let file = fs::OpenOptions::new().read(true).write(true).create(true).truncate(false).open(path)?;
  match file.try_lock() {
    Ok(()) => Ok(Some(file)),
    Err(TryLockError::WouldBlock) => Ok(None),
    Err(TryLockError::Error(why)) => Err(why),
  }
}
