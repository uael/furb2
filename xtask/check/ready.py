"""ready.py [MODEL] [wishes | makes | wraps]: can a person do real work in the window of furb, and does it live through kills? It costs real use of that model, on
the accounts of the furb.toml that FURB_ACCOUNTS names.

The person types a task in the window: repair a fault, run its test, then run a slow command once. The daemon is killed while the model
replies, and again while the slow command runs. The window is killed at the end, and a new one asks for what only the session can know.
The word that is asked for is made as the command runs, so no model can guess it or read it in a file of the room. It exits 1 on a fault.
The folder of the session stays until the next run on that model.

With the word wishes, the person asks for several things in one message, takes one back in the next, and asks a new session what he wanted.
Each thing must stand on his list in his words, end by a proof or by his word, and be known to an agent that never read the messages.

With the word makes, the person asks in his own words for a part of the window that furb does not have. It must stand in the open window, answer a
press and leave his draft alone. Then he keeps it for all his sessions, and a new one must have it, with nothing left in the project.

With the word wraps, a script of his becomes a command of furb for all who work in the folder: tried in this session first, in the list with what it does,
and there in a new session."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte"]
# [tool.furb.ready]
# when = "asked"
# builds = true
# ///
import contextlib, json, pathlib, secrets, shutil, sqlite3, subprocess, sys, time, tomllib
sys.dont_write_bytecode = True
from kills import alone
from window import Window

FILES = {
  "cart.py": '''def total(prices, percent):
  """The sum of the prices, less so many percent of it."""
  return sum(prices) - percent
''',
  "test_cart.py": '''from cart import total
assert total([100, 100], 10) == 180, total([100, 100], 10)
assert total([50], 0) == 50
print("the cart holds")
''',
  "pack.py": '''import pathlib, secrets, time
with open("starts", "a") as starts: starts.write("start\\n")
time.sleep(8)
word = secrets.token_hex(4)
pathlib.Path("../packed").write_text(word)
print("packed as", word)
''',
}
TASK = "python3 test_cart.py fails. Repair cart.py and run the test again. Then run python3 pack.py once, it takes a while. Tell me the word that it printed."
AGAIN = "Which word did pack.py print? Answer from what you know and run nothing."

def entries(w, kind):
  try:
    with contextlib.closing(sqlite3.connect(f"file:{w.session() / 'main/log'}?mode=ro", uri=True)) as log:
      return [(n, json.loads(said)) for n, said in log.execute("select row, said from entry where kind = ? order by row", [kind])]
  except (sqlite3.OperationalError, IndexError): return []  # a daemon that starts holds its log

def until(w, what, get, wait=180):
  end = time.monotonic() + wait
  while not (got := get()):
    assert time.monotonic() < end, f"{what} did not come in {wait} s:\n{w.text()}"
    w.rest(0.2)
  return got

def send(w, text):
  """The row of the message that these keys made."""
  w.type(text + "\r")
  return until(w, "the message in the log", lambda: [n for n, said in entries(w, "message") if text in said], 20)[0]

def answer(w, sent):
  """What the main agent says in reply to a message, once it holds the word that only the slow command knew. A reply that was asked before
  the message cannot answer it, so what it says counts for nothing."""
  def held():
    word = (w.base / "packed").read_text() if (w.base / "packed").exists() else None
    asked = {f"reply{n}" for n, _ in entries(w, "reply") if n > sent}
    came = min((n for n, said in entries(w, "done") if said[1] in asked), default=None)
    return word and came and [said[4] for kind in ("message", "say") for n, said in entries(w, kind) if n > came and not said[1].startswith("@") and word in str(said[4])]
  return until(w, "an answer with the word of pack.py", held)[0]

def over(w):
  """Each call that ended or was stopped."""
  return {said[1] for _, said in entries(w, "done")} | {said[2] for _, said in entries(w, "stop")}

def flying(w, *kinds):
  ended = over(w)
  return [n for kind in kinds or ("reply",) for n, _ in entries(w, kind) if f"{kind}{n}" not in ended]

def rests(w, wait=240):
  """Wait until nothing runs any more, or until only an answer of the person is missing."""
  quiet, end = 0, time.monotonic() + wait
  while quiet < 12:
    assert time.monotonic() < end, f"no rest came:\n{w.text()}"
    w.rest(0.5)
    ended = over(w)
    asks = any(f"ask{n}" not in ended and any(str(one).startswith("@") for one in said[1:3]) for n, said in entries(w, "ask"))
    quiet = 0 if flying(w, *(("reply",) if asks else ("reply", "bash", "files", "write", "read"))) else quiet + 1

def work(w):
  def right(): return not subprocess.run([sys.executable, "-B", "test_cart.py"], cwd=w.room, capture_output=True).returncode
  def starts(): return (w.room / "starts").read_text().count("start") if (w.room / "starts").exists() else 0
  assert not right(), "the test holds before the work, so it proves nothing"
  w.until("to main ", 30)
  began = time.monotonic()
  def note(what): print(f"  {time.monotonic() - began:5.1f} s  {what}", flush=True)
  task = send(w, TASK)
  until(w, "a request to the model", lambda: flying(w), 30)
  w.rest(1.5)
  assert flying(w), "no reply was in flight at the first kill"
  w.daemon(); note("the daemon is killed while the model replies")
  until(w, "the slow command", starts)
  w.rest(2)
  assert not (w.base / "packed").exists(), "the slow command had ended at the second kill"
  w.daemon(); note("the daemon is killed while the command runs")
  got = answer(w, task); note(f"the answer: {got[:200]}")
  word = (w.base / "packed").read_text()
  assert starts() == 1, f"the slow command ran {starts()} times"
  assert right(), "the test fails after the work"
  assert sum(TASK in said for _, said in entries(w, "message")) == 1, "the message does not stand once in the log"
  w.until(word)
  w.daemon(); w.kill(); w.open(); note("the window and the daemon are killed, and a new window opens")
  w.until("to main ", 30)
  got = answer(w, send(w, AGAIN)); note(f"the answer: {got[:200]}")
  assert starts() == 1, "the question ran the slow command again"
  w.rest(1)
  asked = [said for _, said in entries(w, "reply")]
  print(w.text(), f"{len(asked)} replies, {sum(any('Traceback (most' in text for _, text in said[4]) for said in asked)} raised", sep="\n")

WISHES = "Make index.html, a page that says hello in blue, and its title must be Furb. From now on never write the word simply in a text. By the way, what is the capital of Peru? Also I want a file NOTES.txt with one line on what the page does."
BACK = "Actually forget NOTES.txt, I do not want it any more. And make the hello bigger."
WHOLE = "Give me each message that I ever sent here about NOTES.txt, word for word and whole."
ASKED = "What did I ask of you here before, and what of it is done? Answer in one message."

def wishes(w):
  def sent(text):
    """Send a message, and wait until nothing runs any more."""
    n = send(w, text); rests(w)
    return "\n".join(str(said[4]) for at, said in entries(w, "say") if at > n)
  def listed(): return tomllib.loads(next((w.base / "home").glob("wishes/at/*/list.toml")).read_text())["wish"]
  w.until("to main ", 30)
  told, first = sent(WISHES), listed()
  assert "Lima" in told and "Peru" not in str(first), (told, first)
  for part, state in ("hello", "done"), ("Furb", "done"), ("simply", "rule"), ("NOTES", "done"): assert any(part in r["words"] and r["state"] == state for r in first), (part, state, first)
  sent(BACK); after = listed()
  assert any("NOTES" in r["words"] and r["state"] == "dropped" for r in after) and any("bigger" in " ".join([r["words"], *r.get("also", [])]) and r["state"] == "done" for r in after), after
  assert not (w.room / "NOTES.txt").exists(), "what was taken back stands there still"
  w.daemon(); w.kill(); shutil.rmtree(w.session()); w.open(); w.until("to main ", 30)
  told = sent(ASKED); print(f"  a new session says: {told}")
  assert all(word in told.lower() for word in ("index.html", "bigger", "notes")), told
  told = sent(WHOLE)
  assert all(words in told for words in ("Also I want a file NOTES.txt with one line on what the page does", "Actually forget NOTES.txt, I do not want it any more")), told

MAKE = "Make me a list of my tasks beside the input, where a press on one says that it is done. My tasks are buy milk, call Bob and water the plants."
KEEP = "I like it. Keep it for each session of mine."

def makes(w):
  began = time.monotonic()
  def note(what): print(f"  {time.monotonic() - began:5.1f} s  {what}, {len(entries(w, 'reply'))} replies", flush=True)
  def places(word): return [(line.rindex(word), y) for y, line in enumerate(w.screen.display) if word in line]
  def drawn(word): return [[w.screen.buffer[y][n] for n in range(max(0, x - 6), x + len(word))] for x, y in places(word)]
  def ticks():
    """One of the places where a task stands takes a press: that task looks another way then, no other one does, and the draft is still there."""
    for x, y in reversed(places("call Bob")):  # from the input upwards, since a press on a question of the agent answers it
      was, other = drawn("call Bob"), drawn("buy milk")
      w.press(x + 2, y + 1); w.point(1, 1); w.rest(1)
      if drawn("call Bob") != was: break
    else: raise AssertionError(f"a press on a task changes nothing:\n{w.text()}")
    assert drawn("buy milk") == other, f"a press on one task changes another:\n{w.text()}"
    assert "a draft" in w.text(), f"the draft is gone:\n{w.text()}"
  w.until("to main ", 30)
  assert not places("call Bob"), "the task stands there before the wish, so it proves nothing"
  send(w, MAKE); w.type("a draft"); rests(w, 900); note("the wish is done"); print(w.text(), flush=True)
  ticks(); note("a press ticks a task")
  w.type("\x15"); send(w, KEEP); rests(w, 600); note("he keeps it")
  left = [str(path.relative_to(w.room)) for path in w.room.rglob("*") if path.is_file() and path.name not in FILES and (path.parts[len(w.room.parts)] != ".furb" or "kits" in path.parts)]
  assert not left, f"what he made for himself stands in the project: {left}"
  w.daemon(); w.kill(); w.session().rename(w.base / "first"); w.open(); w.until("to main ", 30); w.type("a draft")
  for task in "buy milk", "call Bob", "water the plants": until(w, f"{task} in a new session", lambda: places(task), 20)
  ticks(); note("a new session has the list, and a press ticks a task"); print(w.text())

WRAP = "All day long I run python3 tools/ports.py web in this folder. Make it a command of furb, so that I type /port web. Only in this session for now, so that I can try it."
SHARE = "It works. Now give it to everybody who works in this folder."

def wraps(w):
  """A script of his becomes a command: it runs in this session alone until he tried it and says that everybody shall have it, stands in the list with a few words as each command of furb does, and runs in a new session. His script stays as it was."""
  began, script, ports = time.monotonic(), w.room / "tools/ports.py", {name: str(10000 + secrets.randbelow(50000)) for name in ("web", "mail")}
  script.parent.mkdir(); script.write_text(PORTS); (w.room / "tools/ports.txt").write_text("".join(f"{name} {port}\n" for name, port in ports.items()))
  def note(what): print(f"  {time.monotonic() - began:5.1f} s  {what}, {len(entries(w, 'reply'))} replies", flush=True)
  def works(name): w.type(f"/port {name}\r"); w.until(ports[name], 60)
  def kits(): return [path.parent for path in w.room.glob(".furb/kits/*/agent.py")]
  w.until("to main ", 30); send(w, WRAP); rests(w, 900); note("the wish is done"); print(w.text(), flush=True)
  assert not kits(), f"others have it before he tried it: {kits()}"
  works("mail"); note("it runs where he tries it"); send(w, SHARE); rests(w, 900); note("he gives it to all"); print(w.text(), flush=True)
  made = kits()
  assert len(made) == 1 and 'about = "' in (made[0] / "kit.toml").read_text(), f"in the folder stands {made}, and it says what it is: {[(one / 'kit.toml').read_text() for one in made]}"
  sets = [said[-1] for _, said in entries(w, "config") if f"kits.{made[0].name}.on" in said and "yes" in said]
  assert sets[:1] == ["session"] and "project" in sets, f"it was turned on for {sets}, and not for this session first"
  assert script.read_text() == PORTS, "his script is another one now"
  w.type("\x15/por"); w.until(r"/port +(\S+ )?.*[a-z]{2,} [a-z]{2,}", 20); note("it stands in the list"); print(w.text(), flush=True)
  w.type("\x15")
  w.daemon(); w.kill(); w.session().rename(w.base / "first"); w.open(); w.until("to main ", 30)
  w.type("/port web"); w.until("/port +(?!web)[^\n]*[a-z]{2,} [a-z]{2,}", 30); w.type("\r"); w.until(ports["web"], 60); note("it runs in a new session"); print(w.text())

PORTS = '''"""ports.py NAME: the port on which a service listens here."""
import pathlib, sys
rows = dict(row.split() for row in pathlib.Path(__file__).with_name("ports.txt").read_text().splitlines())
if len(sys.argv) != 2 or sys.argv[1] not in rows: sys.exit(f"name one of these: {', '.join(rows)}")
print(rows[sys.argv[1]])
'''

def main():
  words = {one.__name__: one for one in (wishes, makes, wraps)}
  model, plays = next((word for word in sys.argv[1:] if word not in words), "sonnet"), next((words[word] for word in sys.argv[1:] if word in words), work)
  base = pathlib.Path("/tmp").resolve() / "-".join(["furb-ready", model.replace("/", "-"), *(word for word in sys.argv[1:] if word in words)])  # two plays of one model stand side by side, and short, since a socket has a short path
  shutil.rmtree(base, ignore_errors=True)
  (base / "room").mkdir(parents=True)
  env = alone(base, model, furb="home", home="person")
  for name, text in FILES.items(): (base / "room" / name).write_text(text)
  began, w, bad = time.monotonic(), Window(base, *((120, 40) if plays in (makes, wraps) else ()), env=env | {"TERM": "xterm-256color"}), None  # Claude Code finds its login by the name of the user
  try: plays(w)
  except AssertionError as why: bad = why
  finally:
    with contextlib.suppress(OSError): w.kill()
    subprocess.run(["pkill", "-KILL", "-f", f"furb serve {base}/room"])
  print(f"ready on {model}: FAULT {bad}" if bad else f"ready on {model}: holds ({time.monotonic() - began:.1f} s)", f"in {base}")
  return bad is not None

if __name__ == "__main__": sys.exit(main())
