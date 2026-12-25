//! The compiled interpreter: how it is made, and how a sandbox is made from it.

use crate::{Fault, Start, exports::{Export, Exports, Host, Library, linker}, fault::interpreter, sandbox::Sandbox};
use furb_machine::files::{FRONT, Kept, Kind, digest, keep, kept, replace};
use foldhash::quality::FixedState;
use rustix::mm::{MapFlags, ProtFlags, mmap};
use serde::de::IgnoredAny;
use std::{fs::{self, File}, hash::{BuildHasher as _, BuildHasherDefault, DefaultHasher}, path::{Path, PathBuf}, ptr, result, slice, sync::Arc};
use wasmtime::{Config, Engine, InstancePre, Module, Store, StoreLimitsBuilder};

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
  library: Arc<Library>,
  /// What tells this interpreter from another one. A snapshot loads only in the interpreter that made it.
  pub(crate) name: String,
  /// Where a memory stands that holds the modules of a kernel and nothing else: beside the interpreter in a release, else in the cache.
  imports: [PathBuf; 2],
  pub(crate) fuel: u64,
}

/// How the interpreter is compiled, here or for another machine.
fn config() -> Config {
  let mut config = Config::new();
  config.consume_fuel(true).cranelift_nan_canonicalization(true).wasm_relaxed_simd(false);
  config.max_wasm_stack(STACK).async_stack_size(STACK + (8 << 20));
  config
}

/// A file of the interpreter as it stands on the disk, for as long as the process lives. A buffer that was read and freed stayed with the process on
/// macOS: 44 MB for each daemon and each window.
fn stands(path: &Path) -> Result<&'static [u8]> {
  let file = File::open(path).map_err(Fault::at(path))?;
  let size = usize::try_from(file.metadata().map_err(Fault::at(path))?.len()).map_err(interpreter)?;
  // SAFETY: The system picks the place, so nothing else stands there. Who builds or installs an interpreter puts a new
  // file in the place of the old one and changes none, so these bytes stay as they are.
  #[expect(unsafe_code, reason = "no safe call maps a file, and read they take 12 MB of each process for good")]
  let at = unsafe { mmap(ptr::null_mut(), size, ProtFlags::READ, MapFlags::PRIVATE, &file, 0) }.map_err(Fault::at(path))?;
  // SAFETY: The call above gave these bytes, `size` of them from the start of a page. Nobody unmaps them or writes there, so they live as long as
  // the process.
  #[expect(unsafe_code, reason = "a mapped file is a place and a size until this call")]
  Ok(unsafe { slice::from_raw_parts(at.cast::<u8>(), size) })
}

/// The interpreter of a folder, with the name that its bytes give it. What is compiled from it bears that name, so none is taken for another one.
fn found(folder: &Path) -> Result<(&'static [u8], String)> {
  let bytes = stands(&folder.join("interpreter.wasm"))?;
  Ok((bytes, digest(bytes).chars().take(12).collect()))
}

fn compiled(engine: &Engine, bytes: &[u8], path: &Path) -> Result<()> {
  replace(path, &engine.precompile_module(bytes).map_err(interpreter)?).map_err(Fault::at(path))
}

/// Compile the interpreter of a folder for another machine, beside it, so a first start there compiles nothing.
pub(crate) fn compile(folder: &Path, target: &str) -> Result<()> {
  let mut config = config();
  config.target(target).map_err(interpreter)?;
  let (bytes, name) = found(folder)?;
  compiled(&Engine::new(&config).map_err(interpreter)?, bytes, &folder.join(name).with_extension("cwasm"))
}

/// What tells a memory that the disk spoiled from the one that was kept. A digest of 32 MB took a window 40 ms of its start, and nobody has to be kept
/// from making another memory of the same print: who can write there can change the program too.
fn print(memory: &[u8]) -> String { FixedState::with_seed(0).hash_one(memory).to_string() }

/// The same sandbox, once one of its exports took the texts.
async fn took(mut sandbox: Sandbox, export: fn(&Sandbox) -> Export, texts: &str) -> Result<Sandbox> {
  sandbox.call(&export(&sandbox), &[texts.as_bytes()]).await.map_err(|why| Fault(why.to_string()))?;
  Ok(sandbox)
}

impl Interpreter {
  pub(crate) fn with_fuel(self, fuel: u64) -> Self { Self { fuel, ..self } }

