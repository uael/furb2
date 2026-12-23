"""lines: can one person read the Rust of furb? It counts every line, those of tests and comments too, and holds up to 10,000 of them.

  python3 -B check/lines.py

The control counts a tree with one line too many."""
import pathlib, sys, tempfile

ROOT, MOST = pathlib.Path(__file__).resolve().parent.parent, 10_000

def count(root): return {str(p.relative_to(root)): len(p.read_text().splitlines()) for p in sorted(root.glob("crates/**/*.rs")) if "target" not in p.relative_to(root).parts}
def past(files): return not files or sum(files.values()) > MOST

files = count(ROOT)
with tempfile.TemporaryDirectory() as other:
  one = pathlib.Path(other) / "crates/a/src/a.rs"
  one.parent.mkdir(parents=True); one.write_text("//\n" * (MOST + 1))
  seen = past(count(pathlib.Path(other)))
if not seen: print("FAULT the control is not seen")
print(f"{'FAULT ' * past(files)}{sum(files.values())} lines of Rust in {len(files)} files, of {MOST} at most, the longest {max(files, key=files.get)} with {max(files.values())}")
sys.exit(past(files) or not seen)
