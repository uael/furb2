//! minds: what a session does with its minds as a whole: it shows them, lets one read the past of another, and ends one. What a mind is for,
//! and why another one was begun, stands in no word of this program.
use super::{Name, Session, heard};
use crate::{Result, act::Act};
use furb_log::{Event, Kin, kind};
use furb_protocol::MAIN;
use serde_json::{Map, Value, json};
use std::slice;

/// So much of what a mind is asked stands beside its name.
const SHORT: usize = 200;

impl Session {
  /// An act that asks for what a session does with its minds as a whole.
  pub(super) fn whole(&mut self, act: &Name, asked: &Act) -> Result<()> {
    if let Act::Retire(one) = asked {
      return self.retire(act, &one.name);
    }
    let all = self.list()?;
    self.end(act, Ok(all), None);
    Ok(())
  }

  pub(super) fn look_back(&mut self, act: &Name, path: &str) -> Result<()> {
    let row = path.rsplit_once('/').and_then(|(name, row)| Some((name, row.parse::<i64>().ok()?)));
    let past = match row {
      Some((name, row)) => self.log.said(name, row).ok().and_then(|said| Some(longest(&serde_json::from_str(&said).ok()?))),
      None => self.past(path)?,
    };
    self.end(act, past.map(|text| json!(text)).ok_or_else(|| format!("nothing of a mind stands at {path}")), None);
    Ok(())
  }

  /// Each mind that lives, with what it is asked and what each prompt of it waits for.
  fn list(&self) -> Result<Value> {
    let mut all = Vec::new();
    for (name, life) in &self.minds {
      let waits: Map<String, Value> = serde_json::from_str(self.waits.get(name).map_or("{}", String::as_str))?;
      let mut asked = Map::new();
      for (prompt, on) in waits {
        let act = prompt.split_once('.').map_or_else(|| (name.clone(), prompt.clone()), |(asker, act)| (asker.to_owned(), act.to_owned()));
        let text = self.log.heard(name, &heard(&act), &prompt)?.map(|text| text.chars().take(SHORT).collect::<String>());
        asked.insert(prompt, json!({"text": text, "waits": on}));
      }
      let Kin { source, by } = self.log.kin(name)?;
      let mut one = json!({"name": name, "source": source, "by": by, "prompts": asked, "halted": life.halted});
      if let (Some(one), Some(Value::Object(works))) = (one.as_object_mut(), self.works.get(name)) {
        one.extend(works.clone());
      }
      all.push(one);
    }
    Ok(Value::Array(all))
  }

  /// What the model of a mind has read and written, one part after the other, also when that mind has ended.
  fn past(&self, name: &str) -> Result<Option<String>> {
    if !self.log.named(name)? {
      return Ok(None);
    }
    let mut parts = Vec::new();
    for turn in self.log.asked(name)? {
      let (part, said): (String, String) = serde_json::from_str(turn.get())?;
      parts.push(format!("#{part}\n{said}\n\n"));
    }
    for (row, said) in self.log.since(name)? {
      parts.push(plain(row, &said)?);
    }
    Ok(Some(parts.concat()))
  }

  /// End a mind. Each act that it has open is given up as a stop does it, who waits for its answer hears that none comes, and only then it is
  /// gone from the log, so a kill on the way leaves the act that asks for this open, and the next start does it again.
  fn retire(&mut self, act: &Name, name: &str) -> Result<()> {
    if name == MAIN {
      self.end(act, Err(format!("{MAIN} is where people come in, so it stays")), None);
      return Ok(());
    }
    if !self.minds.contains_key(name) {
      return if self.log.named(name)? { self.over(act) } else { self.end(act, Err(format!("no mind is named {name}")), None); Ok(()) };
    }
    let own: Vec<Name> = self.open.iter().filter(|(which, said)| which.0 == name && *which != act && kind(said) != "mind").map(|(which, _)| which.clone()).collect();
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
    self.over(act)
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
/// One row of the log as a person reads it: its name, then each word of it that says something.
fn plain(row: i64, said: &str) -> Result<String> {
  let words: Vec<Value> = serde_json::from_str(said)?;
  let text = |word: &Value| word.as_str().map_or_else(|| word.to_string(), str::to_owned);
  let part = match (kind(said), words.get(1).and_then(Value::as_str), words.get(2).and_then(|got| got.get(0))) {
    ("done", Some(name), Some(Value::String(reply))) if name.starts_with("reply") => format!("#{name}\n{reply}"),
    ("done", Some(name), _) => format!("#{name} ended\n{}", words.iter().skip(2).filter(|word| !word.is_null()).map(text).collect::<Vec<_>>().join("\n")),
    (kind, ..) => format!("#{kind}{row}\n{}", words.iter().skip(1).filter(|word| !word.is_null() && *word != "").map(text).collect::<Vec<_>>().join("\n")),
  };
  Ok(part + "\n\n")
}

/// The longest text in the words of a row: what a person said, or what a command wrote.
fn longest(said: &Value) -> String {
  match said {
    Value::String(text) => text.clone(),
    Value::Array(words) => words.iter().map(longest).max_by_key(String::len).unwrap_or_default(),
    Value::Null | Value::Bool(_) | Value::Number(_) | Value::Object(_) => String::new(),
  }
}
