//! What goes wrong in here, in words for a person.

use crate::Fault;
use std::{fmt, io, path::Path};

/// A fault of the guest itself.
pub(crate) fn guest(why: impl fmt::Debug) -> Fault {
  Fault(format!("the guest: {why:?}"))
}

/// A fault of a file, with its path.
pub(crate) fn at(path: &Path) -> impl FnOnce(io::Error) -> Fault {
  move |why| Fault(format!("{}: {why}", path.display()))
}

/// A fault of the library, which is one JSON text.
pub(crate) fn json(why: impl fmt::Display) -> Fault {
  Fault(format!("a text that is no JSON: {why}"))
}
