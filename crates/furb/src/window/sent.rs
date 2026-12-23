//! sent: what a person said from his window, and so what may go out in his name.
//!
//! An event goes out in the step of a key or a click, or when the very same line began in such a step before: after a link that broke, or
//! after a window that was killed, it goes again. The host alone knows this, in its memory and in a file that no heap reaches, so no part
//! can claim that an event began with a key.
use crate::{fault::{Fault, Result}, files};
use serde_json::Value;
use std::{fs, path::PathBuf};

/// More lines than this never wait for a session at once.
const MOST: usize = 500;

pub(super) struct Sent {
  path: PathBuf,
  lines: Vec<Value>,
}

impl Sent {
  /// What this file holds of the windows before. A file that cannot be read lets nothing through, and each such line comes back to its person.
  pub(super) fn open(path: PathBuf) -> Self {
    let lines = fs::read(&path).ok().and_then(|text| serde_json::from_slice(&text).ok()).unwrap_or_default();
    Self { path, lines }
  }

  /// Whether a line may go to the session as this person. A line with no key is no event, and a session refuses one that would be.
  pub(super) fn takes(&mut self, acting: bool, who: &str, line: &Value) -> Result<bool> {
    if line.get("who").is_some_and(|named| named != who) {
      return Ok(false);
    }
    if key(line).is_empty() || self.lines.contains(line) {
      return Ok(true);
    }
    if !acting {
      return Ok(false);
    }
    self.lines.push(line.clone());
    self.lines.drain(..self.lines.len().saturating_sub(MOST));
    let text = Value::from(self.lines.as_slice()).to_string();
    files::replace(&self.path, text.as_bytes()).map_err(Fault::at(&self.path))?;
    Ok(true)
  }

  /// Forget what no longer waits. It gives nobody a right, so a heap may ask for it.
  pub(super) fn keeps(&mut self, waiting: Option<&Value>) {
    self.lines.retain(|line| waiting.and_then(|those| those.get(key(line))).is_some());
  }
}

fn key(line: &Value) -> &str {
  line.get("key").and_then(Value::as_str).unwrap_or_default()
}

#[cfg(test)]
mod tests {
  use super::*;
  use serde_json::json;
  use std::{env, process};

  #[test]
  fn only_a_step_of_a_person_begins_an_event_and_it_goes_again_after_a_restart() {
    let path = env::temp_dir().join(format!("furb-sent-{}.json", process::id()));
    let (one, other) = (json!({"key": "a.1", "say": "hi"}), json!({"key": "a.1", "say": "ho"}));
    let mut sent = Sent::open(path.clone());
    assert!(!sent.takes(false, "ada", &one).unwrap());
    assert!(sent.takes(true, "ada", &one).unwrap());
    let mut sent = Sent::open(path.clone());
    assert!(sent.takes(false, "ada", &one).unwrap());
    assert!(!sent.takes(false, "ada", &other).unwrap(), "a known key lets no other words through");
    assert!(sent.takes(false, "ada", &json!({"who": "ada", "facts": 0})).unwrap());
    assert!(!sent.takes(true, "ada", &json!({"who": "bob", "facts": 0})).unwrap());
    sent.keeps(Some(&json!({})));
    assert!(!sent.takes(false, "ada", &one).unwrap());
    fs::remove_file(path).unwrap();
  }
}
