"""The first page offers what stands open in the folder."""
import os, subprocess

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

BEGUN_ = 'said = [t[1] for t in history if t[0][:1] == "@"][-1]\nsay(f"Begun: {said}")'
WINDOWS = {"first_things": (BEGUN_, first_things)}
WINDOW_PLANTS = {"first_things": ('if said: emit("fill", said)', 'if said: emit("fill", said); press("enter")')}
