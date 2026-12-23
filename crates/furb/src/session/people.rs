//! people: how the rights of a person change in a session that runs, and what ends with them.
use super::{Name, Session, Task, now};
use crate::{act::{self, Act}, door::Stage, fault::{Fault, Result}, people::{self, May}};
use furb_log::{Event, kind, who};
use furb_machine::files::Answer;
use serde_json::{Value, json};
use std::{collections::{BTreeMap, BTreeSet}, fs, path::Path, time::{Duration, UNIX_EPOCH}};

/// How often a daemon says that it lives while somebody is here, in seconds.
const BEAT: f64 = 5.0;

/// When the last daemon of this session last said that it lives, or 0.
pub(super) fn lived(folder: &Path) -> f64 {
  let beat = fs::metadata(folder.join("lock")).and_then(|lock| lock.modified()).ok();
  beat.and_then(|at| at.duration_since(UNIX_EPOCH).ok()).map_or(0.0, |since| since.as_secs_f64())
}

/// Who asked for a change of the people, and so how he hears what came of it.
pub(crate) enum Asker {
  Client { client: u64, key: String, who: String },
  Act(Name),
}

impl Session {
  /// Keep a row of the people. It counts from here on, for each line of each client.
  fn note(&mut self, key: Option<&str>, said: &Value) -> Result<(i64, i64)> {
    let said = said.to_string();
    let at = self.log.note(now(), key, &said)?;
    self.people.heard(&said)?;
    Ok(at)
  }

  /// Keep who came and who is gone since the last look. While somebody is here, the time of the lock says that this daemon lives, so a start
  /// after a kill knows since when he is gone.
  pub(super) fn presence(&mut self) -> Result<()> {
    let here: BTreeSet<String> = self.clients.values().filter(|one| one.stage == Stage::Window).map(|one| one.who().to_owned()).collect();
    let now = now();
    if !here.is_empty() && now > self.beat + BEAT {
      let path = self.folder.join("lock");
      fs::OpenOptions::new().append(true).open(&path).and_then(|lock| lock.set_modified(UNIX_EPOCH + Duration::from_secs_f64(now))).map_err(Fault::at(&path))?;
      self.beat = now;
    }
    for row in self.people.look(&here, now) {
      self.note(None, &row)?;
    }
    Ok(())
  }

  /// The person or the mind who asks to give somebody a right, when he may. A mind does what each speaker asks of it, so it takes rights and
  /// gives none: a speaker would get more than he has by asking for it.
  fn asks(&self, asker: &Asker, name: &str, may: May) -> Result<Answer<String>> {
    let who = match asker {
      Asker::Client { who, .. } => who.clone(),
      Asker::Act(act) => match self.author(act)? {
        Some(who) => who,
        None if may <= self.people.may(name) => return Ok(Ok(act.0.clone())),
        None => return Ok(Err(format!("only a person gives a right: he types /invite {} or /allow {0} {} himself", name.trim_start_matches('@'), may.word()))),
      },
    };
    Ok(if self.people.may(&who) == May::Command { Ok(who) } else { Err(format!("{who} may not change who takes part here")) })
  }

  /// Who gave the command that made an act, when a command did.
  pub(super) fn author(&self, act: &Name) -> Result<Option<String>> {
    let row = self.open.get(act).and_then(|said| act::by(said)?.strip_prefix("command")?.parse().ok());
    Ok(row.map(|row| self.log.author(&act.0, row)).transpose()?.flatten())
  }

  fn answer(&mut self, asker: &Asker, got: Answer<(i64, i64, String)>) {
    match asker {
      Asker::Act(act) => self.end(act, got.map(|(_, _, text)| json!(text)), None),
      Asker::Client { client, key, .. } => {
        if let Some(one) = self.clients.get_mut(client) {
          match got {
            Ok((n, row, text)) => one.put(&json!({"kept": key, "n": n, "row": row, "text": text})),
            Err(why) => one.refuse(key, &why),
          }
        }
      }
    }
  }

  /// The row that gives somebody a right, with his name and the right, or why it cannot stand.
  fn gives(&self, asker: &Asker, who: &str, may: &str) -> Result<Answer<(Value, String, May)>> {
    let meant = people::name(who).and_then(|name| { self.people.fixed(&name)?; Ok((name, May::of(may)?)) });
    let (name, may) = match meant {
      Ok(meant) => meant,
      Err(why) => return Ok(Err(why)),
    };
    Ok(self.asks(asker, &name, may)?.map(|by| (json!(["right", name, may.word(), by]), name, may)))
  }

  /// Let somebody in: `who` is his name, and his public key after it when this machine does not know it yet.
  pub(super) fn invite(&mut self, asker: Asker, who: &str, may: &str) -> Result<Option<Task>> {
    let (word, key) = who.trim().split_once(char::is_whitespace).unwrap_or((who.trim(), ""));
    let right = self.gives(&asker, word, may)?.and_then(|(right, _, may)| if may == May::Nothing { Err("an invitation gives a right: read, speak or command".to_owned()) } else { Ok(right) });
    match right {
      Err(why) => self.answer(&asker, Err(why)),
      Ok(right) if self.repeated(&asker, &right)? => {}
      Ok(right) => return Ok(Some(Task::Admit { asker, right, keys: self.keys.clone(), name: word.trim_start_matches('@').to_owned(), key: key.to_owned() })),
    }
    Ok(None)
  }

