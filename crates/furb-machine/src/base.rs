//! What [`crate`] offers beside its two parts: a fault, the clock and a lock.
use crate::Fault;
use std::{any::type_name, error::Error, fmt, fs::{self, File, TryLockError}, io, path::Path, time::{SystemTime, UNIX_EPOCH}};

pub(crate) fn at<E: fmt::Display>(place: &Path) -> impl Fn(E) -> Fault + use<E> {
  let place = place.display().to_string();
  move |why| Fault(format!("{place}: {why}"))
}

pub(crate) fn from<E: Error + 'static>(why: &E) -> Fault {
  let from = type_name::<E>();
  Fault(format!("{}: {why}", from.split_once("::").map_or(from, |(from, _)| from)))
}

#[expect(clippy::disallowed_methods, reason = "this is the one place that reads the clock")]
pub(crate) fn now() -> f64 {
  SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |since| since.as_secs_f64())
}

pub(crate) fn held(path: &Path) -> io::Result<Option<File>> {
  let file = fs::OpenOptions::new().read(true).write(true).create(true).truncate(false).open(path)?;
  match file.try_lock() {
    Ok(()) => Ok(Some(file)),
    Err(TryLockError::WouldBlock) => Ok(None),
    Err(TryLockError::Error(why)) => Err(why),
  }
}
