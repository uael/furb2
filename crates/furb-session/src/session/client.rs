//! client: what a session keeps of one connection. What is told once is told again only when it changed.
use compio::net::UnixStream;
use furb_protocol::Caller;
use serde_json::{Value, json};
use std::{collections::BTreeMap, rc::Rc};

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
}

impl Client {
  pub(crate) fn new(stream: Rc<UnixStream>) -> Self {
    Self { stream, sending: false, said: Vec::new(), caller: Caller::new(), halted: Vec::new(), agents: BTreeMap::new(), waiting: BTreeMap::new(), commands: BTreeMap::new(), config: 0, flows: BTreeMap::new() }
  }

  pub(crate) fn put(&mut self, value: &Value) {
    self.said.extend_from_slice(value.to_string().as_bytes());
    self.said.push(b'\n');
  }

  pub(crate) fn refuse(&mut self, key: &str, why: &str) {
    self.put(&json!({"refused": key, "why": why}));
  }
}
