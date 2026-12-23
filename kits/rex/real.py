#!/usr/bin/env python3
"""real.py [FOLDER]: the whole way on the real Rex, by who changes this kit: ctrl+o opens an agent beside a real window, a word typed there reaches it, and the setting opens the next pane
with no focus. The session of Rex and the home of furb are its own, a script stands in for the model, and three.png in FOLDER shows the tab at full size.

  uv run -q --no-project kits/rex/real.py $TMPDIR"""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz"]
# ///
import json, os, pathlib, re, shutil, sqlite3, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "check"))
import window
def rex(*words, ok=True): return subprocess.run(["rex", *words], check=ok, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout
base = window.stage("furb-real"); out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
with open(base / "home/furb.toml", "a") as f: f.write("kits.rex.on = true\n")
env = {"FURB_HOME": base / "home", "FURB_ROOT": ROOT}
made = json.loads(rex("new", "furb-try", "-c", str(base / "room"), *(f"--env={k}={v}" for k, v in env.items()), "--json", "--", str(ROOT / "target/ready/furb")))
sid, me = made["session_id"], made["initial_windows"][0]["block_ids"][0]
print("session", sid, me, flush=True)
text = lambda b: rex("capture", "-s", sid, "-b", b, ok=False)
def until(b, sought, most=40):
  end = time.monotonic() + most
  while not re.search(sought, text(b)):
    if time.monotonic() > end: raise AssertionError(f"{sought!r} did not come:\n{text(b)}")
    time.sleep(.1)
def send(b, said, *keys):
  if said: rex("send", "-s", sid, "-b", b, said)
  for key in keys: rex("send-key", "-s", sid, "-b", b, key)
def size(b, cells): rex("block", "call", "-s", sid, "-b", b, "resize", json.dumps({"columns": cells[0], "rows": cells[1]}))
def rects(l): return {l["block_id"]: l["rect"]} if "block_id" in l else {**rects(l["split"]["before"]), **rects(l["split"]["after"])}
def fit():
  """No app shows this session, so this gives each pane the size that its place in the tab has, as the app does."""
  at = rects(next(l["layout"] for w in tabs()["windows"] for l in w["layers"] if me in json.dumps(l)))
  got = {b: (round(r[0] * 212), round(r[1] * 56), round(r[2] * 212) - 1, round(r[3] * 56) - (r[3] < 1)) for b, r in at.items()}
  for b, (_, _, wide, high) in got.items(): size(b, (wide, high))
  time.sleep(1.5); return got
def tabs(): return json.loads(rex("session", "inspect", sid, "--json"))
def blocks(): return re.findall(r'"block_id": "(block:[^"]+)"', json.dumps([w["layers"] for w in tabs()["windows"]]))
def focus(): s = tabs(); return next(w for w in s["windows"] if w["window_id"] == s["active_window_id"])["focused_block_id"]
def comes(many):
  end = time.monotonic() + 30
  while len(set(blocks())) < many:
    if time.monotonic() > end: raise AssertionError(f"{len(set(blocks()))} panes stand, and not {many}:\n{text(me)}")
    time.sleep(.1)
  return list(dict.fromkeys(blocks()))
def log(agent, kind):
  [path] = (base / "home/sessions").glob(f"*/{agent}/log")
  return [json.loads(said) for said, in sqlite3.connect(f"file:{path}?mode=ro", uri=True).execute("select said from entry where kind = ?", (kind,))]
def picture(name):
  import pyte, paint
  from PIL import Image
  at, whole = fit(), None
  for b, (x, y, wide, high) in at.items():
    screen = pyte.Screen(wide, high); raw = subprocess.run(["rex", "capture", "-s", sid, "-b", b, "--format=vt"], capture_output=True).stdout.decode()
    (out / f"{name}-{x}-{y}.vt").write_text(raw)
    stream = pyte.Stream(screen); stream.feed("\r\n".join(raw.replace("\r", "").rstrip("\n").split("\n")[-high:]))
    one = paint.view(paint.look(screen), keep=range(high)); cw, ch = one.width / wide, one.height / high
    whole = whole or Image.new("RGB", (round(212 * cw), round(56 * ch)), (70, 70, 80)); whole.paste(one, (round(x * cw), round(y * ch)))
  whole.save(out / f"{name}.png"); print(name, whole.size, at.values(), flush=True)
try:
  until(me, "to main +script"); print("size", len(text(me).split("\n")), max(map(len, text(me).split("\n"))), flush=True)
  size(me, (212, 56)); time.sleep(1.5)
  send(me, "/start_agent writer", "enter"); until(me, "writer"); time.sleep(1.5)
  send(me, "", "ctrl+o"); until(me, "Which agent opens"); send(me, "", "enter")
  two = comes(2); pane = next(b for b in two if b != me)
  until(pane, "Say something to writer"); assert focus() == pane, "the key did not take the focus along"
  send(pane, "hello from the pane", "enter"); until(pane, "heard")
  assert [m[4] for m in log("writer", "message")] == ["hello from the pane"], log("writer", "message")
  assert len(list((base / "home/sessions").iterdir())) == 1, "a second session began"
  print("the key opened writer, and what was typed there reached it once", flush=True)
  assert len(tabs()["windows"]) == 1, "the pane stands in a tab, and not beside"
  fit(); rex("focus", "-s", sid, me); send(me, "a draft of mine")
  with open(base / "home/furb.toml", "a") as f: f.write('kits.rex.agents = ["writer", "helper"]\n')
  subprocess.run([ROOT / "target/ready/furb", "say", "/start_agent helper"], cwd=base / "room", env={**os.environ, **{k: str(v) for k, v in env.items()}}, check=True, capture_output=True)
  three = comes(3); third = next(b for b in three if b not in two); until(third, "Say something to helper")
  assert focus() == me and "a draft of mine" in text(me), "the setting took the focus or the draft"
  print("the setting opened helper alone, and the focus and the draft stayed", flush=True)
  picture("three")
  rex("block", "close", "-s", third, third); time.sleep(4)
  assert len(set(blocks())) == 2, "a pane that he closed came back"
  send(me, "", "ctrl+u"); print("closed, and it stays closed", flush=True)
  send(me, "/beside helper", "enter"); comes(3); print("asked again, it is there", flush=True)
finally:
  rex("session", "kill", sid, ok=False)
  subprocess.run(["pkill", "-KILL", "-f", f"serve {str(base)[:1]}[{str(base)[1:2]}]{str(base)[2:]}"], capture_output=True)
