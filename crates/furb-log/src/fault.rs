//! What goes wrong in here, in words for a person.

use crate::Fault;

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
