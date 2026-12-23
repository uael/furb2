//! call: what an agent asks of the world. Each call is read from its text once, into a type that needs no second check.
use furb_config::Wish;
use furb_machine::files::{Outcome, Wanted};
use furb_log::kind;
use serde::{Deserialize, de::IgnoredAny};
use serde_json::{Map, Value, value::RawValue};
use std::collections::HashMap;

/// Who asked: the ask or the command whose program ran.
pub(crate) fn by(said: &str) -> Option<String> {
  serde_json::from_str::<Vec<Value>>(said).ok()?.get(1)?.as_str().map(str::to_owned)
}

/// Each kind with its words, in the order in which `text/engine.py` and the kits of furb send them. A word that an older engine
/// does not send comes last and has a default, for a session keeps its engine until its text changes.
macro_rules! calls {
  ($($kind:literal $name:ident { $($(#[$note:meta])* $word:ident: $type:ty),* })*) => {
    $(#[derive(Debug, Deserialize)]
    pub(crate) struct $name { _kind: IgnoredAny, _by: IgnoredAny, $($(#[$note])* pub(crate) $word: $type),* })*

    #[derive(Debug)]
    pub(crate) enum Call { $($name($name)),* }

    impl Call {
      /// A call of a known kind with fitting words, or what its agent reads instead of a result.
      pub(crate) fn of(said: &str) -> Outcome<Self> {
        match kind(said) {
          $($kind => serde_json::from_str(said).map(Self::$name).map_err(|why| format!("{} takes other words: {why}", $kind)),)*
          other => Err(format!("nothing here answers {other}")),
        }
      }
    }
  };
}

calls! {
  "bash" Bash { command: String, stdin: String, timeout: Option<f64>, cwd: String }
  "reply" Reply { model: String, same: usize, new: Vec<Box<RawValue>> }
  "first_programs" FirstPrograms { code: String }
  "read" Read { path: String, cwd: String }
  "files" Files { patterns: Vec<String>, known: HashMap<String, String>, most: usize, cwd: String }
  "write" Write { path: String, text: String, cwd: String, #[serde(default)] base: Option<String> }
  "ask" Ask { to: String, answer_type: Value, text: Value, first_programs: Value }
  "answer" Answer { id: String, value: Value, #[serde(default)] why: Option<String> }
  "stop" Stop { id: String }
  "say" Say { to: String, about: Value, text: Value, #[serde(default)] _failed: Option<IgnoredAny> }
  "talk" Talk { to: String, line: Map<String, Value> }
  "back" Back { to: i64, model: Value, given: Value }
  "text" Change { text: String, kit: String }
  "try" Trial { text: String, kit: String, agent: String }
  "kit" Take { name: String }
  "model" Model { name: String, #[serde(default)] effort: Option<String> }
  "config" Setting { key: String, value: Value, place: String }
  "reload" Reload {}
  "cost" Cost {}
}

impl From<Files> for Wanted {
  fn from(Files { patterns, known, most, cwd, .. }: Files) -> Self {
    Self { patterns, known, most, cwd }
  }
}
impl From<Setting> for Wish {
  fn from(Setting { key, value, place, .. }: Setting) -> Self {
    Self { key, value, place }
  }
}
