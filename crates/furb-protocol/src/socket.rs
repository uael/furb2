//! socket: how a line becomes what a client asks, and how bytes go through the socket. The contract says what each line means.
use crate::{Asked, Begin, Caller, KEPT, Look, MAIN, Refused};
use compio::{BufResult, io::{AsyncReadExt as _, AsyncWriteExt as _}, net::UnixStream};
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

impl Caller {
  pub(crate) fn read<'a>(&mut self, text: &'a str) -> Result<Asked<'a>, Refused<'a>> {
    let line: Line = serde_json::from_str(text).map_err(|why| Refused { key: "".into(), why: why.to_string() })?;
    let told = line.who.is_some() || line.entries.is_some();
    if let Some(who) = &line.who {
      self.who = format!("@{}", who.trim_start_matches('@'));
    }
    if let Some(from) = line.entries {
      (self.from, self.last) = (Some(from), line.last);
    }
    let to = if line.to.is_empty() { Cow::Borrowed(MAIN) } else { line.to };
    if let Some(before) = line.before {
      return Ok(Asked::Older { to: to.into_owned(), before, most: line.most.unwrap_or(400).clamp(0, 4000) });
    }
    if let Some(key) = line.look {
      if line.agents {
        return Ok(Asked::Agents { key });
      }
      if let Some(row) = line.past {
        return Ok(Asked::Past { to: to.into_owned(), key, row });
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
    if key.is_empty() && ([&say, &ask, &command, &stop, &answer].iter().any(|one| one.is_some()) || begin.is_some() || end.is_some()) {
      return Err(Refused { key, why: "an event needs a key".to_owned() });
    }
    if let Some(begin) = begin {
      return Ok(Asked::Begin { label: to.into_owned(), key: key.into_owned(), begin });
    }
    if let Some(how) = end {
      return Ok(Asked::End { to: to.into_owned(), key: key.into_owned(), delete: how == "delete" });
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
    } else if key.is_empty() && told {
      return Ok(Asked::Nothing);
    } else {
      let words: BTreeMap<String, Value> = serde_json::from_str(text).unwrap_or_default();
      let words: Vec<&str> = words.keys().map(String::as_str).collect();
      return Err(Refused { key, why: format!("this asks for nothing: it says {}, and an event has one of say, ask, command, stop, answer, begin or end", words.join(", ")) });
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

pub(crate) async fn send(mut stream: &UnixStream, bytes: Vec<u8>) -> (bool, Vec<u8>) {
  let BufResult(got, bytes) = stream.write_all(bytes).await;
  (got.is_ok(), bytes)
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
