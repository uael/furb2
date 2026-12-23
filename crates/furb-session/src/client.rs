//! client: what a session keeps of one who speaks to it. What is told once is told again only when it changed.
use crate::people::People;
use compio::net::UnixStream;
use furb_protocol::{Caller, KEPT, May, Stage, person};
use serde::{Serialize, Serializer};
use std::{collections::BTreeMap, mem, rc::Rc};

/// With more than so many bytes that a client has not read, or so many looks that run, none of its lines is taken.
const UNREAD: usize = 1 << 20;
const LOOKS: usize = 8;

/// Where the lines for a client go.
pub(crate) enum To {
  /// Through a connection.
  Stream(Rc<UnixStream>),
  /// To the call of an agent here, which says a line as any client does.
  Call(String, String),
}

pub(crate) struct Client {
  pub(crate) to: To,
  pub(crate) sending: bool,
  pub(crate) said: Vec<u8>,
  pub(crate) caller: Caller,
  pub(crate) halted: Vec<(String, String)>,
  /// How much it was told of each agent that no row holds: each `News` of that agent with a higher number is new to it.
  pub(crate) heard: BTreeMap<String, u64>,
  /// At which change of the settings it was last told of them.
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

/// What was last said of something, with a number that grows at each change of anything of that agent.
pub(crate) struct News<T> {
  pub(crate) n: u64,
  pub(crate) now: T,
}

impl<T: PartialEq> News<T> {
  pub(crate) const fn new(now: T) -> Self {
    Self { n: 1, now }
  }

  /// Keep what is said now, with a new number when it is new.
  pub(crate) fn note(&mut self, now: T, news: &mut u64) {
    if self.now != now {
      *news += 1;
      *self = Self { n: *news, now };
    }
  }
}

/// A table of one name.
pub(crate) struct One<'a, T>(pub(crate) &'a str, pub(crate) T);

impl<T: Serialize> Serialize for One<'_, T> {
  fn serialize<S: Serializer>(&self, to: S) -> Result<S::Ok, S::Error> {
    to.collect_map([(self.0, &self.1)])
  }
}

/// The JSON of something, in one text of its own. Nothing that is given here can fail, since each has texts as keys.
pub(crate) fn text(value: &impl Serialize) -> String {
  serde_json::to_string(value).unwrap_or_default()
}

/// The line that says why something changed nothing.
pub(crate) fn refused(key: &str, why: &str) -> String {
  text(&BTreeMap::from([("refused", key), ("why", why)]))
}

impl Client {
  pub(crate) fn new(to: To, caller: Caller) -> Self {
    Self { to, sending: false, said: Vec::new(), caller, halted: Vec::new(), heard: BTreeMap::new(), config: 0, flows: BTreeMap::new(), people: 0, spoke: f64::INFINITY, looks: 0, held: None }
  }

  /// Whether it was told so much that it must read before it is heard again.
  pub(crate) fn full(&self) -> bool {
    self.said.len() > UNREAD || self.looks >= LOOKS
  }

  /// Write a value as a line.
  pub(crate) fn put(&mut self, value: &impl Serialize) {
    // Memory takes each write, and each value has texts as keys.
    let _whole = serde_json::to_writer(&mut self.said, value);
    self.said.push(b'\n');
  }

  /// Tell who takes part, when that changed since it was last told.
  pub(crate) fn news(&mut self, people: &People) {
    if self.caller.from.is_some() && mem::replace(&mut self.people, people.changed) != people.changed {
      self.put(&people.told(&self.caller.who));
    }
  }

  /// Tell it why it is heard no more, and end the connection.
  pub(crate) fn end(&mut self, why: &str) {
    if !why.is_empty() {
      self.said.extend_from_slice(refused("", why).as_bytes());
      self.said.push(b'\n');
    }
    (self.caller.from, self.caller.stage) = (None, Stage::Ends);
  }

  /// Take the name that a login gives, or end the connection.
  pub(crate) fn login(&mut self, name: &str, people: &People) {
    match person(name) {
      Ok(who) if who != people.owner() && people.may(&who) > May::Nothing => {
        self.put(&people.told(&who));
        self.caller.who = who;
      }
      got => self.end(&got.err().unwrap_or_else(|| format!("nobody invited {name} to this session"))),
    }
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
}
