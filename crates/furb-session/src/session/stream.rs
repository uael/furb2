//! What a model writes comes to its agent while it writes on. The interpreter alone says what a statement is: here only whole lines are waited for.
use super::{Event, Result, Session, flows, kind, said};
use furb_machine::job::Tail;
use serde::{Deserialize, de::IgnoredAny};

/// Why a reply ends whose provider asked again and got another text, once statements of the first one ran. Nothing takes these back, so the
/// model goes on from what they did.
pub(super) const LOST: &str = "cut: this reply was lost in the middle. What stands of it above did run, so go on from there";

/// How far a reply was read, and what of it its agent heard.
#[derive(Default)]
pub(super) struct Stream {
  from: u64,
  raw: String,
  text: String,
  heard: String,
  parts: u32,
  waits: bool,
}

#[derive(Deserialize)]
struct Line {
  #[serde(default)]
  text: String,
  /// The provider asks again, so what came until here counts no more.
  again: Option<IgnoredAny>,
  /// What it waits for, such as the end of a limit. An empty text says that it asks again.
  waits: Option<String>,
}

impl Stream {
  fn read(&mut self, out: &Tail) {
    while let Some((more, upto)) = out.more(self.from) {
      self.from = upto;
      self.raw += &more;
    }
    let Some(end) = self.raw.rfind('\n') else { return };
    let rest = self.raw.split_off(end + 1);
    for line in self.raw.lines().filter_map(|line| serde_json::from_str::<Line>(line).ok()) {
      if line.again.is_some() {
        self.text.clear();
      }
      self.text += &line.text;
      self.waits = line.waits.map_or(self.waits, |waits| !waits.is_empty());
    }
    self.raw = rest;
  }

  /// Whether the reply goes on in another way than its agent heard. One that is not whole yet may still come to what was heard.
  fn lost(&self, whole: bool) -> bool {
    !self.text.starts_with(&self.heard) && (whole || !self.heard.starts_with(&self.text))
  }

  /// The lines that can end a statement, with the place of the first one in characters. A statement ends with a line at the left edge, or
  /// before one, and in no long string. What this holds back too long costs time alone, since the end of a reply brings all of it.
  fn next(&mut self) -> Option<(usize, String)> {
    let from = self.heard.len();
    let (mut at, mut upto, mut open) = (from, from, [false; 2]);
    for line in self.text.get(from..)?.split_inclusive('\n').filter(|line| line.ends_with('\n')) {
      at += line.len();
      for (open, quote) in open.iter_mut().zip([r#"""""#, "'''"]) {
        *open ^= line.matches(quote).count() % 2 == 1;
      }
      if open == [false; 2] && !line.starts_with([' ', '\t', '\r', '\n', '#']) {
        upto = at;
      }
    }
    let new = self.text.get(from..upto).filter(|new| !new.is_empty())?;
    let next = (self.heard.chars().count(), new.to_owned());
    self.heard += new;
    Some(next)
  }
}

impl Session {
  /// How far a reply was heard. A start goes on after the last part that the log holds.
  fn heard(&mut self, call: &str) -> Result<Stream> {
    let mut one = self.streams.remove(call).unwrap_or_default();
    while one.from == 0 && let Some(heard) = self.log.place(&format!("wrote {call} {}", one.parts), |_, said| serde_json::from_str::<(String, String, usize, String)>(said).map_or_else(|_| String::new(), |(.., text)| text))? {
      one.parts += 1;
      one.heard += &heard;
    }
    if let Some(out) = self.tails.get(call) {
      one.read(out);
    }
    Ok(one)
  }

  /// Keep the output of a job open that somebody reads along, and look at how much stands there.
  fn follows(&mut self, call: &str) {
    if !self.tails.contains_key(call) && let Some(out) = Tail::open(&self.job(call).join("out")) {
      self.tails.insert(call.to_owned(), out);
    }
    self.tails.get_mut(call).into_iter().for_each(Tail::look);
  }

  /// What a job wrote after the byte `from` until the last look, for a client.
  pub(crate) fn flow(&self, call: &str, from: u64) -> Option<(String, u64)> { self.tails.get(call)?.more(from) }

  /// Whether the provider of a reply said that it waits, so it asks no model now.
  pub(crate) fn pauses(&self, call: &str) -> bool { self.streams.get(call).is_some_and(|one| one.waits) }

  /// A reply has its place now, so what its output said of the wait until then holds no more, also before that is read again.
  pub(crate) fn goes(&mut self, call: &str) { self.streams.get_mut(call).into_iter().for_each(|one| one.waits = false); }

  /// Whether a call is a reply that is another one than its agent heard.
  pub(super) fn lost(&mut self, call: &str, whole: bool) -> Result<bool> {
    if self.open.get(call).is_none_or(|said| kind(said) != "reply") {
      return Ok(false);
    }
    self.follows(call);
    let one = self.heard(call)?;
    let lost = one.lost(whole);
    self.streams.insert(call.to_owned(), one);
    Ok(lost)
  }

  /// The agent hears what its model wrote since, once its queue is empty. What a job writes is sought only at a look: at each round, 300 replies
  /// that begin at once took nine in ten looks at the loop for files that did not stand yet.
  pub(crate) fn stream(&mut self, looks: bool) -> Result<()> {
    self.streams.retain(|call, _| self.open.contains_key(call));
    self.tails.retain(|call, _| self.open.contains_key(call));
    let flowing: Vec<String> = self.open.iter().filter(|(call, said)| flows(said) && (looks || self.tails.contains_key(*call))).map(|(call, _)| call.clone()).collect();
    for call in flowing {
      self.follows(&call);
    }
    if self.ended() || self.halted.is_some() || !self.queue.is_empty() {
      return Ok(());
    }
    let replies: Vec<String> = self.open.iter().filter(|(call, said)| kind(said) == "reply" && self.tails.contains_key(*call)).map(|(call, _)| call.clone()).collect();
    for call in replies {
      let was = self.streams.get(&call).map_or(0, |one| one.from);
      let mut one = self.heard(&call)?;
      // The log is asked only once something came.
      if one.from == was || self.log.stopped(&call)? {
      } else if one.lost(false) {
        self.cut(&call, LOST.to_owned())?;
      } else if let Some((at, text)) = one.next() {
        let key = Some(format!("wrote {call} {}", one.parts));
        one.parts += 1;
        self.receive(Event { key, ..said(&("wrote", &call, at, text)) })?;
      }
      self.streams.insert(call, one);
    }
    Ok(())
  }
}
