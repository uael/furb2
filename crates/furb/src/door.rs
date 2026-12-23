//! door: what stands between a session and those who use it. Each side writes one JSON object to a line.
//!
//! A client says `{"who": "ada"}` first, and `{"facts": n}` to read each row of the log after n, then each new one as it comes.
//! `{"facts": n, "last": m}` starts at most m rows before the end, and `{"open": [facts]}` with the row of each open act comes first.
//! `{"before": n, "most": m}` is answered once, by `{"older": [facts]}`, the last m rows before n.
//! `{"key": k, "to": mind, "say": text, "about": place, "for": reader}`, `{"key": k, "to": mind, "prompt": text, "shape": "str"}` and
//! `{"key": k, "to": mind, "stop": name}` are events. `{"key": k, "to": mind, "answer": name, "value": v}` answers a question to people.
//! The key is made by the client, so a line that a person sends twice counts once, also after a restart. The same key with other words is
//! refused. `{"kept": k, "n": n, "row": r}` says that the log holds it as fact n, which is row r of its mind, and
//! `{"refused": k, "why": text}` that it changed nothing, such as an answer that is no value of the shape. A field that nobody knows is
//! passed over.
//!
//! Who reads facts also gets what no row holds. `{"waits": {mind: {prompt: [names]}}}` says what each open prompt of a mind waits for, at each
//! change. `{"flow": [mind, name, text]}` is what a command wrote since the last one, or the lines of the provider of a reply, while it runs.
//! `{"halted": [[mind, why]]}` names each mind that cannot go on. `{"minds": {name: {"model": m, "used": n, "window": w}}}` says what model each mind
//! has, how many tokens its last reply read and how many that model can read, at each change.
//!
//! `{"look": k, "files": [patterns], "most": n}`, `{"look": k, "paths": word}` and `{"look": k, "models": true}` ask for what no log holds, and
//! `{"seen": k, "files": [[path, text]]}`, or `paths` or `models` in its place, answers once.
//!
//! `{"key": k, "to": mind, "command": "/model opus"}` is an event as well: it calls the function `model` of that mind with no model between.
//! After `kept` with the row r, its answer is the fact `["tell", "command<r>", who, "command<r>", text]`, and so is why it failed. What it starts
//! outside is signed by `command<r>`, and `{"stop": "command<r>"}` ends it. A name that no command has is refused, with the nearest ones.
//! `{"commands": {mind: [{"name": "bash", "about": text, "words": [{"name": "command", "type": "text", "must": true}, {"name": "timeout",
//! "type": "number", "must": false, "default": 600}]}]}}` says what a mind can be told so, at each change. Words that must be there come in
//! their order and the last of them takes the rest of the line. The others are given as `timeout=60`, before or after those. A command
//! where none must be there takes all in their order.
//!
//! `{"config": {"keys": [{"key": "kits.clock.quiet", "value": 60, "default": 30, "type": "seconds", "about": text, "file": path, "line": 7}],
//! "wrong": [{"file": path, "line": 9, "key": key, "why": text}]}}` holds every setting, at each change of one, whoever made it. `file` and `line`
//! are null when the default holds. A type is text, seconds, number, yes or no, secret, words with ` or ` between them, or `list of ` one of
//! these. `list of tables` comes with `"fields": [{"key": "name", "type": "text", "about": text}]`. A secret is only ever the place where it
//! stands: `{"file": path}`, `{"env": name}` or `{"keychain": service}`. `kits.<name>.on` turns a kit on and off, and comes with
//! `"with": [names]`, the kits that go when it goes. A wrong value leaves the last good one in force.
//! A setting is changed by the command `/config <key> <value>`: a text as it stands, and all else as TOML or JSON. `/config <key> default` takes
//! it back. Its answer names the file, the line, the old value and the new one.
use crate::{look::Look, session::MAIN};
use compio::{BufResult, io::{AsyncReadExt as _, AsyncWriteExt as _}, net::UnixStream};
use serde::{Deserialize, Serialize, Serializer};
use serde_json::{Value, json, value::RawValue};
use std::{borrow::Cow, collections::BTreeMap, rc::Rc};

/// A line longer than this ends its connection.
const MOST: usize = 32 << 20;
/// So much of it is read at once.
const PART: usize = 16 << 10;
/// Room larger than this is given back once what filled it is gone.
const KEPT: usize = 256 << 10;

pub(crate) struct Client {
  pub(crate) stream: Rc<UnixStream>,
  pub(crate) sending: bool,
  pub(crate) said: Vec<u8>,
  pub(crate) from: Option<i64>,
  /// How many rows before the end it wants at most, until that is done.
  pub(crate) last: Option<i64>,
  pub(crate) halted: Vec<(String, String)>,
  /// How much it was told of what no row holds: each `News` with a higher number is new to it.
  pub(crate) heard: u64,
  pub(crate) config: u64,
  /// How far it read along with each act that runs.
  pub(crate) flows: BTreeMap<(String, String), u64>,
  pub(crate) who: String,
}

/// What a client asked. It borrows from the line, so what is refused or known already takes no memory.
pub(crate) enum Asked<'a> {
  Nothing,
  Older { before: i64, most: i64 },
  Look { key: String, look: Look },
  /// The event as the log keeps it, and the words of it when it is a command.
  Event { to: Cow<'a, str>, key: Cow<'a, str>, said: String, command: Option<Cow<'a, str>> },
  Answer { to: Cow<'a, str>, name: Cow<'a, str>, key: Cow<'a, str>, value: &'a RawValue },
}

/// What a session last said of something, with a number that grows at each change of anything.
#[derive(Default)]
pub(crate) struct News<T> {
  pub(crate) n: u64,
  pub(crate) now: T,
}

