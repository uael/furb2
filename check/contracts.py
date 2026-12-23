"""contracts.py: a person who opens a crate at its lib.rs finds all that the crate offers there, and nothing that does the work.

  uv run --no-project --with tree-sitter --with tree-sitter-rust python check/contracts.py

With --uses and the path of a file, it tells what that module lets others reach, and each line that does: read it before you give a crate its contract.

A contract is the lib.rs of a crate, and the file of each `pub mod` in one. These rules hold in each crate with a lib.rs:
- hidden: a plain `pub` stands only in a contract. Elsewhere it is `pub(crate)` or less.
- passed on: no `pub use` in a contract brings an item from a module of its own crate.
- works: a function in a contract is one expression that calls, reads a field or builds a value. It holds no branch, loop, closure or statement.
- unused: another crate names each public item, or a public item that is used names it in its signature.

`unused` compares names alone, so it misses an item whose name another crate uses for another thing.
Each rule has a planted fault that it must see, and a good crate in which it must see none. It exits 1 on a fault."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["tree-sitter", "tree-sitter-rust"]
# [tool.furb.contracts]
# when = "change"
# reads = ["crates"]
# ///
import pathlib, sys
import tree_sitter, tree_sitter_rust

ROOT = pathlib.Path(__file__).resolve().parent.parent
PARSER = tree_sitter.Parser(tree_sitter.Language(tree_sitter_rust.language()))
WORK = {"let_declaration", "expression_statement", "if_expression", "match_expression", "for_expression", "while_expression", "loop_expression",
  "closure_expression", "macro_invocation", "binary_expression", "unsafe_block", "async_block", "assignment_expression", "function_item"}
NAMES = {"identifier", "type_identifier", "field_identifier", "shorthand_field_identifier"}

def walk(node):
  yield node
  for child in node.children: yield from walk(child)

def text(node): return node.text.decode()

def public(node): return any(child.type == "visibility_modifier" and text(child) == "pub" for child in node.children)

def name(node): return text(node.child_by_field_name("name") or node)

def tested(node):
  """Whether an item stands under #[cfg(test)]."""
  before = node.prev_named_sibling
  while before and before.type in ("attribute_item", "line_comment"):
    if "cfg(test)" in text(before): return True
    before = before.prev_named_sibling
  return False

def modules(path, tree):
  """The public modules that a contract declares, each as the file that holds it."""
  folder = path.parent if path.name == "lib.rs" else path.with_suffix("")
  return [folder / f"{name(node)}.rs" for node in tree.children if node.type == "mod_item" and public(node)]

def contracts(files):
  found, todo = [], [path for path in files if path.name == "lib.rs"]
  while todo:
    if (path := todo.pop()) in files:
      found.append(path)
      todo += modules(path, files[path])
  return found

def offered(tree):
  """Each public item of a contract with the names in its signature. The variants of a public enum are public too."""
  for node in walk(tree):
    if public(node) and node.type not in ("mod_item", "use_declaration") and node.child_by_field_name("name"):
      body = node.child_by_field_name("body") if node.type == "function_item" else None
      yield node, {text(n) for child in node.children if child != body for n in walk(child) if n.type in NAMES and n != node.child_by_field_name("name")}
      if node.type == "enum_item": yield from ((variant, set()) for variant in walk(node) if variant.type == "enum_variant")

def faults(crates):
  """The faults of these crates, each a name with its files as texts by their path."""
  trees = {crate: {path: PARSER.parse(code.encode()).root_node for path, code in files.items()} for crate, files in crates.items()}
  named = {crate: {text(n) for tree in files.values() for n in walk(tree) if n.type in NAMES} for crate, files in trees.items()}
  told = []
  for crate, files in trees.items():
    shown = contracts(files)
    if not shown: continue  # a program has no contract: nobody calls it
    others = set().union(*(names for other, names in named.items() if other != crate))
    items = [(path, node, signature) for path in shown for node, signature in offered(files[path])]
    used = {name(node) for _, node, _ in items} & others
    while more := {n for _, node, signature in items if name(node) in used for n in signature} & {name(node) for _, node, _ in items} - used: used |= more
    told += [f"unused: {path}:{node.start_point.row + 1}: no other crate names {name(node)}" for path, node, _ in items if name(node) not in used]
    for path, tree in files.items():
      if path not in shown:
        told += [f"hidden: {path}:{node.start_point.row + 1}: {text(node).splitlines()[0]}" for node in walk(tree) if public(node)]
        continue
      own = {"crate", "self", "super"} | {name(node) for node in tree.children if node.type == "mod_item"}
      for node in walk(tree):
        if node.type == "use_declaration" and public(node) and text(node.child_by_field_name("argument")).split("::")[0].strip("{ ") in own:
          told.append(f"passed on: {path}:{node.start_point.row + 1}: {text(node)}")
        if node.type == "function_item" and not tested(node.parent.parent if node.parent.type == "declaration_list" else node):
          body = node.child_by_field_name("body")
          works = [n for n in walk(body) if n.type in WORK] or len([n for n in body.named_children if "comment" not in n.type]) > 1
          if works: told.append(f"works: {path}:{node.start_point.row + 1}: fn {name(node)}")
  return told

