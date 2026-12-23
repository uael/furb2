//! What the interpreter can ask of furb while it runs: the text of a module, the time and random numbers. It has no other way out.

use std::{collections::HashMap, sync::Arc};
use wasmtime::{Caller, Engine, Linker, Memory, StoreLimits, TypedFunc};

/// A function of the interpreter that takes the size of the words in its room, and gives the size of its answer.
pub(crate) type Export = TypedFunc<i32, i32>;

#[derive(Clone)]
pub(crate) struct Exports {
  pub(crate) memory: Memory,
  pub(crate) room: Export,
  pub(crate) said: TypedFunc<(), i32>,
}

pub(crate) struct Host {
  pub(crate) library: Arc<HashMap<String, String>>,
  pub(crate) now: f64,
  /// The number of the agent, and the chance of this step.
  pub(crate) own: u64,
  pub(crate) chance: u64,
  pub(crate) runs: String,
  pub(crate) exports: Option<Exports>,
  pub(crate) limits: StoreLimits,
}

pub(crate) fn linker(engine: &Engine) -> wasmtime::Result<Linker<Host>> {
  let mut exports = Linker::new(engine);
  exports.func_wrap_async("furb", "library", |caller: Caller<'_, Host>, (name, size): (i32, i32)| Box::new(library(caller, name, size)))?;
  let wasi = "wasi_snapshot_preview1";
  exports.func_wrap(wasi, "clock_time_get", |mut caller: Caller<'_, Host>, _: i32, _: i64, at: i32| -> wasmtime::Result<i32> {
    let now = nanoseconds(caller.data().now);
    put(&mut caller, at, &now.to_le_bytes())
  })?;
  exports.func_wrap(wasi, "random_get", |mut caller: Caller<'_, Host>, at: i32, size: i32| -> wasmtime::Result<i32> {
    let exports = caller.data().exports.clone().ok_or_else(|| wasmtime::Error::msg("no exports yet"))?;
    let (memory, host) = exports.memory.data_and_store_mut(&mut caller);
    let (at, size) = (usize::try_from(at)?, usize::try_from(size)?);
    for part in memory.get_mut(at..at + size).ok_or_else(|| wasmtime::Error::msg("no such place"))?.chunks_mut(8) {
      part.iter_mut().zip(draw(&mut host.chance).to_le_bytes()).for_each(|(to, byte)| *to = byte);
    }
    Ok(0)
  })?;
  Ok(exports)
}

#[expect(clippy::cast_possible_truncation, clippy::cast_sign_loss, reason = "a time after 1970 in nanoseconds fits until the year 2554")]
fn nanoseconds(seconds: f64) -> u64 {
  (seconds * 1e6) as u64 * 1000
}

fn put(caller: &mut Caller<'_, Host>, at: i32, bytes: &[u8]) -> wasmtime::Result<i32> {
  let memory = caller.data().exports.clone().ok_or_else(|| wasmtime::Error::msg("no exports yet"))?.memory;
  memory.write(caller, usize::try_from(at)?, bytes)?;
  Ok(0)
}

/// The next number of an agent that its start alone decides (splitmix64).
fn draw(chance: &mut u64) -> u64 {
  *chance = chance.wrapping_add(0x9E37_79B9_7F4A_7C15);
  let one = (*chance ^ (*chance >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
  let two = (one ^ (one >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
  two ^ (two >> 31)
}

/// The text of a module, or nothing. A name after @ asks for none: it says which program runs from here on.
async fn library(mut caller: Caller<'_, Host>, name: i32, size: i32) -> wasmtime::Result<i32> {
  let exports = caller.data().exports.clone().ok_or_else(|| wasmtime::Error::msg("no exports yet"))?;
  let (memory, host) = exports.memory.data_and_store_mut(&mut caller);
  let at = usize::try_from(name)?;
  let name = str::from_utf8(memory.get(at..at + usize::try_from(size)?).ok_or_else(|| wasmtime::Error::msg("no such place"))?)?;
  if let Some(program) = name.strip_prefix('@') {
    program.clone_into(&mut host.runs);
    return Ok(0);
  }
  let library = Arc::clone(&host.library);
  let Some(text) = library.get(name) else { return Ok(0) };
  let size = i32::try_from(text.len())?;
  let at = exports.room.call_async(&mut caller, size).await?;
  exports.memory.write(&mut caller, usize::try_from(at)?, text.as_bytes())?;
  Ok(size)
}
