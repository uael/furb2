"""places: does each planted fault still find the lines that it changes, and is what it leaves a program? A change of those lines leaves the check that plants there red, at GitHub, hours later and for somebody else: four of 25 red checks were that on one day.

  uv run -q --no-project xtask/check/places.py

It plays nothing. It reads the planted faults of hands.py, of orders.py and of each check.py and try.py of a kit, for its agent and for its window, and the lines on which the questions of aware.toml rest, and says which place stands no more, or more than once, and which fault only leaves words that no Python reads, so that its check is red for another reason.
Its control reads every file as empty and then twice, and must miss each place both times, and it puts an open bracket at some places."""
# /// script
# requires-python = "==3.15.*"
# [tool.furb.places]
# when = "change"
# reads = ["crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-client/widgets", "kits", "xtask/check/hands", "xtask/check/hands.py", "xtask/check/orders.py", "xtask/check/aware.toml"]
# lands = ["crates/furb-agent/*.py", "crates/furb-client/widgets/*.py", "kits/*.py", "xtask/check/hands/*.py", "xtask/check/hands.py", "xtask/check/orders.py", "xtask/check/aware.toml"]
# ///
import ast, functools, pathlib, re, sys, tomllib

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "xtask/check"))
import hands, orders

def places():
  """Each planted fault: who plants it, its name, the text in which it stands, the lines, and what takes their place."""
  for law, _, plant in hands.LAWS:
    for path, pairs in plant.items():
      for old, new in pairs: yield "hands.py", law.__name__, path, old, new
  for kind, plants in ("kernel", orders.KERNEL_PLANTS), ("engine", orders.PLANTS):
    for name, old, new in plants: yield "orders.py", name, kind, old, new
  for kit, check in orders.CHECKS.items():
    for name, old, new in getattr(check, "PLANTS", []): yield f"the agent of {kit}", name, kit, old, new
    for name, plant in getattr(check, "WINDOW_PLANTS", {}).items(): yield f"the window of {kit}", name, f"kits/{kit}/{(*plant, 'window.py')[2]}", plant[0], plant[1]
  for path in sorted((ROOT / "kits").glob("*/try.py")):  # (case, file beside it, old, new). It is read and never run, since it wants packages of its own
    for node in ast.walk(ast.parse(path.read_text())):
      match node:
        case ast.Tuple([who, ast.Constant(str(file)), ast.Constant(str(old)), ast.Constant(str(new))]) if re.fullmatch(r"[\w/]+\.\w+", file) and not re.fullmatch(r"[\w/]+\.\w+", old): yield f"try.py of {path.parent.name}", ast.unparse(who), f"kits/{path.parent.name}/{file}", old, new

@functools.cache
def text(place): return orders.KERNEL if place == "kernel" else orders.TEXTS[place] if place in orders.TEXTS else (ROOT / place).read_text()

def lost(reads=text): return [f"{who} plants {name!r} in {place}, and that stands there {count} times: {old[:160]!r}" for who, name, place, old, _ in places() if (count := reads(place).count(old)) != 1]

@functools.cache
def parts(place):
  """The first line of each statement at the top of a text, by the letter at which it begins."""
  starts = [0]
  for line in text(place).splitlines(keepends=True): starts.append(starts[-1] + len(line))
  return [starts[min([node.lineno, *(one.lineno for one in getattr(node, "decorator_list", []))]) - 1] for node in ast.parse(text(place)).body]

def torn(those):
  """Which faults leave no program. It reads the statements that a fault touches and not the whole text, which takes 30 ms and so a minute for all."""
  for who, name, place, old, new in those:
    whole = text(place); at = whole.find(old)
    if at < 0 or not place.endswith(".py") and place not in ("kernel", *orders.TEXTS): continue
    lo, hi = max((one for one in parts(place) if one <= at), default=0), min((one for one in parts(place) if one >= at + len(old)), default=len(whole))
    try: ast.parse(whole[lo:at] + new + whole[at + len(old):hi])
    except SyntaxError as why: yield f"{who} plants {name!r} in {place}, and what it leaves is no program: {why}: {new[:160]!r}"

def unasked(reads):
  """Which question of aware.toml has its cause in lines that stand no more, so that its right answer can be another one now."""
  return [f"aware.toml: judge the answer of {one['name']!r} again, since {one['at']} holds no {one['line']!r}" for one in tomllib.loads((ROOT / "xtask/check/aware.toml").read_text())["question"] if "line" in one and one["line"] not in reads(one["at"])]

def main():
  many, wrong = [*places()], lost(); wrong += [*torn(many), *unasked(lambda path: (ROOT / path).read_text())]
  if len(unasked(lambda path: "")) < 9: wrong.append("the control is not seen: no question misses its cause in empty files")
  if len([*torn([(*one[:4], "(") for one in many[:9]])]) != 9: wrong.append("the control is not seen: an open bracket is a program")
  if len(kinds := {who.split(" of ")[0] for who, *_ in many}) != 5: wrong.append(f"it read the planted faults of {sorted(kinds)} alone")
  for how, reads in ("empty", lambda place: ""), ("twice", lambda place: text(place) * 2):
    if len(lost(reads)) != len(many): wrong.append(f"the control is not seen: with each file {how} it misses {len(lost(reads))} of {len(many)} places")
  print(*(f"FAULT {one}" for one in wrong), f"{len(many)} places of planted faults, {len(wrong)} faults", sep="\n")
  sys.exit(bool(wrong))

if __name__ == "__main__": main()
