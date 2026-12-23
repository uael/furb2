"""sent: is each message of a person there once, whatever dies or is cut around it?

The clients are those that a person has: the window of furb in a terminal, and `furb say`. A proxy stands between them and the door and cuts
the link after a random number of bytes, also in the middle of a line. The daemon is killed around each second message, and the window too,
once it shows the message. At the end the log holds each message once, those of one window in the order in which they were typed, and each
one showed as received within a second. A probe starts a program and syncs a file all the while: a message that is late while the probe too
takes ten times as long as it mostly does says nothing about furb, so it is told apart, and more than one in fifty of them is a fault.
Then two people each give a command at one time, to two agents that number it alike, and each must read the answer to his own.

  uv run --no-project --with pyte python -B check/sent.py [messages] [seed]
  uv run --no-project --with pyte python -B check/sent.py --plant    the control: a proxy that loses a line and answers for the door must be seen"""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["pyte"]
# [tool.furb.sent]
# when = "asked"
# builds = true
# ///
import collections, json, os, pathlib, random, re, shutil, socket, sqlite3, subprocess, sys, tempfile, threading, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
os.environ.setdefault("FURB_BIN", str(ROOT / "target/release/furb"))
from breaks import Play
from kills import goes
from window import FURB, SCRIPT, Window

WITHIN, WINDOWS = 1.0, 4

