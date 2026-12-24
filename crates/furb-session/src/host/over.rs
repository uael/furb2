//! over: how a newer build of furb gets an open session. That build opens a copy of each log first, in a process of its own, and takes there
//! each step that waits. Then this process becomes the new one, so what runs outside goes on and no window waits for longer than a start.
use super::{Host, Job, now, run};
use crate::{Fault, Result, build::{self, Build}, session::Session, work::{Done, Made, Task, Work}};
use compio::time::timeout;
use furb_log::{Log, Memory};
use furb_machine::{files::Outcome, job::{self, Spec}};
use furb_protocol::MAIN;
use serde_json::Value;
use std::{collections::VecDeque, fs, io::{self, Write as _}, path::{Path, PathBuf}, time::Duration};

/// An agent of the copy that takes more seconds than this for one step stands still. The whole trial has this time for each agent, so neither a large
/// session nor a busy machine ends one that goes on.
const MOST: f64 = 300.0;
/// So many steps at most are taken on the copy for each agent that opens there, since a program can have a next one for ever.
const STEPS: usize = 200;
/// The folder in which a newer build opens a copy. The name of an agent holds no dot, so none has this one.
const TAKE: &str = ".take";

/// Give a folder a copy of a session: each log, and what stands beside them. It reads that session alone.
pub(crate) fn copy(from: &Path, folder: &Path) -> Result<()> {
  for one in fs::read_dir(from).map_err(Fault::at(from))? {
    let one = one.map_err(Fault::at(from))?;
    let (path, to) = (one.path(), folder.join(one.file_name()));
    if path.is_symlink() {
      continue;
    }
    if path.join("log").is_file() {
      fs::create_dir_all(&to).map_err(Fault::at(&to))?;
      // The memory first: one that is newer than the log beside it counts for nothing, and then the agent plays all of its past here.
      let copied = Memory::copy(&path.join("log"), &to.join("log")).and_then(|()| Log::duplicate(&path.join("log"), &to.join("log")));
      // The session goes on meanwhile, so it can delete an agent that is copied now: then neither of the two has it.
      if path.join("log").exists() {
        copied?;
      } else {
        fs::remove_dir_all(&to).map_err(Fault::at(&to))?;
      }
    } else if path.extension().is_some_and(|end| end == "json") {
      fs::copy(&path, &to).map_err(Fault::at(&to))?;
    }
  }
  Ok(())
}

/// Open each agent of a session that is a copy, and take its new texts and the steps that wait. Nothing that leaves the session is done. It
/// gives each agent that cannot go on, with why.
pub(crate) async fn take(mut host: Host) -> Result<Vec<(String, String)>> {
  let mut names: Vec<String> = host.agents.values().filter(|session| !session.ended()).map(|session| session.id.to_string()).collect();
  let all = names.len();
  // The first one that came goes first, so an agent that always has a next step holds up the opening of no other.
  let (mut jobs, mut steps) = (VecDeque::new(), STEPS);
  loop {
    jobs.extend(host.due()?.filter(Job::inside));
    if steps > 0 && let Some(job) = jobs.pop_front() {
      steps -= 1;
      let still = |_elapsed| Fault(format!("an agent stood still there for {MOST} seconds, when {} of {all} were open", all - names.len()));
      host.came(timeout(Duration::from_secs_f64(MOST), run(job)).await.map_err(still)?)?;
      // The daemon has each sandbox open meanwhile, so the copy keeps only those that have a step to take.
      host.agents.values_mut().filter(|session| session.idle(now())).for_each(Session::sleep);
    } else if let Some(name) = names.pop() {
      // A trial that is cut says by this how far it came.
      writeln!(io::stderr(), "note: {} of {all} agents were open", all - names.len() - 1).map_err(Fault::at("stderr"))?;
      steps = STEPS;
      host.agents.get_mut(&name).map_or(Ok(()), Session::rouse)?;
    } else {
      break;
    }
  }
  match host.running.unkerneled() {
    Some(why) => Err(Fault(format!("its kernel does not run here, and this build needs it: {why}"))),
    None => Ok(host.agents.values().filter_map(|session| session.halted.clone().map(|why| (session.id.to_string(), why))).collect()),
  }
}

