//! What a client and a session say to each other, and how a client reaches the daemon of a session.
//!
//! A *session* is one folder of work in which people and agents call. An *agent* is one model with its living Python. One *daemon* serves a
//! session through a socket, its *socket*. A *client* is whoever connects there, such as the window or `furb ask`. Each side writes one JSON
//! object to a line.
//!
//! [`Site`] says where a session stands and starts its daemon. [`talk`] is a whole client. A daemon reads its clients by [`lines`] and
//! [`Caller::asked`].
//!
//! # What a client reads
//!
//! Each agent has a log of its own, whose rows it numbers. A client says `{"who": "ada"}` first, and `{"entries": {agent: row}}` to read the
//! rows after those, then each new one as it comes, as `{"entry": {"agent": a, "row": r, "cause": c, "at": t, "said": [..], "undone": why}}`.
//! An agent that it does not name is read from its creation on, and so is each new one. With `"last": m` those that work begin at most m rows
//! before their end and those that rest at their end, but main always gives its last rows. Then `{"open": [entries]}` with the row of each
//! open call comes first. `{"to": agent, "before": row, "most": m}` is answered once, by `{"older": [entries], "agent": agent}`, the last m rows
//! before that one, or fewer when they are long.
//!
//! Who reads entries also gets what no row holds:
//! - `{"waits": {agent: {ask: [names]}}}` says what each open ask of an agent waits for, at each change.
//! - `{"flow": [agent, name, text]}` is what a command wrote since the last one, or the lines of the provider of a reply, while it runs.
//! - `{"halted": [[agent, why]]}` names each agent that cannot go on.
//! - `{"agents": {name: {"model": m, "used": n, "window": w}}}` says what model each agent has, how many tokens its last reply read and how many
//!   that model can read, at each change. It says null for one that has ended.
//!
//! `{"look": k, "files": [patterns], "most": n}`, `{"look": k, "paths": word}`, `{"look": k, "models": true}` and `{"look": k, "agents": true}` ask
//! for what no log holds, and `{"seen": k, "files": [[path, text]]}`, or the other word in its place, answers once. Of each agent it gives `name`,
//! `source`, `by`, `model`, `used`, `window`, `spent`, `at`, the time of its last row, `size` in bytes, how many calls are `open`, `asks` as
//! `{ask: {"text", "who", "waits"}}`, `halted` and `ended`. `{"look": k, "to": agent, "past": 0}` gives what its model read and wrote, as
//! `{"seen": k, "past": text}`, and with a row the longest text of that row.
//!
//! # What a client says
//!
//! `{"key": k, "to": agent, "say": text, "about": place, "for": reader}`, `{"key": k, "to": agent, "ask": text, "answer_type": "str"}` and
//! `{"key": k, "to": agent, "stop": name}` are events. `{"key": k, "to": agent, "answer": name, "value": v}` answers a question to people.
//!
//! The key is made by the client, so a line that he sends twice counts once, also after a restart. The same key with other words is refused.
//! `{"kept": k, "agent": a, "row": r}` says that the log of the agent holds it as row r, and `{"refused": k, "why": text}` that it changed
//! nothing, such as an answer that is no value of the type. A field that nobody knows is passed over, but a
//! line that holds no event at all is refused with the names of its fields.
//!
//! A client that reads no answers is asked nothing more until it reads, so what waits for it has a bound.
//!
//! Each question ends with one line more, also for who says it again: `{"answered": k, "value": v}`, or `{"ended": k, "why": text}` when no answer
//! comes. The log of the agent names it `ask<r>` and says who asked.
//!
//! # Agents
//!
//! `{"key": k, "to": label, "begin": {"model": m, "given": {}, "source": agent, "row": r}}` begins an agent, and `kept` names it: a label that is
//! taken gets a number. With a source it is a copy of that one at the end of the step of its event r, or as it stands without r. With `before` in the
//! place of `row` it is what that one was before the step of r.
//! `{"key": k, "to": agent, "end": "keep"}` ends one, and `"delete"` takes its files away too. An agent speaks to another one by these same lines.
//! Its name is then who speaks, and its call is the key, so a kill between the two logs neither loses nor doubles a word.
//!
//! The event `["back", row, model, [names], given]` in an agent says that it is again what it was before that row, and that of its calls only those
//! names still stand. The entries from that row up to this event are no part of its past any more, and stay in the log.
//!
//! # Commands
//!
//! `{"key": k, "to": agent, "command": "/model opus"}` is an event as well: it calls the function `model` of that agent with no model between.
//! After `kept` with the row r, its answer is the entry `["say", "command<r>", who, "command<r>", text]`, and so is why it failed. What it starts
//! outside is signed by `command<r>`, and `{"stop": "command<r>"}` ends it. The end of what it left to run is one more such entry each, with a
//! text such as `bash7: ok`. A name that no command has is refused, with the nearest ones.
//!
//! `{"commands": {agent: [{"name": "bash", "about": text, "words": [{"name": "command", "type": "text", "must": true}, {"name": "timeout",
//! "type": "number", "must": false, "default": 600}]}]}}` says what an agent can be told so, at each change. Words that must be there come in
//! their order and the last of them takes the rest of the line. The others are given as `timeout=60`, before or after those. A command
//! where none must be there takes all in their order.
//!
//! # Settings
//!
//! `{"config": {"keys": [{"key": "kits.clock.quiet", "value": 60, "default": 30, "type": "seconds", "about": text, "file": path, "line": 7}],
//! "wrong": [{"file": path, "line": 9, "key": key, "why": text}]}}` holds every setting, at each change of one, whoever made it. `file` and `line`
//! are null when the default holds. A type is text, seconds, number, yes or no, secret, words with ` or ` between them, or `list of ` one of
//! these. `list of tables` comes with `"fields": [{"key": "name", "type": "text", "about": text}]`. A secret is only ever the place where it
//! stands: `{"file": path}`, `{"env": name}` or `{"keychain": service}`. `kits.<name>.on` turns a kit on and off, and comes with
//! `"with": [names]`, the kits that go when it goes. A wrong value leaves the last good one in force.
//!
//! A setting is changed by the command `/config <key> <value>`: a text as it stands, and all else as TOML or JSON. `/config <key> default` takes
//! it back. Its answer names the file, the line, the old value and the new one. `place=session` sets it for this session alone, `place=project` in
//! the file of the project, and `place=here` for this folder in the file of the person. A key such as `models."opus*".kits.clock.quiet` sets
//! what a kit does with some models alone: it stands in `keys` only while a file gives it.

