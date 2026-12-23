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
//! It says `{"who": "ada"}` first, and `{"entries": n}` to read each row of the log after n, then each new one as it comes.
//! `{"entries": n, "last": m}` starts at most m rows before the end, and `{"open": [entries]}` with the row of each open call comes first.
//! `{"before": n, "most": m}` is answered once, by `{"older": [entries]}`, the last m rows before n, or fewer
//! when they are long.
//!
//! Who reads entries also gets what no row holds:
//! - `{"waits": {agent: {ask: [names]}}}` says what each open ask of an agent waits for, at each change.
//! - `{"flow": [agent, name, text]}` is what a command wrote since the last one, or the lines of the provider of a reply, while it runs.
//! - `{"halted": [[agent, why]]}` names each agent that cannot go on.
//! - `{"agents": {name: {"model": m, "used": n, "window": w}}}` says what model each agent has, how many tokens its last reply read and how many
//!   that model can read, at each change.
//!
//! `{"look": k, "files": [patterns], "most": n}`, `{"look": k, "paths": word}` and `{"look": k, "models": true}` ask for what no log holds, and
//! `{"seen": k, "files": [[path, text]]}`, or `paths` or `models` in its place, answers once.
//!
//! # What a client says
//!
//! `{"key": k, "to": agent, "say": text, "about": place, "for": reader}`, `{"key": k, "to": agent, "ask": text, "answer_type": "str"}` and
//! `{"key": k, "to": agent, "stop": name}` are events. `{"key": k, "to": agent, "answer": name, "value": v}` answers a question to people.
//!
//! The key is made by the client, so a line that a person sends twice counts once, also after a restart. The same key with other words is
//! refused. `{"kept": k, "n": n, "row": r}` says that the log holds it as entry n, which is row r of its agent, and
//! `{"refused": k, "why": text}` that it changed nothing, such as an answer that is no value of the type. A field that nobody knows is
//! passed over, but a line that holds no event at all is refused with the names of its fields.
//!
//! A client that reads no answers is asked nothing more until it reads, so what waits for it has a bound.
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
use serde_json::{Value, value::RawValue};
use std::{borrow::Cow, fs, io, path::PathBuf, process::Child, result};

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
  /// The last entry that he has, once he reads entries.
  pub from: Option<i64>,
  /// How many rows before the end he wants at most, until that is done.
  pub last: Option<i64>,
}

/// What a line of a client asks of a session. It borrows from the line, so what is refused or known already takes no memory.
pub enum Asked<'a> {
  /// Nothing more than what the [`Caller`] holds now.
  Nothing,
  /// The last `most` rows before the row `before`.
  Older {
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
