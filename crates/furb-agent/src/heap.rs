//! One living Python, and how words pass into it and out of it.

use crate::{Fault, Said, Stopped, doors::{Door, Doors, Host}, fault::guest};
use std::{io::{Cursor, Write as _}, ops::Range, pin::pin, task::{Context, Poll, Waker}};
use wasmtime::Store;

pub(crate) struct Heap {
  pub(crate) fuel: u64,
  pub(crate) store: Store<Host>,
  pub(crate) doors: Doors,
  pub(crate) step: Door,
  pub(crate) boot: Door,
  /// Where in its memory the answer of the last step stands.
  pub(crate) said: Range<usize>,
}

pub(crate) fn whole<T>(work: impl Future<Output = T>) -> T {
  let (mut work, mut again) = (pin!(work), Context::from_waker(Waker::noop()));
  loop {
    if let Poll::Ready(got) = work.as_mut().poll(&mut again) {
      return got;
    }
  }
}

pub(crate) fn read(text: &str) -> Result<Said<'_>, Stopped> {
  serde_json::from_str(text).map_err(|why| Stopped::Raised(why.to_string()))
}

impl Heap {
  /// The same heap with another limit of a step.
  pub(crate) fn with_fuel(self, fuel: u64) -> Self {
    Self { fuel, ..self }
  }

  pub(crate) fn memory(&self) -> &[u8] {
    self.doors.memory.data(&self.store)
  }

  pub(crate) fn put(&mut self, at: usize, bytes: &[u8]) -> Result<(), Fault> {
    self.doors.memory.write(&mut self.store, at, bytes).map_err(guest)
  }

  pub(crate) fn said(&self) -> &str {
    self.memory().get(self.said.clone()).and_then(|text| str::from_utf8(text).ok()).unwrap_or_default()
  }

  /// One event, given as JSON with the time and the row that the log gives it.
  pub(crate) async fn step(&mut self, now: f64, row: i64, event: &[u8]) -> Result<(), Stopped> {
    let host = self.store.data_mut();
    // A mind with no number of its own began on an older build, and its past must draw again what it drew.
    (host.now, host.chance) = (now, row.unsigned_abs() ^ if host.own == 0 { 0 } else { host.own ^ now.to_bits() });
    host.runs.clear();
    let door = self.step.clone();
    let mut head = Cursor::new([0; 64]);
    write!(head, "[{now:?},{row},").map_err(|why| Stopped::Raised(why.to_string()))?;
    let size = usize::try_from(head.position()).unwrap_or(0);
    self.call(&door, &[head.get_ref().get(..size).unwrap_or_default(), event, b"]"]).await
  }

  pub(crate) async fn call(&mut self, door: &Door, words: &[&[u8]]) -> Result<(), Stopped> {
    match self.pass(door, words).await {
      Ok(true) => Ok(()),
      Ok(false) => Err(Stopped::Raised(self.said().to_owned())),
      Err(why) => Err(Stopped::Cut { program: self.store.data().runs.clone(), why: format!("{:#}", why.root_cause()) }),
    }
  }

  /// Give a door its words, and say whether it did what they ask.
  async fn pass(&mut self, door: &Door, words: &[&[u8]]) -> wasmtime::Result<bool> {
    self.store.set_fuel(self.fuel)?;
    let size = i32::try_from(words.iter().map(|part| part.len()).sum::<usize>())?;
    let mut at = usize::try_from(self.doors.room.call_async(&mut self.store, size).await?)?;
    for part in words {
      self.doors.memory.write(&mut self.store, at, part)?;
      at += part.len();
    }
    let size = door.call_async(&mut self.store, size).await?;
    let at = usize::try_from(self.doors.said.call_async(&mut self.store, ()).await?)?;
    self.said = at..at + usize::try_from(size.unsigned_abs())?;
    Ok(size >= 0)
  }
}
