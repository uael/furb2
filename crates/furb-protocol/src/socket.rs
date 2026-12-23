//! socket: how a line becomes what a client asks, and how bytes go through the socket. The contract says what each line means.
use crate::{Asked, Begin, Caller, Look, MAIN};
use compio::{BufResult, io::{AsyncRead as _, AsyncWriteExt as _}, net::UnixStream};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;

/// A line longer than this ends its connection.
const MOST: usize = 32 << 20;

#[derive(Deserialize)]
struct Line {
  who: Option<String>,
  entries: Option<BTreeMap<String, i64>>,
  last: Option<i64>,
  before: Option<i64>,
  past: Option<i64>,
  #[serde(default)]
  agents: bool,
  begin: Option<Begin>,
  end: Option<String>,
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
}

impl Caller {
  pub(crate) fn read(&mut self, line: &str) -> Result<Asked, String> {
    let line: Line = serde_json::from_str(line).map_err(|why| why.to_string())?;
    if let Some(who) = &line.who {
      self.who = format!("@{}", who.trim_start_matches('@'));
    }
    if let Some(from) = line.entries {
      (self.from, self.last) = (Some(from), line.last);
    }
    let to = if line.to.is_empty() { MAIN.to_owned() } else { line.to };
    if let Some(before) = line.before {
      return Ok(Asked::Older { to, before, most: line.most.unwrap_or(400).clamp(0, 4000) });
    }
    if let Some(key) = line.look {
      if line.agents {
        return Ok(Asked::Agents { key });
      }
      if let Some(row) = line.past {
        return Ok(Asked::Past { to, key, row });
      }
      let most = line.most.and_then(|most| usize::try_from(most).ok()).unwrap_or(0);
      let look = match (line.files, line.paths) {
        (Some(patterns), _) => Look::Files { patterns, most },
        (None, Some(word)) => Look::Paths(word),
        (None, None) => Look::Models,
      };
      return Ok(Asked::Look { key, look });
    }
    let Line { begin, end, key, about, reader, say, ask, command, answer_type, first_programs, stop, answer, value, .. } = line;
    if key.is_empty() && ([&say, &ask, &command, &stop, &answer, &end].iter().any(|one| one.is_some()) || begin.is_some()) {
      return Err("an event needs a key".to_owned());
    }
    if let Some(begin) = begin {
      return Ok(Asked::Begin { label: to, key, begin });
    }
    if let Some(how) = end {
      return Ok(Asked::End { to, key, delete: how == "delete" });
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
    } else {
      return Ok(Asked::Nothing);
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

pub(crate) async fn send(stream: &UnixStream, bytes: Vec<u8>) -> bool {
  let mut stream = stream;
  stream.write_all(bytes).await.0.is_ok()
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
