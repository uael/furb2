//! people: how the rights of a person change in a session that runs, and what ends with them.
use super::{Name, Session, now};
use crate::{Fault, Result, call::{self, Call}, people::needs};
use furb_log::{Event, kind, who};
use furb_machine::files::Outcome;
use furb_protocol::{May, Stage};
use serde_json::{Value, json};
use std::{collections::BTreeSet, fs, path::Path, time::{Duration, UNIX_EPOCH}};

/// How often a daemon says that it lives while somebody is here, in seconds.
const BEAT: f64 = 5.0;
/// After so many seconds with no word of a window, its machine is gone.
const SILENT: f64 = 35.0;

/// When the last daemon of this session last said that it lives, or 0.
pub(super) fn lived(folder: &Path) -> f64 {
  let beat = fs::metadata(folder.join("lock")).and_then(|lock| lock.modified()).ok();
  beat.and_then(|at| at.duration_since(UNIX_EPOCH).ok()).map_or(0.0, |since| since.as_secs_f64())
}

impl Session {
  /// Keep a row of the people. It counts from here on, for each line of each client.
  fn note(&mut self, key: Option<&str>, said: &str) -> Result<(i64, i64)> {
    let at = self.log.note(now(), key, said)?;
    self.people.heard(said)?;
    Ok(at)
  }

  /// Keep who came and who is gone since the last look, and tell each client. While somebody is here, the time of the lock says that this
  /// daemon lives, so a start after a kill knows since when he is gone.
  pub(super) fn presence(&mut self) -> Result<()> {
    let now = now();
    for one in self.clients.values_mut().filter(|one| one.caller.stage == Stage::Window && now > one.heard + SILENT) {
      one.end();
    }
    let here: BTreeSet<String> = self.clients.values().filter(|one| one.caller.stage == Stage::Window).map(|one| one.caller.who.clone()).collect();
    if !here.is_empty() && now > self.beat + BEAT {
      let path = self.folder.join("lock");
      fs::OpenOptions::new().append(true).open(&path).and_then(|lock| lock.set_modified(UNIX_EPOCH + Duration::from_secs_f64(now))).map_err(Fault::at(&path))?;
      self.beat = now;
    }
    for row in self.people.look(&here, now) {
      self.note(None, &row.to_string())?;
    }
    for one in self.clients.values_mut() {
      one.news(&self.people);
    }
    Ok(())
  }

  /// Who gave the command that made a call, when a command did.
  pub(super) fn author(&self, call: &Name) -> Result<Option<String>> {
    let row = self.open.get(call).and_then(|said| call::by(said)?.strip_prefix("command")?.parse().ok());
    Ok(row.map(|row| self.log.author(&call.0, row)).transpose()?.flatten())
  }

  /// A command that the session does itself, so it acts also while an agent computes or cannot go on: `/allow bob read`.
  pub(super) fn ordered(&mut self, event: &Event) -> Result<bool> {
    let Ok((kind, by, line)) = serde_json::from_str::<(String, String, String)>(&event.said) else { return Ok(false) };
    let words: Vec<&str> = line.split_whitespace().collect();
    let ("command", ["/allow", name, may]) = (kind.as_str(), words.as_slice()) else { return Ok(false) };
    let got = self.allow(&by, (name, may), event.key.as_deref())?;
    if let Some((client, key)) = &event.client && let Some(one) = self.clients.get_mut(client) {
      match got {
        Ok(text) => one.put(&json!({"kept": key, "text": text})),
        Err(why) => one.refuse(key, &why),
      }
    }
    Ok(true)
  }

  /// Change what somebody may do, at once, and say what he may do now. A key that the log holds already changes nothing.
  fn allow(&mut self, by: &str, (name, may): (&str, &str), key: Option<&str>) -> Result<Outcome<String>> {
    let (name, may) = match self.people.gives(by, name, may) {
      Ok(right) => right,
      Err(why) => return Ok(Err(why)),
    };
    if !key.map_or(Ok(false), |key| self.log.knows("", key))? {
      self.note(key, &json!(["right", name, may.word(), by]).to_string())?;
      self.lost(&name)?;
    }
    Ok(Ok(format!("{name} may {} now", self.people.may(&name).word())))
  }

  /// End what somebody has no right to any more: his windows, what his commands and his asks still do, and each question that waits for him.
  fn lost(&mut self, who: &str) -> Result<()> {
    let may = self.people.may(who);
    if may == May::Nothing {
      for one in self.clients.values_mut().filter(|one| one.caller.who == who) {
        one.refuse("", "your invitation to this session ended");
        one.end();
      }
    }
    if may < May::Speak {
      let sent: Vec<Name> = self.open.iter().filter(|(_, said)| matches!(Call::of(said), Ok(Call::Ask(one)) if one.to == who)).map(|(call, _)| call.clone()).collect();
      for call in sent {
        self.end(&call, Err(format!("{who} may not answer any more: ask somebody else")), None);
      }
    }
    let mut stops: Vec<Name> = self.log.unfinished(who)?.into_iter().filter(|(_, _, said)| may < needs(kind(said), said)).map(|(agent, name, _)| (agent, name)).collect();
    if may < May::Command {
      for call in self.open.keys() {
        if self.author(call)?.as_deref() == Some(who) {
          stops.push(call.clone());
        }
      }
    }
    for (agent, name) in stops {
      if self.agents.contains_key(&agent) {
        self.receive(&agent, Event { agent: agent.clone(), said: json!(["stop", name]).to_string(), ..Event::default() });
      }
    }
    Ok(())
  }

  /// What a call of an agent asks about the people.
  pub(super) fn peopled(&mut self, call: &Name, asked: &Call) -> Result<()> {
    let got = if let Call::Allow(one) = asked {
      let by = self.author(call)?.unwrap_or_else(|| call.0.clone());
      self.allow(&by, (&one.who, &one.may), None)?
    } else {
      Ok(self.people.list(now()))
    };
    self.end(call, got.map(Value::String), None);
    Ok(())
  }

  /// Why an event of a person counts no more, when he lost its right after he said it and before an agent heard it.
  pub(super) fn denied(&self, event: &Event) -> Option<String> {
    let who = event.key.as_deref().and_then(who)?;
    let may = needs(kind(&event.said), &event.said);
    (self.people.may(who) < may).then(|| format!("{who} may not {} here any more", may.word()))
  }
}
