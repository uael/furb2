//! The compiled interpreter: how it is made, and how a sandbox is made from it.

use crate::{Fault, Start, exports::{Exports, Host, linker}, fault::interpreter, sandbox::Sandbox};
use furb_machine::files::{Kept, Kind, digest, keep, kept, replace};
use rustix::mm::{MapFlags, ProtFlags, mmap};
use std::{collections::HashMap, fs, path::Path, result, sync::Arc};
use wasmtime::{Cache, CacheConfig, Config, Engine, InstancePre, Module, Store, StoreLimitsBuilder};

type Result<T> = result::Result<T, Fault>;

/// A step that computes longer than this is cut. It is a count and no clock, so a cut comes at the same place each time.
const FUEL: u64 = 40_000_000_000;
/// After so much of it, the thread looks at what else waits.
const SLICE: u64 = 10_000_000;
const STACK: usize = 64 << 20;
const MOST: usize = 1 << 30;
const WASM_PAGE: usize = 1 << 16;
/// The memory of an agent that has heard nothing yet.
const SNAPSHOT: Kind = Kind { name: "snapshot", version: 2 };

pub(crate) struct Interpreter {
  engine: Engine,
  pre: InstancePre<Host>,
  library: Arc<HashMap<String, String>>,
  fuel: u64,
  name: String,
}

/// How the interpreter is compiled, here or for another machine.
fn config() -> Config {
  let mut config = Config::new();
  config.consume_fuel(true).cranelift_nan_canonicalization(true).wasm_relaxed_simd(false);
  config.max_wasm_stack(STACK).async_stack_size(STACK + (8 << 20));
  config
}

/// Compile the interpreter of a folder for another machine, beside it, so a first start there compiles nothing.
pub(crate) fn compile(folder: &Path, target: &str) -> Result<()> {
  let mut config = config();
  config.target(target).map_err(interpreter)?;
  let engine = Engine::new(&config).map_err(interpreter)?;
  let wasm = folder.join("interpreter.wasm");
  let bytes = fs::read(&wasm).map_err(Fault::at(&wasm))?;
  let made = engine.precompile_module(&bytes).map_err(interpreter)?;
  let path = folder.join("interpreter.cwasm");
  replace(&path, &made).map_err(Fault::at(&path))
}

impl Interpreter {
  /// Compile the interpreter, or take what an earlier start compiled.
  pub(crate) fn new(folder: &Path, cache: &Path) -> Result<Self> {
    let mut kept = CacheConfig::new();
    kept.with_directory(cache.join("compiled"));
    let mut config = config();
    config.cache(Some(Cache::new(kept).map_err(interpreter)?));
    let engine = Engine::new(&config).map_err(interpreter)?;
    let wasm = folder.join("interpreter.wasm");
    let bytes = fs::read(&wasm).map_err(Fault::at(&wasm))?;
    let mut name = digest(&bytes);
    name.truncate(12);
    let compiled = folder.join("interpreter.cwasm");
    let module = if compiled.is_file() {
      // SAFETY: `compile` wrote this file, which wasmtime refuses when another version, target or setting made it. `dist.py` puts it
      // beside the program, so who can change it can change the program itself, and no part of furb writes it while a daemon runs.
      #[expect(unsafe_code, reason = "a compiled module loads by no safe call, and a fresh machine takes seconds to compile the interpreter")]
      unsafe { Module::deserialize_file(&engine, &compiled) }
    } else {
      Module::new(&engine, &bytes)
    };
    let module = module.map_err(interpreter)?;
    let path = folder.join("library.json");
    let library = Arc::new(serde_json::from_slice(&fs::read(&path).map_err(Fault::at(&path))?).map_err(Fault::at(&path))?);
    let pre = linker(&engine).map_err(interpreter)?.instantiate_pre(&module).map_err(interpreter)?;
    Ok(Self { engine, pre, library, fuel: FUEL, name })
  }

  /// What tells this interpreter from another one. A snapshot loads only in the interpreter that made it.
  pub(crate) fn name(&self) -> &str {
    &self.name
  }

