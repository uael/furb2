"""unplayed: which lines of the engine, the kernel and the kits does no scene and no random order run? Their number for each text may only fall.

  python3 xtask/check/unplayed.py            what is played, and red when a text has more lines that nothing plays than xtask/check/unplayed.toml allows it
  python3 xtask/check/unplayed.py WORD       each such line of the texts whose name holds this word, such as engine, kernel or a kit
  python3 xtask/check/unplayed.py --keep     writes the numbers of now where they are lower, and those of a new text

It sees what runs under xtask/check/orders.py. A program of a kit is played by its try.py, the window by xtask/check/window.py and Rust by its tests: none of these is counted here.
A line that is played can still be wrong: `mutants.py` says what no law sees in a function."""
# /// script
# requires-python = "==3.15.*"
# [tool.furb.unplayed]
# when = "after"
# on = "mac"
# reads = ["xtask/check/unplayed.py", "xtask/check/unplayed.toml", "xtask/check/orders.py", "crates/furb-agent/text", "crates/furb-agent/interpreter/kernel.py", "kits"]
# ///
import os, sys
if sys.version_info < (3, 15): os.execvp("uv", ["uv", "run", "-q", "--no-project", __file__, *sys.argv[1:]])
import json, multiprocessing, pathlib, tomllib
if os.environ.get("PYTHONHASHSEED") != "0": os.execve(sys.executable, [sys.executable, "-B", *sys.argv], {**os.environ, "PYTHONHASHSEED": "0"})  # as orders.py, so a walk comes again as it was
import orders

KEPT, WALKS = pathlib.Path(__file__).with_name("unplayed.toml"), 250
TEXTS = {"kernel": orders.KERNEL, **{name: text for name, text in orders.TEXTS.items() if name != "beat"}}
seen, told = set(), set()

def ran(code, line):
  seen.add((code.co_filename, line))
  return sys.monitoring.DISABLE  # each line is told once, so the play costs no more than without

def part(given):
  orders.one(given)
  new = seen - told
  told.update(new)
  return new

def lines(text):
  """The lines of a text that hold something to run."""
  todo, found = [orders.plain(text, "a text", "exec", dont_inherit=True)], set()
  while todo: code = todo.pop(); found |= {line for *_, line in code.co_lines() if line}; todo += [one for one in code.co_consts if hasattr(one, "co_lines")]
  return found

def unplayed(texts):
  """For each text the lines that nothing ran."""
  parts = [("scene", "furb", n) for n in range(len(orders.scenes_()))] + [("walk", "furb", n) for n in range(WALKS)]
  see = sys.monitoring; own = see.COVERAGE_ID  # the kernel takes another one for itself
  see.use_tool_id(own, "unplayed"); see.register_callback(own, see.events.LINE, ran); see.set_events(own, see.events.LINE)
  with multiprocessing.get_context("fork").Pool() as pool: every = set().union(*pool.imap_unordered(part, parts, 4))
  see.set_events(own, 0)
  if "--names" in sys.argv: print(sorted({name for name, _ in every if "/" not in name})[:80])
  return {name: sorted(lines(text) - {line for file, line in every if file == FILES.get(name, name)}) for name, text in texts.items()}

FILES = {"engine": "furb"}

def main(words):
  orders.TEXTS["engine"] += "\ndef planted_and_never_called():\n  return 'nothing plays this'\n"
  TEXTS["engine"] = orders.TEXTS["engine"]
  left = unplayed(TEXTS)
  control = left["engine"][-1:] == [len(TEXTS["engine"].splitlines())]
  if control: left["engine"].pop()
  if words:
    for name, those in left.items():
      if words[0] in name: rows = TEXTS[name].splitlines(); print(f"{name}: {len(those)}", *(f"  {n} {rows[n - 1].strip()[:200]}" for n in those), sep="\n")
    return 0
  bounds = tomllib.loads(KEPT.read_text()) if KEPT.exists() else {}
  if "--keep" in sys.argv:
    KEPT.write_text("# The lines of each text that nothing plays, by `python3 xtask/check/unplayed.py --keep`. A number only falls.\n" + "".join(f"{json.dumps(name)} = {min(len(those), bounds.get(name, len(those)))}\n" for name, those in sorted(left.items()) if those))
    return 0
  more = {name: those for name, those in left.items() if len(those) > bounds.get(name, 0)}
  for name, those in more.items(): rows = TEXTS[name].splitlines(); print(f"{name}: nothing plays {len(those)} lines, and {bounds.get(name, 0)} may be so. Give each new one a scene, or take it away:", *(f"  {n} {rows[n - 1].strip()[:160]}" for n in those[:12]), sep="\n")
  if not control: print("the planted function that nothing calls was not seen")
  whole = sum(len(lines(text)) for text in TEXTS.values())
  print(f"{whole} lines in {len(TEXTS)} texts, {sum(map(len, left.values()))} of them played by nothing")
  return bool(more) or not control

if __name__ == "__main__":
  orders.quiet()
  code = main([word for word in sys.argv[1:] if word[0] != "-"])
  sys.stdout.flush(); orders.shutil.rmtree(orders.tempfile.tempdir, ignore_errors=True)
  os._exit(code)
