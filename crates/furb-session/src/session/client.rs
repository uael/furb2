//! client: what a session keeps of one connection. What is told once is told again only when it changed.
use crate::people::People;
use compio::net::UnixStream;
use furb_protocol::{Caller, May, Stage, person};
use serde_json::{Value, json};
use std::{collections::BTreeMap, mem, rc::Rc};

pub(crate) struct Client {
  pub(crate) stream: Rc<UnixStream>,
  pub(crate) sending: bool,
  pub(crate) said: Vec<u8>,
  pub(crate) caller: Caller,
  pub(crate) halted: Vec<(String, String)>,
  /// What it was last told of each agent.
  pub(crate) agents: BTreeMap<String, Value>,
  /// What it was last told that each agent waits for.
  pub(crate) waiting: BTreeMap<String, String>,
  /// What it was last told that each agent can be told as a command, and at which change of the settings.
  pub(crate) commands: BTreeMap<String, Value>,
  pub(crate) config: u64,
  /// How far it read along with each call that runs.
  pub(crate) flows: BTreeMap<(String, String), u64>,
  /// How far it was told who takes part.
  people: u64,
  /// When its last line came.
  pub(crate) heard: f64,
}

impl Client {
  pub(crate) fn new(stream: Rc<UnixStream>, owner: &str) -> Self {
    Self { stream, sending: false, said: Vec::new(), caller: Caller::new(owner), halted: Vec::new(), agents: BTreeMap::new(), waiting: BTreeMap::new(), commands: BTreeMap::new(), config: 0, flows: BTreeMap::new(), people: 0, heard: f64::INFINITY }
  }

  pub(crate) fn put(&mut self, value: &Value) {
    self.said.extend_from_slice(value.to_string().as_bytes());
    self.said.push(b'\n');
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
