//! counts: what one key takes from the global allocator, from its input to the page.
#![cfg(test)]
use super::*;
use crate::count;
use unicode_segmentation::UnicodeSegmentation as _;
use unicode_width::UnicodeWidthStr as _;

/// Three calls of wasmtime, one for each socket of the interpreter, and what `serde_json` takes to follow brackets and escapes. None is our own.
const KEY: u64 = 13;

/// A room whose unit is a column, and the widths of its signs, as a terminal has them.
pub(super) fn columns(wide: usize, high: usize) -> Room {
  Room { wide, high, column: 1, row: 1, cell: None }
}

pub(super) fn measure(text: &str, _: u16, tell: &mut dyn FnMut(&str, u16)) {
  text.graphemes(true).for_each(|sign| tell(sign, sign.width().try_into().map_or(2, |wide: u16| wide.min(2))));
}

/// The widgets of a window and its painter, with no terminal and no session.
struct Parts {
  sandbox: Sandbox,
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
    let arena = &self.bump;
    mem::swap(&mut self.next, &mut self.events);
    if !typed.is_empty() {
      self.events.add(&("type", typed)).unwrap();
    }
    self.row += 1;
    block_on(self.sandbox.step(1e9, self.row, self.events.whole())).unwrap();
    self.events.0.clear();
    let said = self.sandbox.said().unwrap();
    for (kind, one, _) in serde_json::from_str::<Vec<Ask>>(arena.alloc_str(said.calls.get())).unwrap() {
      if kind.get() == "\"theme\"" {
        self.painter.dress(Tree::of(one.get(), arena).unwrap());
      }
    }
    let size = self.painter.frame(Tree::of(arena.alloc_str(said.waits.get()), arena).unwrap(), (columns(100, 30), &mut measure), arena).unwrap().cells.len();
    if let Some(news) = self.painter.news() {
      self.next.first(news);
    }
    size
  }
}

#[test]
fn a_key() {
  let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
  let home = Path::new(&env::var("HOME").unwrap()).join(".cache/furb-v2");
  let text = |name: &str| fs::read_to_string(root.join(name)).unwrap();
  let interpreter = Interpreter::new(&home.join("interpreter"), &home).unwrap();
  let mut own: Vec<_> = fs::read_dir(root.join("crates/furb-client/widgets")).unwrap().map(|one| one.unwrap().path()).filter(|path| path.extension().is_some_and(|end| end == "py")).collect();
  own.sort();
  let mut widgets = text("crates/furb-client/widgets/widgets.py");
  for path in own {
    let name = path.file_name().unwrap().to_str().unwrap();
    if !["kernel.py", "window.py", "widgets.py"].contains(&name) {
      for part in ["\u{c}", name, "\n", &fs::read_to_string(&path).unwrap()] {
        widgets += part;
      }
    }
  }
  let base = json!([text("crates/furb-agent/interpreter/kernel.py") + &text("crates/furb-client/widgets/kernel.py"), text("crates/furb-client/widgets/window.py"), [("furb", widgets)]]).to_string();
  let path = env::temp_dir().join(format!("furb-client-counts-{}", process::id()));
  let sandbox = block_on(interpreter.open(&Start { memory: None, snapshot: &path, texts: &base, chance: 0 })).unwrap();
  fs::remove_file(&path).unwrap();
  let mut parts = Parts { sandbox, painter: Painter::default(), row: 0, bump: Bump::new(), next: Events::default(), events: Events::default() };
  parts.next.add(&("open", json!({"id": "x", "folder": "~/room", "zone": "+0000", "width": 100, "height": 30}), ())).unwrap();
  parts.step("");
  for n in 1..=200 {
    let entry = json!({"n": n, "agent": "main", "row": n, "cause": 0, "at": 1e9, "said": ["message", "@bob", "@people", "", format!("thing **{n}** of many")], "undone": null});
    parts.next.add(&("line", json!({"entry": entry}))).unwrap();
  }
  parts.step("");
  for _ in 0..32 {
    parts.step("x");
  }
  let (before, mut size) = (count::begin(true), 0);
  for _ in 0..32 {
    size += parts.step("y");
  }
  let calls = before.told("key", 32);
  println!("  key: {} cells a round go to the face, and {} stand in its arena", size / 32, parts.bump.allocated_bytes());
  assert!(size > 0, "a key drew nothing");
  count::held("key", calls, KEY);
}