class Probe:
  """How long this machine takes for a program that ends at once and for one sync of a file, again and again."""
  def __init__(self):
    self.took, self.over = [], False
    threading.Thread(target=self.live, daemon=True).start()
  def live(self):
    with tempfile.NamedTemporaryFile(dir="/tmp") as file:
      while not self.over:
        began = time.time()
        subprocess.run(["true"]); file.write(b"x" * 4096); file.flush(); os.fsync(file.fileno())
        self.took.append((began, time.time())); time.sleep(0.02)
  def stalls(self, a, b):
    """The seconds between two moments in which the machine stood still for the probe too."""
    usual = sorted(e - s for s, e in self.took)[len(self.took) // 2]
    return sum(min(e, b) - max(s, a) for s, e in self.took if e > a and s < b and e - s > 10 * usual)

class Proxy:
  """Stands at the door in the place of the daemon, and hands on what each side says until it cuts the link."""
  def __init__(self, session, chance, plant):
    self.session, self.chance, self.plant, self.links, self.cuts, self.mine, self.over = session, chance, plant, collections.deque(maxlen=14), 0, None, False
    threading.Thread(target=self.stand, daemon=True).start()

  def stand(self):
    """Take the place of each new door of a daemon in one step, and leave it when that daemon is gone, so a client sees that nobody answers."""
    link, real, new = (self.session / name for name in ("socket", "real", "new"))
    while not self.over:
      try:
        now = link.stat().st_ino
        if now != self.mine:
          real.unlink(missing_ok=True); os.link(link, real)
          new.unlink(missing_ok=True)
          server = socket.socket(socket.AF_UNIX); server.bind(str(new)); server.listen(16)
          self.mine = new.stat().st_ino; os.rename(new, link); self.note("stands at a new door")
          threading.Thread(target=self.serve, args=(server, real, self.mine), daemon=True).start()
      except FileNotFoundError: pass
      time.sleep(0.002)

  def serve(self, server, real, mine):
    server.settimeout(0.2)
    while self.mine == mine and not self.over:
      try: client, _ = server.accept()
      except TimeoutError:
        if not self.lives(real): break
        continue
      behind = socket.socket(socket.AF_UNIX)
      try: behind.connect(str(real))
      except OSError:
        client.close(); self.note("nobody stands behind"); break
      self.note("a link"); threading.Thread(target=self.link, args=(client, behind), daemon=True).start()
    if self.mine == mine: (self.session / "socket").unlink(missing_ok=True); self.note("left the door")
    server.close()

  def note(self, what): self.links.append(f"{time.monotonic() % 1000:.3f} {what}")

  def lives(self, real):
    probe = socket.socket(socket.AF_UNIX)
    try: probe.connect(str(real)); return True
    except OSError: return False
    finally: probe.close()

  def link(self, client, behind):
    """Hand on both ways. The way to the daemon ends after a number of bytes that chance gives."""
    left = [self.chance.choice([60, 200, 500, 1000, 5000])]
    def way(a, b, bound):
      try:
        while got := a.recv(1 << 16):
          if bound and len(got) >= left[0]: b.sendall(got[:left[0]]); self.cuts += 1; self.note("a cut"); break
          if bound: left[0] -= len(got)
          if self.plant and bound and b'"say"' in got and self.chance.random() < 0.05:
            client.sendall(b"".join(json.dumps({"kept": json.loads(line)["key"], "n": 1, "row": 1}).encode() + b"\n" for line in got.splitlines() if b'"message"' in line)); continue
          b.sendall(got)
      except (OSError, ValueError): pass
      for one in (client, behind):
        try: one.shutdown(socket.SHUT_RDWR)
        except OSError: pass
    threading.Thread(target=way, args=(client, behind, True), daemon=True).start()
    way(behind, client, False)
    client.close(); behind.close()

def crash(w):
  """Kill the daemon as a crash does, or nothing while none stands: a cut comes at any moment here."""
  subprocess.run(["pkill", "-KILL", "-f", f"furb serve {w.room}"])

def scene(number, many, seed, plant):
  """One session with one window and one command line, which say so many things together. It gives what is wrong, the times and what was met."""
  chance, met, took, wrong = random.Random(f"{seed}-{number}"), collections.Counter(), [], []
  base = goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-sent-", dir="/tmp")).resolve())
  kit = base / "home/kits/script"; kit.mkdir(parents=True); (base / "room").mkdir()
  (base / "home/furb.toml").write_text('model = "script"\nkits.script.on = true\n')
  (kit / "kit.toml").write_text('about = "a script"\ndefault = false\n[provider]\nmodels = ["script"]\nprogram = "script.py"\n')
  (kit / "script.py").write_text(SCRIPT); (kit / "script.py").chmod(0o755); (kit / "words").write_text("pass")
  w = Window(base)
  typed, said = [], []
  try:
    w.until("● script", 60)
    proxy = Proxy(w.session(), chance, plant)
    env = {**os.environ, "FURB_HOME": str(base / "home"), "USER": "bob"}
    for n in range(many):
      if n % 5 == 4:
        one = subprocess.Popen([FURB, "say", f"told {n} end"], cwd=w.room, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        said.append((n, one))
        if n % 10 == 9: time.sleep(chance.uniform(0, 0.02)); crash(w); met["the daemon dies while furb say talks"] += 1
        continue
      if n % 4 == 1: crash(w); met["the daemon dies before a message"] += 1
      began = time.time()
      w.type(f"@people typed {n} end\\r".replace("\\r", "\r"))
      if n % 4 == 2: time.sleep(chance.uniform(0, 0.02)); crash(w); met["the daemon dies after a message"] += 1
      typed.append(n)
      if n % 16 == 3:
        w.until(f"typed {n} end", 10); w.kill(); w.open(); met["the window dies after it shows a message"] += 1
      try: w.until(rf"@people\s+(✓ received|\d\d:\d\d)[^\n]*\n[^\n]*typed {n} end", 20)
      except AssertionError as why:
        serving = subprocess.run(["pgrep", "-fl", f"furb serve {base}/room"], capture_output=True, text=True).stdout.split("\n")
        wrong.append(f"message {n} does not show as received. {len(serving) - 1} daemons run, {sorted(p.name for p in w.session().iterdir())}, {(w.session() / 'daemon.log').read_text()[-300:]!r}, {time.monotonic() % 1000:.3f} {list(proxy.links)}: {w.text()[:200]} ... {str(why)[-500:]}"); break
      took.append((began, time.time()))
    for n, one in said:
      try: out = one.communicate(timeout=60)[0]
      except subprocess.TimeoutExpired: one.kill(); wrong.append(f"furb say {n} has no end"); continue
      if one.returncode: wrong.append(f"furb say {n} exits {one.returncode}: {out[-300:]}")
    w.rest(1)
    proxy.over = True
    met["the link is cut"] = proxy.cuts
    db = sqlite3.connect(f"file:{w.session() / 'main/log'}?mode=ro", uri=True)
    texts = [json.loads(line)[4] for line, in db.execute("select said from entry where kind = 'message' and cause = 0 and undone is null order by row")]; db.close()
    count = collections.Counter(texts)
    want = [f"typed {n} end" for n in typed] + [f"told {n} end" for n, _ in said]
    if lost := [text for text in want if not count[text]]: wrong.append(f"{len(lost)} of {len(want)} are lost, such as {lost[:3]}")
    if twice := [text for text in want if count[text] > 1]: wrong.append(f"{len(twice)} stand twice, such as {twice[:3]}")
    if more := count.keys() - set(want): wrong.append(f"nobody said {[*more][:3]}")
    order = [text for text in texts if text.startswith("typed")]
    if not wrong and order != want[:len(typed)]: wrong.append(f"the order is another one near {next(b for a, b in zip(order, want) if a != b)}")
  finally:
    try: w.kill()
    except OSError: pass
    subprocess.run(["pkill", "-KILL", "-f", f"furb serve {base}/room"])
    if not wrong: shutil.rmtree(base, ignore_errors=True)
  return {"wrong": [f"{one} (in {base})" for one in wrong], "took": took, "met": met, "count": len(typed) + len(said)}

def answers():
  """What is wrong when two commands of one number run at once, one in each of two agents."""
  s = Play("answers")
  last = lambda agent: s.rows("select coalesce(max(row), 0) from log", agent)[0][0]
  try:
    s.send({"key": "kid", "to": "", "command": "/start_agent kid"})
    s.until("creation of the kid", 60, lambda: s.said("created", "kid", calls=False) and s.quiet())
    for n in range(2000):
      if last("main") == last("kid"): break
      s.send({"key": f"even{n}", "to": min(("main", "kid"), key=last), "stop": "nothing"})
    row = last("main") + 1
    slow = subprocess.Popen([FURB, "say", '/run await asyncio.sleep(1.5); "-".join(["of", "main"])'], cwd=s.work, env=s.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
      s.until("the command of main", 30, lambda: s.rows(f"select 1 from entry where kind = 'command' and row = {row}"))
      [got] = s.send({"key": "quick", "to": "kid", "command": '/run "-".join(["of", "kid"])'})
      if got.get("row") != row: return [f"the two commands have the rows {row} and {got}, so this proves nothing"]
      out = slow.communicate(timeout=60)[0]
    finally: slow.kill(); slow.wait()
    return [] if "of-main" in out and "of-kid" not in out else [f"the command that went to main is answered {out[-200:]!r}"]
  except Exception as why: return [f"two commands at one time: {type(why).__name__}: {why}"[:900]]
  finally: s.daemon.kill(); s.daemon.wait(); shutil.rmtree(s.folder, ignore_errors=True)

def main():
  words = [word for word in sys.argv[1:] if word != "--plant"]
  if words[:1] == ["scene"]:
    print(json.dumps(scene(int(words[1]), int(words[2]), words[3], "--plant" in sys.argv))); return 0
  plant = "--plant" in sys.argv
  many, seed = int(words[0]) if words else 100 if plant else 1000, words[1] if words[1:] else str(int(time.time()))
  each = [subprocess.Popen([sys.executable, "-B", __file__, "scene", str(n), str(many // WINDOWS), seed, *["--plant"] * plant], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for n in range(WINDOWS)]
  wrong, spans, met, count, probe = [], [], collections.Counter(), 0, Probe()
  for one in each:
    out, err = one.communicate()
    try: got = json.loads(out)
    except ValueError: wrong.append(f"a scene broke: {err[-900:]}"); continue
    wrong += got["wrong"]; spans += got["took"]; met.update(got["met"]); count += got["count"]
  probe.over = True
  took = sorted(b - a for a, b in spans)
  late = [(round(b - a, 2), round(probe.stalls(a, b), 2)) for a, b in spans if b - a > WITHIN]
  ours = [one for one in late if one[0] - one[1] > WITHIN]
  if ours: wrong.append(f"{len(ours)} of {len(took)} showed as received only after {WITHIN} s, as [seconds, of them the machine stood still]: {ours[:6]}")
  if len(late) - len(ours) > len(took) / 50: wrong.append(f"the machine stood still at {len(late) - len(ours)} messages, so this says nothing: {late[:6]}")
  if plant:
    seen = any("lost" in one for one in wrong)
    print("the control is seen" if seen else f"FAULT the control is not seen: {wrong[:3]}")
    return not seen
  wrong += answers()
  if min(met.values(), default=0) < 1 or len(met) < 5: wrong.append(f"not each kind of cut was met: {dict(met)}")
  print(f"seed {seed}: {count} messages. {dict(met)}. Received after {took[len(took) // 2]:.2f} s at the median, {took[len(took) * 99 // 100]:.2f} s at 99 of 100 and {took[-1]:.2f} s at most" if took else "nothing was typed")
  print(*[f"FAULT {one}" for one in wrong] or [f"{count} messages stand once and in their order, each received within {WITHIN} s, but for {len(late)} at which the machine itself stood still"], sep="\n")
  return bool(wrong)

if __name__ == "__main__": sys.exit(main())
