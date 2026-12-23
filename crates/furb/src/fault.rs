//! fault: the one error of the crate. Each says what failed and where, in words for a person.
use std::{io, path::Path, result};

#[derive(Debug, thiserror::Error)]
pub(crate) enum Fault {
  #[error("{0}: {1}")]
  File(String, io::Error),
  #[error("a text that is no JSON: {0}")]
  Json(#[from] serde_json::Error),
  #[error(transparent)]
  Interpreter(#[from] furb_agent::Fault),
  #[error(transparent)]
  Config(#[from] furb_config::Fault),
  #[error(transparent)]
  Protocol(#[from] furb_protocol::Fault),
  #[error(transparent)]
  Session(#[from] furb_session::Fault),
  #[error(transparent)]
  Window(#[from] furb_window::Fault),
  #[error("{0}")]
  Refused(String),
  /// A command was given other words than it takes. Who called it knows its usage.
  #[error("these words do not fit")]
  Words,
}

impl Fault {
  /// The error of a file, with its path.
  pub(crate) fn at(path: &Path) -> impl FnOnce(io::Error) -> Self {
    let path = path.display().to_string();
    move |why| Self::File(path, why)
  }
}

pub(crate) type Result<T, E = Fault> = result::Result<T, E>;
