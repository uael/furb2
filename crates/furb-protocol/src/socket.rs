//! socket: how a line becomes what a client asks, and how bytes go through the socket. The contract says what each line means.
use crate::{Asked, Caller, Look, MAIN, May, Stage};
use compio::{BufResult, io::{AsyncRead as _, AsyncWrite as _, AsyncWriteExt as _}, net::UnixStream};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;

/// A line longer than this ends its connection.
const MOST: usize = 32 << 20;

#[derive(Deserialize)]
struct Line {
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
  #[serde(default, rename = "for")]
  reader: String,
  #[serde(default)]
  key: String,
  #[serde(default)]
  to: String,
  #[serde(default)]
  about: String,
  say: Option<String>,
  ask: Option<String>,
  command: Option<String>,
  #[serde(default)]
  answer_type: String,
  #[serde(default)]
  first_programs: Vec<String>,
  stop: Option<String>,
  answer: Option<String>,
  #[serde(default)]
  value: Value,
  /// The fields that nobody knows here, as a newer client writes them.
  #[serde(flatten)]
  more: BTreeMap<String, Value>,
}

impl Line {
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
  /// A login comes before all else, so nothing that an interpreter says can hold one.
  pub(crate) fn read(&mut self, line: &str, may: May, owner: &str) -> Result<Asked, (String, String)> {
    let line: Line = serde_json::from_str(line).map_err(|why| (String::new(), why.to_string()))?;
    let key = line.look.as_ref().unwrap_or(&line.key).clone();
    let fresh = self.stage == Stage::Fresh;
    if fresh {
      self.stage = Stage::Speaks;
    }
    if let Some(name) = line.login {
      return if fresh { Ok(Asked::Login(name)) } else { Err((key, "only a login says who somebody is".to_owned())) };
    }
    let needs = line.needs();
    if may < needs {
      return Err((key, format!("you may {} here, and not {}: {owner} can change that with /allow {} {}", may.word(), needs.word(), self.who.trim_start_matches('@'), needs.word())));
    }
    self.wants(line, may).map_err(|why| (key, why))
  }

  fn wants(&mut self, line: Line, may: May) -> Result<Asked, String> {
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
    let to = if line.to.is_empty() { MAIN.to_owned() } else { line.to };
    let Line { key, about, reader, say, ask, command, answer_type, first_programs, stop, answer, value, entries, more, .. } = line;
    if key.is_empty() && [&say, &ask, &command, &stop, &answer].iter().any(|one| one.is_some()) {
      return Err("an event needs a key".to_owned());
    }
    if let Some(name) = answer {
      return Ok(Asked::Answer { to, name, key, value });
    }
    let words = if let Some(text) = say {
      vec![json!("message"), json!(self.who), json!(reader), json!(about), json!(text)]
    } else if let Some(text) = ask {
      vec![json!("ask"), Value::Null, json!(if answer_type.is_empty() { "str" } else { &answer_type }), json!(text), json!(first_programs), json!(self.who)]
    } else if let Some(text) = command {
      vec![json!("command"), json!(self.who), json!(text)]
    } else if let Some(name) = stop {
      vec![json!("stop"), json!(name)]
    } else if key.is_empty() || entries.is_some() {
      return Ok(Asked::Nothing);
    } else {
      // Who sent a key waits for what comes of it, so what this daemon does not know is said and not passed over.
      let named: Vec<&str> = more.keys().map(String::as_str).collect();
      return Err(format!("this furb knows no request in that line, whose fields it does not know are: {}", if named.is_empty() { "none".to_owned() } else { named.join(", ") }));
    };
    Ok(Asked::Event { to, key, words })
  }
}

/// The next whole lines, with what came after them, or nothing once the other side left.
pub(crate) async fn lines(stream: &UnixStream, mut rest: Vec<u8>) -> Option<(Vec<String>, Vec<u8>)> {
  loop {
    if let Some(end) = rest.iter().rposition(|byte| *byte == b'\n') {
      let after = rest.split_off(end + 1);
      let lines = String::from_utf8_lossy(&rest).lines().map(str::to_owned).collect();
      return Some((lines, after));
    }
    let mut stream = stream;
    let BufResult(got, more) = stream.read(Vec::with_capacity(16 << 10)).await;
    if got.is_ok_and(|size| size > 0) && rest.len() < MOST {
      rest.extend_from_slice(&more);
    } else {
      return None;
    }
  }
}

pub(crate) async fn send(stream: &UnixStream, bytes: Vec<u8>, last: bool) -> bool {
  let mut stream = stream;
  let well = stream.write_all(bytes).await.0.is_ok();
  if last { stream.shutdown().await.is_ok() && well } else { well }
}

pub(crate) fn replied(out: &str) -> Result<Value, String> {
  let (mut code, mut spent) = (String::new(), None);
  for line in out.lines() {
    let mut line: Value = serde_json::from_str(line).map_err(|why| format!("the provider wrote a line that is no JSON, {why}: {line:.300}"))?;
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
