//! One living Python, and how words pass into it and out of it.

use crate::{Fault, Said, Stopped, exports::{Export, Exports, Host}, fault::interpreter};
use std::{io::{Cursor, Write as _}, ops::Range};
use wasmtime::Store;

const WASM_PAGE: usize = 1 << 16;

pub(crate) struct Sandbox {
  pub(crate) fuel: u64,
  pub(crate) store: Store<Host>,
  pub(crate) exports: Exports,
  pub(crate) step: Export,
  pub(crate) boot: Export,
  /// Where in its memory the answer of the last step stands.
  pub(crate) said: Range<usize>,
}

impl Sandbox {
  /// The same sandbox with another limit of a step.
  pub(crate) fn with_fuel(self, fuel: u64) -> Self {
    Self { fuel, ..self }
  }

  pub(crate) fn memory(&self) -> &[u8] {
    self.exports.memory.data(&self.store)
  }

  /// A part of its memory, which grows until it holds that part.
  pub(crate) fn part(&mut self, at: usize, size: usize) -> Result<&mut [u8], Fault> {
    let more = (at + size).saturating_sub(self.memory().len()).div_ceil(WASM_PAGE);
    self.exports.memory.grow(&mut self.store, more as u64).map_err(interpreter)?;
    self.exports.memory.data_mut(&mut self.store).get_mut(at..at + size).ok_or_else(|| interpreter("no such place"))
  }

  pub(crate) fn said(&self) -> Result<Said<'_>, Stopped> {
    serde_json::from_str(self.text()).map_err(|why| Stopped::Raised(why.to_string()))
  }

  fn text(&self) -> &str {
    self.memory().get(self.said.clone()).and_then(|text| str::from_utf8(text).ok()).unwrap_or_default()
  }

  /// One event, given as JSON with the time and the row that the log gives it.
  pub(crate) async fn step(&mut self, now: f64, row: i64, event: &[u8]) -> Result<(), Stopped> {
    let host = self.store.data_mut();
    // An agent with no number of its own began on an older build, and its past must draw again what it drew.
    (host.now, host.chance) = (now, row.unsigned_abs() ^ if host.own == 0 { 0 } else { host.own ^ now.to_bits() });
    host.runs.clear();
    let export = self.step.clone();
    let mut head = Cursor::new([0; 64]);
    write!(head, "[{now:?},{row},").map_err(|why| Stopped::Raised(why.to_string()))?;
    let size = usize::try_from(head.position()).unwrap_or(0);
    self.call(&export, &[head.get_ref().get(..size).unwrap_or_default(), event, b"]"]).await
  }

  pub(crate) async fn call(&mut self, export: &Export, words: &[&[u8]]) -> Result<(), Stopped> {
    match self.pass(export, words).await {
      Ok(true) => Ok(()),
      Ok(false) => Err(Stopped::Raised(self.text().to_owned())),
      Err(why) => Err(Stopped::Cut { program: self.store.data().runs.clone(), why: format!("{:#}", why.root_cause()) }),
    }
  }

  /// Give a socket its words, and say whether it did what they ask.
  async fn pass(&mut self, export: &Export, words: &[&[u8]]) -> wasmtime::Result<bool> {
    self.store.set_fuel(self.fuel)?;
    let size = i32::try_from(words.iter().map(|part| part.len()).sum::<usize>())?;
    let mut at = usize::try_from(self.exports.room.call_async(&mut self.store, size).await?)?;
    for part in words {
      self.exports.memory.write(&mut self.store, at, part)?;
      at += part.len();
    }
    let size = export.call_async(&mut self.store, size).await?;
    let at = usize::try_from(self.exports.said.call_async(&mut self.store, ()).await?)?;
    self.said = at..at + usize::try_from(size.unsigned_abs())?;
    Ok(size >= 0)
  }
}
