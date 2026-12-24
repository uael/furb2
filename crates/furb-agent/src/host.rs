//! The compiled interpreter: how it is made, and how a sandbox is made from it.

use crate::{Fault, Start, exports::{Export, Exports, Host, linker}, fault::interpreter, sandbox::Sandbox};
use furb_machine::files::{FRONT, Kept, Kind, digest, keep, kept, replace};
use rustix::mm::{MapFlags, ProtFlags, mmap};
use serde::de::IgnoredAny;
use std::{collections::HashMap, fs, path::{Path, PathBuf}, result, sync::Arc};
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
/// What stands in place of a kernel until the first step brings the real one, below the modules that it imports. `start` is the first Python of
/// interpreter.c: its `boot` takes the texts and shuts the door `Early`, which `seal` opens again for them.
const IMPORTS: &str = "
import sys, start
def begin(*_): pass
def seal(): sys.meta_path.append(start.Early)
step = start.boot
";

pub(crate) struct Interpreter {
  engine: Engine,
  pre: InstancePre<Host>,
  library: Arc<HashMap<String, String>>,
  name: String,
  /// Where a memory stands that holds the modules of a kernel and nothing else: beside the interpreter in a release, else in the cache.
  imports: [PathBuf; 2],
}

/// How the interpreter is compiled, here or for another machine.
fn config() -> Config {
  let mut config = Config::new();
  config.consume_fuel(true).cranelift_nan_canonicalization(true).wasm_relaxed_simd(false);
  config.max_wasm_stack(STACK).async_stack_size(STACK + (8 << 20));
  config
}

/// The interpreter of a folder, with the name that its bytes give it. What is compiled from it bears that name, so none is taken for another one.
fn found(folder: &Path) -> Result<(Vec<u8>, String)> {
  let wasm = folder.join("interpreter.wasm");
  let bytes = fs::read(&wasm).map_err(Fault::at(&wasm))?;
  let mut name = digest(&bytes);
  name.truncate(12);
  Ok((bytes, name))
}

/// Compile the interpreter of a folder for another machine, beside it, so a first start there compiles nothing.
pub(crate) fn compile(folder: &Path, target: &str) -> Result<()> {
  let mut config = config();
  config.target(target).map_err(interpreter)?;
  let engine = Engine::new(&config).map_err(interpreter)?;
  let (bytes, name) = found(folder)?;
  let made = engine.precompile_module(&bytes).map_err(interpreter)?;
  let path = folder.join(name).with_extension("cwasm");
  replace(&path, &made).map_err(Fault::at(&path))
}

async fn took(sandbox: &mut Sandbox, export: &Export, texts: &str) -> Result<()> {
  sandbox.call(export, &[texts.as_bytes()]).await.map_err(|why| Fault(why.to_string()))
}

impl Interpreter {
  /// Compile the interpreter, or take what an earlier start compiled.
  pub(crate) fn new(folder: &Path, cache: &Path) -> Result<Self> {
    let mut kept = CacheConfig::new();
    kept.with_directory(cache.join("compiled"));
    let mut config = config();
    config.cache(Some(Cache::new(kept).map_err(interpreter)?));
    let engine = Engine::new(&config).map_err(interpreter)?;
    let (bytes, name) = found(folder)?;
    // SAFETY: `compile` wrote this file, which wasmtime refuses when another version, target or setting made it. `xtask/dist.py` puts it
    // beside the program, so who can change it can change the program itself, and no part of furb writes it while a daemon runs.
    #[expect(unsafe_code, reason = "a compiled module loads by no safe call, and a fresh machine takes seconds to compile the interpreter")]
    let compiled = unsafe { Module::deserialize_file(&engine, folder.join(&name).with_extension("cwasm")) };
    // One that is missing or refused costs these seconds and no more.
    let module = compiled.or_else(|_| Module::new(&engine, &bytes)).map_err(interpreter)?;
    let path = folder.join("library.json");
    let library = Arc::new(serde_json::from_slice(&fs::read(&path).map_err(Fault::at(&path))?).map_err(Fault::at(&path))?);
    let pre = linker(&engine).map_err(interpreter)?.instantiate_pre(&module).map_err(interpreter)?;
    Ok(Self { engine, pre, library, name, imports: [folder.to_owned(), cache.join("imports")] })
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
    store.set_fuel(FUEL).map_err(interpreter)?;
    store.fuel_async_yield_interval(Some(SLICE)).map_err(interpreter)?;
    let made = self.pre.instantiate_async(&mut store).await.map_err(interpreter)?;
    let memory = made.get_memory(&mut store, "memory").ok_or_else(|| interpreter("no memory"))?;
    let room = made.get_typed_func(&mut store, "room").map_err(interpreter)?;
    let said = made.get_typed_func(&mut store, "said").map_err(interpreter)?;
    let step = made.get_typed_func(&mut store, "step").map_err(interpreter)?;
    let boot = made.get_typed_func(&mut store, "boot").map_err(interpreter)?;
    let exports = Exports { memory, room, said };
    store.data_mut().exports = Some(exports.clone());
    Ok(Sandbox { fuel: FUEL, store, exports, step, boot, said: 0..0 })
  }

