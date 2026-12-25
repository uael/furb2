//! socket: how a line becomes what a client asks, and how bytes go through the socket. The contract says what each line means.
use crate::{Asked, Begin, Caller, End, KEPT, Look, May, Refused, Stage, What, Whom};
use compio::{BufResult, io::{AsyncReadExt as _, AsyncWrite as _, AsyncWriteExt as _}, net::UnixStream};
use serde::{Deserialize, Serialize, de::IgnoredAny};
use serde_json::{Value, json, value::RawValue};
use std::{borrow::Cow, collections::BTreeMap};

/// A line longer than this ends its connection.
pub(crate) const MOST: usize = 32 << 20;
/// So much of it is read at once.
const PART: usize = 16 << 10;

/// The JSON of an event, in one text of its own, since the log and the agent take it later.
fn said(words: &impl Serialize) -> String {
  serde_json::to_string(words).unwrap_or_default()
}

/// A text of a line, which stands in it as it is unless a sign of it is escaped.
#[derive(Clone, Default, Deserialize, Serialize)]
#[serde(default)]
struct Word<'a>(#[serde(borrow)] Cow<'a, str>);

/// A line of a client: what it asks, and the words that go with it.
#[derive(Default, Deserialize)]
#[serde(default)]
struct Line<'a> {
  login: Option<String>,
  window: bool,
  entries: Option<BTreeMap<String, i64>>,
  last: Option<i64>,
  most: Option<i64>,
  upto: Option<i64>,
  folders: Option<bool>,
  known: String,
  said: Value,
  look: Option<Word<'a>>,
  #[serde(rename = "for")]
  reader: Word<'a>,
  key: Word<'a>,
  to: Word<'a>,
  about: Word<'a>,
  by: Option<Word<'a>>,
  answer_type: Word<'a>,
  first_programs: Vec<Word<'a>>,
  value: Option<&'a RawValue>,
  was: u64,
  until: Option<Word<'a>>,
  why: Option<Word<'a>>,
  before: Option<&'a RawValue>,
  #[serde(borrow, flatten)]
  act: Option<Act<'a>>,
}

