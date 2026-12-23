//! door: what stands between a session and those who use it. Each side writes one JSON object to a line.
//!
//! A client says `{"facts": n}` to read each row of the log after n, then each new one as it comes. A fact that a person said names him as `who`.
//!
//! Nobody says who he is. The door opens to the account of the machine alone, so who comes through it is its owner. `furb door <name>`, which
//! the key of a guest runs at his login, says `{"login": name}` before anything of him, and no later line can. Each client hears
//! `{"you": "@bob", "may": "speak", "people": [{"name": "@bob", "may": "speak", "owner": false, "here": false, "gone": at}]}` at each change. A
//! right is read, speak or command, each with those before it, and each line is held against the right of that moment. With `"window": true`
//! beside `facts` the person counts as here. `{"key": k, "invite": "bob github:bob", "may": "speak"}` lets somebody in and
//! `{"key": k, "allow": "bob", "may": "nothing"}` changes what he may do. No mind is asked for either, and `kept` holds what to tell as `text`.
//!
//! `{"facts": n, "last": m}` starts at most m rows before the end, and `{"open": [facts]}` with the row of each open act comes first.
//! `{"before": n, "most": m}` is answered once, by `{"older": [facts]}`, the last m rows before n.
//! `{"key": k, "to": mind, "say": text, "about": place, "for": reader}`, `{"key": k, "to": mind, "prompt": text, "shape": "str"}` and
//! `{"key": k, "to": mind, "stop": name}` are events. A prompt with `"craft": [programs]`, or with a shape that calls something, takes the right
//! of a command, since it runs code with no model between. `{"key": k, "to": mind, "answer": name, "value": v}` answers a question to people.
//! The key is made by the client, so a line that a person sends twice counts once, also after a restart. The same key with other words is
//! refused. `{"kept": k, "n": n, "row": r}` says that the log holds it as fact n, which is row r of its mind, and
//! `{"refused": k, "why": text}` that it changed nothing, such as an answer that is no value of the shape. A field that nobody knows is
//! passed over, and a line that has a key and no request that this daemon knows is refused, with the fields that it does not know.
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
//! `{"commands": {mind: [{"name": "chain", "about": text, "words": [{"name": "label", "type": "text", "must": true}, {"name": "source",
//! "type": "text", "must": false, "default": ""}]}]}}` says what a mind can be told so, at each change. Words that must be there come in
//! their order and the last of them takes the rest of the line. The others are given as `source=main`, before or after those. A command
//! where none must be there takes all in their order.
//!
//! `{"config": {"keys": [{"key": "kits.claude.quiet", "value": 60, "default": 30, "type": "seconds", "about": text, "file": path, "line": 7}],
//! "wrong": [{"file": path, "line": 9, "key": key, "why": text}]}}` holds every setting, at each change of one, whoever made it. `file` and `line`
//! are null when the default holds. A type is text, seconds, number, yes or no, secret, words with ` or ` between them, or `list of ` one of
//! these. `list of tables` comes with `"fields": [{"key": "name", "type": "text", "about": text}]`. A secret is only ever the place where it
//! stands: `{"file": path}`, `{"env": name}` or `{"keychain": service}`. `kits.<name>.on` turns a kit on and off, and comes with
//! `"with": [names]`, the kits that go when it goes. A wrong value leaves the last good one in force.
//! A setting is changed by the command `/config <key> <value>`: a text as it stands, and all else as TOML or JSON. `/config <key> default` takes
//! it back. Its answer names the file, the line, the old value and the new one.
use crate::{look::Look, people::{self, May, People}, session::MAIN};
use compio::{BufResult, io::{AsyncRead as _, AsyncWrite as _, AsyncWriteExt as _}, net::UnixStream};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{collections::BTreeMap, mem, rc::Rc};

/// A line longer than this ends its connection.
const MOST: usize = 32 << 20;

/// How far a connection came.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum Stage {
  /// It has said nothing yet, so a login can still name it.
  Fresh,
  Speaks,
  /// It is a window, whose person counts as here.
  Window,
  /// It is told no more than what waits for it, and then it ends.
  Ends,
}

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
  /// How far it was told who takes part.
  pub(crate) people: u64,
  pub(crate) stage: Stage,
  who: String,
}

/// What a client asks about the people.
pub(crate) enum Asks {
  Invite,
  Allow,
}

pub(crate) enum Asked {
  People { key: String, asks: Asks, who: String, may: String },
  Nothing,
  Older { before: i64, most: i64 },
  Look { key: String, look: Look },
  Event { to: String, key: String, words: Vec<Value> },
  Answer { to: String, name: String, key: String, value: Value },
}

#[derive(Deserialize)]
struct Line {
  login: Option<String>,
  #[serde(default)]
  window: bool,
  invite: Option<String>,
  allow: Option<String>,
  #[serde(default)]
  may: String,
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
  /// The fields that nobody knows here, as a newer client writes them.
  #[serde(flatten)]
  more: BTreeMap<String, Value>,
}

