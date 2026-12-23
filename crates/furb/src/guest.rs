//! guest: stock Python in a closed box. The memory of a heap is its whole state, a step is one event in and its acts out, and
//! nothing else enters or leaves: the time comes with the event, chance comes from its row, its time and a number of the mind, and the library is pinned.
use crate::{fault::{Fault, Result}, files::replace, log::digest};
use serde::Deserialize;
use serde_json::value::RawValue;
use std::{collections::HashMap, fmt, fs::{self, File}, io::{Cursor, Read as _, Write as _}, ops::Range, path::Path, pin::pin, sync::Arc, task::{Context, Poll, Waker}};
use wasmtime::{Cache, CacheConfig, Caller, Config, Engine, InstancePre, Linker, Memory, Module, Store, StoreLimits, StoreLimitsBuilder, TypedFunc};

/// A step that computes longer than this is cut. It is a count and no clock, so a cut comes at the same place each time.
const FUEL: u64 = 12_000_000_000;
/// After so much of it, the thread looks at what else waits.
const SLICE: u64 = 10_000_000;
const STACK: usize = 64 << 20;
const MOST: usize = 1 << 30;
const WASM_PAGE: usize = 1 << 16;

type Door = TypedFunc<i32, i32>;

#[derive(Clone)]
struct Doors {
  memory: Memory,
  room: Door,
  said: TypedFunc<(), i32>,
}

struct Host {
  library: Arc<HashMap<String, String>>,
  now: f64,
  /// The number of the mind, and the chance of this step.
  own: u64,
  chance: u64,
  runs: String,
  doors: Option<Doors>,
  limits: StoreLimits,
}

/// What one step says, each part as its text stands: its acts, what each open prompt waits for, and when the next timer is due.
#[derive(Clone, Copy, Debug, Deserialize)]
pub(crate) struct Said<'a> {
  #[serde(borrow)]
  pub(crate) acts: &'a RawValue,
  #[serde(borrow)]
  pub(crate) waits: &'a RawValue,
  pub(crate) clock: Option<f64>,
}

impl<'a> Said<'a> {
  pub(crate) fn of(text: &'a str) -> Result<Self, Stopped> {
    serde_json::from_str(text).map_err(|why| Stopped::Raised(why.to_string()))
  }
}

/// Why a step has no answer. After each of them the heap is worth nothing, and its last image is.
#[derive(Debug)]
pub(crate) enum Stopped {
  /// It computed too long, or its memory or its stack was full, while this program ran.
  Cut { program: String, why: String },
  /// The kernel itself raised.
  Raised(String),
}

pub(crate) struct Guest {
  engine: Engine,
  pre: InstancePre<Host>,
  library: Arc<HashMap<String, String>>,
  fuel: u64,
  name: String,
}

pub(crate) struct Heap {
  fuel: u64,
  store: Store<Host>,
  doors: Doors,
  step: Door,
  boot: Door,
  /// Where in its memory the answer of the last step stands.
  said: Range<usize>,
}

fn guest(why: impl fmt::Debug) -> Fault {
  Fault::Guest(format!("{why:?}"))
}

/// Bring work of a heap to its end. It waits for nothing outside, and gives up its turn only to be asked again, so who serves nobody else
/// needs no runtime for it.
pub(crate) fn whole<T>(work: impl Future<Output = T>) -> T {
  let (mut work, mut again) = (pin!(work), Context::from_waker(Waker::noop()));
  loop {
    if let Poll::Ready(got) = work.as_mut().poll(&mut again) {
      return got;
    }
  }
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
  let bytes = fs::read(&wasm).map_err(Fault::at(&wasm))?;
  let made = engine.precompile_module(&bytes).map_err(guest)?;
  let path = folder.join("guest.cwasm");
  replace(&path, &made).map_err(Fault::at(&path))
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
    let bytes = fs::read(&wasm).map_err(Fault::at(&wasm))?;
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
    let library = Arc::new(serde_json::from_slice(&fs::read(&path).map_err(Fault::at(&path))?)?);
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

  /// A heap that goes on from the image of a file, which is read straight into its memory, with room for at least so many bytes.
  pub(crate) async fn load(&self, path: &Path, size: usize, chance: i64) -> Result<Heap> {
    let mut file = File::open(path).map_err(Fault::at(path))?;
    let long = usize::try_from(file.metadata().map_err(Fault::at(path))?.len()).unwrap_or(usize::MAX);
    let mut heap = self.fresh().await?;
    heap.store.data_mut().own = chance.cast_unsigned();
    let more = size.max(long).saturating_sub(heap.memory().len()).div_ceil(WASM_PAGE);
    heap.doors.memory.grow(&mut heap.store, more as u64).map_err(guest)?;
    let memory = heap.doors.memory.data_mut(&mut heap.store).get_mut(..long).ok_or_else(|| guest("the image has no room"))?;
    file.read_exact(memory).map_err(Fault::at(path))?;
    Ok(heap)
  }
}

impl Heap {
  /// The same heap with another limit of a step.
  pub(crate) fn with_fuel(self, fuel: u64) -> Self {
    Self { fuel, ..self }
  }

  pub(crate) fn memory(&self) -> &[u8] {
    self.doors.memory.data(&self.store)
  }

  /// Put saved bytes back where they stood.
  pub(crate) fn put(&mut self, at: usize, bytes: &[u8]) -> Result<()> {
    self.doors.memory.write(&mut self.store, at, bytes).map_err(guest)
  }

  /// What the last step said. It stands there until the next one.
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