  async fn fresh(&self) -> Result<Sandbox> {
    let limits = StoreLimitsBuilder::new().memory_size(MOST).build();
    let host = Host { library: Arc::clone(&self.library), now: 0.0, own: 0, chance: 0, runs: String::new(), exports: None, limits };
    let mut store = Store::new(&self.engine, host);
    store.limiter(|host| &mut host.limits);
    store.set_fuel(self.fuel).map_err(interpreter)?;
    store.fuel_async_yield_interval(Some(SLICE)).map_err(interpreter)?;
    let made = self.pre.instantiate_async(&mut store).await.map_err(interpreter)?;
    let memory = made.get_memory(&mut store, "memory").ok_or_else(|| interpreter("no memory"))?;
    let room = made.get_typed_func(&mut store, "room").map_err(interpreter)?;
    let said = made.get_typed_func(&mut store, "said").map_err(interpreter)?;
    let step = made.get_typed_func(&mut store, "step").map_err(interpreter)?;
    let boot = made.get_typed_func(&mut store, "boot").map_err(interpreter)?;
    let exports = Exports { memory, room, said };
    store.data_mut().exports = Some(exports.clone());
    Ok(Sandbox { fuel: self.fuel, store, exports, step, boot, said: 0..0 })
  }

  /// The snapshot of an agent that has lived nothing yet: the kernel, the engine and the kits as `[kernel, engine, [[name, text]]]`.
  pub(crate) async fn boot(&self, texts: &str) -> Result<Vec<u8>> {
    let mut sandbox = self.fresh().await?;
    let export = sandbox.boot.clone();
    sandbox.call(&export, &[texts.as_bytes()]).await.map_err(|why| Fault(why.to_string()))?;
    Ok(sandbox.memory().to_vec())
  }

  /// A sandbox that goes on from a snapshot.
  pub(crate) async fn wake(&self, snapshot: &[u8], chance: i64) -> Result<Sandbox> {
    let mut sandbox = self.grown(snapshot.len(), chance).await?;
    sandbox.exports.memory.write(&mut sandbox.store, 0, snapshot).map_err(interpreter)?;
    Ok(sandbox)
  }

  /// A sandbox with room for a memory of this size.
  async fn grown(&self, size: usize, chance: i64) -> Result<Sandbox> {
    let mut sandbox = self.fresh().await?;
    sandbox.store.data_mut().own = chance.cast_unsigned();
    let more = size.saturating_sub(sandbox.memory().len()).div_ceil(WASM_PAGE);
    sandbox.exports.memory.grow(&mut sandbox.store, more as u64).map_err(interpreter)?;
    Ok(sandbox)
  }

  /// A sandbox whose memory is the text of a file. It is mapped, so nothing is read before the agent looks there, and a page becomes its own
  /// only when it first writes there. The others are one for all agents.
  async fn mapped(&self, from: &Kept, chance: i64) -> Result<Sandbox> {
    let mut sandbox = self.grown(from.size, chance).await?;
    let memory = sandbox.exports.memory.data_mut(&mut sandbox.store).get_mut(..from.size).ok_or_else(|| interpreter("a saved memory has no room"))?;
    let (at, size) = (memory.as_mut_ptr().cast(), memory.len());
    // SAFETY: These bytes are the memory of this sandbox alone, which nothing else holds now, and they begin at a page. Wasmtime gives its whole
    // memory back at once, with what is mapped in it. No byte of a file that furb keeps changes, so none changes here but by the sandbox.
    #[expect(unsafe_code, reason = "a memory of 19 MB for each agent is too much, and no safe call maps a file into one")]
    let mapped = unsafe { mmap(at, size, ProtFlags::READ | ProtFlags::WRITE, MapFlags::PRIVATE | MapFlags::FIXED, &from.file, from.from) };
    mapped.map_err(interpreter)?;
    Ok(sandbox)
  }

  /// A sandbox that goes on from the saved memory of the agent, or from the snapshot of a file, which is made when it does not stand there
  /// whole.
  pub(crate) async fn open(&self, from: &Start<'_>) -> Result<Sandbox> {
    if let Some(memory) = from.memory {
      return self.mapped(memory, from.chance).await;
    }
    let path = from.snapshot;
    if let Some(sandbox) = self.load(from).await? {
      return Ok(sandbox);
    }
    let snapshot = self.boot(from.texts).await?;
    keep(path, SNAPSHOT, &digest(&snapshot), &snapshot).map_err(Fault::at(path))?;
    self.load(from).await?.ok_or_else(|| interpreter("a snapshot changed as soon as it was made"))
  }

  /// A sandbox from the snapshot of a file, or nothing when no snapshot stands there whole. Its note is the digest of the memory.
  async fn load(&self, from: &Start<'_>) -> Result<Option<Sandbox>> {
    let path = from.snapshot;
    let Some(file) = kept(path, SNAPSHOT).map_err(Fault::at(path))?.filter(|file| file.size <= MOST) else { return Ok(None) };
    let sandbox = self.mapped(&file, from.chance).await?;
    let whole = sandbox.memory().get(..file.size).is_some_and(|memory| digest(memory) == file.note);
    Ok(whole.then_some(sandbox))
  }
}
