//! fault: what the interpreter says when it fails.
use crate::Stopped;
use furb_machine::Fault;
use std::fmt;

/// A fault of the interpreter itself, with all that led to it.
pub(crate) fn interpreter(why: impl fmt::Debug) -> Fault {
  Fault(format!("the interpreter: {why:?}"))
}

/// In words for a person.
impl fmt::Display for Stopped {
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
    match self {
      Self::Cut { why, .. } => write!(f, "its step was cut: {why}"),
      Self::Raised(why) => write!(f, "it raised: {why}"),
    }
  }
}
