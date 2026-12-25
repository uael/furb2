import json, os, subprocess
WORDS = 'say("It is " + "said.")'
KITS = "the name of a session comes from projects"
PLANT = '@wrap("top")\ndef _(below): me.session = "another"; return below'

def whither(w):
  """With another session on this machine the input says into which one his words go, and the foot names the key that leads to the others."""
  w.resize(150, 45); w.until("to main +script"); w.type("Begin\r"); w.until("It is said"); w.until("Message main"); assert "Message main in" not in w.text(), w.text()
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  shop = w.base / "shop"; shop.mkdir()
  furb("--in", furb("sessions", "new", str(shop)), "say", "Paint the door")
  furb("sessions", "rename", next(one["id"] for one in json.loads(furb("sessions", "--json"))["sessions"] if one["folder"] == str(w.room)), "Wash the car")
  w.until("Message main in Wash the car"); w.until("P sessions"); w.shown("whither")
