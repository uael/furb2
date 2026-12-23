//! The compiled interpreter: how it is made, and how a sandbox is made from it.

use crate::{Fault, exports::{Exports, Host, linker}, fault::{at, interpreter, json}, sandbox::Sandbox};
use furb_machine::files::{Kept, Kind, digest, keep, kept, replace};
use std::{collections::HashMap, fs, io::Read as _, path::Path, result, sync::Arc};
use wasmtime::{Cache, CacheConfig, Config, Engine, InstancePre, Module, Store, StoreLimitsBuilder};

type Result<T> = result::Result<T, Fault>;

/// A step that computes longer than this is cut. It is a count and no clock, so a cut comes at the same place each time.
const FUEL: u64 = 40_000_000_000;
/// After so much of it, the thread looks at what else waits.
const SLICE: u64 = 10_000_000;
const STACK: usize = 64 << 20;
const MOST: usize = 1 << 30;
/// The length of a digest.
const END: usize = 64;
/// The memory of an agent that has heard nothing yet.
const SNAPSHOT: Kind = Kind { name: "snapshot", version: 1 };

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
  let bytes = fs::read(&wasm).map_err(at(&wasm))?;
  let made = engine.precompile_module(&bytes).map_err(interpreter)?;
  let path = folder.join("interpreter.cwasm");
  replace(&path, &made).map_err(at(&path))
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
    let bytes = fs::read(&wasm).map_err(at(&wasm))?;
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
    let library = Arc::new(serde_json::from_slice(&fs::read(&path).map_err(at(&path))?).map_err(json)?);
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

  /// A sandbox that goes on from the snapshot of a file, which is made when it does not stand there whole.
  pub(crate) async fn open(&self, path: &Path, texts: &str, chance: i64) -> Result<Sandbox> {
    if let Some(sandbox) = self.load(path, chance).await? {
      return Ok(sandbox);
    }
    let mut sandbox = self.fresh().await?;
    let export = sandbox.boot.clone();
    sandbox.call(&export, &[texts.as_bytes()]).await.map_err(interpreter)?;
    let snapshot = [sandbox.memory(), digest(sandbox.memory()).as_bytes()].concat();
    keep(path, SNAPSHOT, &snapshot).map_err(at(path))?;
    self.load(path, chance).await?.ok_or_else(|| interpreter("a snapshot changed as soon as it was made"))
  }

  /// A sandbox from the snapshot of a file, or nothing when no snapshot stands there whole. The file ends with the digest of the rest.
  async fn load(&self, path: &Path, chance: i64) -> Result<Option<Sandbox>> {
    let Kept::Whole(mut file, long) = kept(path, SNAPSHOT).map_err(at(path))? else { return Ok(None) };
    let Some(long) = long.checked_sub(END).filter(|long| *long <= MOST) else { return Ok(None) };
    let mut sandbox = self.fresh().await?;
    sandbox.store.data_mut().own = chance.cast_unsigned();
    let (memory, mut end) = (sandbox.part(0, long)?, [0; END]);
    file.read_exact(memory).and_then(|()| file.read_exact(&mut end)).map_err(at(path))?;
    let whole = digest(memory).as_bytes() == end;
    Ok(whole.then_some(sandbox))
  }
}
