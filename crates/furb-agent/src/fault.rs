//! fault: what the interpreter says when it fails.
use furb_machine::Fault;
use std::fmt;

/// A fault of the interpreter itself, with all that led to it.
pub(crate) fn interpreter(why: impl fmt::Debug) -> Fault {
  Fault(format!("the interpreter: {why:?}"))
}
