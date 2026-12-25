"""The first page offers what stands open in the folder."""
import os, re, subprocess

def first_things(w):
  """What stands open in the folder is offered below the keys, beside the sessions to go on with. A press or the arrow puts one into the input and sends nothing, words of his own let all go, and enter sends the one that stands there."""
  w.resize(100, 30); w.until("to main +script")
  subprocess.run("git init -q -b main . && git config user.email ada@example.com && git config user.name ada && echo 1 > door.py && git add . && git commit -qm 'Paint the door' && git checkout -qb red-door && echo 2 > door.py && git commit -qam 'Red' && echo 3 > hall.py", shell=True, cwd=w.room, check=True)
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  shop = w.base / "shop"; shop.mkdir(); other = furb("sessions", "new", str(shop)); furb("--in", other, "say", "Feed the cat"); furb("sessions", "rename", other, "Feed the cat")
  w.kill(); w.open(); w.until(r"(?s)Or go on with.*Feed the cat.*Or begin with +↓\n +Review my changes in hall.py\n +Commit my changes.*\n +Say what is left to do on the branch red-door\n.*Work continues", 60); w.rest(1); w.shown("first_things")
  at = w.find("Review my changes"); w.press(*at); w.until("┃ Review my changes in hall.py"); w.rest(1)
  assert "What shall we do" in w.text(), f"the press sent it:\n{w.text()}"
  assert w.find("^ +Review my changes")[1] == at[1], f"the rows moved under the pointer:\n{w.text()}"
  w.type(" now"); w.until("┃ Review my changes in hall.py now"); w.until(r"(?s)\A(?!.*Or begin with)"); w.type("\x15"); w.until("Or begin with"); w.until("┃ Describe a task")
  for key, stands in (("B", "Review my changes"), ("B", "Commit my changes"), ("A", "Review my changes"), ("A", "Describe a task"), ("B", "Review my changes")): w.type(f"\x1b[{key}"); w.until(f"┃ {stands}")
  w.type("\r"); w.until("Begun: Review my changes in hall.py"); assert "Or begin with" not in w.text(), w.text()

def by_pointer(w):
  """Before the first words the pointer alone chooses all in the row of the input: a project, in which a new session begins, then the model, its effort and the kits. A kit that he turns off is off in the session, and the words that he then sends are answered there."""
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  shop = w.base / "shop"; shop.mkdir(); other = furb("sessions", "new", str(shop)); furb("--in", other, "say", "Feed the cat"); furb("sessions", "rename", other, "Feed the cat")
  w.kill(); w.size = 150, 40; w.open(); w.until(r"to main +script.*▪ .*\d+ kits", 60); w.until("Or go on with"); w.shown("by_pointer")
  row = r"(?<=▪ )" + w.room.name + r"(?= +\d+ kits)"
  w.press(*w.find(row)); w.until("Search your projects"); w.until("shop +.*1 session"); w.shown("by_pointer_project"); w.press(*w.find("shop +.*1 session")); w.until("What shall we do in shop", 60); w.until(r"to main +script.*▪ shop +\d+ kits", 30)
  w.press(*w.find("(?<=to main   )script")); w.until("script +current", 60); w.shown("by_pointer_model"); w.press(*w.find("script +current")); w.until(r"(?s)/model script.*to main +script.*▪ shop +\d+ kits")
  w.rest(1); w.press(*w.find("(?<=script  )(default )?effort")); w.until("high"); w.shown("by_pointer_effort"); w.press(*w.find(r"\bhigh\b")); w.until(r"to main +script +high.*▪ shop")
  kits = int(re.search(r"(\d+) kits", w.text())[1]); w.press(*w.find(r"\d+ kits")); w.until("Search kits"); w.shown("by_pointer_kits"); w.type("emoji"); w.until("Emoji +on.*(?s:.*) 1 of 1 "); w.press(*w.find("Emoji +on")); w.until("Emoji +off")
  w.type("\x1b"); w.until(rf"▪ shop +{kits - 1} kits"); assert "false" in furb("--in", max((w.base / "home/sessions").iterdir(), key=lambda one: one.stat().st_ctime).name, "say", "/config kits.emoji.on").lower(), "the session still has it on"
  w.type("Paint the door\r"); w.until("Begun: Paint the door"); assert not re.search(r"\d+ kits", w.text()), f"the row still offers the kits:\n{w.text()}"

BEGUN_ = 'said = [t[1] for t in history if t[0][:1] == "@"][-1]\nsay(f"Begun: {said}")'
WINDOWS = {"first_things": (BEGUN_, first_things), "by_pointer": (BEGUN_, by_pointer)}
WINDOW_PLANTS = {"first_things": ('if said: emit("fill", said)', 'if said: emit("fill", said); press("enter")'), "by_pointer": ("""'yes' if on else 'no'""", "'yes'")}