use compio::net::UnixStream;
use serde::Deserialize;
use serde_json::{Value, value::RawValue};
use std::{borrow::Cow, collections::BTreeMap, fs, io, path::{Path, PathBuf}, process::Child, result};

mod socket;
mod fault;
mod site;

/// The agent that a person speaks to when he names nobody.
pub const MAIN: &str = "main";

/// Room for the bytes of a client that is larger than this is given back once what filled it is gone.
pub const KEPT: usize = 256 << 10;

/// Why no session can be reached, or why it refused, in words for a person.
#[derive(Debug, thiserror::Error)]
#[error("{0}")]
pub struct Fault(String);

/// What a session gives, or why it cannot be reached.
pub type Result<T> = result::Result<T, Fault>;

/// Where a session stands, and with what its daemon is started.
pub struct Site {
  /// The folder with all that the session keeps.
  pub session: PathBuf,
  /// The folder in which it works.
  pub folder: PathBuf,
  /// What names the session of one run, whose daemon ends with the process that started it. A session that stays has none.
  pub once: Option<String>,
  /// The model of that run, over each file of settings.
  pub model: Option<String>,
}

/// The daemon that this process started, if it did. Give the same one to each [`talk`] of a session.
#[derive(Default)]
pub struct Daemon {
  child: Option<Child>,
  starts: u32,
}

/// What a session knows of who speaks through one connection.
pub struct Caller {
  /// His name, which begins with `@`.
  pub who: String,
  /// The last row that he has of each agent, once he reads entries.
  pub from: Option<BTreeMap<String, i64>>,
  /// How many rows before the end he wants at most of the agents that he did not name, until that is done.
  pub last: Option<i64>,
}

/// What a line of a client asks of a session. It borrows from the line, so what is refused or known already takes no memory.
pub enum Asked<'a> {
  /// Nothing more than what the [`Caller`] holds now.
  Nothing,
  /// The last `most` rows of the agent `to` before the row `before`.
  Older {
    /// The agent.
    to: String,
    /// The row.
    before: i64,
    /// How many at most.
    most: i64,
  },
  /// Something that no log holds. The answer names `key`.
  Look {
    /// What the client calls this question.
    key: String,
    /// What it wants to see.
    look: Look,
  },
  /// What each agent is and does. The answer names `key`.
  Agents {
    /// What the client calls this question.
    key: String,
  },
  /// What the model of the agent `to` read and wrote, or the longest text of a row above 0. The answer names `key`.
  Past {
    /// The agent.
    to: String,
    /// What the client calls this question.
    key: String,
    /// The row, or 0.
    row: i64,
  },
  /// A new agent.
  Begin {
    /// What it should be called.
    label: String,
    /// The key of the client, by which it begins once.
    key: String,
    /// With what.
    begin: Begin,
  },
  /// The end of the agent `to`.
  End {
    /// The agent.
    to: String,
    /// The key of the client.
    key: String,
    /// Whether its files go too.
    delete: bool,
  },
  /// An event for the agent `to`, such as `["message", "@ada", "", "", "hello"]`.
  Event {
    /// The agent.
    to: Cow<'a, str>,
    /// The key of the client, by which the event counts once.
    key: Cow<'a, str>,
    /// The event, as JSON.
    said: String,
    /// The line of it, when it is a command.
    command: Option<Cow<'a, str>>,
  },
  /// An answer to the ask `name` that the agent `to` asked people.
  Answer {
    /// The agent.
    to: Cow<'a, str>,
    /// The ask, such as `ask7`.
    name: Cow<'a, str>,
    /// The key of the client, by which the answer counts once.
    key: Cow<'a, str>,
    /// The answer.
    value: &'a RawValue,
  },
}

