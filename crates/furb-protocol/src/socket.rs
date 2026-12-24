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

#[derive(Default, Deserialize)]
#[serde(default)]
struct Line<'a> {
  login: Option<String>,
  window: bool,
  entries: Option<BTreeMap<String, i64>>,
  last: Option<i64>,
  #[serde(borrow)]
  before: Option<&'a RawValue>,
  #[serde(borrow)]
  view: Option<Word<'a>>,
  past: Option<i64>,
  upto: Option<i64>,
  agents: Option<IgnoredAny>,
  people: Option<IgnoredAny>,
  models: Option<IgnoredAny>,
  context: Option<Value>,
  begin: Option<Begin>,
  end: Option<End>,
  choose: Option<&'a RawValue>,
  #[serde(borrow)]
  rename: Option<Word<'a>>,
  most: Option<i64>,
  files: Option<Vec<String>>,
  paths: Option<String>,
  folders: Option<bool>,
  bytes: Option<String>,
  known: String,
  kit: Option<String>,
  said: Value,
  #[serde(borrow)]
  look: Option<Word<'a>>,
  #[serde(borrow, rename = "for")]
  reader: Word<'a>,
  #[serde(borrow)]
  key: Word<'a>,
  #[serde(borrow)]
  to: Word<'a>,
  #[serde(borrow)]
  about: Word<'a>,
  #[serde(borrow)]
  by: Option<Word<'a>>,
  #[serde(borrow)]
  say: Option<Word<'a>>,
  #[serde(borrow)]
  ask: Option<Word<'a>>,
  #[serde(borrow)]
  command: Option<Word<'a>>,
  #[serde(borrow)]
  answer_type: Word<'a>,
  #[serde(borrow)]
  first_programs: Vec<Word<'a>>,
  #[serde(borrow)]
  stop: Option<Word<'a>>,
  #[serde(borrow)]
  answer: Option<Word<'a>>,
  #[serde(borrow)]
  value: Option<&'a RawValue>,
}

impl<'a> Line<'a> {
  fn needs(&self) -> May {
    if self.command.is_some() || self.begin.is_some() || self.end.is_some() || self.rename.is_some() || self.look.is_some() && self.kit.is_some() {
      May::Command
    } else if self.ask.is_some() {
      May::asking(&self.answer_type.0, !self.first_programs.is_empty())
    } else if self.say.is_some() || self.answer.is_some() || self.stop.is_some() || self.choose.is_some() {
      May::Speak
    } else {
      May::Read
    }
  }

  /// What it asks to see. The files of the owner are open to who could read them with a command as well.
  fn looks(self, may: May) -> Result<What<'a>, String> {
    let most = self.most.and_then(|most| usize::try_from(most).ok()).unwrap_or(0);
    Ok(match (self.past, self.files, self.paths, self.bytes) {
      _ if self.agents.is_some() => What::Agents,
      _ if self.people.is_some() => What::People,
      _ if let Some(part) = self.context => What::Context(part.as_str().map(str::to_owned)),
      _ if let Some(kit) = self.kit => What::Show(kit, self.said),
      (Some(row), ..) => What::Past(row, self.upto),
      (_, Some(patterns), ..) => What::Look(Look::Files(if may < May::Command { Vec::new() } else { patterns }, most)),
      (.., Some(path)) => What::Look(Look::Bytes((may >= May::Command).then_some(path), self.known)),
      (_, _, Some(word), _) => What::Paths { word, folders: self.folders.unwrap_or_default(), outside: may >= May::Command },
      _ if self.models.is_some() => What::Look(Look::Models),
      _ => return Err("this look asks for nothing that this furb knows: it takes past, view, before, files, paths, bytes, models, agents, people, context or kit".to_owned()),
    })
  }
}

pub(crate) fn may(word: &str) -> Result<May, String> {
  let known = [May::Nothing, May::Read, May::Speak, May::Command].into_iter().find(|may| may.word() == word);
  known.ok_or_else(|| format!("a person may read, speak or command, each with those before it, or nothing, and not {word:?}"))
}

pub(crate) const fn word(may: May) -> &'static str {
  match may {
    May::Nothing => "nothing",
    May::Read => "read",
    May::Speak => "speak",
    May::Command => "command",
  }
}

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
      if line.say.is_none() && line.ask.is_none() && line.command.is_none() {
        return Err("`by` goes with say, ask or command alone: a person answers himself".to_owned());
      }
      speaks(by, may)?;
    }
    if let Some(from) = line.entries.take() {
      (self.from, self.last, self.stage) = (Some(from), line.last, if line.window { Stage::Window } else { Stage::Speaks });
    }
    if let Some(Word(of)) = line.view.take() {
      return self.view(of, (line.before, line.most), line.window && !reads);
    }
    if let Some(before) = line.before {
      let before = before.get().parse().map_err(|why| format!("before is the number of a row, or with a view what its last past gave: {why}"))?;
      return Ok(What::Older(before, line.most.unwrap_or(400).clamp(0, 4000)));
    }
    if line.look.is_some() {
      return line.looks(may);
    }
    if line.key.0.is_empty() && needs > May::Read {
      return Err("an event needs a key".to_owned());
    }
    let who = by.unwrap_or(&self.who);
    Ok(if let Some(begin) = line.begin {
      What::Begin(begin)
    } else if let Some(how) = line.end {
      What::End(how)
    } else if let Some(Word(name)) = line.rename {
      What::Rename(name)
    } else if line.choose.is_some_and(|yes| yes.get() == "true") {
      What::Choose
    } else if let Some(Word(name)) = line.answer {
      What::Answer(name, line.value.unwrap_or(RawValue::NULL))
    } else if let Some(Word(text)) = line.say {
      What::Said(crate::Words(Words { reader: line.reader.0, about: line.about.0, text, asks: None }))
    } else if let Some(Word(text)) = line.ask {
      What::Said(crate::Words(Words { reader: "".into(), about: "".into(), text, asks: Some((line.answer_type.0, line.first_programs)) }))
    } else if let Some(Word(text)) = line.command {
      // `/furb:allow` is `/allow`: who acts on a command before its agent does meets one form of it.
      let short = text.strip_prefix("/furb:").map(|rest| format!("/{rest}"));
      let text = short.map_or(text, Cow::Owned);
      What::Event(said(&("command", who, &text)), Some(text))
    } else if let Some(Word(name)) = line.stop {
      if name.is_empty() { What::Stop } else { What::Event(said(&("stop", name)), None) }
    } else {
      return if reads { Ok(What::Nothing) } else { unknown(whole) };
    })
  }
}

/// What a line asks that names no act. Who sent a key waits for what comes of it, so what this daemon does not know is said and not passed over.
fn unknown(whole: &str) -> Result<What<'static>, String> {
  let words: BTreeMap<String, Value> = serde_json::from_str(whole).unwrap_or_default();
  if words.is_empty() {
    return Ok(What::Nothing);
  }
  let words: Vec<&str> = words.keys().map(String::as_str).collect();
  Err(format!("this asks for nothing: it says {}, and an event has one of say, ask, command, stop, answer, begin, end, rename or choose", words.join(", ")))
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