/// What a line asks, by the first word in it that is one of these.
#[derive(Deserialize)]
#[serde(rename_all = "lowercase")]
enum Act<'a> {
  View(#[serde(borrow)] Word<'a>),
  Past(i64),
  Files(Vec<String>),
  Paths(String),
  Bytes(String),
  Models(IgnoredAny),
  Agents(IgnoredAny),
  People(IgnoredAny),
  Context(Value),
  Kit(String),
  Say(Word<'a>),
  Ask(Word<'a>),
  Command(Word<'a>),
  Answer(Word<'a>),
  Stop(Word<'a>),
  Choose(IgnoredAny),
  Keep(Word<'a>),
  Begin(Begin),
  End(End),
  Rename(Word<'a>),
}

impl Line<'_> {
  fn needs(&self) -> May {
    match &self.act {
      Some(Act::Command(_) | Act::Begin(_) | Act::End(_) | Act::Rename(_) | Act::Kit(_)) => May::Command,
      Some(Act::Ask(_)) => May::asking(&self.answer_type.0, !self.first_programs.is_empty()),
      Some(Act::Say(_) | Act::Answer(_) | Act::Stop(_) | Act::Choose(_) | Act::Keep(_)) => May::Speak,
      _ => May::Read,
    }
  }
}

pub(crate) fn may(word: &str) -> Result<May, String> {
  let known = [May::Nothing, May::Read, May::Speak, May::Command].into_iter().find(|may| may.word() == word);
  known.ok_or_else(|| format!("a person may read, speak or command, each with those before it, or nothing, and not {word:?}"))
}

pub(crate) fn word(may: May) -> String { format!("{may:?}").to_ascii_lowercase() }

pub(crate) fn asking(answer_type: &str, crafted: bool) -> May {
  if crafted || answer_type.contains('(') { May::Command } else { May::Speak }
}

pub(crate) fn person(word: &str) -> Result<String, String> {
  let plain = word.strip_prefix('@').unwrap_or(word);
  let fits = plain.starts_with(|sign: char| sign.is_ascii_alphanumeric()) && plain.chars().all(|sign| sign.is_ascii_alphanumeric() || "._-".contains(sign));
  if fits && !["people", "everyone"].contains(&plain) { Ok(format!("@{plain}")) } else { Err(format!("{word:?} is no name of a person: take letters, numbers, dots and dashes, as bob")) }
}

/// Whether somebody with this right may say that `by` speaks: an agent, and in which session it lives. A dot would end the name of an agent in a key.
fn speaks(by: &str, may: May) -> Result<(), String> {
  let part = |part: &str| !part.is_empty() && part.chars().all(|sign| sign.is_alphanumeric() || "_-".contains(sign));
  if may < May::Command {
    Err("only who may command here lets an agent speak, by `by`".to_owned())
  } else if by.split_once('@').is_some_and(|(agent, session)| part(agent) && part(session)) {
    Ok(())
  } else {
    Err(format!("{by:?} names no agent with its session, as main@7f49a9f82298 does"))
  }
}

/// A name that stands in front of a text, and what is said behind it. It ends at a space, and a comma or a colon before that is no part of it.
fn front(text: &str) -> Option<(&str, &str)> {
  let (name, rest) = text.strip_prefix('@')?.split_once(char::is_whitespace)?;
  let (name, rest) = (name.strip_suffix([',', ':']).unwrap_or(name), rest.trim_start());
  let fits = !name.is_empty() && !rest.is_empty() && name.chars().all(|sign| sign.is_alphanumeric() || "._-".contains(sign));
  fits.then_some((name, rest))
}

pub(crate) struct Words<'a> {
  reader: Cow<'a, str>,
  about: Cow<'a, str>,
  text: Cow<'a, str>,
  /// The type of the answer and the first programs, when it is an ask.
  asks: Option<(Cow<'a, str>, Vec<Word<'a>>)>,
}

impl Words<'_> {
  pub(crate) fn names(&self) -> Option<(&str, Option<&str>)> {
    let (name, rest) = front(&self.text).filter(|_| self.reader.is_empty())?;
    Some((name, front(rest).map(|(next, _)| next)))
  }

  pub(crate) const fn asks(&self) -> bool {
    self.asks.is_some()
  }

  pub(crate) fn event(&self, who: &str, whom: Whom) -> String {
    let (reader, text) = match (whom, front(&self.text)) {
      (Whom::Agent, Some((_, rest))) => (Cow::Borrowed(""), rest),
      (Whom::Person, Some(("everyone", rest))) => (Cow::Borrowed("@people"), rest),
      (Whom::Person, Some((name, rest))) => (Cow::Owned(format!("@{name}")), rest),
      _ => (Cow::Borrowed(&*self.reader), &*self.text),
    };
    match &self.asks {
      None => said(&("message", who, reader, &self.about, text)),
      Some((answer_type, first_programs)) => said(&("ask", (), if answer_type.is_empty() { "str" } else { answer_type }, text, first_programs, who)),
    }
  }
}

impl Caller {
  pub(crate) fn read<'a>(&mut self, text: &'a str, may: May, owner: &str) -> Result<Asked<'a>, Refused<'a>> {
    let mut line: Line = serde_json::from_str(text).map_err(|why| {
      // Who waits for a key hears of it also when another word of its line does not fit.
      let whole: Value = serde_json::from_str(text).unwrap_or_default();
      let named = |name: &str| whole.get(name).and_then(Value::as_str);
      Refused { key: named("look").or_else(|| named("key")).unwrap_or_default().to_owned().into(), why: why.to_string() }
    })?;
    let (Word(key), Word(to)) = (line.look.as_ref().unwrap_or(&line.key).clone(), line.to.clone());
    let by = line.by.take().map(|Word(by)| by);
    match self.what(line, text, (by.as_deref(), may, owner)) {
      Ok(what) => Ok(Asked { key, to: Some(to).filter(|to| !to.is_empty()), by, what }),
      Err(why) => Err(Refused { key, why }),
    }
  }

  /// A window that begins hears of its past once it has its place in each agent.
  fn view<'a>(&mut self, of: Cow<'a, str>, (before, most): (Option<&RawValue>, Option<i64>), begins: bool) -> Result<What<'a>, String> {
    let most = most.and_then(|most| usize::try_from(most).ok()).unwrap_or(300).clamp(1, 4000);
    if begins {
      (self.from, self.last, self.view, self.stage) = (Some(BTreeMap::new()), Some(0), Some((of.into_owned(), most)), Stage::Window);
      return Ok(What::Nothing);
    }
    let before = before.map(|before| serde_json::from_str(before.get())).transpose();
    Ok(What::View { of, before: before.map_err(|why| format!("before is what the last past gave under that name, or null: {why}"))?, most })
  }

  /// A login comes before all else, so nothing that a guest says can hold one.
  fn what<'a>(&mut self, mut line: Line<'a>, whole: &str, (by, may, owner): (Option<&str>, May, &str)) -> Result<What<'a>, String> {
    let (fresh, reads, needs) = (self.stage == Stage::Fresh, line.entries.is_some(), line.needs());
    if fresh {
      self.stage = Stage::Speaks;
    }
    if let Some(name) = line.login.take() {
      return if fresh { Ok(What::Login(name)) } else { Err("only a login says who somebody is".to_owned()) };
    }
    if may < needs {
      let (may, needs, who) = (may.word(), needs.word(), self.who.trim_start_matches('@'));
      return Err(format!("you may {may} here, and not {needs}: {owner} can change that with /allow {who} {needs}"));
    }
    if let Some(by) = by {
      if !matches!(line.act, Some(Act::Say(_) | Act::Ask(_) | Act::Command(_))) {
        return Err("`by` goes with say, ask or command alone: a person answers himself".to_owned());
      }
      speaks(by, may)?;
    }
    if let Some(from) = line.entries.take() {
      (self.from, self.last, self.stage) = (Some(from), line.last, if line.window { Stage::Window } else { Stage::Speaks });
    }
    if line.look.is_none() && line.key.0.is_empty() && needs > May::Read {
      return Err("an event needs a key".to_owned());
    }
    let who = by.unwrap_or(&self.who);
    Ok(match line.act {
      Some(Act::View(Word(of))) => return self.view(of, (line.before, line.most), line.window && !reads),
      Some(Act::Past(row)) => What::Past(row, line.upto),
      // The files of the owner are open to who could read them with a command as well.
      Some(Act::Files(patterns)) => {
        What::Look(Look::Files(if may < May::Command { Vec::new() } else { patterns }, line.most.and_then(|most| most.try_into().ok()).unwrap_or(0)))
      }
      Some(Act::Bytes(path)) => What::Look(Look::Bytes((may >= May::Command).then_some(path), line.known)),
      Some(Act::Paths(word)) => What::Paths { word, folders: line.folders.unwrap_or_default(), outside: may >= May::Command },
      Some(Act::Models(_)) => What::Look(Look::Models),
      Some(Act::Agents(_)) => What::Agents,
      Some(Act::People(_)) => What::People,
      Some(Act::Context(part)) => What::Context(part.as_str().map(str::to_owned)),
      Some(Act::Kit(kit)) => What::Show(kit, line.said),
      Some(Act::Say(Word(text))) => What::Said(crate::Words(Words { reader: line.reader.0, about: line.about.0, text, asks: None })),
      Some(Act::Ask(Word(text))) => What::Said(crate::Words(Words { reader: "".into(), about: "".into(), text, asks: Some((line.answer_type.0, line.first_programs)) })),
      Some(Act::Command(Word(text))) => {
        // `/furb:allow` is `/allow`: who acts on a command before its agent does meets one form of it.
        let short = text.strip_prefix("/furb:").map(|rest| format!("/{rest}"));
        let text = short.map_or(text, Cow::Owned);
        What::Event(said(&("command", who, &text)), Some(text))
      }
      Some(Act::Answer(Word(name))) => What::Answer(name, line.why.map_or(Ok(line.value.unwrap_or(RawValue::NULL)), |Word(why)| Err(why))),
      Some(Act::Stop(Word(name))) if name.is_empty() => What::Stop,
      Some(Act::Stop(Word(name))) => What::Event(said(&("stop", name, who)), None),
      Some(Act::Choose(_)) => What::Choose,
      Some(Act::Keep(_)) if self.who != owner => return Err(format!("only {owner} keeps something here")),
      Some(Act::Keep(_)) if whole.len() > 1 << 20 => return Err("what is kept takes 1 MiB at most with its line".to_owned()),
      Some(Act::Keep(Word(name))) => What::Keep { name, value: line.value, was: line.was, until: line.until.map(|Word(key)| key) },
      Some(Act::Begin(begin)) => What::Begin(begin),
      Some(Act::End(how)) => What::End(how),
      Some(Act::Rename(Word(name))) => What::Rename(name),
      None if reads => What::Nothing,
      None => return unknown(whole),
    })
  }
}