impl Host {
  /// The session as this build serves it.
  pub(crate) fn on(mut self, build: Build) -> Self {
    self.build = Some(build);
    // A person who starts it again after a repair waits for the newer build, and with nobody there the next look is a minute away.
    self.looked = 0.0;
    self
  }

  /// Take the texts of this build when they stand elsewhere now, and let a newer build open a copy of this session, when one stands there.
  pub(super) fn newer(&mut self) -> Result<()> {
    self.build.as_mut().map_or(Ok(()), Build::moves)?;
    let folder = self.folder.join(TAKE);
    let Some(program) = self.build.as_mut().and_then(|build| build.newer(&folder)) else { return Ok(()) };
    // A kill can have left the one before.
    if let Err(why) = build::supervisor().and_then(|supervisor| job::remove(&folder, &supervisor).map_err(|why| why.to_string())) {
      return self.decline(&why);
    }
    let each = u32::try_from(self.agents.len()).unwrap_or(u32::MAX);
    let spec = Spec { program, cwd: PathBuf::from("."), env: Vec::new(), timeout: Some(MOST * f64::from(each)), memory: None, apart: true };
    self.jobs.push(Job::Of("".into(), Task::Lay { call: TAKE.to_owned(), folder, made: Made { spec, files: Vec::new(), scratch: None }, work: Work::Trial }));
    Ok(())
  }

  /// What came of the copy in the newer build.
  pub(super) fn rehearsed(&mut self, done: Done) -> Result<()> {
    let got: Outcome<Value> = match done {
      Done::Laid { call, got: Ok(()), work } => {
        self.jobs.push(Job::Of("".into(), Task::Job { call, folder: self.folder.join(TAKE), work }));
        return Ok(());
      }
      Done::Laid { got: Err(why), .. } => Err(why),
      Done::Ended { got, .. } => got.map(|got| got.value),
      Done::Opened(_) | Done::Stepped { .. } | Done::Copied(_) | Done::Saved { .. } | Done::Spared(_) | Done::Planned { .. } | Done::Cleared => return Ok(()),
    };
    let halted = got.and_then(|got| serde_json::from_value::<Vec<(String, String)>>(got).map_err(|why| why.to_string()));
    match halted.map(|halted| halted.into_iter().find(|(agent, _)| self.agents.get(agent).is_some_and(|session| session.halted.is_none()))) {
      Err(why) => self.decline(&why),
      Ok(Some((agent, why))) => self.decline(&format!("the agent {agent} does not open there: {why}")),
      Ok(None) => {
        if let Some(build) = &mut self.build {
          build.passed();
        }
        Ok(())
      }
    }
  }

  fn decline(&mut self, why: &str) -> Result<()> {
    match self.build.as_mut().map(|build| build.refuse(why)).transpose()?.flatten() {
      Some((key, told)) => self.tell(MAIN, Some(key), ["@people", &told]),
      None => Ok(()),
    }
  }

  /// Whether no step begins now, since a newer build takes over, or since a kernel is tried that this build needs.
  pub(super) fn holds(&self) -> bool {
    self.full.is_some() || self.running.unfit() || self.build.as_ref().is_some_and(Build::comes)
  }

  /// Once no step runs, this process becomes the newer build that takes over. The new one plays the last events again from the log.
  pub(super) fn yields(&mut self) -> Result<()> {
    if let Some((key, told)) = self.build.as_mut().and_then(Build::back) {
      self.tell(MAIN, Some(key), ["@people", told])?;
    }
    let Some(build) = &mut self.build else { return Ok(()) };
    // In a session at work hardly a moment comes at which all agents rest.
    if !self.agents.values().any(Session::opens) {
      build.opened(self.agents.get(MAIN).is_some_and(|main| main.halted.is_none()))?;
    }
    if !build.comes() || !self.agents.values().all(Session::rests) {
      return Ok(());
    }
    match build.over()? {
      Some(why) => self.decline(&why.to_string()),
      None => Ok(()),
    }
  }
}
