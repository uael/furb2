//! back: how an agent goes back to a moment of its past. What it began since is stopped first, then its sandbox opens as it was, and there it hears
//! that it came back. The call that asks for it stays open until that stands in the log, so a kill on the way begins it again.
use super::{Name, Session, Task, id};
use crate::{Result, call::{self, Call}};
use furb_log::Event;
use serde_json::{Value, json};

impl Session {
  /// The call by which an agent goes back now, when there is one.
  pub(super) fn leaving(&self, agent: &str) -> Option<&Name> {
    self.open.keys().find(|(of, name)| of == agent && name.starts_with("back"))
  }

  /// An agent asks to go back to before a row.
  pub(super) fn goes(&mut self, call: &Name, to: i64) -> Result<Option<Task>> {
    if self.log.moment(&call.0, to)?.is_some() {
      return self.rehistory(&call.0);
    }
    self.end(call, Err(format!("row {to} is no moment of {} that it can go back to", call.0)), None);
    Ok(None)
  }

  /// Go on with the way back of an agent, when it is on one and nothing stands before the next part of it.
  pub(super) fn rehistory(&mut self, agent: &str) -> Result<Option<Task>> {
    let Some(life) = self.agents.get(agent) else { return Ok(None) };
    let call = self.leaving(agent).cloned();
    let (row, model, given, mut event) = match (&life.freed, call.as_ref().and_then(|call| self.open.get(call)).map(|said| Call::of(said))) {
      (Some((row, event)), _) => (*row, Value::Null, Value::Null, event.clone()),
      (None, Some(Ok(Call::Back(call::Back { to, model, given, .. })))) if life.sandbox.is_some() && !life.lands() => {
        (to, model, given, Event { agent: agent.to_owned(), settles: call.iter().cloned().collect(), ..Event::default() })
      }
      _ => return Ok(None),
    };
    let Some(to) = self.log.moment(agent, row)? else {
      if let Some(life) = self.agents.get_mut(agent) {
        life.freed = None;
      }
      self.tell(&event, Err(format!("row {row} is no moment of {agent} that it can go back to")));
      return Ok(None);
    };
    if self.gives_up(agent, &event.settles, to)? {
      return Ok(None);
    }
    let task = self.wake(agent, Some(to))?;
    // What stands open for an agent is what it asked for and what it was asked, each by the name that it knows.
    let open: Vec<String> = self.open.iter().filter_map(|(which, said)| {
      let asked = which.0 == agent || matches!(Call::of(said), Ok(Call::Ask(one)) if one.to == agent);
      asked.then(|| id(which, agent).into_owned())
    }).collect();
    event.said = json!(["back", to, model, open, given]).to_string();
    if let Some(life) = self.agents.get_mut(agent) {
      life.queue.push_front((event, 0));
    }
    Ok(Some(task))
  }

  /// Stop what an agent began since a moment, and say whether a part of it still runs. An agent that it began lives on. A write goes to its
  /// end, which is near, so it never changes a file after its agent went back.
  fn gives_up(&mut self, agent: &str, but: &[Name], since: i64) -> Result<bool> {
    let row = |name: &str| name.trim_start_matches(|c: char| !c.is_ascii_digit()).parse::<i64>().unwrap_or(0);
    let later = |which: &&Name| which.0 == agent && !but.contains(which) && row(&which.1) > since && !which.1.starts_with("agent");
    let left: Vec<Name> = self.open.keys().filter(later).cloned().collect();
    for which in left {
      let ended = format!("done {}", which.1);
      if self.agents.get(agent).is_some_and(|life| life.queue.iter().any(|(event, _)| event.key.as_ref() == Some(&ended))) {
        self.settle(&[which])?;
      } else if !which.1.starts_with("write") && !self.log.stopped(&which.0, &which.1)? {
        self.leave(which)?;
      }
    }
    Ok(self.open.keys().any(|which| later(&which)))
  }

  /// An agent that cannot go back stays where it is, and who asked for it hears why.
  pub(super) fn stays(&mut self, agent: &str, why: &str) -> Result<Task> {
    let event = self.agents.get_mut(agent).filter(|life| life.lands()).and_then(|life| life.queue.pop_front());
    let task = self.wake(agent, None)?;
    if let Some((event, _)) = event {
      self.tell(&event, Err(why.to_owned()));
      for call in &event.settles {
        self.end(call, Err(why.to_owned()), None);
      }
    }
    Ok(task)
  }
}
