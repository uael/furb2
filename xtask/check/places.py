"""places: does each planted fault still find the lines that it changes? A change of those lines leaves the check that plants there red, at GitHub, hours later and for somebody else: four of 25 red checks were that on one day.

  uv run -q --no-project xtask/check/places.py

It plays nothing. It reads the planted faults of hands.py, of orders.py and of each check.py of a kit, for its agent and for its window, and says which place stands no more, or more than once.
Its control reads every file as empty and then twice, and must miss each place both times."""
# /// script
# requires-python = "==3.15.*"
# [tool.furb.places]
# when = "change"
# reads = ["crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-window/widgets", "kits", "xtask/check/hands", "xtask/check/hands.py", "xtask/check/orders.py"]
# lands = ["crates/furb-agent/*.py", "crates/furb-window/widgets/*.py", "kits/*.py", "xtask/check/hands/*.py", "xtask/check/hands.py", "xtask/check/orders.py"]
# ///
import functools, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "xtask/check"))
import hands, orders

def places():
  """Each planted fault: who plants it, its name, the text in which it stands, and the lines."""
  for law, _, plant in hands.LAWS:
    for path, pairs in plant.items():
      for old, _ in pairs: yield "hands.py", law.__name__, path, old
  for kind, plants in ("kernel", orders.KERNEL_PLANTS), ("engine", orders.PLANTS):
    for name, old, _ in plants: yield "orders.py", name, kind, old
  for kit, check in orders.CHECKS.items():
    for name, old, _ in getattr(check, "PLANTS", []): yield f"the agent of {kit}", name, kit, old
    for name, plant in getattr(check, "WINDOW_PLANTS", {}).items(): yield f"the window of {kit}", name, f"kits/{kit}/{(*plant, 'window.py')[2]}", plant[0]

@functools.cache
def text(place): return orders.KERNEL if place == "kernel" else orders.TEXTS[place] if place in orders.TEXTS else (ROOT / place).read_text()

def lost(reads=text): return [f"{who} plants {name!r} in {place}, and that stands there {count} times: {old[:160]!r}" for who, name, place, old in places() if (count := reads(place).count(old)) != 1]

def main():
  many, wrong = [*places()], lost()
  if len(kinds := {who.split(" of ")[0] for who, *_ in many}) != 4: wrong.append(f"it read the planted faults of {sorted(kinds)} alone")
  for how, reads in ("empty", lambda place: ""), ("twice", lambda place: text(place) * 2):
    if len(lost(reads)) != len(many): wrong.append(f"the control is not seen: with each file {how} it misses {len(lost(reads))} of {len(many)} places")
  print(*(f"FAULT {one}" for one in wrong), f"{len(many)} places of planted faults, {len(wrong)} faults", sep="\n")
  sys.exit(bool(wrong))

if __name__ == "__main__": main()
