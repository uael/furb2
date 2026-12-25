import os, subprocess
WORDS = """said = [t for w, t in history if w[0] == "@"][-1]
if "long" in said:
  await bash("sleep 11")
  say("The wood is ready.")
elif "door" in said: say(await ask(str, "Which color for the door?", to="@people"))
else: say("You are welcome.")"""
PLANT = '@wrap("notices")\ndef _(below): return None\n'

def elsewhere(w):
  """What ends and what is asked in another session shows here by the name of that session, and one press leads there. A question goes once it has its answer, or when he hides it."""
  w.resize(66, 45); w.until("to main +script"); w.type("Wash the car\r"); w.until("You are welcome")
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  shop = w.base / "shop"; shop.mkdir(); other = furb("sessions", "new", str(shop)); furb("sessions", "rename", other, "Saw the long wood")
  furb("--in", other, "say", "Saw the long wood"); w.until("Saw the long wood is done +go there"); assert "asks you" not in w.text(), w.text()
  w.resize(150, 50); w.until("● Saw the long wood( +\\S+)? +now"); w.shown("elsewhere_side"); w.resize(66, 45)
  furb("--in", other, "say", "Paint the door"); w.until("\\? Saw the long wood asks you +Which color.*go there"); w.shown("elsewhere")
  w.press(*w.find("hide")); w.rest(1); assert "wood asks you" not in w.text(), w.text()
  w.type("a draft"); furb("--in", other, "say", "Paint the other door"); w.until("asks you +Which color.*go there"); w.press(*w.find("go there")); w.until("(?s)┃ Paint the door.*Which color")
  assert "a draft" not in w.text(), w.text()
