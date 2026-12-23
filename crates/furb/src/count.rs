//! count: what reaches the global allocator, so that a test can bound it. It counts for each thread, since the tests share a process.
#![expect(clippy::disallowed_types, reason = "an allocator is reached through a shared reference, and each value here is that of one thread")]
use std::{alloc::{GlobalAlloc, Layout, System}, backtrace::Backtrace, cell::{Cell, RefCell}, collections::BTreeMap, env};

struct Counted;

#[global_allocator]
static ALL: Counted = Counted;

/// Calls of the global allocator, and the bytes that they asked for.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct Count {
  pub(crate) calls: u64,
  pub(crate) bytes: u64,
}

thread_local! {
  static COUNT: Cell<Count> = const { Cell::new(Count { calls: 0, bytes: 0 }) };
  static TRACED: Cell<bool> = const { Cell::new(false) };
  static FOUND: RefCell<Vec<(usize, Backtrace)>> = const { RefCell::new(Vec::new()) };
}

fn note(size: usize) {
  let before = COUNT.try_with(Cell::get).unwrap_or_default();
  if TRACED.try_with(|traced| traced.replace(false)) == Ok(true) {
    FOUND.with_borrow_mut(|found| found.push((size, Backtrace::force_capture())));
    TRACED.set(true);
  }
  // What the trace took itself counts for nothing.
  let _ended = COUNT.try_with(|count| count.set(Count { calls: before.calls + 1, bytes: before.bytes + size as u64 }));
}

// SAFETY: each call goes to the allocator of the system with the same words, and counting changes none of them.
#[expect(unsafe_code, reason = "an allocator is an unsafe trait")]
unsafe impl GlobalAlloc for Counted {
  unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
    note(layout.size());
    // SAFETY: the caller keeps the rules of `alloc`.
    unsafe { System.alloc(layout) }
  }

  unsafe fn alloc_zeroed(&self, layout: Layout) -> *mut u8 {
    note(layout.size());
    // SAFETY: the caller keeps the rules of `alloc_zeroed`.
    unsafe { System.alloc_zeroed(layout) }
  }

  unsafe fn realloc(&self, at: *mut u8, layout: Layout, size: usize) -> *mut u8 {
    note(size);
    // SAFETY: the caller keeps the rules of `realloc`.
    unsafe { System.realloc(at, layout, size) }
  }

  unsafe fn dealloc(&self, at: *mut u8, layout: Layout) {
    // SAFETY: the caller keeps the rules of `dealloc`.
    unsafe { System.dealloc(at, layout) }
  }
}

pub(crate) fn now() -> Count {
  COUNT.get()
}

impl Count {
  /// What this thread took since then.
  pub(crate) fn since(self) -> Self {
    let now = now();
    Self { calls: now.calls - self.calls, bytes: now.bytes - self.bytes }
  }
}

/// Keep where each call comes from until `told`, when `FURB_TRACE` is set.
pub(crate) fn trace() {
  TRACED.set(env::var_os("FURB_TRACE").is_some());
}

/// So many places are told. An open has some 200, and the first of them make most of its calls.
const MOST: usize = 40;

/// Print the lines of furb that reached the allocator most, through which crate, how often and for how many bytes, for so many rounds.
pub(crate) fn told(name: &str, rounds: u64) {
  TRACED.set(false);
  let mut places: BTreeMap<String, (u64, usize)> = BTreeMap::new();
  for (size, trace) in FOUND.take() {
    let said = trace.to_string();
    let lines: Vec<&str> = said.lines().map(str::trim).collect();
    let own = lines.iter().position(|line| line.split_once(": ").is_some_and(|(_, name)| name.trim_start_matches('<').starts_with("furb") && !name.contains("furb::count::"))).unwrap_or(lines.len() - 1);
    let through = lines[..own].iter().rev().filter_map(|line| line.split_once(": ").filter(|(at, _)| at.parse::<u32>().is_ok())).map(|(_, name)| name.trim_start_matches('<').split("::").next().unwrap_or(name)).find(|name| !["core", "std", "alloc", "__rustc", "furb"].contains(name) && !name.contains([' ', '[', '(', '&'])).unwrap_or("");
    let place = lines.get(own + 1).map_or("", |line| line.rsplit("crates/").next().unwrap_or(line).trim_start_matches("at ./src/"));
    let one = places.entry(format!("{place:<28} {through}")).or_default();
    *one = (one.0 + 1, one.1 + size);
  }
  let mut places: Vec<_> = places.into_iter().collect();
  places.sort_by_key(|(_, (calls, _))| u64::MAX - calls);
  for (place, (calls, bytes)) in places.iter().take(MOST) {
    println!("  {name} {:>5}.{:02} calls {:>9} bytes  {place}", calls / rounds, calls * 100 / rounds % 100, *bytes as u64 / rounds);
  }
  if let Some(rest) = places.get(MOST..).filter(|rest| !rest.is_empty()) {
    println!("  {name} {} more places with {} calls", rest.len(), rest.iter().map(|(_, (calls, _))| calls).sum::<u64>() / rounds);
  }
}

/// How far a count may stand below its bound.
const LOOSE: u64 = 3;

/// Hold a count to its bound, from both sides: under a loose bound the next needless copy passes.
pub(crate) fn held(name: &str, calls: u64, bound: u64) {
  assert!(calls <= bound, "a {name} takes {calls} calls of the global allocator, and {bound} at most: FURB_TRACE=1 tells where");
  assert!(calls + LOOSE >= bound, "a {name} takes {calls} calls of the global allocator, so its bound of {bound} is loose: set it to {}", calls + 1);
}

#[cfg(test)]
mod tests {
  use super::*;

  #[test]
  fn each_call_counts_and_what_keeps_its_room_does_not() {
    let mut kept = String::with_capacity(64);
    let before = now();
    kept.push_str("sixty-four bytes hold this");
    assert_eq!(before.since(), Count::default());
    let more = kept.clone();
    assert_eq!(before.since(), Count { calls: 1, bytes: more.len() as u64 });
  }
}
