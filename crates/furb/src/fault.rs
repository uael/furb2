//! fault: the one error of the crate, in words for a person. It is no `Error` itself, so each one becomes it by `?`.
use std::{error::Error, io, path::Path, result};

pub(crate) enum Fault {
  /// A command was given other words than it takes. Who called it knows its usage.
  Words,
  Refused(String),
}

pub(crate) type Result<T, E = Fault> = result::Result<T, E>;

impl<E: Error> From<E> for Fault {
  fn from(why: E) -> Self {
    Self::Refused(why.to_string())
  }
}

impl Fault {
  /// The error of a file, with its path, or of anything else that has a name.
  pub(crate) fn at(path: impl AsRef<Path>) -> impl FnOnce(io::Error) -> Self {
    move |why| Self::Refused(format!("{}: {why}", path.as_ref().display()))
  }

  pub(crate) fn told(&self) -> &str {
    if let Self::Refused(why) = self { why } else { "these words do not fit" }
  }
}
