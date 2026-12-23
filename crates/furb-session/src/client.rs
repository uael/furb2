//! client: what a session keeps of one who speaks to it. What is told once is told again only when it changed.
use compio::net::UnixStream;
use furb_protocol::Caller;
use serde_json::{Value, json};
use std::{collections::BTreeMap, rc::Rc};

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
  pub(crate) fn new(to: To, caller: Caller) -> Self {
    Self { to, sending: false, said: Vec::new(), caller, halted: Vec::new(), agents: BTreeMap::new(), waiting: BTreeMap::new(), commands: BTreeMap::new(), config: 0, flows: BTreeMap::new() }
  }

  pub(crate) fn put(&mut self, value: &Value) {
    self.said.extend_from_slice(value.to_string().as_bytes());
    self.said.push(b'\n');
  }
}

pub(crate) fn refused(key: &str, why: &str) -> Value {
  json!({"refused": key, "why": why})
}