/// A line that asks for nothing. Who sent a key waits for what comes of it, so what this daemon does not know is said and not passed over.
fn unknown(whole: &str) -> Result<What<'static>, String> {
  let words: BTreeMap<String, Value> = serde_json::from_str(whole).unwrap_or_default();
  if words.is_empty() {
    return Ok(What::Nothing);
  }
  // The value of a word that it knows can be a wrong one. Of any other word serde names all that it knows.
  let wrong = |(word, value): (&String, &Value)| Act::deserialize(json!({word: value})).err().map(|why| (why.to_string().starts_with("unknown variant"), format!("{word}: {why}")));
  let why = words.iter().filter(|(word, _)| !["key", "to", "look"].contains(&word.as_str())).filter_map(wrong).min().map(|(_, why)| why);
  Err(format!("this asks for nothing that this furb knows: {}", why.unwrap_or_else(|| words.keys().map(String::as_str).collect::<Vec<_>>().join(", "))))
}

/// What a client wrote, up to where its last whole line ends, or nothing once it left. The room is the same at each read.
pub(crate) async fn lines(mut stream: &UnixStream, mut text: Vec<u8>) -> Option<(usize, Vec<u8>)> {
  text.shrink_to(KEPT);
  loop {
    let before = text.len();
    text.reserve(PART);
    let BufResult(got, more) = stream.append(text).await;
    text = more;
    if got.is_err() || text.len() == before || before >= MOST {
      return None;
    }
    if let Some(end) = text.iter().skip(before).rposition(|byte| *byte == b'\n') {
      return Some((before + end + 1, text));
    }
  }
}

