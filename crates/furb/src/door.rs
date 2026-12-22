//! door: what stands between a session and those who use it. Each side writes one JSON object to a line.
//!
//! A client says `{"who": "ada"}` first, and `{"facts": n}` to read each row of the log after n, then each new one as it comes.
//! `{"key": k, "to": mind, "say": text, "about": place}`, `{"key": k, "to": mind, "prompt": text, "shape": "str"}` and
//! `{"key": k, "to": mind, "stop": name}` are events. `{"key": k, "to": mind, "answer": name, "value": v}` answers a question to people.
//! The key is made by the client, so a line that it sends twice counts once. `{"kept": k, "row": n}` says that the log holds it,
//! and `{"refused": k, "why": text}` that it never will. A field that nobody knows is passed over.
use compio::{BufResult, io::{AsyncRead as _, AsyncWriteExt as _}, net::UnixStream};
use serde::Deserialize;
use serde_json::{Value, json};
use std::rc::Rc;

/// A line longer than this ends its connection.
const MOST: usize = 32 << 20;

pub(crate) struct Client {
  pub(crate) stream: Rc<UnixStream>,
  pub(crate) sending: bool,
  pub(crate) said: Vec<u8>,
  pub(crate) from: Option<i64>,
  pub(crate) halted: Vec<(String, String)>,
  who: String,
  /// The key of an event that this client waits for, with the key by which it asked.
  waits: Vec<(String, String)>,
}

pub(crate) enum Asked {
  Nothing,
  Event { to: String, key: String, words: Vec<Value> },
  Answer { mind: String, name: String, key: String, value: Value },
}

#[derive(Deserialize)]
struct Line {
  who: Option<String>,
  facts: Option<i64>,
  #[serde(default)]
  key: String,
  #[serde(default)]
  to: String,
  #[serde(default)]
  about: String,
  say: Option<String>,
  prompt: Option<String>,
  #[serde(default)]
  shape: String,
  #[serde(default)]
  craft: Vec<String>,
  stop: Option<String>,
  answer: Option<String>,
  #[serde(default)]
  value: Value,
}

impl Client {
  pub(crate) fn new(stream: Rc<UnixStream>) -> Self {
    Self { stream, sending: false, said: Vec::new(), from: None, halted: Vec::new(), who: "@somebody".to_owned(), waits: Vec::new() }
  }

  fn put(&mut self, value: &Value) {
    self.said.extend_from_slice(value.to_string().as_bytes());
    self.said.push(b'\n');
  }

  pub(crate) fn refuse(&mut self, key: &str, why: &str) {
    self.put(&json!({"refused": key, "why": why}));
  }

  /// An answer has the key of the act that it ends, so the client waits for that one.
  pub(crate) fn answers(&mut self, key: &str, event: &str) {
    self.waits.push((event.to_owned(), key.to_owned()));
  }

  pub(crate) fn kept(&mut self, event: &str, row: i64) {
    if let Some(at) = self.waits.iter().position(|(one, _)| one == event) {
      let (_, key) = self.waits.swap_remove(at);
      self.put(&json!({"kept": key, "row": row}));
    }
  }

  pub(crate) fn asked(&mut self, line: &str) -> Result<Asked, String> {
    let line: Line = serde_json::from_str(line).map_err(|why| why.to_string())?;
    if let Some(who) = &line.who {
      self.who = format!("@{}", who.trim_start_matches('@'));
    }
    if let Some(from) = line.facts {
      self.from = Some(from);
    }
    let Line { key, to, about, say, prompt, shape, craft, stop, answer, value, .. } = line;
    if let Some(name) = answer {
      return Ok(Asked::Answer { mind: to, name, key, value });
    }
    let words = if let Some(text) = say {
      vec![json!("say"), json!(self.who), json!(""), json!(about), json!(text)]
    } else if let Some(text) = prompt {
      vec![json!("prompt"), json!("prompt?"), json!(if shape.is_empty() { "str" } else { &shape }), json!(text), json!(craft)]
    } else if let Some(name) = stop {
      vec![json!("stop"), json!(name)]
    } else {
      return Ok(Asked::Nothing);
    };
    if key.is_empty() {
      return Err("an event needs a key".to_owned());
    }
    self.answers(&key, &key);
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

/// The program and the size that a provider wrote, as the kernel takes them.
pub(crate) fn replied(out: &str) -> Result<Value, String> {
  let (mut code, mut used) = (String::new(), None);
  for line in out.lines() {
    let line: Value = serde_json::from_str(line).map_err(|why| format!("the provider wrote a line that is no JSON, {why}: {line:.300}"))?;
    if let Some(text) = line.get("text").and_then(Value::as_str) {
      code += text;
    }
    if let Some(done) = line.get("done") {
      used = Some(done.get("used").and_then(Value::as_u64).unwrap_or(0));
    }
  }
  used.map(|used| json!([code, used])).ok_or_else(|| "the provider ended before its reply did".to_owned())
}
