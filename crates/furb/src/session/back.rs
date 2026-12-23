//! back: how a mind goes back to a moment of its past. What it began since is stopped first, then its heap opens as it was, and there it hears
//! that it came back. The act that asks for it stays open until that stands in the log, so a kill on the way begins it again.
use super::{Name, Session, Task, id};
use crate::{act::{self, Act}, fault::{Fault, Result}};
use furb_log::Event;
use serde_json::json;

impl Session {
  /// The act by which a mind goes back now, when there is one.
  pub(super) fn leaving(&self, mind: &str) -> Option<&Name> {
    self.open.keys().find(|(of, name)| of == mind && name.starts_with("back"))
  }

  /// A mind asks to go back to before a row.
  pub(super) fn goes(&mut self, act: &Name, to: i64) -> Result<Option<Task>> {
    if self.log.moment(&act.0, to)?.is_some() {
      return self.returns(&act.0);
    }
    self.end(act, Err(format!("row {to} is no moment of {} that it can go back to", act.0)), None);
    Ok(None)
  }

  /// Go on with the way back of a mind, when it is on one and nothing stands before the next part of it.
  pub(super) fn returns(&mut self, mind: &str) -> Result<Option<Task>> {
    let Some(act) = self.leaving(mind).cloned() else { return Ok(None) };
    if self.minds.get(mind).is_none_or(|life| life.heap.is_none() || life.lands()) {
      return Ok(None);
    }
    let Some(Ok(Act::Back(act::Back { to, model, given, .. }))) = self.open.get(&act).map(|said| Act::of(said)) else { return Ok(None) };
    let Some(to) = self.log.moment(mind, to)? else { return Ok(None) };
    if self.gives_up(&act, to)? {
      return Ok(None);
    }
    let task = self.wake(mind, Some(to))?;
    // What stands open for a mind is what it asked for and what it was asked, each by the name that it knows.
    let open: Vec<String> = self.open.iter().filter_map(|(which, said)| {
      let asked = which.0 == mind || matches!(Act::of(said), Ok(Act::Prompt(one)) if one.to == mind);
      asked.then(|| id(which, mind))
    }).collect();
    let said = json!(["back", to, model, open, given]).to_string();
    if let Some(life) = self.minds.get_mut(mind) {
      life.queue.push_front((Event { mind: mind.to_owned(), said, settles: vec![act], ..Event::default() }, 0));
    }
    Ok(Some(task))
  }

  /// Stop what a mind began since a moment, and say whether a part of it still runs. A mind that it began lives on.
  fn gives_up(&mut self, act: &Name, since: i64) -> Result<bool> {
    let row = |name: &str| name.trim_start_matches(|c: char| !c.is_ascii_digit()).parse::<i64>().unwrap_or(0);
    let later: Vec<Name> = self.open.keys().filter(|which| which.0 == act.0 && *which != act && row(&which.1) > since && !which.1.starts_with("mind")).cloned().collect();
    for which in later {
      let ended = format!("done {}", which.1);
      if self.minds.get(&act.0).is_some_and(|life| life.queue.iter().any(|(event, _)| event.key.as_ref() == Some(&ended))) {
        self.settle(&[which])?;
      } else if !self.log.stopped(&which.0, &which.1)? {
        self.leave(which)?;
      }
    }
    let runs = self.open.keys().any(|which| which.0 == act.0 && which != act && row(&which.1) > since && !which.1.starts_with("mind"));
    Ok(runs || self.writes.values().any(|turns| turns.now.0 == act.0))
  }

  /// A mind that cannot go back stays where it is, and who asked for it hears why.
  pub(super) fn stays(&mut self, mind: &str, why: &str) -> Result<Task> {
    if let Some(life) = self.minds.get_mut(mind) && life.lands() {
      life.queue.pop_front();
    }
    let act = self.leaving(mind).cloned().ok_or_else(|| Fault::Refused(format!("{mind} went back and nobody asked for it")))?;
    let task = self.wake(mind, None)?;
    self.end(&act, Err(why.to_owned()), None);
    Ok(task)
  }
}