  /// The memory of an agent that has lived nothing yet, from the texts of a [`Start`]. The modules that a kernel imports take four fifths of that
  /// work and change with no text of furb or a kit, so a memory that holds them alone stands in the cache, for each boot after the first.
  async fn boot(&self, texts: &str) -> Result<Vec<u8>> {
    let (kernel, ..): (String, IgnoredAny, IgnoredAny) = serde_json::from_str(texts).map_err(interpreter)?;
    let imports = kernel.lines().filter(|line| line.starts_with("import ") || line.starts_with("from ")).chain([IMPORTS]).collect::<Vec<_>>().join("\n");
    let name = format!("{}.{}", digest(imports.as_bytes()), self.name);
    let [shipped, path] = self.imports.each_ref().map(|folder| folder.join(&name));
    // One that nobody can read is made again, as one that is missing.
    let mut sandbox = if let Ok(Some(sandbox)) = self.load(if shipped.exists() { &shipped } else { &path }, 0).await { sandbox } else {
      let mut sandbox = self.fresh().await?;
      let export = sandbox.boot.clone();
      took(&mut sandbox, &export, &serde_json::to_string(&(&imports, "", [(); 0])).map_err(interpreter)?).await?;
      let memory = sandbox.memory();
      #[expect(clippy::let_underscore_must_use, let_underscore_drop, reason = "a cache that takes no file costs the next boot these seconds again, and no more")]
      let _ = fs::create_dir_all(path.parent().unwrap_or(&path)).and_then(|()| keep(&path, SNAPSHOT, &digest(memory), memory));
      sandbox
    };
    let export = sandbox.step.clone();
    took(&mut sandbox, &export, texts).await?;
    Ok(sandbox.memory().to_vec())
  }

  /// A sandbox whose memory is the text of a file. It is mapped, so nothing is read before the agent looks there, and a page becomes its own
  /// only when it first writes there. The others are one for all agents.
  async fn mapped(&self, from: &Kept, chance: i64) -> Result<Sandbox> {
    let mut sandbox = self.fresh().await?;
    sandbox.store.data_mut().own = chance.cast_unsigned();
    let more = from.size().saturating_sub(sandbox.memory().len()).div_ceil(WASM_PAGE);
    sandbox.exports.memory.grow(&mut sandbox.store, more as u64).map_err(interpreter)?;
    let memory = sandbox.exports.memory.data_mut(&mut sandbox.store).get_mut(..from.size()).ok_or_else(|| interpreter("a saved memory has no room"))?;
    let (at, size) = (memory.as_mut_ptr().cast(), memory.len());
    // SAFETY: These bytes are the memory of this sandbox alone, which nothing else holds now, and they begin at a page. Wasmtime gives its whole
    // memory back at once, with what is mapped in it. No byte of a file that furb keeps changes, so none changes here but by the sandbox.
    #[expect(unsafe_code, reason = "a memory of 19 MB for each agent is too much, and no safe call maps a file into one")]
    let mapped = unsafe { mmap(at, size, ProtFlags::READ | ProtFlags::WRITE, MapFlags::PRIVATE | MapFlags::FIXED, from.file(), FRONT as u64) };
    mapped.map_err(interpreter)?;
    Ok(sandbox)
  }

  /// A sandbox that goes on from the saved memory of the agent, or from the snapshot of a file, which is made when it does not stand there
  /// whole. The window runs this with no runtime of compio, so nothing here can call `spawn_blocking`.
  pub(crate) async fn open(&self, from: &Start<'_>) -> Result<Sandbox> {
    if let Some(memory) = from.memory {
      return self.mapped(memory, from.chance).await;
    }
    let path = from.snapshot;
    if let Some(sandbox) = self.load(path, from.chance).await? {
      return Ok(sandbox);
    }
    let snapshot = self.boot(from.texts).await?;
    keep(path, SNAPSHOT, &digest(&snapshot), &snapshot).map_err(Fault::at(path))?;
    self.load(path, from.chance).await?.ok_or_else(|| interpreter("a snapshot changed as soon as it was made"))
  }

  /// A sandbox from the snapshot of a file, or nothing when no snapshot stands there whole. Its note is the digest of the memory.
  async fn load(&self, path: &Path, chance: i64) -> Result<Option<Sandbox>> {
    let Some(file) = kept(path, SNAPSHOT).map_err(Fault::at(path))?.filter(|file| file.size() <= MOST) else { return Ok(None) };
    let sandbox = self.mapped(&file, chance).await?;
    let whole = sandbox.memory().get(..file.size()).is_some_and(|memory| digest(memory) == file.note());
    Ok(whole.then_some(sandbox))
  }
}
