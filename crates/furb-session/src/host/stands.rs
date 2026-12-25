//! stands: what a session says of itself in one file, for whoever lists the sessions.
use super::{Host, rare};
use crate::{Result, call, disk, work::apart};
use furb_log::kind;
use furb_protocol::{MAIN, Stands};
use serde_json::Value;
use std::{fs, io, path::Path};

/// Puts the file in its place in one step.
#[expect(clippy::disallowed_methods, reason = "it waits for no disk: after a loss of power the next start writes it anew")]
fn put(path: &Path, mut stands: Stands) -> io::Result<()> {
  for agent in fs::read_dir(path.with_file_name(""))?.collect::<io::Result<Vec<_>>>()? {
    // A link is a name that an agent had before. An agent can go meanwhile, and what is gone takes no room.
    if agent.file_type()?.is_dir() {
      stands.size += ["log", "log-wal"].iter().map(|log| fs::metadata(agent.path().join(log)).map_or(0, |file| file.len())).sum::<u64>();
    }
  }
  let new = path.with_extension("new");
  fs::write(&new, serde_json::to_vec(&stands)?)?;
  fs::rename(new, path)
}

impl Host {
  /// Write how this session stands once that is another way than its file says. One write is under way at a time, and what changed meanwhile follows it.
  pub(super) fn stands(&mut self) -> Result<()> {
    // Each change brings a row to a log, but for a halt and the end of a call that was stopped.
    let rows = (self.agents.values().map(|session| session.row * 2 + i64::from(session.halted.is_some())).sum(), self.agents.values().map(|session| session.open.len()).sum());
    let (Some(was), old) = &mut self.stood else { return Ok(()) };
    if *was == rows || self.full.is_some() {
      return Ok(());
    }
    let mut all: Vec<_> = self.agents.values().collect();
    // A pause of the main agent pauses all that it began, so its word comes first.
    all.sort_by_key(|session| *session.id != *MAIN);
    let (first, by) = all.first().map_or(Ok(None), |main| main.log.first())?.unwrap_or_default();
    let mut now = Stands { first: first.split_whitespace().collect::<Vec<_>>().join(" ").chars().take(Stands::LONGEST).collect(), by, texts: self.build.lent(), ..Stands::default() };
    for session in all {
      now.at = now.at.max(session.at.floor());
      if let Some(why) = &session.halted {
        now.halted.get_or_insert_with(|| format!("{}: {why}", session.name));
      }
      // A call with no author is housekeeping of a kit. A reply has one, and holds too much to be read here.
      let own: Vec<_> = session.open.iter().filter(|(_, said)| kind(said) == "reply" || call::by(said).is_some()).collect();
      if now.does.is_none() && let Some((_, said)) = own.iter().max_by_key(|(call, _)| call.trim_start_matches(|sign: char| !sign.is_ascii_digit()).parse().unwrap_or(0_i64)) {
        let words: Vec<Value> = if kind(said) == "reply" { Vec::new() } else { serde_json::from_str(said)? };
        let line = words.get(2).and_then(Value::as_str).and_then(|word| word.lines().next()).unwrap_or_default();
        now.does = Some((session.name.to_string(), kind(said).to_owned(), line.chars().take(Stands::LONGEST).collect()));
      }
      for (call, said) in own {
        if kind(said) != "ask" {
          now.works.push(session.job(call));
          continue;
        }
        let said: Value = serde_json::from_str(said)?;
        let word = |at: &str| said.pointer(at).and_then(Value::as_str).unwrap_or_default();
        let line = word("/4").lines().next().unwrap_or_default().to_owned();
        // An ask to people that says how its agent stands is no question.
        match word("/5/0/state") {
          "stuck" => _ = now.halted.get_or_insert(line),
          "paused" => _ = now.paused.get_or_insert(line),
          "" if word("/2").starts_with('@') => now.asks.push((session.name.to_string(), call.clone(), line)),
          _ => {}
        }
      }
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
