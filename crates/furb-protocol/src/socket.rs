//! socket: how a line becomes what a client asks, and how bytes go through the socket. The contract says what each line means.
use crate::{Asked, Caller, KEPT, Look, MAIN, May, Refused, Stage};
use compio::{BufResult, io::{AsyncReadExt as _, AsyncWrite as _, AsyncWriteExt as _}, net::UnixStream};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json, value::RawValue};
use std::{borrow::Cow, collections::BTreeMap};

/// A line longer than this ends its connection.
const MOST: usize = 32 << 20;
/// So much of it is read at once.
const PART: usize = 16 << 10;

/// The JSON of an event, in one text of its own, since the log and the agent take it later.
fn said(words: &impl Serialize) -> String {
  serde_json::to_string(words).unwrap_or_default()
}

/// A text of a line, which stands in it as it is unless a sign of it is escaped.
#[derive(Deserialize, Serialize)]
struct Word<'a>(#[serde(borrow)] Cow<'a, str>);

#[derive(Deserialize)]
struct Line<'a> {
  login: Option<String>,
  #[serde(default)]
  window: bool,
  entries: Option<i64>,
  last: Option<i64>,
  before: Option<i64>,
  most: Option<i64>,
  look: Option<String>,
  files: Option<Vec<String>>,
  paths: Option<String>,
  #[serde(borrow, default, rename = "for")]
  reader: Cow<'a, str>,
  #[serde(borrow, default)]
  key: Cow<'a, str>,
  #[serde(borrow, default)]
  to: Cow<'a, str>,
  #[serde(borrow, default)]
  about: Cow<'a, str>,
  #[serde(borrow)]
  say: Option<Word<'a>>,
  #[serde(borrow)]
  ask: Option<Word<'a>>,
  #[serde(borrow)]
  command: Option<Word<'a>>,
  #[serde(borrow, default)]
  answer_type: Cow<'a, str>,
  #[serde(borrow, default)]
  first_programs: Vec<Word<'a>>,
  #[serde(borrow)]
  stop: Option<Word<'a>>,
  #[serde(borrow)]
  answer: Option<Word<'a>>,
  #[serde(borrow, default)]
  value: Option<&'a RawValue>,
}

impl Line<'_> {
  fn needs(&self) -> May {
    if self.command.is_some() {
      May::Command
    } else if self.ask.is_some() {
      asking(&self.answer_type, !self.first_programs.is_empty())
    } else if self.say.is_some() || self.answer.is_some() || self.stop.is_some() {
      May::Speak
    } else {
      May::Read
    }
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
  if !fits || plain == "people" {
    return Err(format!("{word:?} is no name of a person: take letters, numbers, dots and dashes, as bob"));
  }
  Ok(format!("@{plain}"))
}

pub(crate) fn ago(seconds: f64) -> String {
  match seconds {
    s if s < 60.0 => format!("{s:.0} s"),
    s if s < 3600.0 => format!("{:.0} min", s / 60.0),
    s if s < 172_800.0 => format!("{:.0} h", s / 3600.0),
    s => format!("{:.0} days", s / 86400.0),
  }
}

impl Caller {
  /// A login comes before all else, so nothing that a guest says can hold one.
  pub(crate) fn read<'a>(&mut self, text: &'a str, may: May, owner: &str) -> Result<Asked<'a>, Refused<'a>> {
    let line: Line = serde_json::from_str(text).map_err(|why| Refused { key: "".into(), why: why.to_string() })?;
    let key = line.look.clone().map_or_else(|| line.key.clone(), Cow::Owned);
    let fresh = self.stage == Stage::Fresh;
    if fresh {
      self.stage = Stage::Speaks;
    }
    if let Some(name) = line.login {
      return if fresh { Ok(Asked::Login(name)) } else { Err(Refused { key, why: "only a login says who somebody is".to_owned() }) };
    }
    let needs = line.needs();
    if may < needs {
      return Err(Refused { key, why: format!("you may {} here, and not {}: {owner} can change that with /allow {} {}", may.word(), needs.word(), self.who.trim_start_matches('@'), needs.word()) });
    }
    self.wants(line, text, may)
  }

  fn wants<'a>(&mut self, line: Line<'a>, whole: &str, may: May) -> Result<Asked<'a>, Refused<'a>> {
    if let Some(from) = line.entries {
      (self.from, self.last, self.stage) = (Some(from), line.last, if line.window { Stage::Window } else { Stage::Speaks });
    }
    if let Some(before) = line.before {
      return Ok(Asked::Older { before, most: line.most.unwrap_or(400).clamp(0, 4000) });
    }
    if let Some(key) = line.look {
      let most = line.most.and_then(|most| usize::try_from(most).ok()).unwrap_or(0);
      let look = match (line.files, line.paths) {
        // The files of the owner are open to who could read them with a command as well.
        (Some(patterns), _) => Look::Files { patterns: if may < May::Command { Vec::new() } else { patterns }, most },
        (None, Some(word)) => Look::Paths(word),
        (None, None) => Look::Models,
      };
      return Ok(Asked::Look { key, look });
    }
    let to = if line.to.is_empty() { Cow::Borrowed(MAIN) } else { line.to };
    let Line { key, about, reader, say, ask, command, answer_type, first_programs, stop, answer, value, entries, .. } = line;
    if key.is_empty() && [&say, &ask, &command, &stop, &answer].iter().any(|one| one.is_some()) {
      return Err(Refused { key, why: "an event needs a key".to_owned() });
    }
    if let Some(name) = answer {
      return Ok(Asked::Answer { to, name: name.0, key, value: value.unwrap_or(RawValue::NULL) });
    }
    let said = if let Some(text) = say {
      said(&("message", &self.who, reader, about, text))
    } else if let Some(text) = ask {
      said(&("ask", (), if answer_type.is_empty() { "str" } else { &answer_type }, text, first_programs, &self.who))
    } else if let Some(text) = &command {
      said(&("command", &self.who, text))
    } else if let Some(name) = stop {
      said(&("stop", name))
    } else if entries.is_some() {
      return Ok(Asked::Nothing);
    } else {
      // Who sent a key waits for what comes of it, so what this daemon does not know is said and not passed over.
      let words: BTreeMap<String, Value> = serde_json::from_str(whole).unwrap_or_default();
      if words.is_empty() {
        return Ok(Asked::Nothing);
      }
      let words: Vec<&str> = words.keys().map(String::as_str).collect();
      return Err(Refused { key, why: format!("this asks for nothing: it says {}, and an event has one of say, ask, command, stop or answer", words.join(", ")) });
    };
    Ok(Asked::Event { to, key, said, command: command.map(|text| text.0) })
  }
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
    for bad in ["", "@", "people", "a b", "a\"b", "a'b", "-a", "a\nb", "$a"] {
      assert!(person(bad).is_err(), "{bad:?}");
    }
  }
}
