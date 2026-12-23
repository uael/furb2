//! counts: what one key takes from the global allocator, from its bytes to the bytes of the frame.
use super::*;
use crate::count;

/// Three calls of wasmtime, one for each door of the guest, and what `serde_json` takes to follow brackets and escapes. None is our own.
const KEY: u64 = 20;

/// The parts of a window and its painter, with no terminal and no session.
struct Parts {
  heap: Heap,
  painter: Painter,
  row: i64,
  bump: Bump,
  next: Events,
  events: Events,
}

impl Parts {
  /// As `Window::step` does it.
  fn step(&mut self, typed: &str) -> usize {
    self.bump.reset();
    let arena = Arena::of(&self.bump);
    mem::swap(&mut self.next, &mut self.events);
    if !typed.is_empty() {
      self.events.add(&("type", typed)).unwrap();
    }
    self.row += 1;
    whole(self.heap.step(1e9, self.row, self.events.whole())).unwrap();
    self.events.0.clear();
    let said = Said::of(arena.copy(self.heap.said())).unwrap();
    for act in each(said.acts.get(), arena).unwrap() {
      let words = each(act, arena).unwrap();
      if words[0] == "\"theme\"" {
        self.painter.dress(Tree::of(words[1], arena).unwrap());
      }
    }
    let size = self.painter.frame(Tree::of(said.waits.get(), arena).unwrap(), (100, 30), arena).unwrap().len();
    if let Some(news) = self.painter.news() {
      self.next.made(&[news]);
    }
    size
  }
}

#[test]
fn a_key() {
  let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
  let home = Path::new(&env::var("HOME").unwrap()).join(".cache/furb-v2");
  let text = |name: &str| fs::read_to_string(root.join(name)).unwrap();
  let guest = Guest::new(&home.join("guest"), &home).unwrap();
  let base = json!([text("guest/kernel.py") + &text("window/kernel.py"), text("window/window.py"), []]).to_string();
  let heap = whole(guest.wake(&whole(guest.boot(&base)).unwrap(), 0)).unwrap();
  let mut parts = Parts { heap, painter: Painter::default(), row: 0, bump: Bump::new(), next: Events::default(), events: Events::default() };
  parts.next.add(&("open", json!({"who": "ada", "id": "x", "folder": "~/room", "offset": 0, "width": 100, "height": 30}), ())).unwrap();
  parts.next.add(&("kit", "furb", text("window/parts.py"))).unwrap();
  parts.step("");
  for n in 1..=200 {
    let fact = json!({"n": n, "mind": "main", "row": n, "cause": 0, "at": 1e9, "said": ["say", "@bob", "@people", "", format!("thing **{n}** of many")], "cut": null});
    parts.next.add(&("line", json!({"fact": fact}))).unwrap();
  }
  parts.step("");
  for _ in 0..32 {
    parts.step("x");
  }
  count::trace();
  let (before, mut size) = (count::now(), 0);
  for _ in 0..32 {
    size += parts.step("y");
  }
  let took = before.since();
  count::told("key", 32);
  println!("key: {} calls and {} bytes a round, with {} bytes for the terminal and {} in its arena", took.calls / 32, took.bytes / 32, size / 32, parts.bump.allocated_bytes());
  assert!(size > 0 && took.calls / 32 <= KEY, "a key takes more than {KEY} calls: FURB_TRACE=1 tells where");
}
