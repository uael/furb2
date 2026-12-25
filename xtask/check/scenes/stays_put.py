import os, subprocess
WORDS = """said = [t for w, t in history if w[0] == "@"][-1]
if "again" in said: say(await ask(str, "Which color for the door?", to="@people"))
else: say("You are welcome.")"""
PLANT = """@wrap("deeds")
def _(those):
  for one in dialogs: one.kept = {}
  return those
"""

def stays_put(w):
  """While the list of the sessions is open one of them begins to ask him. It says so in its row, no row moves, and enter opens the one that was lit. The next time that he opens the list it stands first."""
  w.resize(110, 45); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  (shop := w.base / "shop").mkdir(); ids = {}
  for name in ("Paint", "Saw", "Mend"): ids[name] = furb("sessions", "new", str(shop)); furb("sessions", "rename", ids[name], f"{name} it"); furb("--in", ids[name], "say", f"{name} it"); w.rest(1.5)
  row = lambda name: w.find(rf"(?m)^ +([?●] )?{name} it +shop")[1]  # the side names them too, further right
  asks = lambda name: rf"(?m)^ +\? {name} it +shop +Which color"
  for name in ids: w.until(rf"{name} it +(now|\dm)")  # one that works as the list opens keeps its place under Working
  w.type("/sessions\r"); w.until(r"(?s)Idle\b.*it +shop.*it +shop.*it +shop"); w.type("\x1b[B"); w.rest(1); was = {name: row(name) for name in ids}
  last = max(ids, key=was.get); furb("--in", ids[last], "say", "again"); w.until(asks(last)); w.shown("stays_put"); assert {name: row(name) for name in ids} == was, w.text()
  w.type("\x1b"); w.until(r"(?s)\A(?!.*Search sessions)"); w.type("/sessions\r"); w.until(rf"Waits for you.*\n +\? {last} it"); w.type("\r"); w.until("Which color")