  /// Whether the log holds this change already, since who asks says it again after a lost link.
  fn repeated(&mut self, asker: &Asker, right: &Value) -> Result<bool> {
    let Asker::Client { client, key, who } = asker else { return Ok(false) };
    self.known(&Event { mind: String::new(), key: Some(format!("{who} {key}")), said: right.to_string(), settles: Vec::new(), client: Some((*client, key.clone())) })
  }

  /// The keys of a guest stand, or they cannot.
  pub(super) fn admitted(&mut self, asker: &Asker, right: &Value, got: Answer<String>) -> Result<()> {
    match got {
      Ok(text) => {
        // Who may only read cannot steer a mind, and each other right is worth this account.
        let steers = right.get(2).is_some_and(|may| may != "read");
        let more = if steers { "\nWhat he asks, a mind here can do with your account, its files and commands too. may=read lets him only look on" } else { "" };
        self.right(asker, right, text + more)
      }
      Err(why) => { self.answer(asker, Err(why)); Ok(()) }
    }
  }

  /// Change what somebody may do, at once.
  pub(super) fn allow(&mut self, asker: &Asker, who: &str, may: &str) -> Result<Option<Task>> {
    let (right, name, may) = match self.gives(asker, who.trim(), may.trim())? {
      Ok(right) => right,
      Err(why) => { self.answer(asker, Err(why)); return Ok(None); }
    };
    if self.repeated(asker, &right)? {
      return Ok(None);
    }
    if let Err(why) = self.people.known(&name) {
      self.answer(asker, Err(format!("{why}. /invite lets somebody in")));
      return Ok(None);
    }
    let told = if may == May::Nothing { format!("{name} is out: his windows are closed, and his key opens nothing here") } else { format!("{name} may {} now", may.word()) };
    self.right(asker, &right, told)?;
    Ok((may == May::Nothing).then(|| Task::Sweep(self.keys.clone())))
  }

  fn right(&mut self, asker: &Asker, right: &Value, told: String) -> Result<()> {
    let key = match asker {
      Asker::Client { key, who, .. } => Some(format!("{who} {key}")),
      Asker::Act(_) => None,
    };
    let (n, row) = self.note(key.as_deref(), right)?;
    if let Some(who) = right.get(1).and_then(Value::as_str) {
      self.lost(who)?;
    }
    self.answer(asker, Ok((n, row, told)));
    Ok(())
  }

  /// End what somebody has no right to any more: his windows, what his commands and his prompts still do, and each question that waits for him.
  fn lost(&mut self, who: &str) -> Result<()> {
    let may = self.people.may(who);
    if may == May::Nothing {
      for one in self.clients.values_mut().filter(|one| one.who() == who) {
        one.end("your invitation to this session ended");
      }
    }
    if may < May::Speak {
      let asked: Vec<Name> = self.open.iter().filter(|(_, said)| matches!(Act::of(said), Ok(Act::Prompt(one)) if one.to == who)).map(|(act, _)| act.clone()).collect();
      for act in asked {
        self.end(&act, Err(format!("{who} may not answer any more: ask somebody else")), None);
      }
    }
    let mut stops = Vec::new();
    if may < May::Command {
      stops = self.log.commanded(who)?;
      for act in self.open.keys() {
        if self.author(act)?.as_deref() == Some(who) {
          stops.push(act.clone());
        }
      }
    }
    for (mind, waits) in &self.waits {
      let waits: BTreeMap<String, Value> = serde_json::from_str(waits)?;
      for name in waits.into_keys() {
        let Some(row) = name.strip_prefix("prompt").and_then(|row| row.parse().ok()) else { continue };
        if self.log.asked_by(mind, row)?.is_some_and(|(by, said)| by == who && may < May::needed("prompt", &said)) {
          stops.push((mind.clone(), name));
        }
      }
    }
    for (mind, name) in stops {
      self.hear(&mind, Event { mind: mind.clone(), said: json!(["stop", name]).to_string(), ..Event::default() });
    }
    Ok(())
  }

  /// What an act of a mind asks about the people.
  pub(super) fn peopled(&mut self, act: Name, asked: &Act) -> Result<Option<Task>> {
    if let Act::Invite(one) = asked {
      return self.invite(Asker::Act(act), &one.who, &one.may);
    }
    if let Act::Allow(one) = asked {
      return self.allow(&Asker::Act(act), &one.who, &one.may);
    }
    self.end(&act, Ok(json!(self.people.list(now()))), None);
    Ok(None)
  }

  /// Why an event of a person counts no more, when he lost its right after he said it and before a mind heard it.
  pub(super) fn denied(&self, event: &Event) -> Option<String> {
    let who = event.key.as_deref().and_then(who)?;
    let needs = May::needed(kind(&event.said), &event.said);
    (self.people.may(who) < needs).then(|| format!("{who} may not {} here any more", needs.word()))
  }
}
