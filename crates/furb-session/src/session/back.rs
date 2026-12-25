//! back: how the agent goes back to a moment of its past. Its sandbox opens as it was, then what it began since is stopped, and there it hears
//! that it came back. The call that asks for it stays open until that stands in the log, so a kill on the way begins it again.
use super::{Session, Want, placed};
use crate::{Result, call::{self, Call}};
use furb_log::Event;
use serde_json::{Value, json, value::RawValue};
use std::collections::{BTreeMap, BTreeSet};

/// Where the agent goes back to, from the word for it until its log holds that it is there.
#[derive(Default)]
pub(super) struct Way {
  /// It goes on from before the event in this row.
  pub(super) to: i64,
  /// The model that it has there, when that is another one.
  pub(super) model: Option<String>,
  pub(super) given: Value,
  /// Who asked for it: the call that it settles, or the words of a person.
  pub(super) event: Event,
  /// Whether its sandbox opened as it was then, or opens. Until that is sure nothing is stopped.
  pub(super) stands: bool,
}

impl Session {
  /// Set out for the moment to which the row of a way belongs. An agent that cannot go on is taken there from outside.
  pub(super) fn leads(&mut self, way: Way) -> Result<()> {
    let Some(to) = self.log.moment(way.to)? else {
      return self.gone_nowhere(&way.event, &format!("row {} is no moment of {} that it can go back to", way.to, self.name));
    };
    let own = (way.event.key.clone(), way.event.settles.clone());
    match self.way.replace(Way { to, ..way }) {
      // He says it once more, as after a lost answer.
      Some(before) if (&before.event.key, &before.event.settles) != (&own.0, &own.1) => self.gone_nowhere(&before.event, "another row was named after it"),
      _ => Ok(()),
    }
  }

  /// Tell who asked for a way back why it leads nowhere.
  fn gone_nowhere(&mut self, event: &Event, why: &str) -> Result<()> {
    self.tell(event, Err(why.to_owned()));
    event.settles.iter().try_for_each(|call| self.end(call, Err(why.to_owned())))
  }

  /// Go on with the way back, when the agent is on one, and say whether it hears nothing meanwhile.
  pub(super) fn returns(&mut self) -> Result<bool> {
    let free = self.late.is_none() && self.rests();
    let Some(way) = self.way.take_if(|_| free) else { return Ok(false) };
    if !way.stands {
      if way.event.settles.iter().any(|call| !self.open.contains_key(call)) {
        return Ok(false);
      }
      // A call of an agent that cannot go on waits: a person says where it goes.
      let waits = self.halted.is_some() && way.event.client.is_none();
      if !waits {
        self.halted = None;
        self.wake(Some(way.to))?;
      }
      self.way = Some(Way { stands: !waits, ..way });
      return Ok(!waits);
    }
    let on = self.gives_up(&way.event.settles, way.to)?;
    if !on {
      // What still stands is what it asked for and what it was asked.
      let waits: BTreeMap<String, &RawValue> = serde_json::from_str(&self.waits.now)?;
      let stands: BTreeSet<&String> = self.open.keys().chain(waits.keys()).collect();
      let said = json!(["back", way.to, way.model, stands, way.given]).to_string();
      self.queue.push_front((Event { said, ..way.event.clone() }, 0));
    }
    self.way = Some(way);
    Ok(on)
  }

  /// Whether the end of a call waits to be heard.
  pub(super) fn ends(&self, call: &str) -> bool {
    self.queue.iter().any(|(event, _)| event.key.as_deref().and_then(|key| key.strip_prefix("done ")) == Some(call))
  }

  /// Stop what the agent began since a moment, and say whether a part of it still runs. A write, a setting and a word to another agent go to
  /// their end, which is near: so no file changes after the agent went back, and an agent that it began lives on.
  fn gives_up(&mut self, but: &[String], since: i64) -> Result<bool> {
    let later: Vec<String> = self.open.keys().filter(|call| !but.contains(call) && placed(call) > since).cloned().collect();
    for call in &later {
      let asked = self.open.get(call).map(|said| Call::of(said));
      let own = matches!(&asked, Some(Ok(Call::Ask(call::Ask { to, .. }) | Call::Talk(call::Talk { to, .. }))) if self.is(to));
      if self.ends(call) || own {
        // It takes no step on the way, so what it said to itself would never come to its end. It must not hear of it later either.
        let heard = if matches!(asked, Some(Ok(Call::Talk(_)))) { format!(" {}", self.key(call)) } else { format!("ask {call}") };
        self.queue.retain(|(event, _)| event.key.as_ref().is_none_or(|key| !key.ends_with(&heard)));
        self.wants.retain(|want| !matches!(want, Want::Say { call: said, .. } if said == call));
        self.settle(call)?;
      } else if !matches!(asked, Some(Ok(Call::Write(_) | Call::Talk(_) | Call::Setting(_)))) && !self.log.stopped(call)? {
        self.leave(call)?;
      }
    }
    Ok(later.iter().any(|call| self.open.contains_key(call)))
  }

  /// When the agent cannot go back it stays where it is, and who asked for it hears why.
  pub(super) fn stays(&mut self, why: &str) -> Result<()> {
    let way = self.way.take();
    self.wake(None)?;
    self.regains()?;
    way.map_or(Ok(()), |way| self.gone_nowhere(&way.event, why))
  }

  /// End each call for which the agent waits and which was given up on a way that led nowhere, so it hears of that and goes on.
  pub(super) fn regains(&mut self) -> Result<()> {
    let waits: BTreeMap<String, Vec<String>> = serde_json::from_str(&self.waits.now)?;
    for call in waits.into_values().flatten() {
      if !self.open.contains_key(&call) && let Some(said) = self.log.said(placed(&call))? {
        self.open.insert(call.clone(), said);
        self.end(&call, Err("it was stopped for a way back that failed".to_owned()))?;
      }
    }
    Ok(())
  }
}
