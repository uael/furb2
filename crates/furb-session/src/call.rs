//! call: what an agent asks of the world. Each call is read from its text once, into a type that needs no second check.
use furb_machine::files::Outcome;
use furb_log::kind;
use serde::{Deserialize, Deserializer, de::{DeserializeOwned, IgnoredAny, MapAccess, SeqAccess, Visitor}};
use serde_json::{Map, Value};
use std::{collections::{BTreeMap, BTreeSet, HashMap}, fmt};

/// Who asked: the ask or the command whose program ran.
pub(crate) fn by(said: &str) -> Option<String> {
  serde_json::from_str::<Vec<Value>>(said).ok()?.get(1)?.as_str().map(str::to_owned)
}

/// Words that can be read again, whatever they are. Nothing of them is kept, so to look at a call costs no memory.
struct Readable;

impl<'de> Deserialize<'de> for Readable {
  fn deserialize<D: Deserializer<'de>>(words: D) -> Result<Self, D::Error> {
    words.deserialize_any(Self)
  }
}

impl<'de> Visitor<'de> for Readable {
  type Value = Self;

  fn expecting(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result { to.write_str("words that JSON holds") }
  fn visit_unit<E>(self) -> Result<Self, E> { Ok(self) }
  fn visit_bool<E>(self, _: bool) -> Result<Self, E> { Ok(self) }
  fn visit_i64<E>(self, _: i64) -> Result<Self, E> { Ok(self) }
  fn visit_u64<E>(self, _: u64) -> Result<Self, E> { Ok(self) }
  fn visit_f64<E>(self, _: f64) -> Result<Self, E> { Ok(self) }
  fn visit_str<E>(self, _: &str) -> Result<Self, E> { Ok(self) }

  fn visit_seq<A: SeqAccess<'de>>(self, mut all: A) -> Result<Self, A::Error> {
    while all.next_element::<Self>()?.is_some() {}
    Ok(self)
  }

  fn visit_map<A: MapAccess<'de>>(self, mut all: A) -> Result<Self, A::Error> {
    while all.next_entry::<Self, Self>()?.is_some() {}
    Ok(self)
  }
}

/// A text of which only its place counts here, so a list of them takes no memory.
#[derive(Debug)]
pub(crate) struct Unread;

impl<'de> Deserialize<'de> for Unread {
  fn deserialize<D: Deserializer<'de>>(words: D) -> Result<Self, D::Error> { words.deserialize_str(Self) }
}

impl Visitor<'_> for Unread {
  type Value = Self;

  fn expecting(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result { to.write_str("a text") }
  fn visit_str<E>(self, _: &str) -> Result<Self, E> { Ok(self) }
}

/// Why a call cannot stand in the log, when it cannot. What stands there is read again at each start, so a call that nobody can read would
/// end each start. One of another kind can take other words and stand: its agent hears so as its end.
pub(crate) fn stands(said: &str) -> Outcome<()> {
  serde_json::from_str::<Readable>(said).map_err(|why| format!("no log can hold a call with these words: {why}. Give fewer lists in one another, and smaller numbers"))?;
  let kind = kind(said);
  // The name of a call is its kind and its row, so a kind that ends in a number could take the name of another call.
  if !said.starts_with("[\"") || kind.is_empty() || !kind.chars().all(|sign| sign.is_ascii_alphabetic() || sign == '_') {
    return Err(format!("the kind of a call is a word of letters: {said:.80}"));
  }
  // These two tell the session something and have no end, so their agent would never hear why.
  match kind {
    "commands" => serde_json::from_str::<(IgnoredAny, IgnoredAny, Vec<Command>)>(said).map(drop),
    "forget" => serde_json::from_str::<Forgets>(said).map(drop),
    _ => Ok(()),
  }
  .map_err(|why| format!("{kind} takes other words: {why}"))
}

/// What an agent keeps of its past, by name, and the text that stands for the rest.
pub(crate) type Forgets = (IgnoredAny, IgnoredAny, BTreeSet<String>, String);

/// What people can call in an agent, as far as this reads it.
#[derive(Deserialize)]
struct Command {
  #[serde(rename = "name")]
  _name: String,
}

/// Why a word is not of its type, if it is not.
type Refuses = fn(Value) -> Option<String>;

/// Which word of a call does not fit, by its name. The fault of the whole call names only a column of a text that no agent sees.
fn misfit(said: &str, kind: &str, words: &[(&str, Refuses)]) -> Option<String> {
  let said: Vec<Value> = serde_json::from_str(said).ok()?;
  words.iter().zip(said.into_iter().skip(2)).find_map(|((word, refused), said)| Some(format!("{word} of {kind}: {}", refused(said)?)))
}

fn refused<T: DeserializeOwned>(word: Value) -> Option<String> { serde_json::from_value::<T>(word).err().map(|why| why.to_string()) }

/// Each kind with its words, in the order in which `crates/furb-agent/text/engine.py` and the kits of furb send them. A word that an older engine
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
          $($kind => serde_json::from_str(said).map(Self::$name).map_err(|why| {
            misfit(said, $kind, &[$((stringify!($word), refused::<$type>)),*]).unwrap_or_else(|| format!("{} takes other words: {why}", $kind))
          }),)*
          other => Err(format!("nothing here answers {other}")),
        }
      }
    }
  };
}

calls! {
  "bash" Bash { command: String, stdin: String, timeout: Option<f64>, cwd: String }
  "reply" Reply { model: String, same: usize, new: Vec<(Unread, Unread)> }
  "first_programs" FirstPrograms { code: String }
  "read" Read { path: String, cwd: String }
  "files" Files { patterns: Vec<String>, known: HashMap<String, String>, most: usize, cwd: String }
  "write" Write { path: String, text: String, cwd: String, #[serde(default)] base: Option<String> }
  "ask" Ask { to: String, answer_type: String, text: String, first_programs: Value }
  "answer" Answer { id: String, value: Value, #[serde(default)] why: Option<String> }
  "stop" Stop { id: String }
  "say" Say { to: String, about: Value, text: Value, #[serde(default)] _failed: Option<IgnoredAny> }
  "talk" Talk { to: String, line: Map<String, Value> }
  "back" Back { to: i64, model: Option<String>, given: Value }
  "text" Change { text: String, kit: String }
  "try" Trial { text: String, kit: String, agent: String }
  "kit" Take { name: String }
  "model" Model { name: String, #[serde(default)] effort: Option<String> }
  "config" Setting { key: String, value: Value, place: String }
  "reload" Reload {}
  "cost" Cost {}
  "trusts" Trusts { things: BTreeMap<String, Option<String>> }
}

