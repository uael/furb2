//! fault: how an error of the system gets its path.
use crate::Fault;
use std::{io, path::Path};

impl Fault {
  /// The error of a file, with its path.
  pub(crate) fn at(path: &Path) -> impl FnOnce(io::Error) -> Self {
    let path = path.display().to_string();
    move |why| Self::File(path, why)
  }
}
