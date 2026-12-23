//! fault: how an error of a file or of a text becomes words for a person.
use crate::Fault;
use std::{io, path::Path};

impl Fault {
  /// The error of a file, with its path.
  pub(crate) fn at(path: &Path) -> impl FnOnce(io::Error) -> Self {
    let path = path.display().to_string();
    move |why| Self(format!("{path}: {why}"))
  }
}

impl From<serde_json::Error> for Fault {
  fn from(why: serde_json::Error) -> Self {
    Self(format!("a text that is no JSON: {why}"))
  }
}
