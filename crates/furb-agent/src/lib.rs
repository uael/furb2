//! Python in a closed box: the place where the program of a mind runs.
//!
//! A *mind* is one model with its living Python. That Python is a usual `CPython`, compiled to WebAssembly and named the *guest*. The guest
//! has no files, no network, no processes and no clock of its own. An event goes in as JSON, the acts that the mind asks for come out, and
//! nothing else passes.
//!
//! # From an image to a step
//!
//! 1. [`Guest::new`] compiles the guest once for the whole process.
//! 2. [`Guest::boot`] gives the memory of a mind that has heard nothing yet. Such a copy of a memory is an *image*.
//! 3. [`Guest::wake`] makes a [`Heap`] from an image, and [`Heap::step`] gives it one event after the other.
//! 4. [`Heap::memory`] is the whole state of the mind, so a copy of it is the next image.
//!
//! # The same events give the same memory
//!
//! A mind comes back after a restart because its events are played again. For that, each step must do the same as the first time. So the
//! time is a part of the event, and random numbers come from its row, its time and a number of the mind. A step that computes too long is
//! cut after a count of instructions and by no clock, so it is cut at the same place again.

use serde::Deserialize;
use serde_json::{Value, value::RawValue};
use std::path::Path;

mod doors;
mod fault;
mod heap;
mod host;

/// The compiled guest, from which each heap is made.
pub struct Guest(host::Guest);

/// The living Python of one mind.
pub struct Heap(heap::Heap);

/// Why no guest or heap can be made, in words for a person.
#[derive(Debug, thiserror::Error)]
#[error("{0}")]
pub struct Fault(String);

/// What one step says.
#[derive(Debug, Deserialize)]
pub struct Said {
  /// The acts that the mind asks for, each a JSON array that begins with its kind.
  pub acts: Vec<Box<RawValue>>,
  /// The program and its line that asked for each act, such as `reply3:12`. An image from an older furb gives none.
  #[serde(default)]
  pub lines: Vec<Option<String>>,
  /// What each open prompt of the mind waits for.
  pub waits: Value,
  /// When its next timer is due, in seconds since 1970.
  pub clock: Option<f64>,
}

/// Why a step gave no answer. The heap is of no use after it: take the last image again.
#[derive(Debug)]
pub enum Stopped {
  /// The step computed too long, or its memory or its stack was full.
  Cut {
    /// The act whose program ran, such as `reply3`.
    program: String,
    /// What was too much.
    why: String,
  },
  /// The engine of the mind itself failed, with this traceback.
  Raised(String),
}

/// Compiles the guest in `folder` for the machine `target`, such as `aarch64-unknown-linux-gnu`, and puts the result beside it.
///
/// A release does this once, so that the first start on such a machine need not compile for seconds.
pub fn compile(folder: &Path, target: &str) -> Result<(), Fault> {
  host::compile(folder, target)
}

impl Guest {
  /// Takes the guest in `folder`, already compiled when [`compile`] ran there. Else it compiles it, and keeps the result in `cache` for
  /// the next start.
  pub fn new(folder: &Path, cache: &Path) -> Result<Self, Fault> {
    host::Guest::new(folder, cache).map(Self)
  }

  /// A short name that changes with each build of the guest. An image fits only the guest that made it, so keep this name with it.
  pub fn name(&self) -> &str {
    self.0.name()
  }

  /// The image of a mind that has heard nothing yet. `texts` is the JSON `[kernel, engine, [[name, text], ...]]`, with one pair for each kit.
  pub async fn boot(&self, texts: &str) -> Result<Vec<u8>, Fault> {
    self.0.boot(texts).await
  }

  /// A heap that goes on from an image. `chance` is the number of the mind from which its random numbers come.
  pub async fn wake(&self, image: &[u8], chance: i64) -> Result<Heap, Fault> {
    self.0.wake(image, chance).await.map(Heap)
  }
}

impl Heap {
  /// Lets the mind hear one event, a JSON array, with the time and the row that the log gave it.
  ///
  /// It gives way to other work on its thread again and again, also while the program of the mind computes.
  pub async fn step(&mut self, now: f64, row: i64, event: &str) -> Result<Said, Stopped> {
    self.0.step(now, row, event).await
  }

  /// The whole memory of the mind.
  pub fn memory(&self) -> &[u8] {
    self.0.memory()
  }

  /// The same heap with another limit of a step, counted in instructions of the guest.
  #[must_use]
  pub fn with_fuel(self, fuel: u64) -> Self {
    Self(self.0.with_fuel(fuel))
  }
}