/// With what an agent begins.
#[derive(Debug, Deserialize)]
pub struct Begin {
  /// Its model, or nothing for that of its source.
  #[serde(default)]
  pub model: String,
  /// What it finds in `me.given`.
  #[serde(default)]
  pub given: Value,
  /// The agent that it is a copy of, or nothing.
  #[serde(default)]
  pub source: String,
  /// The event of the source with whose step the copy ends, or 0 for the last one.
  #[serde(default)]
  pub row: i64,
  /// The event of the source before which the copy ends, or a call of its step, or 0 for none.
  #[serde(default)]
  pub before: i64,
}

/// A line that cannot be, or that asks for nothing.
pub struct Refused<'a> {
  /// The key that it gives, or nothing.
  pub key: Cow<'a, str>,
  /// Why, in words for who wrote the client.
  pub why: String,
}

/// What a client can ask to see and no log holds.
pub enum Look {
  /// The files that fit these patterns, each with its text, up to `most` bytes.
  Files {
    /// Such as `src/*.rs`.
    patterns: Vec<String>,
    /// How much at most.
    most: usize,
  },
  /// The paths that hold this word, for an input that completes it.
  Paths(String),
  /// The models that can answer.
  Models,
}

/// Reaching a session.
impl Site {
  /// The socket at which its daemon listens.
  pub fn socket(&self) -> PathBuf {
    site::socket(self)
  }

  /// The right to serve this session, for as long as the file is held, or nothing while another daemon has it.
  pub fn lock(&self) -> Result<Option<fs::File>> {
    site::lock(self)
  }

  /// Starts a daemon and does not wait for it. It outlives this process, unless the session is that of one run: that one ends when its stdin
  /// does, so also when this process is killed.
  pub fn start(&self) -> Result<Child> {
    site::start(self)
  }

  /// Whether another build than `mine` stands by now where this program stands, and opened this session. One that cannot open it does not count.
  pub fn newer(&self, mine: Option<&String>) -> bool {
    site::newer(self, mine)
  }
}

impl Daemon {
  /// Lets the daemon of a run end: its stdin ends, so it stops its jobs and goes. One that does not go is killed.
  pub fn end(self) -> io::Result<()> {
    site::end(self)
  }
}

/// Says one event to a session, and gives `each` line that comes back, from the row of that event on, until `each` gives true. With no event
/// it gives all entries. It starts a daemon when none runs.
///
/// A lost connection is made again. The event is then said again too, and its key lets the session know it, so it counts once.
pub fn talk(site: &Site, daemon: &mut Daemon, event: Option<&Value>, each: impl FnMut(&Value) -> io::Result<bool>) -> Result<()> {
  site::talk(site, daemon, event, each)
}

/// What names the build of furb in a file: when it was written, and its size.
pub fn build(program: &Path) -> Option<String> {
  site::build(program)
}

/// A key that no other event has.
pub fn key() -> String {
  site::key()
}

/// Serving clients.
impl Caller {
  /// Somebody who has not said his name yet.
  pub fn new() -> Self {
    Self { who: "@somebody".to_owned(), from: None, last: None }
  }

  /// Reads one line of this client, or says why it cannot be. What it tells of himself stands in the fields after it.
  pub fn asked<'a>(&mut self, line: &'a str) -> result::Result<Asked<'a>, Refused<'a>> {
    self.read(line)
  }
}

impl Default for Caller {
  fn default() -> Self {
    Self::new()
  }
}

/// What a client wrote after `rest`, with where its last whole line ends, or nothing once he left. Take the lines away, and give what is
/// left back as `rest`: it is the start of the next line, and the same memory takes what comes.
pub async fn lines(stream: &UnixStream, rest: Vec<u8>) -> Option<(usize, Vec<u8>)> {
  socket::lines(stream, rest).await
}

/// Writes to a client, and says whether he is still there. It gives the memory of the bytes back.
pub async fn send(stream: &UnixStream, bytes: Vec<u8>) -> (bool, Vec<u8>) {
  socket::send(stream, bytes).await
}

/// What the program of a provider wrote, as `[program, used, spent]`: the program that the model replied, how many tokens it read and wrote,
/// and the rest of what the provider says of them. That is `read` from its cache, `written` to it, `new` beside both, `out`, the `window` of
/// the model, for how many seconds the cache `keeps` it, what it costs at list price in `usd`, and whether a subscription covers it, as `plan`.
///
/// It writes a JSON object to a line too: `{"text": part}` for each part of the program, and `{"done": {"used": n}}` at the end.
/// A line with `again` takes back the text before it: the reply broke off, and the provider asks once more.
pub fn replied(out: &str) -> result::Result<Value, String> {
  socket::replied(out)
}
