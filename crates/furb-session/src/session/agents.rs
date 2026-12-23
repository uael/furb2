//! agents: what a session does with its agents as a whole: it shows them, lets one read the past of another, and ends one. What an agent is for,
//! and why another one was begun, stands in no word of this program.
use super::{GONE, Name, Session, heard, note};
use crate::{Result, call::Call};
use furb_log::{Event, Kin, kind};
use furb_protocol::MAIN;
use serde_json::{Map, Value, json};
use std::slice;

/// So much of what an agent is asked stands beside its name.
const SHORT: usize = 200;

impl Session {
  /// A call that asks for what a session does with its agents as a whole.
  pub(super) fn whole(&mut self, call: &Name, asked: &Call) -> Result<()> {
    if let Call::Retire(one) = asked {
      return self.retire(call, &one.name);
    }
    if matches!(asked, Call::People(_) | Call::Allow(_)) {
      return self.peopled(call, asked);
    }
    let all = self.list()?;
    self.end(call, Ok(all), None);
    Ok(())
  }

  pub(super) fn look_back(&mut self, call: &Name, path: &str) -> Result<()> {
    let row = path.rsplit_once('/').and_then(|(name, row)| Some((name, row.parse::<i64>().ok()?)));
    let past = match row {
      Some((name, row)) => self.log.said(name, row).ok().and_then(|said| Some(longest(&serde_json::from_str(&said).ok()?))),
      None => self.past(path)?,
    };
    self.end(call, past.map(|text| json!(text)).ok_or_else(|| format!("nothing of an agent stands at {path}")), None);
    Ok(())
  }

  /// Each agent that lives, with what it is asked and what each ask of it waits for.
  fn list(&self) -> Result<Value> {
    let mut all = Vec::new();
    for (name, life) in &self.agents {
      let waits: Map<String, Value> = serde_json::from_str(self.waits.get(name).map_or("{}", |waits| &waits.now))?;
      let mut asked = Map::new();
      for (ask, on) in waits {
        let call = ask.split_once('.').map_or_else(|| (name.clone(), ask.clone()), |(asker, call)| (asker.to_owned(), call.to_owned()));
        let text = self.log.heard(name, &heard(&call), &ask)?.map(|text| text.chars().take(SHORT).collect::<String>());
        asked.insert(ask, json!({"text": text, "waits": on}));
      }
      let Kin { source, by } = self.log.kin(name)?;
      let mut one = json!({"name": name, "source": source, "by": by, "asks": asked, "halted": life.halted});
      if let Some(one) = one.as_object_mut() {
        one.extend(serde_json::from_str::<Map<_, _>>(self.works.get(name).map_or("{}", |works| &works.now))?);
      }
      all.push(one);
    }
    Ok(Value::Array(all))
  }

  /// What the model of an agent has read and written, one part after the other, also when that agent has ended.
  fn past(&self, name: &str) -> Result<Option<String>> {
    if !self.log.named(name)? {
      return Ok(None);
    }
    let mut parts = Vec::new();
    for turn in self.log.sent(name, None)? {
      let (part, said): (String, String) = serde_json::from_str(turn.get())?;
      parts.push(format!("#{part}\n{said}\n\n"));
    }
    for (row, said) in self.log.since(name)? {
      parts.push(plain(row, &said)?);
    }
    Ok(Some(parts.concat()))
  }

  /// End an agent. Each call that it has open is given up as a stop does it, who waits for its answer hears that none comes, and only then it is
  /// gone from the log, so a kill on the way leaves the call that asks for this open, and the next start does it again.
  fn retire(&mut self, call: &Name, name: &str) -> Result<()> {
    if name == MAIN {
      self.end(call, Err(format!("{MAIN} is where people come in, so it stays")), None);
      return Ok(());
    }
    if !self.agents.contains_key(name) {
      return if self.log.named(name)? { self.over(call) } else { self.end(call, Err(format!("no agent is named {name}")), None); Ok(()) };
    }
    let own: Vec<Name> = self.open.iter().filter(|(which, said)| which.0 == name && *which != call && kind(said) != "agent").map(|(which, _)| which.clone()).collect();
    for which in own {
      self.leave(which)?;
    }
    let asks: Vec<Name> = self.open.iter().filter(|(which, said)| which.0 != name && matches!(Call::of(said), Ok(Call::Ask(one)) if one.to == name)).map(|(which, _)| which.clone()).collect();
    for which in asks {
      self.end(&which, Err(format!("{name} was retired before it answered this")), None);
    }
    self.log.retire(name)?;
    if let Some(life) = self.agents.remove(name) {
      for (event, _) in life.queue {
        self.unheard(&event)?;
      }
    }
    self.waits.remove(name);
    note(&mut self.works, (name, GONE.to_owned()), &mut self.news);
    self.commands.remove(name);
    self.over(call)
  }

  /// An event came for an agent that has ended. Who said it hears so, and the call that brought it is done.
  pub(super) fn unheard(&mut self, event: &Event) -> Result<()> {
    self.tell(event, Err(format!("{} has ended", event.agent)));
    let others: Vec<Name> = event.settles.iter().filter(|which| which.0 != event.agent).cloned().collect();
    self.settle(&others)
  }

  /// The call of an agent that ended itself has nobody left who hears its end.
  fn over(&mut self, call: &Name) -> Result<()> {
    if self.agents.contains_key(&call.0) {
      self.end(call, Ok(json!(true)), None);
      return Ok(());
    }
    self.settle(slice::from_ref(call))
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
