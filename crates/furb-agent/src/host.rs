//! The compiled guest: how it is made, and how a heap is made from it.

use crate::{Fault, doors::{Doors, Host, linker}, fault::{at, guest, json}, heap::Heap};
use furb_machine::files::{digest, replace};
use std::{collections::HashMap, fs::{self, File}, io::Read as _, path::Path, result, sync::Arc};
use wasmtime::{Cache, CacheConfig, Config, Engine, InstancePre, Module, Store, StoreLimitsBuilder};

type Result<T> = result::Result<T, Fault>;

/// A step that computes longer than this is cut. It is a count and no clock, so a cut comes at the same place each time.
const FUEL: u64 = 12_000_000_000;
/// After so much of it, the thread looks at what else waits.
const SLICE: u64 = 10_000_000;
const STACK: usize = 64 << 20;
const MOST: usize = 1 << 30;
const WASM_PAGE: usize = 1 << 16;

pub(crate) struct Guest {
  engine: Engine,
  pre: InstancePre<Host>,
  library: Arc<HashMap<String, String>>,
  fuel: u64,
  name: String,
}

/// How the guest is compiled, here or for another machine.
fn config() -> Config {
  let mut config = Config::new();
  config.consume_fuel(true).cranelift_nan_canonicalization(true).wasm_relaxed_simd(false);
  config.max_wasm_stack(STACK).async_stack_size(STACK + (8 << 20));
  config
}

/// Compile the guest of a folder for another machine, beside it, so a first start there compiles nothing.
pub(crate) fn compile(folder: &Path, target: &str) -> Result<()> {
  let mut config = config();
  config.target(target).map_err(guest)?;
  let engine = Engine::new(&config).map_err(guest)?;
  let wasm = folder.join("guest.wasm");
  let bytes = fs::read(&wasm).map_err(at(&wasm))?;
  let made = engine.precompile_module(&bytes).map_err(guest)?;
  let path = folder.join("guest.cwasm");
  replace(&path, &made).map_err(at(&path))
}

impl Guest {
  /// Compile the guest, or take what an earlier start compiled.
  pub(crate) fn new(folder: &Path, cache: &Path) -> Result<Self> {
    let mut kept = CacheConfig::new();
    kept.with_directory(cache.join("compiled"));
    let mut config = config();
    config.cache(Some(Cache::new(kept).map_err(guest)?));
    let engine = Engine::new(&config).map_err(guest)?;
    let wasm = folder.join("guest.wasm");
    let bytes = fs::read(&wasm).map_err(at(&wasm))?;
    let mut name = digest(&bytes);
    name.truncate(12);
    let compiled = folder.join("guest.cwasm");
    let module = if compiled.is_file() {
      // SAFETY: `compile` wrote this file, which wasmtime refuses when another version, target or setting made it. `dist.py` puts it
      // beside the program, so who can change it can change the program itself, and no part of furb writes it while a daemon runs.
      #[expect(unsafe_code, reason = "a compiled module loads by no safe call, and a fresh machine takes seconds to compile the guest")]
      unsafe { Module::deserialize_file(&engine, &compiled) }
    } else {
      Module::new(&engine, &bytes)
    };
    let module = module.map_err(guest)?;
    let path = folder.join("library.json");
    let library = Arc::new(serde_json::from_slice(&fs::read(&path).map_err(at(&path))?).map_err(json)?);
    let pre = linker(&engine).map_err(guest)?.instantiate_pre(&module).map_err(guest)?;
    Ok(Self { engine, pre, library, fuel: FUEL, name })
  }

  /// What tells this guest from another one. An image loads only in the guest that made it.
  pub(crate) fn name(&self) -> &str {
    &self.name
  }

  async fn fresh(&self) -> Result<Heap> {
    let limits = StoreLimitsBuilder::new().memory_size(MOST).build();
    let host = Host { library: Arc::clone(&self.library), now: 0.0, own: 0, chance: 0, runs: String::new(), doors: None, limits };
    let mut store = Store::new(&self.engine, host);
    store.limiter(|host| &mut host.limits);
    store.set_fuel(self.fuel).map_err(guest)?;
    store.fuel_async_yield_interval(Some(SLICE)).map_err(guest)?;
    let made = self.pre.instantiate_async(&mut store).await.map_err(guest)?;
    let memory = made.get_memory(&mut store, "memory").ok_or_else(|| guest("no memory"))?;
    let room = made.get_typed_func(&mut store, "room").map_err(guest)?;
    let said = made.get_typed_func(&mut store, "said").map_err(guest)?;
    let step = made.get_typed_func(&mut store, "step").map_err(guest)?;
    let boot = made.get_typed_func(&mut store, "boot").map_err(guest)?;
    let doors = Doors { memory, room, said };
    store.data_mut().doors = Some(doors.clone());
    Ok(Heap { fuel: self.fuel, store, doors, step, boot, said: 0..0 })
  }

  /// The image of a mind that has lived nothing yet: the kernel, the engine and the kits as `[kernel, engine, [[name, text]]]`.
  pub(crate) async fn boot(&self, texts: &str) -> Result<Vec<u8>> {
    let mut heap = self.fresh().await?;
    let door = heap.boot.clone();
    heap.call(&door, &[texts.as_bytes()]).await.map_err(guest)?;
    Ok(heap.memory().to_vec())
  }

  /// A heap that goes on from an image.
  pub(crate) async fn wake(&self, image: &[u8], chance: i64) -> Result<Heap> {
    let mut heap = self.fresh().await?;
    heap.store.data_mut().own = chance.cast_unsigned();
    let more = image.len().saturating_sub(heap.memory().len()).div_ceil(WASM_PAGE);
    heap.doors.memory.grow(&mut heap.store, more as u64).map_err(guest)?;
    heap.doors.memory.write(&mut heap.store, 0, image).map_err(guest)?;
    Ok(heap)
  }

  /// A heap that goes on from the image of a file, with room for at least so many bytes.
  pub(crate) async fn load(&self, path: &Path, size: usize, chance: i64) -> Result<Heap> {
    let mut file = File::open(path).map_err(at(path))?;
    let long = usize::try_from(file.metadata().map_err(at(path))?.len()).unwrap_or(usize::MAX);
    let mut heap = self.fresh().await?;
    heap.store.data_mut().own = chance.cast_unsigned();
    let more = size.max(long).saturating_sub(heap.memory().len()).div_ceil(WASM_PAGE);
    heap.doors.memory.grow(&mut heap.store, more as u64).map_err(guest)?;
    let memory = heap.doors.memory.data_mut(&mut heap.store).get_mut(..long).ok_or_else(|| guest("the image has no room"))?;
    file.read_exact(memory).map_err(at(path))?;
    Ok(heap)
  }
}