  async fn call(&mut self, door: &Door, words: &[&[u8]]) -> Result<(), Stopped> {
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

/// The only three doors of the guest.
fn linker(engine: &Engine) -> wasmtime::Result<Linker<Host>> {
  let mut doors = Linker::new(engine);
  doors.func_wrap_async("furb", "library", |caller: Caller<'_, Host>, (name, size): (i32, i32)| Box::new(library(caller, name, size)))?;
  let wasi = "wasi_snapshot_preview1";
  doors.func_wrap(wasi, "clock_time_get", |mut caller: Caller<'_, Host>, _: i32, _: i64, at: i32| -> wasmtime::Result<i32> {
    let now = nanoseconds(caller.data().now);
    put(&mut caller, at, &now.to_le_bytes())
  })?;
  doors.func_wrap(wasi, "random_get", |mut caller: Caller<'_, Host>, at: i32, size: i32| -> wasmtime::Result<i32> {
    let doors = caller.data().doors.clone().ok_or_else(|| wasmtime::Error::msg("no doors yet"))?;
    let (memory, host) = doors.memory.data_and_store_mut(&mut caller);
    let (at, size) = (usize::try_from(at)?, usize::try_from(size)?);
    for part in memory.get_mut(at..at + size).ok_or_else(|| wasmtime::Error::msg("no such place"))?.chunks_mut(8) {
      part.iter_mut().zip(draw(&mut host.chance).to_le_bytes()).for_each(|(to, byte)| *to = byte);
    }
    Ok(0)
  })?;
  Ok(doors)
}

#[expect(clippy::cast_possible_truncation, clippy::cast_sign_loss, reason = "a time after 1970 in nanoseconds fits until the year 2554")]
fn nanoseconds(seconds: f64) -> u64 {
  (seconds * 1e6) as u64 * 1000
}

fn put(caller: &mut Caller<'_, Host>, at: i32, bytes: &[u8]) -> wasmtime::Result<i32> {
  let memory = caller.data().doors.clone().ok_or_else(|| wasmtime::Error::msg("no doors yet"))?.memory;
  memory.write(caller, usize::try_from(at)?, bytes)?;
  Ok(0)
}

/// The next number of a chain that its start alone decides (splitmix64).
fn draw(chance: &mut u64) -> u64 {
  *chance = chance.wrapping_add(0x9E37_79B9_7F4A_7C15);
  let one = (*chance ^ (*chance >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
  let two = (one ^ (one >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
  two ^ (two >> 31)
}

/// The text of a module, or nothing. A name after @ asks for none: it says which program runs from here on.
async fn library(mut caller: Caller<'_, Host>, name: i32, size: i32) -> wasmtime::Result<i32> {
  let doors = caller.data().doors.clone().ok_or_else(|| wasmtime::Error::msg("no doors yet"))?;
  let (memory, host) = doors.memory.data_and_store_mut(&mut caller);
  let at = usize::try_from(name)?;
  let name = str::from_utf8(memory.get(at..at + usize::try_from(size)?).ok_or_else(|| wasmtime::Error::msg("no such place"))?)?;
  if let Some(program) = name.strip_prefix('@') {
    program.clone_into(&mut host.runs);
    return Ok(0);
  }
  let library = Arc::clone(&host.library);
  let Some(text) = library.get(name) else { return Ok(0) };
  let size = i32::try_from(text.len())?;
  let at = doors.room.call_async(&mut caller, size).await?;
  doors.memory.write(&mut caller, usize::try_from(at)?, text.as_bytes())?;
  Ok(size)
}

#[cfg(test)]
mod tests {
  use super::*;
  use compio::runtime::Runtime;
  use std::env;

  fn texts() -> String {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let text = |name: &str| fs::read_to_string(root.join(name)).unwrap();
    serde_json::to_string(&(text("guest/kernel.py"), text("text/engine.py"), Vec::<(String, String)>::new())).unwrap()
  }

  const ASKED: &str = r#"["prompt","prompt2","int","How many?",[]]"#;

  #[test]
  fn a_heap_goes_on_from_its_image_and_a_loop_is_cut_with_its_name() {
    Runtime::new().unwrap().block_on(async {
      let home = Path::new(&env::var("HOME").unwrap()).join(".cache/furb-v2");
      let mut guest = Guest::new(&home.join("guest"), &home).unwrap();
      let born = guest.boot(&texts()).await.unwrap();
      guest.fuel = 1_000_000_000;

      let mut one = guest.wake(&born, 0).await.unwrap();
      one.step(1.0, 1, r#"["born","mind1","script"]"#.as_bytes()).await.unwrap();
      let image = one.memory().to_vec();
      let answer = r#"["done","reply3",["close(1 + 1)",10],null]"#;
      one.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
      assert!(one.said().starts_with(r#"{"acts": [["reply", "prompt2""#), "{}", one.said());
      one.step(3.0, 4, answer.as_bytes()).await.unwrap();
      assert!(one.said().contains(r#"["close", "prompt2", "prompt2", 2]"#), "{}", one.said());

      let mut two = guest.wake(&image, 0).await.unwrap();
      two.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
      two.step(3.0, 4, answer.as_bytes()).await.unwrap();
      assert!(one.memory() == two.memory(), "the same events gave another memory");

      let mut late = guest.wake(&image, 0).await.unwrap();
      late.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
      late.step(3.5, 4, answer.as_bytes()).await.unwrap();
      assert!(one.memory() != late.memory(), "another time gave the same memory, so the comparison proves nothing");

      let mut cut = guest.wake(&image, 0).await.unwrap();
      cut.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
      let why = cut.step(3.0, 4, r#"["done","reply3",["while True: pass",10],null]"#.as_bytes()).await.unwrap_err();
      assert!(matches!(&why, Stopped::Cut { program, .. } if program == "reply3"), "{why:?}");
    });
  }
}
