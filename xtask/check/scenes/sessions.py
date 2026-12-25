import json, re, subprocess, time
WORDS = 'say("You are welcome.")'
PLANT = '@wrap("deeds")\ndef _(those): return [one for one in those or [] if one.group != "Sessions"]\n'

def sessions(w):
  """He goes on in another session of this machine from this window, by its first words in what ctrl+p finds, and comes back the same way. A draft stays where he wrote it."""
  w.resize(66, 45); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**__import__('os').environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  shop = w.base / "shop"; shop.mkdir()
  other, empty = furb("sessions", "new", str(shop)), furb("sessions", "new", str(shop)); furb("--in", other, "say", "Paint the door")
  furb("sessions", "rename", other, "Paint the door"); furb("sessions", "rename", next(one["id"] for one in json.loads(furb("sessions", "--json"))["sessions"] if one["folder"] == str(w.room)), "Wash the car")
  w.type("a draft"); w.until("┃ a draft"); w.type("\x10"); w.type("paint"); w.until(r"(?s)Sessions\s*\n.*Paint the door.*With these words\s*\n.*Find “paint”"); w.until(r"Session in \S+/shop"); w.shown("sessions_find"); at, began = len(w.raw), time.monotonic(); w.type("\r")
  w.until("┃ Paint the door"); w.until("to main +script"); assert "a draft" not in w.text() and "┃ Wash the car" not in w.text(), w.text()
  assert b"\x1b[?1049" not in w.raw[at:], "the window left the screen on its way, so the page of before was gone until the next window drew"
  assert time.monotonic() - began > 1 or b"Describe a task" not in w.raw[at:], "an empty page stood between the two sessions"  # after a second it says that it loads
  w.type("/sessions\r"); w.until("Search sessions"); w.until("Wash the car"); w.shown("sessions"); assert not re.search("Paint the door +(idle|work)", w.text()), w.text()  # the one that he is in is no choice
  w.type("\r"); w.until("┃ Wash the car"); w.until("┃ a draft")
  w.resize(150, 50); w.until("Sessions +⌃B"); w.press(*w.find("Paint the door +\\S")); w.until("┃ Paint the door"); w.until("(?s)Sessions +⌃B.*Wash the car( +\\S+)? +(now|\\dm)"); w.rest(1); w.shown("sessions_side"); w.press(*w.find("Wash the car +\\S")); w.until("┃ a draft")
  w.rest(2); w.type("\x10paint\r"); w.until("┃ Paint the door")  # with no wait between the letters and enter
  new = type(w)(w.base, 66, 45, words=("--in", empty)); new.until("(?s)Or go on with.*Wash the car"); new.shown("sessions_first"); new.press(*new.find("Paint the door")); new.until("┃ Paint the door")
