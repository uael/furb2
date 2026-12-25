//! sent: what a person said from his window, and so what may go out in his name.
//!
//! An event goes out in the step of a key or a click, or when the very same line began in such a step before: after a link that broke, or
//! after a window that was killed, it goes again. The host alone knows this, in its memory and in the file of the window beside the state of the widgets, which
//! no sandbox reaches, so no widget can claim that an event began with a key.
use crate::{Result, tree::Tree};
use bumpalo::Bump;
use serde_json::Value;

/// How long the last words of a person may take to come after the key that sends them.
const LATER: f64 = 10.0;
/// More lines than this never wait for a session at once: each message takes two, and 300 of them waited at a link that was cut again and again.
const MOST: usize = 5000;

#[derive(Default)]
pub(super) struct Sent {
  /// What the file held of the window before. When it could not be read nothing goes through, and each such line comes back to its person.
  pub(super) lines: Vec<Value>,
  /// The one event that a key or a click allowed for later, without its words, and until when. Once he does something else it goes no more.
  pub(super) promise: Option<(Value, f64)>,
}

impl Sent {
  /// Whether a line may go to the session as this person. A line with no key is no event, and a session refuses one that would be. A login
  /// would give him another name. One that begins here is the last of `lines` then, and stands in the file before it goes. What he only began to write, a `keep` and no word more,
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
    true
  }

  /// Let one event go later with no key, since its last words are still on their way. All but the words is fixed now.
  pub(super) fn promises(&mut self, acting: bool, event: &Value, now: f64) {
    if acting && !key(event).is_empty() {
      self.promise = Some((event.clone(), now + LATER));
    }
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

  #[test]
  fn only_a_step_of_a_person_begins_an_event_and_it_goes_again_after_a_restart() {
    let (one, other) = (json!({"key": "a.1", "say": "hi"}), json!({"key": "a.1", "say": "ho"}));
    let mut sent = Sent::default();
    assert!(!sent.takes(false, &one, 0.0));
    assert!(sent.takes(true, &one, 0.0));
    assert_eq!(sent.lines.last(), Some(&one), "the window writes it before it goes");
    let mut sent = Sent { lines: sent.lines, promise: None };
    assert!(sent.takes(false, &one, 0.0));
    assert!(!sent.takes(false, &other, 0.0), "a known key lets no other words through");
    assert!(sent.takes(false, &json!({"entries": 0}), 0.0));
    assert!(!sent.takes(true, &json!({"login": "bob"}), 0.0));
    assert!(sent.takes(false, &json!({"key": "a.2", "keep": "draft", "value": {"text": "h"}, "was": 0, "until": "a.3"}), 0.0));
    assert!(!sent.takes(false, &json!({"key": "a.2", "keep": "draft", "value": null, "say": "hi"}), 0.0), "a draft takes no word along");
    sent.keeps(r#"{"sent":{}}"#, &Bump::new()).unwrap();
    assert!(!sent.takes(false, &one, 0.0));
  }

  #[test]
  fn a_promise_lets_one_event_go_to_the_reader_of_that_key_and_only_soon() {
    let (event, line, other) = (json!({"key": "a.1", "for": "@bob"}), json!({"key": "a.1", "for": "@bob", "say": "hi"}), json!({"key": "a.1", "say": "hi"}));
    let mut sent = Sent::default();
    sent.promises(false, &event, 0.0);
    assert!(!sent.takes(false, &line, 1.0), "no key promised it");
    sent.promises(true, &event, 0.0);
    assert!(!sent.takes(false, &other, 1.0), "it goes to another reader");
    assert!(!sent.takes(false, &line, 11.0), "it comes too late");
    sent.promises(true, &event, 20.0);
    assert!(sent.takes(false, &line, 21.0));
    assert!(!sent.takes(false, &json!({"key": "a.1", "for": "@bob", "say": "more"}), 21.0), "it goes once");
    sent.promises(true, &event, 30.0);
    sent.promise = None;
    assert!(!sent.takes(false, &json!({"key": "a.1", "for": "@bob", "say": "late"}), 31.0), "he did something else since");
  }
}
