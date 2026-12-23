//! people: how the rights of a person change in a session that runs, and what ends with them.
use super::{Name, Session, now};
use crate::{Fault, Result, act::{self, Act}, people::needs};
use furb_log::{Event, kind, who};
use furb_machine::files::Answer;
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

  /// Who gave the command that made an act, when a command did.
  pub(super) fn author(&self, act: &Name) -> Result<Option<String>> {
    let row = self.open.get(act).and_then(|said| act::by(said)?.strip_prefix("command")?.parse().ok());
    Ok(row.map(|row| self.log.author(&act.0, row)).transpose()?.flatten())
  }

  /// A command that the session does itself, so it acts also while a mind computes or cannot go on: `/allow bob read`.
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
  fn allow(&mut self, by: &str, (name, may): (&str, &str), key: Option<&str>) -> Result<Answer<String>> {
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

  /// End what somebody has no right to any more: his windows, what his commands and his prompts still do, and each question that waits for him.
  fn lost(&mut self, who: &str) -> Result<()> {
    let may = self.people.may(who);
    if may == May::Nothing {
      for one in self.clients.values_mut().filter(|one| one.caller.who == who) {
        one.refuse("", "your invitation to this session ended");
        one.end();
      }
    }
    if may < May::Speak {
      let asked: Vec<Name> = self.open.iter().filter(|(_, said)| matches!(Act::of(said), Ok(Act::Prompt(one)) if one.to == who)).map(|(act, _)| act.clone()).collect();
      for act in asked {
        self.end(&act, Err(format!("{who} may not answer any more: ask somebody else")), None);
      }
    }
    let mut stops: Vec<Name> = self.log.unfinished(who)?.into_iter().filter(|(_, _, said)| may < needs(kind(said), said)).map(|(mind, name, _)| (mind, name)).collect();
    if may < May::Command {
      for act in self.open.keys() {
        if self.author(act)?.as_deref() == Some(who) {
          stops.push(act.clone());
        }
      }
    }
    for (mind, name) in stops {
      if self.minds.contains_key(&mind) {
        self.hear(&mind, Event { mind: mind.clone(), said: json!(["stop", name]).to_string(), ..Event::default() });
      }
    }
    Ok(())
  }

  /// What an act of a mind asks about the people.
  pub(super) fn peopled(&mut self, act: &Name, asked: &Act) -> Result<()> {
    let got = if let Act::Allow(one) = asked {
      let by = self.author(act)?.unwrap_or_else(|| act.0.clone());
      self.allow(&by, (&one.who, &one.may), None)?
    } else {
      Ok(self.people.list(now()))
    };
    self.end(act, got.map(Value::String), None);
    Ok(())
  }

  /// Why an event of a person counts no more, when he lost its right after he said it and before a mind heard it.
  pub(super) fn denied(&self, event: &Event) -> Option<String> {
    let who = event.key.as_deref().and_then(who)?;
    let may = needs(kind(&event.said), &event.said);
    (self.people.may(who) < may).then(|| format!("{who} may not {} here any more", may.word()))
  }
}
