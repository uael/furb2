//! over: how an open session goes to another furb, forth to a newer one and back from it.
use super::{Host, rare};
use crate::{Result, look, session::Session};
use furb_log::Event;
use furb_machine::files::digest;
use furb_protocol::MAIN;
use serde_json::json;
use std::path::{Path, PathBuf};

impl Host {
  /// Make another furb ready when one stands there.
  pub(super) fn newer(&mut self) {
    self.jobs.extend(self.build.newer().map(|program| rare(async move { look::warm(&program).await }, |host, got| host.build.ready(got))));
  }

  /// Whether no step begins now, since a newer furb takes over.
  pub(super) fn holds(&self) -> bool {
    self.full.is_some() || self.build.comes()
  }

  /// Once no step runs, this process goes on as the furb that is ready. A new one plays the last events again from the log.
  pub(super) fn yields(&mut self) -> Result<()> {
    if let Some((key, told, fault)) = self.build.tells() {
      if let Some((path, why)) = fault {
        self.untaken(format!("untaken {key}"), &path, &why)?;
      }
      self.tell(MAIN, Some(key), ["@people", &told])?;
    }
    // In a session at work hardly a moment comes at which all agents rest.
    if !self.agents.values().any(Session::opens) && self.agents.get(MAIN).is_some_and(|main| main.halted.is_none()) {
      self.build.opened()?;
    }
    if self.build.comes() && self.agents.values().all(Session::rests) {
      self.build.over()?;
      self.looked = 0.0;
    }
    Ok(())
  }

  /// This failed in furb itself, so the session goes back to the furb before. It returns when none stands there, and when the same failed in that
  /// one: then no furb is to blame.
  pub(super) fn goes_back(&mut self, (agent, said): (&str, &str), path: Option<PathBuf>, why: &str) -> Result<()> {
    let event = digest(format!("{agent} {said}").as_bytes());
    if self.build.excuses(&event)? { Ok(()) } else { self.build.back(why, path, Some(event)) }
  }

  /// An agent does not open from its log.
  pub(super) fn unopened(&mut self, agent: &str, why: &str) -> Result<()> {
    self.goes_back((agent, "open"), None, &format!("the agent {agent} does not open in it: {why}"))?;
    self.agents.get_mut(agent).map_or(Ok(()), |session| session.fails(why))
  }

  /// Say that a text does not run. It is an event and no message to people: they cannot repair it, and an agent can. The engine and the kits say who
  /// does, and tell people.
  pub(super) fn untaken(&mut self, key: String, path: &Path, why: &str) -> Result<()> {
    let said = json!(["untaken", path, why]).to_string();
    self.agents.get_mut(MAIN).map_or(Ok(()), |main| main.hear(Event { key: Some(key), said, ..Event::default() }, None))
  }
}