  /// Compile the interpreter, or take what an earlier start compiled. Of those that start side by side one compiles and the others wait: each did it
  /// for itself, and of 17 daemons on four cores none was heard for a minute. They take turns at the interpreter, since a write takes that of the cache.
  pub(crate) fn new(folder: &Path, cache: &Path) -> Result<Self> {
    let engine = Engine::new(&config()).map_err(interpreter)?;
    let (bytes, name) = found(folder)?;
    // Another wasmtime or another setting has a file of its own, so two versions of furb do not compile in turn.
    let fits = BuildHasherDefault::<DefaultHasher>::default().hash_one(engine.precompile_compatibility_hash());
    let kept = cache.join(format!("{name}.{fits:x}.cwasm"));
    // SAFETY: `compile` or the lines below wrote this file, which wasmtime refuses when another version, target or setting made it. It stands beside
    // the program or in the cache of its user, so who can change it can change the program itself, and furb puts a new file in place and changes none.
    #[expect(unsafe_code, reason = "a compiled module loads by no safe call, and in memory of its own it takes 18 MB of each process")]
    let load = |path: &Path| unsafe { Module::deserialize_file(&engine, path) };
    let module = load(&folder.join(&name).with_extension("cwasm")).or_else(|_| load(&kept)).or_else(|_| {
      fs::create_dir_all(cache).map_err(Fault::at(cache))?;
      let _turn = File::open(folder.join("interpreter.wasm")).and_then(|turn| turn.lock().map(|()| turn)).map_err(Fault::at(folder))?;
      load(&kept).or_else(|_| compiled(&engine, bytes, &kept).and_then(|()| load(&kept).map_err(interpreter)))
    })?;
    let library = Arc::new(Library::new(stands(&folder.join("library.json"))?));
    let pre = linker(&engine).map_err(interpreter)?.instantiate_pre(&module).map_err(interpreter)?;
    Ok(Self { engine, pre, library, name, imports: [folder.to_owned(), cache.join("imports")], fuel: FUEL })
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

  /// The memory of an agent that has lived nothing yet, from the texts of a [`Start`]. The modules that a kernel imports take four fifths of that
  /// work and change with no text of furb or a kit, so a memory that holds them alone stands in the cache, for each boot after the first.
  async fn boot(&self, texts: &str) -> Result<Sandbox> {
    let (kernel, ..): (String, IgnoredAny, IgnoredAny) = serde_json::from_str(texts).map_err(interpreter)?;
    let imports = kernel.lines().filter(|line| line.starts_with("import ") || line.starts_with("from ")).chain([IMPORTS]).collect::<Vec<_>>().join("\n");
    // With the version in its name furbs of two versions do not take the place from each other at each start.
    let name = format!("{}.{}.{}", digest(imports.as_bytes()), self.name, SNAPSHOT.version);
    let [shipped, path] = self.imports.each_ref().map(|folder| folder.join(&name));
    let bare = serde_json::to_string(&(&imports, "", [(); 0])).map_err(interpreter)?;
    let make = async || took(self.fresh().await?, |it| it.boot.clone(), &bare).await;
    took(self.stood(if shipped.exists() { &shipped } else { &path }, 0, make).await?, |it| it.step.clone(), texts).await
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
    self.stood(from.snapshot, from.chance, async || self.boot(from.texts).await).await
  }

  /// A sandbox from the snapshot of a file, which `make` fills when none stands there whole.
  async fn stood(&self, path: &Path, chance: i64, make: impl AsyncFnOnce() -> Result<Sandbox>) -> Result<Sandbox> {
    if let Some(sandbox) = self.load(path, chance).await? {
      return Ok(sandbox);
    }
    let fresh = make().await?;
    fs::create_dir_all(path.parent().unwrap_or(path)).and_then(|()| keep(path, SNAPSHOT, &print(fresh.memory()), fresh.memory())).map_err(Fault::at(path))?;
    drop(fresh);
    self.load(path, chance).await?.ok_or_else(|| interpreter("a snapshot changed as soon as it was made"))
  }

  /// A sandbox from the snapshot of a file, or nothing when no snapshot stands there whole. Its note is the print of the memory. One of before
  /// holds its digest and stays as it is, since each agent that began from it plays its past on it.
  async fn load(&self, path: &Path, chance: i64) -> Result<Option<Sandbox>> {
    let Some(file) = kept(path, SNAPSHOT).map_err(Fault::at(path))?.filter(|file| file.size() <= MOST) else { return Ok(None) };
    let sandbox = self.mapped(&file, chance).await?;
    let whole = sandbox.memory().get(..file.size()).is_some_and(|memory| print(memory) == file.note() || digest(memory) == file.note());
    Ok(whole.then_some(sandbox))
  }
}
