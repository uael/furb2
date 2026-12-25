//! asks: which replies wait until others end, by the setting `at_once`. The folder of one that waits stands, and its job does not run yet.
use super::{Host, Job};
use crate::disk::note;
use furb_config::names;
use serde_json::json;
use std::{fs, io::Write as _, mem, rc::Rc};

/// A reply that waits for its place.
pub(super) struct Asks {
  pub(super) agent: Rc<str>,
  pub(super) call: String,
  pub(super) job: Job,
  /// What people read of why it waits.
  pub(super) told: String,
}

impl Host {
  /// Let each reply ask that has a place, the one that waited longest first. One that waits at a limit takes none, and one to the words of a person
  /// needs none. A job that was stopped only comes to its end, and one that ran before a restart never comes here.
  pub(super) fn places(&mut self) {
    if self.asks.is_empty() {
      return;
    }
    let (bounds, waiting) = (self.home.config.at_once(), mem::take(&mut self.asks));
    let waits = |agent: &str, call: &str| waiting.iter().any(|one| *one.agent == *agent && one.call == call);
    let open = self.agents.iter().flat_map(|(agent, session)| session.replying().filter(move |(call, _)| !waits(agent, call) && !session.pauses(call)));
    let (mut asked, mut first) = (open.map(|(_, model)| model).collect::<Vec<_>>(), Vec::new());
    for mut one in waiting {
      let Some(session) = self.agents.get(&*one.agent) else { continue };
      let Some((_, model)) = session.replying().find(|(call, _)| *call == one.call) else { continue };
      let (job, many) = (session.job(&one.call), |pattern: &str, of: &[String]| of.iter().filter(|other| names(pattern, other)).count());
      let free = session.waits.now.contains("\"room\":") || job.join("stop").exists();
      let full = bounds.iter().find(|(pattern, most)| !free && names(pattern, &model) && many(pattern, &asked) >= *most);
      let told = full.map_or_else(String::new, |(pattern, most)| format!("{most} at once is the most for {}, and {} came first. /config at_once changes it", if pattern == "*" { "all models" } else { pattern }, many(pattern, &first)));
      if one.told != told && let Err(why) = fs::OpenOptions::new().append(true).create(true).open(job.join("out")).and_then(|mut out| writeln!(out, "{}", json!({"waits": told}))) {
        note(&format!("{} does not say that it waits: {why}", job.display()));
      }
      one.told = told;
      if full.is_none() {
        self.agents.get_mut(&*one.agent).into_iter().for_each(|session| session.goes(&one.call));
        self.jobs.push(one.job);
        asked.push(model);
      } else {
        self.asks.push(one);
        first.push(model);
      }
    }
  }
}
