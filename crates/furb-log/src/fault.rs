//! What goes wrong in here, in words for a person.

use crate::Fault;
use std::{io, path::Path};

impl Fault {
  /// What went wrong with a file, with its place.
  pub(crate) fn at(place: &Path) -> impl Fn(io::Error) -> Self {
    move |why| Self(format!("{}: {why}", place.display()))
  }
}

impl From<rusqlite::Error> for Fault {
  fn from(why: rusqlite::Error) -> Self {
    Self(format!("the log: {why}"))
  }
}

impl From<serde_json::Error> for Fault {
  fn from(why: serde_json::Error) -> Self {
    Self(format!("a text that is no JSON: {why}"))
  }
}
