//! sent: what a person said from his window, and so what may go out in his name.
//!
//! An event goes out in the step of a key or a click, or when the very same line began in such a step before: after a link that broke, or
//! after a window that was killed, it goes again. The host alone knows this, in its memory and in a file that no sandbox reaches, so no widget
//! can claim that an event began with a key.
use super::slot::{Stored, read};
use crate::{Fault, Result, tree::Tree};
use bumpalo::Bump;
use furb_machine::files::{self, Kind};
use serde_json::Value;
use std::path::{Path, PathBuf};

/// How long the last words of a person may take to come after the key that sends them.
const LATER: f64 = 10.0;
/// More lines than this never wait for a session at once: each message takes two, and 300 of them waited at a link that was cut again and again.
const MOST: usize = 5000;
const LINES: Kind = Kind { name: "sent", version: 1 };

pub(super) struct Sent {
  lines: Vec<Value>,
  /// These lines, for the next window.
  pub(super) file: Stored,
  /// The one event that a key or a click allowed for later, without its words, and until when.
  promise: Option<(Value, f64)>,
}

impl Sent {
  /// What this file holds of the window before. One that cannot be read lets nothing through, and each such line comes back to its person.
  pub(super) fn open(path: PathBuf) -> Result<Self> {
    Ok(Self { lines: read(&path, LINES)?, file: Stored::new(path, LINES), promise: None })
  }

  /// Whether a line may go to the session as this person. A line with no key is no event, and a session refuses one that would be. A login
  /// would give him another name. One that begins here is due in the file before it goes. What he only began to write, a `keep` and no word more,
  /// goes with no key of his: nobody but his own other clients reads it, and the next one stands for it when it is lost.
  pub(super) fn takes(&mut self, acting: bool, line: &Value, now: f64) -> bool {
    if line.get("login").is_some() {
      return false;
    }
    let begun = line.get("keep").is_some() && line.as_object().is_some_and(|line| line.keys().all(|word| matches!(&**word, "key" | "keep" | "value" | "was" | "until")));
    if key(line).is_empty() || begun || self.lines.contains(line) {
      return true;
    }
    if !acting && self.promise.take_if(|(event, until)| now <= *until && fits(event, line)).is_none() {
      return false;
    }
    self.lines.push(line.clone());
    self.lines.drain(..self.lines.len().saturating_sub(MOST));
    (self.file.text, self.file.due) = (Value::from(&*self.lines).to_string(), 0.0);
    true
  }

  /// Let one event go later with no key, since its last words are still on their way. All but the words is fixed now.
  pub(super) fn promises(&mut self, acting: bool, event: &Value, now: f64) {
    if acting && !key(event).is_empty() {
      self.promise = Some((event.clone(), now + LATER));
    }
  }

  /// The person did something else, so what he promised before goes no more.
  pub(super) fn moves(&mut self) {
    self.promise = None;
  }

  /// Forget what no longer waits, as the state of the widgets says. It gives nobody a right, so a sandbox may ask for it.
  pub(super) fn keeps(&mut self, state: &str, arena: &Bump) -> Result<()> {
    if !self.lines.is_empty() {
      let waiting = Tree::of(state, arena)?.get("sent");
      self.lines.retain(|line| !matches!(waiting.get(key(line)), Tree::Nothing));
    }
    Ok(())
  }
}

/// Let a window send again what another one that is closed said, and never got to its session.
pub(super) fn joins(own: &Path, other: &Path) -> Result<()> {
  let lines = [read::<Vec<Value>>(other, LINES)?, read(own, LINES)?].concat();
  files::keep(own, LINES, "", Value::from(lines).to_string().as_bytes()).map_err(Fault::at(own))
}

/// Whether a line is the promised event with its words, and nothing else.
fn fits(event: &Value, line: &Value) -> bool {
  let mut bare = line.clone();
  let words = bare.as_object_mut().and_then(|bare| bare.remove("say"));
  words.is_some_and(|words| words.is_string()) && bare == *event
}

fn key(line: &Value) -> &str {
  line.get("key").and_then(Value::as_str).unwrap_or_default()
}

#[cfg(test)]
mod tests {
  use super::*;
  use serde_json::json;
  use std::{env, fs, process};

  #[test]
  fn only_a_step_of_a_person_begins_an_event_and_it_goes_again_after_a_restart() {
    let path = env::temp_dir().join(format!("furb-sent-{}.json", process::id()));
    let (one, other) = (json!({"key": "a.1", "say": "hi"}), json!({"key": "a.1", "say": "ho"}));
    let mut sent = Sent::open(path.clone()).unwrap();
    assert!(!sent.takes(false, &one, 0.0));
    assert!(sent.takes(true, &one, 0.0));
    assert_eq!(sent.file.keep(f64::INFINITY), None);
    let mut sent = Sent::open(path.clone()).unwrap();
    assert!(sent.takes(false, &one, 0.0));
    assert!(!sent.takes(false, &other, 0.0), "a known key lets no other words through");
    assert!(sent.takes(false, &json!({"entries": 0}), 0.0));
    assert!(!sent.takes(true, &json!({"login": "bob"}), 0.0));
    assert!(sent.takes(false, &json!({"key": "a.2", "keep": "draft", "value": {"text": "h"}, "was": 0, "until": "a.3"}), 0.0));
    assert!(!sent.takes(false, &json!({"key": "a.2", "keep": "draft", "value": null, "say": "hi"}), 0.0), "a draft takes no word along");
    sent.keeps(r#"{"sent":{}}"#, &Bump::new()).unwrap();
    assert!(!sent.takes(false, &one, 0.0));
    fs::remove_file(path).unwrap();
  }

  #[test]
  fn a_promise_lets_one_event_go_to_the_reader_of_that_key_and_only_soon() {
    let path = env::temp_dir().join(format!("furb-promise-{}.json", process::id()));
    let (event, line, other) = (json!({"key": "a.1", "for": "@bob"}), json!({"key": "a.1", "for": "@bob", "say": "hi"}), json!({"key": "a.1", "say": "hi"}));
    let mut sent = Sent::open(path).unwrap();
    sent.promises(false, &event, 0.0);
    assert!(!sent.takes(false, &line, 1.0), "no key promised it");
    sent.promises(true, &event, 0.0);
    assert!(!sent.takes(false, &other, 1.0), "it goes to another reader");
    assert!(!sent.takes(false, &line, 11.0), "it comes too late");
    sent.promises(true, &event, 20.0);
    assert!(sent.takes(false, &line, 21.0));
    assert!(!sent.takes(false, &json!({"key": "a.1", "for": "@bob", "say": "more"}), 21.0), "it goes once");
    sent.promises(true, &event, 30.0);
    sent.moves();
    assert!(!sent.takes(false, &json!({"key": "a.1", "for": "@bob", "say": "late"}), 31.0), "he did something else since");
  }
}
