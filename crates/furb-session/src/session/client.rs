//! client: what a session keeps of one connection. What is told once is told again only when it changed.
use crate::people::People;
use compio::net::UnixStream;
use furb_protocol::{Caller, KEPT, May, Stage, person};
use serde::{Serialize, Serializer};
use serde_json::json;
use std::{collections::BTreeMap, io::Write as _, mem, rc::Rc};

/// With more than so many bytes that a client has not read, or so many looks that run, none of its lines is taken.
const UNREAD: usize = 1 << 20;
const LOOKS: usize = 8;

pub(crate) struct Client {
  pub(crate) stream: Rc<UnixStream>,
  pub(crate) sending: bool,
  pub(crate) said: Vec<u8>,
  pub(crate) caller: Caller,
  pub(crate) halted: Vec<(String, String)>,
  /// How much it was told of what no row holds: each `News` with a higher number is new to it.
  pub(crate) heard: u64,
  pub(crate) config: u64,
  /// How far it read along with each call that runs.
  pub(crate) flows: BTreeMap<(String, String), u64>,
  /// How far it was told who takes part.
  people: u64,
  /// When its last line came.
  pub(crate) spoke: f64,
  /// How many looks of it run.
  pub(crate) looks: usize,
  /// Lines that wait until it has read what it was told, as the reader of the socket gave them.
  pub(crate) held: Option<(usize, Vec<u8>)>,
}

/// What a session last said of something, with a number that grows at each change of anything.
pub(crate) struct News<T> {
  pub(crate) n: u64,
  pub(crate) now: T,
}

/// A table of one name.
pub(crate) struct One<'a, T>(pub(crate) &'a str, pub(crate) T);

impl<T: Serialize> Serialize for One<'_, T> {
  fn serialize<S: Serializer>(&self, to: S) -> Result<S::Ok, S::Error> {
    to.collect_map([(self.0, &self.1)])
  }
}

/// The JSON of an event, in one text of its own, since the log and the agent take it later.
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
  pub(crate) fn new(stream: Rc<UnixStream>, owner: &str) -> Self {
    Self { stream, sending: false, said: Vec::new(), caller: Caller::new(owner), halted: Vec::new(), heard: 0, config: 0, flows: BTreeMap::new(), people: 0, spoke: f64::INFINITY, looks: 0, held: None }
  }

  /// Whether it was told so much that it must read before it is heard again.
  pub(crate) fn full(&self) -> bool {
    self.said.len() > UNREAD || self.looks >= LOOKS
  }

  pub(crate) fn put(&mut self, value: &impl Serialize) {
    line(&mut self.said, value);
  }

  /// What was sent leaves its room to what is said next.
  pub(crate) fn sent(&mut self, mut bytes: Vec<u8>) {
    self.sending = false;
    if self.said.is_empty() {
      bytes.clear();
      bytes.shrink_to(KEPT);
      self.said = bytes;
    }
  }

  /// Say that the log holds what it sent.
  pub(crate) fn keep(&mut self, key: &str, n: i64, row: i64) {
    // Memory takes each write, and a text is always JSON.
    self.said.extend_from_slice(br#"{"kept":"#);
    let _key = serde_json::to_writer(&mut self.said, key);
    let _rest = writeln!(self.said, r#","n":{n},"row":{row}}}"#);
  }

  pub(crate) fn refuse(&mut self, key: &str, why: &str) {
    self.put(&json!({"refused": key, "why": why}));
  }

  /// Tell who takes part, when that changed since it was told last.
  pub(crate) fn news(&mut self, people: &People) {
    if self.caller.from.is_some() && mem::replace(&mut self.people, people.changed) != people.changed {
      self.put(&people.told(&self.caller.who));
    }
  }

  /// Tell it nothing new, and end the connection.
  pub(crate) fn end(&mut self) {
    (self.caller.from, self.caller.stage) = (None, Stage::Ends);
  }

  /// Take the name that a login gives, or end the connection.
  pub(crate) fn login(&mut self, name: &str, people: &People) {
    match person(name) {
      Ok(who) if who != people.owner() && people.may(&who) > May::Nothing => {
        self.put(&people.told(&who));
        self.caller.who = who;
      }
      got => {
        self.refuse("", &got.err().unwrap_or_else(|| format!("nobody invited {name} to this session")));
        self.end();
      }
    }
  }
}
