//! What a model writes comes to its agent while it writes on. The interpreter alone says what a statement is: here only whole lines are waited for.
use super::{Event, Result, Session, job, kind, said};
use serde::Deserialize;
use std::path::Path;

/// How far a reply was read, and how much of it its agent heard.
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
  /// The agent hears what its model wrote since, once its queue is empty. A start goes on after the last part that the log holds.
  pub(crate) fn stream(&mut self) -> Result<()> {
    self.streams.retain(|call, _| self.open.contains_key(call));
    if self.ended() || self.halted.is_some() || !self.queue.is_empty() {
      return Ok(());
    }
    let replies: Vec<String> = self.open.iter().filter(|(_, said)| kind(said) == "reply").map(|(call, _)| call.clone()).collect();
    for call in replies {
      let mut one = self.streams.remove(&call).unwrap_or_default();
      while one.from == 0 && let Some(heard) = self.log.place(&format!("wrote {call} {}", one.parts), |_, said| serde_json::from_str::<(String, String, usize, String)>(said).map_or(0, |(.., text)| text.len()))? {
        one.parts += 1;
        one.heard += heard;
      }
      one.read(&self.job(&call).join("out"));
      if let Some((at, text)) = one.next() && !self.log.stopped(&call)? {
        let key = Some(format!("wrote {call} {}", one.parts));
        one.parts += 1;
        self.receive(Event { key, ..said(&("wrote", &call, at, text)) })?;
      }
      self.streams.insert(call, one);
    }
    Ok(())
  }
}
