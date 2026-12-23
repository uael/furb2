//! What a model writes comes to its mind while it writes on. The guest alone says what a statement is: here only whole lines are waited for.
use super::{Event, Name, Result, Session, job, json, kind};
use serde::Deserialize;
use std::path::Path;

/// How far a reply was read, and how much of it its mind heard.
#[derive(Default)]
pub(super) struct Stream {
  from: u64,
  raw: String,
  text: String,
  heard: usize,
  parts: u32,
}

#[derive(Deserialize)]
struct Line {
  #[serde(default)]
  text: String,
}

impl Stream {
  fn read(&mut self, out: &Path) {
    while let Some((more, upto)) = job::more(out, self.from) {
      self.from = upto;
      self.raw += &more;
    }
    let Some(end) = self.raw.rfind('\n') else { return };
    let rest = self.raw.split_off(end + 1);
    self.text.extend(self.raw.lines().filter_map(|line| serde_json::from_str::<Line>(line).ok()).map(|line| line.text));
    self.raw = rest;
  }

  /// The lines that can end a statement, with the place of the first one in characters. A statement ends with a line at the left edge, or
  /// before one, and in no long string. What this holds back too long costs time alone, since the end of a reply brings all of it.
  fn next(&mut self) -> Option<(usize, String)> {
    let (mut at, mut upto, mut open) = (self.heard, self.heard, [false; 2]);
    for line in self.text.get(self.heard..)?.split_inclusive('\n').filter(|line| line.ends_with('\n')) {
      at += line.len();
      for (open, quote) in open.iter_mut().zip([r#"""""#, "'''"]) {
        *open ^= line.matches(quote).count() % 2 == 1;
      }
      if open == [false; 2] && !line.starts_with([' ', '\t', '\r', '\n', '#']) {
        upto = at;
      }
    }
    let (before, new) = (self.text.get(..self.heard)?, self.text.get(self.heard..upto)?);
    let next = (!new.is_empty()).then(|| (before.chars().count(), new.to_owned()));
    self.heard = upto;
    next
  }
}

impl Session {
  /// Each mind with an empty queue hears what its model wrote since. A start goes on after the last part that the log holds.
  pub(super) fn stream(&mut self) -> Result<()> {
    self.streams.retain(|act, _| self.open.contains_key(act));
    let rests = |mind| self.minds.get(mind).is_some_and(|life| life.halted.is_none() && life.queue.is_empty());
    let replies: Vec<Name> = self.open.iter().filter(|((mind, _), said)| kind(said) == "reply" && rests(mind)).map(|(act, _)| act.clone()).collect();
    for act in replies {
      let (mind, name) = &act;
      let mut one = self.streams.remove(&act).unwrap_or_default();
      while one.from == 0 && let Some((.., said)) = self.log.place(mind, &format!("wrote {name} {}", one.parts))? {
        one.parts += 1;
        one.heard += serde_json::from_str::<(String, String, usize, String)>(&said).map_or(0, |(.., text)| text.len());
      }
      one.read(&self.job(&act).join("out"));
      if let Some((at, text)) = one.next() && !self.log.stopped(mind, name)? {
        let key = Some(format!("wrote {name} {}", one.parts));
        one.parts += 1;
        self.hear(mind, Event { mind: mind.clone(), key, said: json!(["wrote", name, at, text]).to_string(), ..Event::default() });
      }
      self.streams.insert(act, one);
    }
    Ok(())
  }
}
