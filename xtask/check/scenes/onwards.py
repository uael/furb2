import os, subprocess
WORDS = """said = [t for w, t in history if w[0] == "@"][-1]
if "door" in said: say(await ask(str, "Which color for the door?", to="@people"))
else: say("You are welcome.")"""
KITS = "f8, the key to the next session that asks, is one of projects"
PLANT = '@wrap("siblings")\ndef _(those): return those and [one for one in those if one["id"] == me.session]\n'

def onwards(w):
  """One key goes to the next session that asks him, and again to the one after it, also while a question has the keys. A draft stays where he wrote it, and with no such session the key says so."""
  w.resize(66, 45); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  w.rest(2); w.type("\x1b[19~"); w.until("No other session asks you")
  ids = []
  for color in ("red", "blue"):
    (at := w.base / color).mkdir(); furb("sessions", "rename", id := furb("sessions", "new", str(at)), f"The {color} one"); furb("--in", id, "say", f"Paint the {color} door")
    w.until(f"The {color} one asks you.*go there f8"); ids.append(id)
  furb("--in", ids[0], "say", "/run pass"); w.rest(6)  # it is the latest at work by now, and the key still goes where the row says
  w.type("a draft"); w.until("┃ a draft"); w.shown("onwards"); w.type("\x1b[19~"); w.until("(?s)┃ Paint the blue door.*Which color"); w.until("answers main"); w.rest(1.5)
  w.type("\x1b[19~"); w.until("(?s)┃ Paint the red door.*Which color"); w.until("answers main"); w.rest(1.5)
  w.type("\x1b[19~"); w.until("(?s)┃ Paint the blue door.*Which color")
  w.until("answers main"); w.type("\x0c"); w.until("to main +script"); w.type("/sessions\r"); w.until("Search sessions"); w.type("wash"); w.until(r"Sessions +1 found +esc"); w.type("\r"); w.until("┃ a draft"); w.resize(150, 50); w.until("f8 go to who asks you"); w.shown("onwards_wide")
