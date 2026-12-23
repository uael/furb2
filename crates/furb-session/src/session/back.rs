//! back: how the agent goes back to a moment of its past. What it began since is stopped first, then its sandbox opens as it was, and there it hears
//! that it came back. The call that asks for it stays open until that stands in the log, so a kill on the way begins it again.
use super::{Session, Want};
use crate::{Result, call::{self, Call}};
use furb_log::{Event, kind};
use serde_json::{Map, Value, json};

impl Session {
  /// Whether it is on its way to a moment of its past: the next thing that it hears is where it stands.
  fn lands(&self) -> bool {
    self.queue.front().is_some_and(|(event, _)| kind(&event.said) == "back")
  }

  /// Whether it takes no step now, since it leaves the moment at which it stands.
  pub(super) fn leaves(&self) -> bool {
    !self.lands() && self.leaving().is_some()
  }

  /// The call by which the agent goes back now, when there is one. One that was refused goes nowhere.
  fn leaving(&self) -> Option<&String> {
    self.open.iter().find(|(call, said)| kind(said) == "back" && !self.ends(call)).map(|(call, _)| call)
  }

  /// Whether the end of a call waits to be heard.
  fn ends(&self, call: &str) -> bool {
    self.queue.iter().any(|(event, _)| event.key.as_deref().and_then(|key| key.strip_prefix("done ")) == Some(call))
  }

  /// Go on with the way back, when the agent is on one, and say whether it is. It takes no other step until it is there.
  pub(super) fn returns(&mut self) -> Result<bool> {
    if self.lands() {
      return Ok(false);
    }
    let call = self.leaving().filter(|_| self.halted.is_none()).cloned();
    let (row, model, given, mut event) = match (&self.freed, call.as_ref().and_then(|call| self.open.get(call)).map(|said| Call::of(said))) {
      (Some((row, model, event)), _) => (*row, model.clone(), Value::Null, event.clone()),
      (None, Some(Ok(Call::Back(call::Back { to, model, given, .. })))) => (to, model, given, Event { settles: call.into_iter().collect(), ..Event::default() }),
      _ => return Ok(false),
    };
    let Some(to) = self.log.moment(row)? else { return Ok(false) };
    if self.gives_up(&event.settles, to)? {
      return Ok(true);
    }
    // What still stands is what it asked for and what it was asked.
    let waits: Map<String, Value> = serde_json::from_str(&self.waits.now)?;
    let mut stands: Vec<&String> = self.open.keys().chain(waits.keys()).collect();
    stands.sort_unstable();
    stands.dedup();
    event.said = json!(["back", to, model, stands, given]).to_string();
    (self.freed, self.halted) = (None, None);
    self.wake(Some(to))?;
    self.queue.push_front((event, 0));
    Ok(true)
  }

  /// Somebody takes it back from outside, where it runs no command for that.
  pub(super) fn frees(&mut self, row: i64, model: Option<String>, event: Event) -> Result<()> {
    if self.log.moment(row)?.is_none() {
      self.tell(&event, Err(self.nowhere(row)));
    } else if let Some((_, _, before)) = self.freed.replace((row, model, event)) {
      self.tell(&before, Err("another row was named after it".to_owned()));
    }
    Ok(())
  }

  /// Why the agent cannot go back to before a row that is no moment of it.
  pub(super) fn nowhere(&self, row: i64) -> String {
    format!("row {row} is no moment of {} that it can go back to", self.name)
  }

  /// Stop what the agent began since a moment, and say whether a part of it still runs. A write, and a word to another agent, go to their
  /// end, which is near: so no file changes after the agent went back, and an agent that it began lives on.
  fn gives_up(&mut self, but: &[String], since: i64) -> Result<bool> {
    let row = |name: &str| name.trim_start_matches(|c: char| !c.is_ascii_digit()).parse::<i64>().unwrap_or(0);
    let later: Vec<String> = self.open.keys().filter(|call| !but.contains(call) && row(call) > since).cloned().collect();
    for call in &later {
      let asked = self.open.get(call).map(|said| Call::of(said));
      let own = matches!(&asked, Some(Ok(Call::Ask(call::Ask { to, .. }) | Call::Talk(call::Talk { to, .. }))) if **to == *self.name);
      if self.ends(call) || own {
        // It takes no step on the way, so what it said to itself would never come to its end. It must not hear of it later either.
        let heard = if matches!(asked, Some(Ok(Call::Talk(_)))) { format!(" {}", self.key(call)) } else { format!("ask {call}") };
        self.queue.retain(|(event, _)| event.key.as_ref().is_none_or(|key| !key.ends_with(&heard)));
        self.wants.retain(|want| !matches!(want, Want::Say { call: said, .. } if said == call));
        self.settle(call)?;
      } else if !matches!(asked, Some(Ok(Call::Write(_) | Call::Talk(_)))) && !self.log.stopped(call)? {
        self.leave(call)?;
      }
    }
    Ok(later.iter().any(|call| self.open.contains_key(call)))
  }

  /// When the agent cannot go back it stays where it is, and who asked for it hears why. It says whether the agent was on its way.
  pub(super) fn stays(&mut self, why: &str) -> Result<bool> {
    if !self.lands() {
      return Ok(false);
    }
    let event = self.queue.pop_front();
    self.wake(None)?;
    if let Some((event, _)) = event {
      self.tell(&event, Err(why.to_owned()));
      for call in &event.settles {
        self.end(call, Err(why.to_owned()))?;
      }
    }
    Ok(true)
  }
}
