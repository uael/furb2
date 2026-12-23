//! minds: what a session does with its minds as a whole: it shows them, lets one read the past of another, and ends one. What a mind is for,
//! and why another one was begun, stands in no word of this program.
use super::{Name, Session, heard};
use crate::{act::Act, fault::Result, log::{Event, kind}, session::MAIN};
use serde_json::{Map, Value, json};
use std::slice;

/// So much of what a mind is asked stands beside its name.
const SHORT: usize = 200;

impl Session {
  /// Each mind that lives, with what it is asked and what each prompt of it waits for.
  pub(super) fn list(&self) -> Result<Value> {
    let mut all = Vec::new();
    for (name, life) in &self.minds {
      let waits: Map<String, Value> = serde_json::from_str(self.waits.get(name).map_or("{}", String::as_str))?;
      let mut asked = Map::new();
      for (prompt, on) in waits {
        let act = prompt.split_once('.').map_or_else(|| (name.clone(), prompt.clone()), |(asker, act)| (asker.to_owned(), act.to_owned()));
        let text = self.log.prompted(name, &heard(&act), &prompt)?.map(|text| text.chars().take(SHORT).collect::<String>());
        asked.insert(prompt, json!({"text": text, "waits": on}));
      }
      let (source, by) = self.log.kin(name)?;
      let mut one = json!({"name": name, "source": source, "by": by, "prompts": asked, "halted": life.halted});
      if let (Some(one), Some(Value::Object(works))) = (one.as_object_mut(), self.works.get(name)) {
        one.extend(works.clone());
      }
      all.push(one);
    }
    Ok(Value::Array(all))
  }

  /// What the model of a mind has read and written, one part after the other, also when that mind has ended.
  pub(super) fn past(&self, name: &str) -> Result<Option<String>> {
    if !self.log.named(name)? {
      return Ok(None);
    }
    let mut text = String::new();
    for turn in self.log.asked(name)? {
      let (part, said): (String, String) = serde_json::from_str(turn.get())?;
      text += &format!("#{part}\n{said}\n\n");
    }
    if let Some((part, said)) = self.log.replied(name)? {
      text += &format!("#{part}\n{said}\n");
    }
    Ok(Some(text))
  }

  /// End a mind. Each act that it has open is given up as a stop does it, who waits for its answer hears that none comes, and only then it is
  /// gone from the log, so a kill on the way leaves the act that asks for this open, and the next start does it again.
  pub(super) fn retire(&mut self, act: Name, name: &str) -> Result<()> {
    if name == MAIN {
      self.end(&act, Err(format!("{MAIN} is where people come in, so it stays")), None);
      return Ok(());
    }
    if !self.minds.contains_key(name) {
      return if self.log.named(name)? { self.over(&act) } else { self.end(&act, Err(format!("no mind is named {name}")), None); Ok(()) };
    }
    let own: Vec<Name> = self.open.iter().filter(|(which, said)| which.0 == name && **which != act && kind(said) != "mind").map(|(which, _)| which.clone()).collect();
    for which in own {
      self.leave(which)?;
    }
    let asks: Vec<Name> = self.open.iter().filter(|(which, said)| which.0 != name && matches!(Act::of(said), Ok(Act::Prompt(one)) if one.to == name)).map(|(which, _)| which.clone()).collect();
    for which in asks {
      self.end(&which, Err(format!("{name} was retired before it answered this")), None);
    }
    self.log.retire(name)?;
    if let Some(life) = self.minds.remove(name) {
      for (event, _) in life.queue {
        self.unheard(&event)?;
      }
    }
    self.waits.remove(name);
    self.works.remove(name);
    self.commands.remove(name);
    self.over(&act)
  }

  /// An event came for a mind that has ended. Who said it hears so, and the act that brought it is done.
  pub(super) fn unheard(&mut self, event: &Event) -> Result<()> {
    self.tell(event, Err(format!("{} has ended", event.mind)));
    let others: Vec<Name> = event.settles.iter().filter(|which| which.0 != event.mind).cloned().collect();
    self.settle(&others)
  }

  /// The act of a mind that ended itself has nobody left who hears its end.
  fn over(&mut self, act: &Name) -> Result<()> {
    if self.minds.contains_key(&act.0) {
      self.end(act, Ok(json!(true)), None);
      return Ok(());
    }
    self.settle(slice::from_ref(act))
  }
}
