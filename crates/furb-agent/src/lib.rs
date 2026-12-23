//! Python in a closed box: the place where the program of an agent runs.
//!
//! An *agent* is one model with its living Python. That Python is a usual `CPython`, compiled to WebAssembly and named the *interpreter*. The interpreter
//! has no files, no network, no processes and no clock of its own. An event goes in as JSON, the calls that the agent asks for come out, and
//! nothing else passes.
//!
//! # From a snapshot to a step
//!
//! 1. [`Interpreter::new`] compiles the interpreter once for the whole process.
//! 2. [`Interpreter::boot`] gives the memory of an agent that has heard nothing yet. Such a copy of a memory is a *snapshot*.
//! 3. [`Interpreter::wake`] makes a [`Sandbox`] from a snapshot, and [`Interpreter::open`] from one in a file, which it makes when it is missing.
//!    [`Sandbox::step`] gives it one event after the other, and [`Sandbox::said`] is what it answers.
//! 4. [`Sandbox::memory`] is the whole state of the agent, so a copy of it is the next snapshot.
//!
//! # The same events give the same memory
//!
//! An agent comes back after a restart because its events are played again. For that, each step must do the same as the first time. So the
//! time is a part of the event, and random numbers come from its row, its time and a number of the agent. A step that computes too long is
//! cut after a count of instructions and by no clock, so it is cut at the same place again.

use serde::Deserialize;
use serde_json::value::RawValue;
use std::path::Path;

mod exports;
mod fault;
mod sandbox;
mod host;

/// The compiled interpreter, from which each sandbox is made.
pub struct Interpreter(host::Interpreter);

/// What [`Interpreter::open`] makes a sandbox from.
pub struct Start<'a> {
  /// The file of the snapshot. Its name must change with `texts` and with [`Interpreter::name`].
  pub snapshot: &'a Path,
  /// The texts that the snapshot comes from, as [`Interpreter::boot`] takes them.
  pub texts: &'a str,
  /// The bytes for which the memory has room at least, so that [`Sandbox::put`] can bring back what stood after the snapshot.
  pub size: usize,
  /// The number of the agent from which its random numbers come.
  pub chance: i64,
}

/// The living Python of one agent.
pub struct Sandbox(sandbox::Sandbox);

/// Why no interpreter or sandbox can be made, in words for a person.
#[derive(Debug, thiserror::Error)]
#[error("{0}")]
pub struct Fault(String);

/// What one step says. Each part is the text as it stands in the answer, so reading it copies nothing.
#[derive(Clone, Copy, Debug, Deserialize)]
pub struct Said<'a> {
  /// The calls that the agent asks for: a JSON array with one array for each, which begins with its kind.
  #[serde(borrow)]
  pub calls: &'a RawValue,
  /// What each open ask of the agent waits for, as JSON.
  #[serde(borrow)]
  pub waits: &'a RawValue,
  /// The program and its line that asked for each call, such as `reply3:12`: a JSON array in the order of `calls`. A snapshot from an older
  /// furb gives none.
  #[serde(borrow, default)]
  pub lines: Option<&'a RawValue>,
  /// When its next timer is due, in seconds since 1970.
  pub clock: Option<f64>,
}

/// Why a step gave no answer. The sandbox is of no use after it: take the last snapshot again.
#[derive(Clone, Debug, thiserror::Error)]
pub enum Stopped {
  /// The step computed too long, or its memory or its stack was full.
  #[error("its step was cut: {why}")]
  Cut {
    /// The call whose program ran, such as `reply3`.
    program: String,
    /// What was too much.
    why: String,
  },
  /// The engine of the agent itself failed, with this traceback.
  #[error("it raised: {0}")]
  Raised(String),
}

/// Compiles the interpreter in `folder` for the machine `target`, such as `aarch64-unknown-linux-gnu`, and puts the result beside it.
///
/// A release does this once, so that the first start on such a machine need not compile for seconds.
pub fn compile(folder: &Path, target: &str) -> Result<(), Fault> {
  host::compile(folder, target)
}

impl Interpreter {
  /// Takes the interpreter in `folder`, already compiled when [`compile`] ran there. Else it compiles it, and keeps the result in `cache` for
  /// the next start.
  pub fn new(folder: &Path, cache: &Path) -> Result<Self, Fault> {
    host::Interpreter::new(folder, cache).map(Self)
  }

  /// A short name that changes with each build of the interpreter. A snapshot fits only the interpreter that made it, so keep this name with it.
  pub fn name(&self) -> &str {
    self.0.name()
  }

  /// The snapshot of an agent that has heard nothing yet. `texts` is the JSON `[kernel, engine, [[name, text], ...]]`, with one pair for each kit.
  pub async fn boot(&self, texts: &str) -> Result<Vec<u8>, Fault> {
    self.0.boot(texts).await
  }

  /// A sandbox that goes on from a snapshot. `chance` is the number of the agent from which its random numbers come.
  pub async fn wake(&self, snapshot: &[u8], chance: i64) -> Result<Sandbox, Fault> {
    self.0.wake(snapshot, chance).await.map(Sandbox)
  }

  /// A sandbox that goes on from the snapshot in a file, which is read straight into its memory.
  ///
  /// The file is only a cache. When it is missing or damaged, the snapshot is made again, as [`Interpreter::boot`] does, and kept there.
  pub async fn open(&self, from: &Start<'_>) -> Result<Sandbox, Fault> {
    self.0.open(from).await.map(Sandbox)
  }
}

impl Sandbox {
  /// Lets the agent hear one event, a JSON array, with the time and the row that the log gave it. [`Sandbox::said`] then gives its answer.
  ///
  /// It gives way to other work on its thread again and again, also while the program of the agent computes.
  pub async fn step(&mut self, now: f64, row: i64, event: &[u8]) -> Result<(), Stopped> {
    self.0.step(now, row, event).await
  }

  /// The answer to the last event. It stands in the memory of the agent until the next step.
  pub fn said(&self) -> Result<Said<'_>, Stopped> {
    self.0.said()
  }

  /// Puts saved bytes back at their place in the memory.
  pub fn put(&mut self, at: usize, bytes: &[u8]) -> Result<(), Fault> {
    self.0.put(at, bytes)
  }

  /// The whole memory of the agent.
  pub fn memory(&self) -> &[u8] {
    self.0.memory()
  }

  /// The same sandbox with another limit of a step, counted in instructions of the interpreter.
  #[must_use]
  pub fn with_fuel(self, fuel: u64) -> Self {
    Self(self.0.with_fuel(fuel))
  }
}
