//! stands: what a session says of itself in one file, for whoever lists the sessions.
use super::{Host, age, rare};
use crate::{Result, call, disk, session::{Session, placed, short}, work::apart};
use furb_log::kind;
use furb_protocol::{Stands, State, Talk};
use serde_json::Value;
use std::{fs, io, path::Path};

/// Puts a file in its place in one step, for what may be lost with the power: it waits for no disk.
#[expect(clippy::disallowed_methods, reason = "it writes beside the file and then renames, so a kill leaves a whole one")]
pub(super) fn lays(path: &Path, text: &[u8]) -> io::Result<()> {
  let new = path.with_extension("new");
  fs::write(&new, text)?;
  fs::rename(new, path)
}

fn put(path: &Path, mut stands: Stands) -> io::Result<()> {
  for agent in fs::read_dir(path.with_file_name(""))?.collect::<io::Result<Vec<_>>>()? {
    // A link is a name that an agent had before. An agent can go meanwhile, and what is gone takes no room.
    if agent.file_type()?.is_dir() {
      stands.size += ["log", "log-wal"].iter().map(|log| fs::metadata(agent.path().join(log)).map_or(0, |file| file.len())).sum::<u64>();
    }
  }
  lays(path, &serde_json::to_vec(&stands)?)
}

/// Look for what a person said to an agent first. To read each question of it again and again kept the disk at work, so only what is new counts,
/// and there a person alone. A copy holds the words to its source before its own birth, and nobody said those to it.
fn firsts(session: &mut Session) -> Result<()> {
  let Some(born) = session.born else { return Ok(()) };
  let (seen, first, by) = &mut session.first;
  let open = *seen != session.row && (first.is_empty() || by.as_ref().is_some_and(|by| !by.starts_with('@')));
  if open && let Some((said, who)) = session.log.first((*seen).max(born))? && (first.is_empty() || who.as_deref().is_none_or(|who| who.starts_with('@'))) {
    (*first, *by) = (short(&said), who);
  }
  *seen = session.row;
  Ok(())
}

impl Host {
  /// What moves with each change of how it stands: a row of a log, a halt, an end, or the end of a call that was stopped.
  pub(super) fn rows(&self) -> (i64, usize) {
    (self.agents.values().map(|session| session.row * 4 + 2 * i64::from(session.ended()) + i64::from(session.halted.is_some())).sum(), self.agents.values().map(|session| session.open.len()).sum())
  }

  /// Write how this session stands once that is another way than its file says, at a look: at each row it took half of the work of a message. One
  /// write is under way at a time, and what changed meanwhile follows it.
  pub(super) fn stands(&mut self) -> Result<()> {
    let rows = self.rows();
    let (Some(was), old) = &mut self.stood else { return Ok(()) };
    if *was == rows || self.full.is_some() {
      return Ok(());
    }
    let mut all: Vec<_> = self.agents.values_mut().filter(|session| !session.ended()).collect();
    all.sort_by_key(|session| age(session));
    let mut now = Stands { texts: self.build.lent(), ..Stands::default() };
    for session in all {
      now.at = now.at.max(session.at.floor());
      firsts(session)?;
      let (_, first, by) = session.first.clone();
      if now.agents.is_empty() {
        (now.first, now.by) = (first.clone(), by.clone());
      }
      let first = if by.is_none_or(|by| by.starts_with('@')) { first } else { String::new() };
      let mut state = session.halted.as_ref().map_or(State::Rests, |why| State::Halted(format!("{} cannot go on: {why}", session.name)));
      let (mut does, mut asks, mut jobs) = (None, Vec::new(), Vec::new());
      // A call with no author is housekeeping of a kit. A reply has one, and holds too much to be read here.
      let own: Vec<_> = session.open.iter().filter(|(_, said)| kind(said) == "reply" || call::by(said).is_some()).collect();
      if let Some((_, said)) = own.iter().max_by_key(|(call, _)| placed(call)) {
        let words: Vec<Value> = if kind(said) == "reply" { Vec::new() } else { serde_json::from_str(said)? };
        let line = words.get(2).and_then(Value::as_str).and_then(|word| word.lines().next()).unwrap_or_default();
        does = Some((kind(said).to_owned(), line.chars().take(Stands::LONGEST).collect::<String>()));
      }
      for (call, said) in own {
        if kind(said) != "ask" {
          jobs.push(session.job(call));
          state = state.min(State::Works);
          continue;
        }
        let said: Value = serde_json::from_str(said)?;
        let word = |at: &str| said.pointer(at).and_then(Value::as_str).unwrap_or_default();
        let line = word("/4").lines().next().unwrap_or_default().to_owned();
        // An ask to people that says how its agent stands is no question.
        match word("/5/0/state") {
          "stuck" => state = state.min(State::Halted(line)),
          "paused" => state = state.min(State::Paused(line)),
          "" if word("/2").starts_with('@') => {
            asks.push((call.clone(), line));
            state = state.min(State::Asks);
          }
          _ => {}
        }
      }
      now.agents.push(Talk { name: session.name.to_string(), born: session.id.to_string(), first, at: session.at.floor(), said: session.said.or_else(|| old.agents.iter().find(|one| *one.born == *session.id)?.said), state, does, asks, works: jobs });
    }
    if now == *old {
      *was = rows;
    } else {
      let (path, new) = (self.folder.join(Stands::FILE), now.clone());
      self.jobs.push(rare(apart(move || put(&path, new).map_err(|why| format!("{}: {why}", path.display()))), move |host, got| {
        host.stood.0 = Some(rows);
        got.unwrap_or_else(|why| disk::note(&why));
        Ok(())
      }));
      self.stood = (None, now);
    }
    Ok(())
  }
}
