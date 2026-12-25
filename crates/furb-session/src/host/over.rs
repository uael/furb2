//! over: how an open session goes to another furb, forth to a newer one and back from it.
use super::{Host, eldest};
use crate::{Result, session::Session};
use furb_log::Event;
use furb_machine::files::digest;
use serde_json::json;
use std::path::{Path, PathBuf};

impl Host {
  /// Whether no step begins now, since a newer furb takes over. While a memory goes to the disk all goes on, and no other one is saved: an `exec` waits
  /// until each thread has left the system, and the end of one such file held a whole session for 5 to 20 s.
  pub(super) fn holds(&self) -> bool {
    self.full.is_some() || self.build.comes() && !self.agents.values().any(|one| one.saves)
  }

  /// Once no step runs, this process goes on as the furb that is ready. A new one plays the last events again from the log.
  pub(super) fn yields(&mut self) -> Result<()> {
    if let Some((key, told, fault)) = self.build.tells() {
      if let Some((path, why)) = fault {
        self.untaken(format!("untaken {key}"), &path, &why)?;
      }
      self.tell(Some(key), ["@people", &told])?;
    }
    // In a session at work hardly a moment comes at which all agents rest.
    if !self.agents.values().any(Session::opens) && eldest(&self.agents).is_some_and(|first| first.halted.is_none()) {
      self.build.opened()?;
    }
    if self.build.comes() && self.agents.values().all(|one| one.rests() && !one.saves) {
      // What the next furb asks of each log is known here in a moment, and there only after the disk, while everybody waits.
      self.agents.values().filter(|one| one.log.is_open() && one.late.is_none() && one.synced == one.row).for_each(Session::leaves);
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
    self.agents.get_mut(&*self.first()).map_or(Ok(()), |first| first.hear(Event { key: Some(key), said, ..Event::default() }, None))
  }
}