/// A text of a line, which stands in it as it is unless a sign of it is escaped.
#[derive(Deserialize, Serialize)]
struct Word<'a>(#[serde(borrow)] Cow<'a, str>);

#[derive(Deserialize)]
struct Line<'a> {
  who: Option<String>,
  facts: Option<i64>,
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
  prompt: Option<Word<'a>>,
  #[serde(borrow)]
  command: Option<Word<'a>>,
  #[serde(borrow, default)]
  shape: Cow<'a, str>,
  #[serde(borrow, default)]
  craft: Vec<Word<'a>>,
  #[serde(borrow)]
  stop: Option<Word<'a>>,
  #[serde(borrow)]
  answer: Option<Word<'a>>,
  #[serde(borrow, default)]
  value: Option<&'a RawValue>,
}

/// A table of one name.
pub(crate) struct One<'a, T>(pub(crate) &'a str, pub(crate) T);

impl<T: Serialize> Serialize for One<'_, T> {
  fn serialize<S: Serializer>(&self, to: S) -> Result<S::Ok, S::Error> {
    to.collect_map([(self.0, &self.1)])
  }
}

/// The JSON of an event, in one text of its own, since the log and the mind take it later.
pub(crate) fn said(words: &impl Serialize) -> String {
  serde_json::to_string(words).unwrap_or_default()
}

/// Write a value as a line.
pub(crate) fn line(to: &mut Vec<u8>, value: &impl Serialize) {
  // A value that is no JSON would leave a torn line, and none that is given here is one: each has texts as keys.
  let _whole = serde_json::to_writer(&mut *to, value);
  to.push(b'\n');
}

impl Client {
  pub(crate) fn new(stream: Rc<UnixStream>) -> Self {
    Self { stream, sending: false, said: Vec::new(), from: None, last: None, halted: Vec::new(), heard: 0, config: 0, flows: BTreeMap::new(), who: "@somebody".to_owned() }
  }

  pub(crate) fn put(&mut self, value: &impl Serialize) {
    line(&mut self.said, value);
  }

  /// What was sent leaves its room to what is said next.
  pub(crate) fn sent(&mut self, mut bytes: Vec<u8>) {
    self.sending = false;
    if self.said.is_empty() && bytes.capacity() <= KEPT {
      bytes.clear();
      self.said = bytes;
    }
  }

  /// Say that the log holds what it sent.
  pub(crate) fn keep(&mut self, key: &str, n: i64, row: i64) {
    #[derive(Serialize)]
    struct Took<'a> {
      kept: &'a str,
      n: i64,
      row: i64,
    }
    self.put(&Took { kept: key, n, row });
  }

  pub(crate) fn refuse(&mut self, key: &str, why: &str) {
    self.put(&json!({"refused": key, "why": why}));
  }

  pub(crate) fn asked<'a>(&mut self, line: &'a str) -> Result<Asked<'a>, String> {
    let line: Line = serde_json::from_str(line).map_err(|why| why.to_string())?;
    if let Some(who) = &line.who {
      self.who = format!("@{}", who.trim_start_matches('@'));
    }
    if let Some(from) = line.facts {
      (self.from, self.last) = (Some(from), line.last);
    }
    if let Some(before) = line.before {
      return Ok(Asked::Older { before, most: line.most.unwrap_or(400).clamp(0, 4000) });
    }
    if let Some(key) = line.look {
      let most = line.most.and_then(|most| usize::try_from(most).ok()).unwrap_or(0);
      let look = match (line.files, line.paths) {
        (Some(patterns), _) => Look::Files { patterns, most },
        (None, Some(word)) => Look::Paths(word),
        (None, None) => Look::Models,
      };
      return Ok(Asked::Look { key, look });
    }
    let to = if line.to.is_empty() { Cow::Borrowed(MAIN) } else { line.to };
    let Line { key, about, reader, say, prompt, command, shape, craft, stop, answer, value, .. } = line;
    if key.is_empty() && [&say, &prompt, &command, &stop, &answer].iter().any(|one| one.is_some()) {
      return Err("an event needs a key".to_owned());
    }
    if let Some(name) = answer {
      return Ok(Asked::Answer { to, name: name.0, key, value: value.unwrap_or(RawValue::NULL) });
    }
    let said = if let Some(text) = say {
      said(&("say", &self.who, reader, about, text))
    } else if let Some(text) = prompt {
      said(&("prompt", (), if shape.is_empty() { "str" } else { &shape }, text, craft))
    } else if let Some(text) = &command {
      said(&("command", &self.who, text))
    } else if let Some(name) = stop {
      said(&("stop", name))
    } else {
      return Ok(Asked::Nothing);
    };
    Ok(Asked::Event { to, key, said, command: command.map(|text| text.0) })
  }
}

/// What a client wrote, up to where its last whole line ends, or nothing once it left. The room is the same at each read.
pub(crate) async fn lines(mut stream: &UnixStream, mut text: Vec<u8>) -> Option<(usize, Vec<u8>)> {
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

/// Take away what was read of a room, and the room itself when one long line made it large.
pub(crate) fn rest(mut text: Vec<u8>, end: usize) -> Vec<u8> {
  text.drain(..end);
  if text.is_empty() && text.capacity() > KEPT {
    return Vec::new();
  }
  text
}

pub(crate) async fn send(mut stream: &UnixStream, bytes: Vec<u8>) -> (bool, Vec<u8>) {
  let BufResult(got, bytes) = stream.write_all(bytes).await;
  (got.is_ok(), bytes)
}

/// The program that a provider wrote, how many tokens it read and wrote, and the rest of what it says of them: `read` from the cache of the
/// provider, `written` to it, `new` beside both, `out`, the `window` of the model, and for how many seconds the cache `keeps` it.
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
