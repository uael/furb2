//! keeps: what the owner keeps beside his talk, such as the draft of a message, so that it goes with him from one client to the next.
//! One file holds it, and no log, no agent and no model reads it.
use super::{Host, holder, stands::lays};
use crate::{Result, client::{Client, One, refused}, disk};
use serde::{Deserialize, Serialize};
use serde_json::{json, value::RawValue};
use std::{collections::BTreeMap, fs, io, path::PathBuf};

/// One thing, as the file holds it and as a client reads it.
#[derive(Deserialize, Serialize)]
struct Keep {
  /// None once it is over. Then its number stays, so that each one after it is larger, also after a restart.
  value: Option<Box<RawValue>>,
  is: u64,
  /// The key of the line by which it will be sent.
  until: Option<String>,
}

pub(super) struct Keeps {
  path: PathBuf,
  all: BTreeMap<String, Keep>,
}

impl Keeps {
  /// Each client has its draft on its own disk too, so a file that a loss of power left torn counts as none.
  pub(super) fn new(path: PathBuf) -> Self {
    let all = fs::read(&path).ok().and_then(|said| serde_json::from_slice(&said).ok()).unwrap_or_default();
    Self { path, all }
  }

  fn last(&self) -> u64 { self.all.values().map(|keep| keep.is).max().unwrap_or(0) }

  fn set(&mut self, name: &str, value: Option<&RawValue>, until: Option<&str>) {
    let keep = Keep { value: value.map(ToOwned::to_owned), is: self.last() + 1, until: until.map(str::to_owned) };
    self.all.insert(name.to_owned(), keep);
  }

  /// A kill of this process loses nothing after it. The disk itself is not waited for, since he types on meanwhile.
  fn write(&self) -> io::Result<()> { lays(&self.path, &serde_json::to_vec(&self.all)?) }

  /// End what waits for a line, once a log holds that one.
  pub(super) fn over(&mut self, holds: impl Fn(&str) -> Result<bool>) -> Result<()> {
    let mut over = Vec::new();
    for (name, keep) in &self.all {
      if let Some(until) = &keep.until && holds(until)? { over.push(name.clone()); }
    }
    for name in &over { self.set(name, None, None); }
    // The next start finds the line in its log again.
    if !over.is_empty() && let Err(why) = self.write() { disk::note(&format!("{}: {why}", self.path.display())); }
    Ok(())
  }

  /// Tell the owner what changed since this client heard of it, and at first all that stands.
  pub(super) fn tell(&self, client: &mut Client, owner: &str) {
    let last = self.last();
    if client.caller.from.is_none() || client.caller.who != owner || client.keeps == Some(last) { return; }
    let told = client.keeps.replace(last);
    let news = self.all.iter().filter(|(_, keep)| told.map_or(keep.value.is_some(), |told| keep.is > told));
    let news: BTreeMap<_, _> = news.map(|(name, keep)| (name, keep.value.is_some().then_some(keep))).collect();
    client.put(&One("keeps", news));
  }
}

impl Host {
  /// Keep a value of the owner in the place of the one with the number that he knows, or drop that one.
  pub(super) fn keep(&mut self, (client, key): (u64, &str), (name, value): (&str, Option<&RawValue>), knows: (u64, Option<&str>)) -> Result<()> {
    let (was, until) = knows;
    let Some(one) = self.clients.get_mut(&client) else { return Ok(()) };
    let owner = self.people.owner();
    let stood = self.keeps.all.get(name);
    let (is, text, waits) = stood.map_or((0, None, None), |keep| {
      let text = keep.value.as_deref().map(RawValue::get);
      (if text.is_some() { keep.is } else { 0 }, text, keep.until.as_deref())
    });
    let same = text == value.map(RawValue::get) && (text.is_none() || waits == until);
    let says = [owner, " ", until.unwrap_or_default()].concat();
    let why = if same {
      None
    } else if was != is {
      // He hears first what stands there, also when he heard it before.
      one.keeps = one.keeps.map(|told| told.min(stood.map_or(0, |keep| keep.is - 1)));
      Some(format!("{name} changed since: its number is {is} now, and not {was}"))
    } else if value.is_some() && waits != until && until.is_some() && holder(&self.agents, &says, |_| true)?.is_some() {
      Some(format!("a log holds the line of {says} already, so {name} is over"))
    } else {
      None
    };
    self.keeps.tell(one, owner);
    if !same && why.is_none() {
      self.keeps.set(name, value, until);
      one.keeps = one.keeps.map(|_| self.keeps.last());
    }
    let is = if value.is_none() { 0 } else if same { is } else { self.keeps.last() };
    let why = why.or_else(|| self.keeps.write().err().map(|why| format!("{}: {why}", self.keeps.path.display())));
    self.put(client, &why.map_or_else(|| json!({"kept": key, "is": is}).to_string(), |why| refused(key, &why)))
  }
}