impl Client {
  pub(crate) fn new(stream: Rc<UnixStream>, owner: &str) -> Self {
    Self { stream, sending: false, said: Vec::new(), from: None, last: None, halted: Vec::new(), minds: BTreeMap::new(), waiting: BTreeMap::new(), commands: BTreeMap::new(), config: 0, flows: BTreeMap::new(), people: 0, stage: Stage::Fresh, who: owner.to_owned() }
  }

  pub(crate) fn put(&mut self, value: &Value) {
    self.said.extend_from_slice(value.to_string().as_bytes());
    self.said.push(b'\n');
  }

  pub(crate) fn refuse(&mut self, key: &str, why: &str) {
    self.put(&json!({"refused": key, "why": why}));
  }

  pub(crate) fn who(&self) -> &str {
    &self.who
  }

  /// Who takes part, when that changed since it was told last.
  pub(crate) fn news(&mut self, people: &People) -> Option<Value> {
    let new = self.from.is_some() && mem::replace(&mut self.people, people.changed) != people.changed;
    new.then(|| people.told(&self.who))
  }

  /// Say a last thing, and end the connection.
  pub(crate) fn end(&mut self, why: &str) {
    self.refuse("", why);
    (self.from, self.stage) = (None, Stage::Ends);
  }

  /// Take the name that a login gives. It comes before all else, so nothing that a guest says can hold one.
  fn login(&mut self, name: &str, people: &People) -> Result<Asked, String> {
    let who = people::name(name)?;
    if mem::replace(&mut self.stage, Stage::Speaks) != Stage::Fresh {
      return Err("only a login says who somebody is".to_owned());
    }
    if who == people.owner() || people.may(&who) == May::Nothing {
      self.end(&format!("nobody invited {name} to this session"));
      return Ok(Asked::Nothing);
    }
    self.who = who;
    self.put(&people.told(&self.who));
    Ok(Asked::Nothing)
  }

  /// What a line asks, when its person may ask it now. A refusal names the key of the line.
  pub(crate) fn asked(&mut self, line: &str, people: &People) -> Result<Asked, (String, String)> {
    let line: Line = serde_json::from_str(line).map_err(|why| (String::new(), why.to_string()))?;
    if self.stage == Stage::Ends {
      return Ok(Asked::Nothing);
    }
    let key = line.look.as_ref().unwrap_or(&line.key).clone();
    if let Some(name) = &line.login {
      return self.login(name, people).map_err(|why| (key, why));
    }
    if self.stage == Stage::Fresh {
      self.stage = Stage::Speaks;
    }
    let may = people.may(&self.who);
    let needs = if line.command.is_some() || line.invite.is_some() || line.allow.is_some() {
      May::Command
    } else if line.prompt.is_some() {
      May::asking(&line.shape, !line.craft.is_empty())
    } else if line.say.is_some() || line.answer.is_some() || line.stop.is_some() {
      May::Speak
    } else {
      May::Read
    };
    if may < needs {
      return Err((key, format!("you may {} here, and not {}: {} can change that with /allow {} {}", may.word(), needs.word(), people.owner(), self.who.trim_start_matches('@'), needs.word())));
    }
    self.wants(line, may).map_err(|why| (key, why))
  }

  fn wants(&mut self, line: Line, may: May) -> Result<Asked, String> {
    if let Some(from) = line.facts {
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
    let Line { key, about, reader, say, prompt, command, shape, craft, stop, answer, value, invite, allow, may, facts, more, .. } = line;
    if key.is_empty() && [&say, &prompt, &command, &stop, &answer, &invite, &allow].iter().any(|one| one.is_some()) {
      return Err("an event needs a key".to_owned());
    }
    for (asks, who) in [(Asks::Invite, invite), (Asks::Allow, allow)] {
      if let Some(who) = who {
        return Ok(Asked::People { key, asks, who, may });
      }
    }
    if let Some(name) = answer {
      return Ok(Asked::Answer { to, name, key, value });
    }
    let words = if let Some(text) = say {
      vec![json!("say"), json!(self.who), json!(reader), json!(about), json!(text)]
    } else if let Some(text) = prompt {
      vec![json!("prompt"), Value::Null, json!(if shape.is_empty() { "str" } else { &shape }), json!(text), json!(craft), json!(self.who)]
    } else if let Some(text) = command {
      vec![json!("command"), json!(self.who), json!(text)]
    } else if let Some(name) = stop {
      vec![json!("stop"), json!(name)]
    } else if key.is_empty() || facts.is_some() {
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

/// Send what waits for a client. After the last of it the other side reads an end.
pub(crate) async fn send(stream: &UnixStream, bytes: Vec<u8>, last: bool) -> bool {
  let mut stream = stream;
  let well = stream.write_all(bytes).await.0.is_ok();
  if last { stream.shutdown().await.is_ok() && well } else { well }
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
