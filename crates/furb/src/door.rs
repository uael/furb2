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
//! it back. Its answer names the file, the line, the old value and the new one. `place=session` sets it for this session alone, `place=project` in
//! the file of the project, and `place=here` for this folder in the file of the person. A key such as `models."opus*".kits.compact.limit` sets
//! what a kit does with some models alone: it stands in `keys` only while a file gives it.
use crate::{look::Look, session::MAIN};
use compio::{BufResult, io::{AsyncRead as _, AsyncWriteExt as _}, net::UnixStream};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{collections::BTreeMap, rc::Rc};

/// A line longer than this ends its connection.
const MOST: usize = 32 << 20;

pub(crate) struct Client {
  pub(crate) stream: Rc<UnixStream>,
  pub(crate) sending: bool,
  pub(crate) said: Vec<u8>,
  pub(crate) from: Option<i64>,
  /// How many rows before the end it wants at most, until that is done.
  pub(crate) last: Option<i64>,
  pub(crate) halted: Vec<(String, String)>,
  /// What it was last told of each mind.
  pub(crate) minds: BTreeMap<String, Value>,
  /// What it was last told that each mind waits for.
  pub(crate) waiting: BTreeMap<String, String>,
  /// What it was last told that each mind can be told as a command, and at which change of the settings.
  pub(crate) commands: BTreeMap<String, Value>,
  pub(crate) config: u64,
  /// How far it read along with each act that runs.
  pub(crate) flows: BTreeMap<(String, String), u64>,
  pub(crate) who: String,
}

pub(crate) enum Asked {
  Nothing,
  Older { before: i64, most: i64 },
  Look { key: String, look: Look },
  Event { to: String, key: String, words: Vec<Value> },
  Answer { to: String, name: String, key: String, value: Value },
}

#[derive(Deserialize)]
struct Line {
  who: Option<String>,
  facts: Option<i64>,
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
  prompt: Option<String>,
  command: Option<String>,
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
    Self { stream, sending: false, said: Vec::new(), from: None, last: None, halted: Vec::new(), minds: BTreeMap::new(), waiting: BTreeMap::new(), commands: BTreeMap::new(), config: 0, flows: BTreeMap::new(), who: "@somebody".to_owned() }
  }

  pub(crate) fn put(&mut self, value: &Value) {
    self.said.extend_from_slice(value.to_string().as_bytes());
    self.said.push(b'\n');
  }

  pub(crate) fn refuse(&mut self, key: &str, why: &str) {
    self.put(&json!({"refused": key, "why": why}));
  }

  pub(crate) fn asked(&mut self, line: &str) -> Result<Asked, String> {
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
    let to = if line.to.is_empty() { MAIN.to_owned() } else { line.to };
    let Line { key, about, reader, say, prompt, command, shape, craft, stop, answer, value, .. } = line;
    if key.is_empty() && [&say, &prompt, &command, &stop, &answer].iter().any(|one| one.is_some()) {
      return Err("an event needs a key".to_owned());
    }
    if let Some(name) = answer {
      return Ok(Asked::Answer { to, name, key, value });
    }
    let words = if let Some(text) = say {
      vec![json!("say"), json!(self.who), json!(reader), json!(about), json!(text)]
    } else if let Some(text) = prompt {
      vec![json!("prompt"), Value::Null, json!(if shape.is_empty() { "str" } else { &shape }), json!(text), json!(craft)]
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

/// The program that a provider wrote, how many tokens it read and wrote, and the rest of what it says of them: `read` from the cache of the
/// provider, `written` to it, `new` beside both, `out`, the `window` of the model, for how many seconds the cache `keeps` it, what it costs at
/// list price in `usd`, and whether a subscription covers it, as `plan`. A line with `again` takes back the text before it: the reply broke
/// off, and the provider asks once more.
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