GOOD = {
  "a": {"lib.rs": "mod work;\npub struct End { pub code: i32 }\nimpl End { pub fn well(&self) -> bool { work::well(self) } pub fn new() -> Self { Self { code: 0 } } }\npub async fn run(at: &str) -> End { work::run(at).await }\n#[cfg(test)]\nmod tests { fn one() { let a = 1; assert_eq!(a, 1); } }",
    "work.rs": "pub(crate) fn run(at: &str) -> End { let a = 1; End { code: a } }"},
  "b": {"main.rs": "fn main() { let end = a::run(\"x\"); if end.code == 0 && end.well() { End::new(); } }"},
}
PLANTS = {
  "hidden": ("a", "work.rs", "impl End { pub fn hid(&self) {} }"),
  "passed on": ("a", "lib.rs", "pub use work::run as well;"),
  "works": ("a", "lib.rs", "pub fn well(a: i32) -> i32 { if a > 0 { work::a() } else { work::b() } }"),
  "unused": ("a", "lib.rs", "pub fn alone() { work::alone() }"),
}

def texts(crates): return {crate: {pathlib.Path(crate, path): code for path, code in files.items()} for crate, files in crates.items()}

def uses(path):
  """What a module lets others of its crate reach, each item with its signature and the lines that seem to use it: what its contract must hold once it is a crate."""
  crate = next(folder for folder in path.parents if folder.name == "src")
  files = {one: PARSER.parse(code) for one in sorted(crate.rglob("*.rs")) if path.stem.encode() in (code := one.read_bytes()) and one != path and not one.is_relative_to(path.with_suffix(""))}
  for node in walk(PARSER.parse(path.read_bytes()).root_node):
    if not any(child.type == "visibility_modifier" for child in node.children) or node.type in ("use_declaration", "mod_item"): continue
    body, rows = node.child_by_field_name("body"), []
    ways = {"field_declaration": ("field_expression", "field_initializer", "field_pattern"), "function_item": ("field_expression", "scoped_identifier", "use_list", "call_expression")}.get(node.type)
    for one, tree in files.items():
      found = sorted({n.start_point.row + 1 for n in walk(tree.root_node) if n.type in NAMES and text(n) == name(node) and (not ways or n.parent.type in ways)})
      if found: rows.append(f"{one.relative_to(crate)} " + " ".join(map(str, found[:12])))
    print(f"{node.start_point.row + 1}: " + " ".join(text(node)[:body.start_byte - node.start_byte if body else None].split())[:200], *rows, sep="\n    ")


def main():
  told = [f"NOT GOOD: {fault}" for fault in faults(texts(GOOD))]
  for rule, (crate, path, code) in PLANTS.items():
    seen = faults(texts({**GOOD, crate: {**GOOD[crate], path: GOOD[crate][path] + "\n" + code}}))
    if len(seen) != 1 or not seen[0].startswith(rule + ":"): told.append(f"NOT SEEN: {rule}: {seen}")
  crates = {folder.name: {path.relative_to(ROOT): path.read_text() for path in sorted((folder / "src").rglob("*.rs"))} for folder in sorted((ROOT / "crates").iterdir()) if folder.is_dir()}
  shown = [crate for crate, files in crates.items() if any(path.name == "lib.rs" for path in files)]
  if not shown: told.append("no crate has a contract")
  told += faults(crates)
  print(*told[:40], f"{len(shown)} contracts of {len(crates)} crates, {len(PLANTS)} planted faults, {len(told)} faults", sep="\n")
  return bool(told)

if __name__ == "__main__": sys.exit(uses(pathlib.Path(sys.argv[2]).resolve()) if "--uses" in sys.argv else main())
