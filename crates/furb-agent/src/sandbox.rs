//! One living Python, and how words pass into it and out of it.

use crate::{Said, Stopped, exports::{Export, Exports, Host}};
use wasmtime::Store;

pub(crate) struct Sandbox {
  pub(crate) fuel: u64,
  pub(crate) store: Store<Host>,
  pub(crate) exports: Exports,
  pub(crate) step: Export,
  pub(crate) boot: Export,
}

impl Sandbox {
  /// The same sandbox with another limit of a step.
  pub(crate) fn with_fuel(self, fuel: u64) -> Self {
    Self { fuel, ..self }
  }

  pub(crate) fn memory(&self) -> &[u8] {
    self.exports.memory.data(&self.store)
  }

  /// One event, given as JSON with the time and the row that the log gives it.
  pub(crate) async fn step(&mut self, now: f64, row: i64, event: &str) -> Result<Said, Stopped> {
    let host = self.store.data_mut();
    // An agent with no number of its own began on an older build, and its past must draw again what it drew.
    (host.now, host.chance) = (now, row.unsigned_abs() ^ if host.own == 0 { 0 } else { host.own ^ now.to_bits() });
    host.runs.clear();
    let export = self.step.clone();
    let text = self.call(&export, format!("[{now:?},{row},{event}]").as_bytes()).await?;
    serde_json::from_slice(&text).map_err(|why| Stopped::Raised(why.to_string()))
  }

  pub(crate) async fn call(&mut self, export: &Export, words: &[u8]) -> Result<Vec<u8>, Stopped> {
    let (size, text) = match self.pass(export, words).await {
      Ok(got) => got,
      Err(why) => return Err(Stopped::Cut { program: self.store.data().runs.clone(), why: format!("{:#}", why.root_cause()) }),
    };
    if size < 0 { Err(Stopped::Raised(String::from_utf8_lossy(&text).into_owned())) } else { Ok(text) }
  }

  async fn pass(&mut self, export: &Export, words: &[u8]) -> wasmtime::Result<(i32, Vec<u8>)> {
    self.store.set_fuel(self.fuel)?;
    let size = i32::try_from(words.len())?;
    let at = self.exports.room.call_async(&mut self.store, size).await?;
    self.exports.memory.write(&mut self.store, usize::try_from(at)?, words)?;
    let size = export.call_async(&mut self.store, size).await?;
    let at = self.exports.said.call_async(&mut self.store, ()).await?;
    let mut text = vec![0; size.unsigned_abs() as usize];
    self.exports.memory.read(&self.store, usize::try_from(at)?, &mut text)?;
    Ok((size, text))
  }
}