pub(crate) async fn send(mut stream: &UnixStream, bytes: Vec<u8>, last: bool) -> (bool, Vec<u8>) {
  let BufResult(got, bytes) = stream.write_all(bytes).await;
  let ended = !last || stream.shutdown().await.is_ok();
  (got.is_ok() && ended, bytes)
}

pub(crate) fn spent(out: &str) -> Option<Value> {
  let said = |line: &str| {
    let line: Value = serde_json::from_str(line).ok()?;
    line.get("done").or_else(|| line.get("spent")).cloned()
  };
  out.lines().rev().find_map(said).map(|spent| json!([null, 0, spent]))
}

pub(crate) fn replied(out: &str) -> Result<Value, String> {
  let (mut code, mut spent) = (String::new(), None);
  for line in out.lines() {
    let mut line: Value = serde_json::from_str(line).map_err(|why| format!("the provider wrote a line that is no JSON, {why}: {line:.300}"))?;
    if line.get("again").is_some() {
      code.clear();
    }
    if let Some(text) = line.get("text").and_then(Value::as_str) {
      code += text;
    }
    if let Some(done) = line.get_mut("done") {
      let used = done.as_object_mut().and_then(|done| done.remove("used"));
      spent = Some((used.and_then(|used| used.as_u64()).unwrap_or(0), done.take()));
    }
  }
  spent.map(|(used, done)| json!([code, used, done])).ok_or_else(|| "the provider ended before its reply did".to_owned())
}

#[cfg(test)]
mod tests {
  use super::*;

  #[test]
  fn a_name_holds_nothing_that_a_shell_or_a_file_of_keys_reads() {
    assert_eq!(person("@bob.b-2"), Ok("@bob.b-2".to_owned()));
    for bad in ["", "@", "people", "everyone", "a b", "a\"b", "a'b", "-a", "a\nb", "$a"] {
      assert!(person(bad).is_err(), "{bad:?}");
    }
  }
}
