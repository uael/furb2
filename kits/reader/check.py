"""A press on a link to a text opens it in the window, and never the program of the system."""
SAID = "The plan is [the plan](docs/plan.md:61), the code `src/door.py:90`, the old one [the old plan](docs/old.md), and [the drawing](docs/drawing.pdf)."

def reads_here(w):
  """Markdown opens at the line of its link, a link in it leads on, the wheel and the keys read all of it, and esc leads back to his draft. Only o and what is no text start a program."""
  import os
  tools, opened = w.base / "tools", w.base / "opened"
  tools.mkdir()
  for one in "open", "xdg-open": (tools / one).write_text(f'#!/bin/sh\necho "$1" >> {opened}\n'); (tools / one).chmod(0o755)
  for name, said in {"docs/plan.md": "# Plan of the garden\n\n" + "\n\n".join(f"Bed **{n}** gets water." for n in range(2, 100)) + "\n\nSee [the pump](pump.toml) last.\n",
    "docs/pump.toml": "[pump]\n\nlitres = 40\n", "docs/drawing.pdf": "no text", "src/door.py": "\n".join(f"def door{n}(): return {n}" for n in range(1, 200))}.items():
    (w.room / name).parent.mkdir(exist_ok=True); (w.room / name).write_text(said)
  w.until("to main +script"); w.kill(); w.daemon()
  w.env = {**w.env, "PATH": f"{tools}:{os.environ['PATH']}"}; w.open()
  w.until("to main +script"); w.type("go\r"); w.until("The plan is"); w.until("Done"); w.type("half a thought"); w.until("half a thought")
  w.press(*w.find("the plan")); w.until("plan.md  docs"); w.until("Bed 31 gets water"); w.shown("reads_here"); assert "**" not in w.text() and "Bed 3 gets" not in w.text(), w.text()
  w.point(20, 9, 65); w.until(r"\A(?![\s\S]*Bed 26 gets)"); w.type("\x1b[H"); w.until("Plan of the garden"); w.type("\x1b[F"); w.until("Bed 99 gets water"); w.until(r"plan.md  docs  100%"); assert "more row" not in w.text(), w.text()
  w.press(*w.find("the pump")); w.until("pump.toml  docs"); w.until(r"1  \[pump\].*\n.*\b2\b.*\n.*3  litres = 40"); w.type("\x1b"); w.until("Bed 99 gets water")
  w.type("\x1b"); w.until("The plan is"); w.until("half a thought")
  w.press(*w.find("src/door")); w.until("90  def door90"); w.shown("reads_code"); w.type("\x1b"); w.until("The plan is")
  w.press(*w.find("the old plan")); w.until("old.md is not there"); w.type("\x1b"); w.until("The plan is"); w.until("half a thought")
  assert not opened.exists(), f"a program of the system got {opened.read_text()}"
  w.press(*w.find("the drawing")); told(w, opened, "docs/drawing.pdf")
  w.press(*w.find("src/door")); w.until("90  def door90"); w.type("o"); told(w, opened, "src/door.py")

def told(w, opened, path):
  for _ in range(200):
    if opened.exists() and opened.read_text().strip().endswith(path): return
    w.read(0.05)
  raise AssertionError(f"no program got {path}: {opened.exists() and opened.read_text()}")

WINDOWS = {"reads_here": (f"me.went = getattr(me, 'went', 0) + 1\nsay({SAID!r})\nsay('Done')", reads_here)}
WINDOW_PLANTS = {"reads_here": ('if "://" in path or not is_text(path): return False', "return False")}
