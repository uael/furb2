"""sent: is each message of a person there once, whatever dies or is cut around it?

The clients are those that a person has: the window of furb in a terminal, and `furb say`. A proxy stands between them and the door. Around each
message one thing goes wrong: the daemon is killed before it or after it, the window is killed once it shows it, or the link is cut in the middle
of its line, or right behind it, so that its receipt is lost. Each one then shows as received within a second. In one window of the four the link
is cut again and again, also as it begins, and the daemon dies faster than `furb say` starts it, while the person types on: no time is asked
there, and a word of which `furb say` tells that it did not go may be missing. At the end the link holds, and the log has each
message once, those of one window in the order in which they were typed. A probe starts a program and syncs a file all the while: a message that is
late while the probe too takes ten times as long as it mostly does says nothing about furb, so it is told apart, and more than one in ten of them
is a fault. A run of 1,000 messages lets no other one be late, on a machine that has room. The probe also counts how many
times longer than its own seconds of the processor a short piece of work takes, since others compute too. On a full machine the bound of each message is that
many times longer, as the probe saw it in the seconds of that message, and two starts of furb with their syncs come on top, since a daemon that begins again and
the word that starts it are two. One bound for a whole run of eight minutes was wrong: 39 of 477 were late by it at a load that went from 100 to 350. There, and in a shorter run, which plays after each landing, half of them may be late, for either reason, and none by more
than 20 s: at a load of 300 one of 114 took 11 s and the middle one 1.7 s, which says nothing of furb. A wait for a word on
the screen ends after a minute, so it finds what never comes and judges no time: one of 10 s ended 1.3 s before the word, on a machine that took twenty times as long. Then two people each give a command at one time, to two agents that number it alike, and each must read the answer to his own.
Last, forty messages go into a session where ten agents run commands and get replies one after the other: the middle one shows as received within that bound,
and the control, a message that is handed on only once an agent has its next reply, is late.

  uv run --no-project --with pyte python -B xtask/check/sent.py [messages] [seed]
  uv run --no-project --with pyte python -B xtask/check/sent.py --plant    the control alone, which one more window plays at each run: a proxy that loses one message and answers for the door must be seen"""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["pyte"]
# [tool.furb.sent]
# when = "asked"
# builds = true
# ///
import collections, contextlib, json, os, pathlib, random, shutil, socket, sqlite3, statistics, subprocess, sys, tempfile, threading, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
if program := os.environ.get("FURB_BIN"): os.environ.setdefault("FURB", program)  # the name by which kills.py and breaks.py find it
from concurrent.futures import ThreadPoolExecutor
from breaks import Play
from kills import goes
from window import FURB, SCRIPT, Window

WITHIN, WINDOWS = 1.0, 4

class Probe:
  """How long this machine takes for furb when it only says its version and for one sync of a file, again and again."""
  def __init__(self):
    self.took, self.shares, self.over = [], [], False
    threading.Thread(target=self.live, daemon=True).start()
  def live(self):
    with tempfile.NamedTemporaryFile(dir="/tmp") as file:
      while not self.over:
        began = time.time()
        subprocess.run([FURB, "--version"], stdout=subprocess.DEVNULL); file.write(b"x" * 4096); file.flush(); os.fsync(file.fileno())
        self.took.append((began, time.time())); time.sleep(0.05)
        began, used = time.perf_counter(), time.thread_time()
        while time.thread_time() < used + 0.005: pass
        self.shares.append((time.time(), (time.perf_counter() - began) / (time.thread_time() - used)))
  def stalls(self, a, b):
    """The seconds between two moments in which the machine stood still for the probe too."""
    usual = sorted(e - s for s, e in self.took)[len(self.took) // 2]
    return sum(min(e, b) - max(s, a) for s, e in self.took if e > a and s < b and e - s > 10 * usual)
  def bound(self, a, b, strict):
    """What a message may take between two moments: the bound as many times as others held up the processor then, and two starts of furb as they were then."""
    shares, took = [n for at, n in self.shares if a - 1 < at < b + 1], [e - s for s, e in self.took if e > a - 1 and s < b + 1]
    return WITHIN * max(1, statistics.mean(shares or [n for _, n in self.shares])) + (0 if strict else 2 * statistics.mean(took or [e - s for s, e in self.took]))

class Proxy:
  """Stands at the door in the place of the daemon, and hands on what each side says until it cuts the link."""
  def __init__(self, session, room, chance, plant, storm):
    self.room, self.session, self.chance, self.plant, self.storm, self.links, self.cuts, self.mine, self.over = room, session, chance, plant, storm, collections.deque(maxlen=14), 0, None, False
    self.armed, self.server = False, None  # armed: the next message meets a cut
    self.here = None  # the link by which the window came to its session, while it holds
    self.holds, self.ends = False, []  # holds: who comes is let in, and nobody hears him
    threading.Thread(target=self.stand, daemon=True).start()

  def stand(self):
    """Take the place of each new door of a daemon in one step."""
    link, real, new = (self.session / name for name in ("socket", "real", "new"))
    while not self.over:
      try:
        now = link.stat().st_ino
        if now != self.mine:
          with socket.socket(socket.AF_UNIX) as one: one.connect(str(link))  # the door of a daemon that was killed stays: who came there was held here for five seconds, where that door itself refuses him at once
          real.unlink(missing_ok=True); os.link(link, real)
          new.unlink(missing_ok=True)
          server = socket.socket(socket.AF_UNIX); server.bind(str(new)); server.listen(16)
          self.server, self.mine = server, new.stat().st_ino; os.rename(new, link); self.note("stands at a new door")
          threading.Thread(target=self.serve, args=(server, real), daemon=True).start()
      except (FileNotFoundError, ConnectionRefusedError): pass
      time.sleep(0.002)

  def leave(self):
    """Refuse who comes, as the door of a daemon that is gone does: one that is let in and then dropped would be another fault than a crash."""
    if self.server: self.server.close(); self.note("refuses")

  def serve(self, server, real):
    try: server.settimeout(0.2)
    except OSError: return  # it left before this began
    while not self.over:
      try: client, _ = server.accept()
      except TimeoutError: continue
      except OSError: break  # it left
      client.settimeout(None)
      if self.holds: self.ends.append(client); self.note("holds a link"); continue
      behind, end = None, time.monotonic() + 10
      while not behind:
        one = socket.socket(socket.AF_UNIX)
        try: one.connect(str(real)); behind = one
        except OSError:  # its door stands a moment before the daemon listens there, which a busy machine makes long, and one that was killed then never does
          one.close()
          if self.server is not server or server.fileno() < 0 or time.monotonic() > end or not serving(self.room): break
          time.sleep(0.01)
      if not behind: client.close(); self.note("nobody stands behind, so it refuses"); break  # the daemon died as this took its place
      self.note("a link"); threading.Thread(target=self.link, args=(client, behind), daemon=True).start()
    server.close()

  def hold(self, holds):
    """Cut each link, and from now on hear nobody, or everybody again."""
    self.holds = holds
    for one in self.ends:
      try: one.shutdown(socket.SHUT_RDWR)
      except OSError: pass
    self.ends = []

  def note(self, what): self.links.append(f"{time.monotonic() % 1000:.3f} {what}")

  def link(self, client, behind):
    """Hand on both ways. In a storm the way to the daemon ends after a number of bytes that chance gives, and else in the next message or right behind it."""
    self.ends += [client, behind]
    left = (self.chance.choice([60, 200, 500, 1000, 2000]) if self.cuts else 60) if self.storm else None  # the first one surely ends
    def there(got):
      """How much of this goes on before a cut, or None for all."""
      nonlocal left
      if left is not None and self.storm:
        left -= len(got)
        return max(left + len(got), 0) if left <= 0 else None
      if not self.armed or (at := got.find(b'"say"')) < 0: return None
      self.armed = False
      start, end = got.rfind(b"\n", 0, at) + 1, got.find(b"\n", at) + 1 or len(got)
      return end if self.chance.random() < 0.5 else self.chance.randrange(start, end)
    def to_daemon():
      try:
        while got := client.recv(1 << 16):
          if b'"window"' in got: self.here = client
          if self.plant and b"typed 2 end" in got:
            client.sendall(b"".join(json.dumps({"kept": json.loads(line)["key"], "n": 1, "row": 1}).encode() + b"\n" for line in got.splitlines() if b'"say"' in line)); continue
          if (most := there(got)) is not None: behind.sendall(got[:most]); self.cuts += 1; self.note(f"a cut after {most} of {len(got)}"); break
          behind.sendall(got)
      except (OSError, ValueError): pass
      shut()
    def shut():
      if self.here is client: self.here = None
      for one in (client, behind):
        try: one.shutdown(socket.SHUT_RDWR)
        except OSError: pass
    threading.Thread(target=to_daemon, daemon=True).start()
    try:
      while got := behind.recv(1 << 16): client.sendall(got)
    except OSError: pass
    shut()
    client.close(); behind.close()

def serving(room):
  """Each daemon that runs for this folder."""
  return subprocess.run(["pgrep", "-fl", f"furb serve {room}"], capture_output=True, text=True).stdout.splitlines()

def crash(w, proxy):
  """Kill the daemon as a crash does, or nothing while none stands: a cut comes at any moment here."""
  proxy.leave()
  subprocess.run(["pkill", "-KILL", "-f", f"furb serve {w.room}"])

def furnished(base, words):
  """A window on a session of its own, whose model says these words at each reply."""
  kit = base / "home/kits/script"; kit.mkdir(parents=True); (base / "room").mkdir()
  (base / "home/furb.toml").write_text('model = "script"\nkits.script.on = true\nkits.projects.names = false\n')
  (kit / "kit.toml").write_text('about = "a script"\ndefault = false\n[provider]\nmodels = ["script"]\nprogram = "script.py"\n')
  (kit / "script.py").write_text(SCRIPT); (kit / "script.py").chmod(0o755); (kit / "words").write_text(words)
  return Window(base)

def scene(number, many, seed, plant):
  """One session with one window and one command line, which say so many things together. It gives what is wrong, the times and what was met."""
  chance, met, took, wrong = random.Random(f"{seed}-{number}"), collections.Counter(), [], []
  base = goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-sent-", dir="/tmp")).resolve())
  w = furnished(base, "pass")
  typed, said, unsaid, storm = [], [], [], number == WINDOWS - 1 and not plant
  try:
    w.until("to main +script", 60)
    proxy = Proxy(w.session(), w.room, chance, plant, False)
    env = {**os.environ, "FURB_HOME": str(base / "home"), "USER": "bob"}
    while not proxy.here:  # the window came before the proxy, or by the door of a new daemon before the proxy stood there
      crash(w, proxy); proxy.here, end = None, time.monotonic() + 5
      while not proxy.here and time.monotonic() < end: w.rest(0.1)
    w.until("to main +script", 60)
    proxy.storm = storm
    for n in range(many):
      if n % 5 == 4:
        one = subprocess.Popen([FURB, "say", f"told {n} end"], cwd=w.room, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        said.append((n, one))
        if n % 10 == 9: time.sleep(chance.uniform(0, 0.02)); crash(w, proxy); met["the daemon dies while furb say talks"] += 1
        continue
      if n % 4 == 1 and not plant: crash(w, proxy); met["the daemon dies before a message"] += 1
      proxy.armed = n > 0 and not plant and (n % 4 == 0 or n % 16 in (7, 11, 15))
      began = time.time()
      w.type(f"@people typed {n} end\\r".replace("\\r", "\r"))
      if n % 4 == 2 and not plant: time.sleep(chance.uniform(0, 0.02)); crash(w, proxy); met["the daemon dies after a message"] += 1
      typed.append(n)
      if n % 16 == 3:
        w.until(f"typed {n} end", 60); w.kill(); w.open(); w.until("to main", 60); met["the window dies after it shows a message"] += 1  # an enter before its first page is no key of the input
      if storm: w.rest(chance.uniform(0, 0.3)); continue
      try: w.until(rf"to everyone\s+(✓ received|\d\d:\d\d)[^\n]*\n[^\n]*typed {n} end", 5 if plant and n == 2 else 60)
      except AssertionError as why:
        wrong.append(f"message {n} does not show as received. {len(serving(w.room))} daemons run, {sorted(p.name for p in w.session().iterdir())}, {(w.session() / 'daemon.log').read_text()[-300:]!r}, {time.monotonic() % 1000:.3f} {list(proxy.links)}: {str(why)[:300]}\n{w.text()}"); break
      if n: took.append((began, time.time(), n))  # the first one waits for what took the window to the proxy
    for n, one in said:
      try: out = one.communicate(timeout=60)[0]
      except subprocess.TimeoutExpired: one.kill(); wrong.append(f"furb say {n} has no end"); continue
      if one.returncode and storm: unsaid.append(f"told {n} end"); met["furb say tells that it did not go"] += 1
      elif one.returncode: wrong.append(f"furb say {n} exits {one.returncode}: {out[-300:]}")
    proxy.storm = proxy.armed = False
    if storm:  # so many wait at once that their numbers get a digit more, and then the window begins anew
      proxy.hold(True)
      for n in range(many, many + 12): w.type(f"@people typed {n} end\r"); w.until(f"typed {n} end", 20); typed.append(n)
      w.kill(); w.open(); proxy.hold(False); met["the window dies while twelve messages wait"] += 1
    met["the link is cut again and again" if storm else "the link is cut"] = proxy.cuts
    want = [f"typed {n} end" for n in typed] + [text for n, _ in said if (text := f"told {n} end") not in unsaid]
    def told():
      """What each person said by the log, in its order."""
      with contextlib.closing(sqlite3.connect(f"file:{w.session() / 'main/log'}?mode=ro", uri=True)) as db:
        return [json.loads(line)[4] for line, in db.execute("select said from entry where kind = 'message' and cause = 0 and undone is null order by row")]
    end = time.monotonic() + (3 if plant else 40)  # who waited 15 s to connect again needs no more, and a line that the control lost never comes
    while not {*told()} >= {*want} and time.monotonic() < end: w.rest(0.1)
    w.rest(0.5)  # a second one of a message comes right behind the first
    proxy.over = True
    texts = told()
    count = collections.Counter(texts)
    if lost := [text for text in want if not count[text]]: wrong.append(f"{len(lost)} of {len(want)} are lost, such as {lost[:3]}")
    if twice := [text for text in want + unsaid if count[text] > 1]: wrong.append(f"{len(twice)} stand twice, such as {twice[:3]}")
    if more := count.keys() - {*want, *unsaid}: wrong.append(f"nobody said {[*more][:3]}")
    order = [text for text in texts if text.startswith("typed")]
    if not wrong and order != want[:len(typed)]: wrong.append(f"the order is another one near {next(b for a, b in zip(order, want) if a != b)}")
  finally:
    try: w.kill()
    except OSError: pass
    subprocess.run(["pkill", "-KILL", "-f", f"furb serve {base}/room"])
    if not wrong: shutil.rmtree(base, ignore_errors=True)
  return {"wrong": [f"{one} (in {base})" for one in wrong], "took": took, "met": met, "count": len(typed) + len(said)}

def busy(plant=0):
  """How long a message takes in a session where ten agents run commands and get replies. The control hands a message on only once a reply of an agent ended, which takes so many seconds."""
  base = goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-sent-", dir="/tmp")).resolve())
  w, took = furnished(base, f"""tag = "".join(random.choices("abcdefgh", k=16))  # letters, since the same words with other numbers are no progress, and after six such replies an agent asks what now and works no more
await bash(f"echo {{tag}}; seq 400; sleep " + ("{plant or 1}" if me.name == "kid0" else "0.5"))
print(tag)"""), []
  def replies(agent):
    with contextlib.closing(sqlite3.connect(f"file:{w.session() / agent / 'log'}?mode=ro", uri=True)) as db: return db.execute("select count(*) from entry where kind = 'reply'").fetchone()[0]
  try:
    w.until("to main +script", 60)
    w.type("/run for n in range(10): ask(str, 'go', await start_agent(f'kid{n}'))\r")
    for n in range(10):
      end = time.monotonic() + 120
      while not (w.session() / f"kid{n}/log").exists() or replies(f"kid{n}") < 2:
        if time.monotonic() > end: raise AssertionError(f"kid{n} got no second reply in 120 s:\n{w.text()}")
        w.rest(0.2)
    before = sum(replies(f"kid{n}") for n in range(10))
    for n in range(3 if plant else 40):
      began = time.time()
      if plant:
        had = replies("kid0")
        while replies("kid0") == had: time.sleep(0.02)
      w.type(f"@people busy {n} end\r"); w.until(rf"to everyone\s+(✓ received|\d\d:\d\d)[^\n]*\n[^\n]*busy {n} end", 60)
      took.append((began, time.time())); w.rest(0.1)
    after = sum(replies(f"kid{n}") for n in range(10))
    if after - before < 10: raise AssertionError(f"the ten agents got {after - before} replies meanwhile, so this says nothing")
  finally:
    try: w.kill()
    except OSError: pass
    subprocess.run(["pkill", "-KILL", "-f", f"furb serve {base}/room"]); shutil.rmtree(base, ignore_errors=True)
  return {"took": took, "replies": after - before}

def answers():
  """What is wrong when two commands of one number run at once, one in each of two agents."""
  s = None
  last = lambda agent: s.rows("select coalesce(max(row), 0) from log", agent)[0][0]
  try:
    s = Play("answers")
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
  finally:
    if s: s.daemon.kill(); s.daemon.wait(); shutil.rmtree(s.folder, ignore_errors=True)

def warms():
  """The first session on a machine makes the interpreter ready, which takes a small one over a minute. So one does it alone, before six ask for it at once and none has it in time."""
  base = goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-sent-", dir="/tmp")).resolve()); w = furnished(base, "pass")
  try: w.until("to main +script", 240)
  finally: w.kill(); subprocess.run(["pkill", "-KILL", "-f", f"furb serve {base}/room"]); shutil.rmtree(base, ignore_errors=True)

def main():
  words = [word for word in sys.argv[1:] if word != "--plant"]
  if words[:1] == ["scene"]:
    print(json.dumps(scene(int(words[1]), int(words[2]), words[3], "--plant" in sys.argv))); return 0
  plant = "--plant" in sys.argv
  warms()
  many, seed = int(words[0]) if words else 100 if plant else 1000, words[1] if words[1:] else str(int(time.time()))
  each = [subprocess.Popen([sys.executable, "-B", __file__, "scene", str(n), str(many // (WINDOWS + 1) * (1 + (n == WINDOWS - 1))), seed, *["--plant"] * plant], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for n in range(WINDOWS)]
  begun = time.time()
  wrong, spans, met, count, probe = [], [], collections.Counter(), 0, Probe()
  commands = None if plant else ThreadPoolExecutor(1).submit(answers)
  control = None if plant else subprocess.Popen([sys.executable, "-B", __file__, "scene", "0", "4", seed, "--plant"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
  for n, one in enumerate(each):
    out, err = one.communicate()
    print(f"window {n} ended after {time.time() - begun:.0f} s", flush=True)
    try: got = json.loads(out)
    except ValueError: wrong.append(f"a scene broke: {err[-900:]}"); continue
    wrong += got["wrong"]; spans += got["took"]; met.update(got["met"]); count += got["count"]
  slow = max(1, statistics.mean(n for _, n in probe.shares))  # others that compute take the processor for a while each, so the middle one of these says nothing
  strict, begins = many >= 1000 and slow < 1.5, statistics.median(b - a for a, b in probe.took)
  bound = WITHIN * slow + (0 if strict else 2 * begins)
  took = sorted(b - a for a, b, _ in spans)
  late = [(round(b - a, 2), round(probe.stalls(a, b), 2), n, round(own, 2)) for a, b, n in spans if b - a > (own := probe.bound(a, b, strict))]
  ours = [one for one in late if one[0] - one[1] > one[3]]
  if ours and (strict or took[len(took) // 2] > bound or any(one[0] > 20 + one[3] for one in ours)): wrong.append(f"{len(ours)} of {len(took)} showed as received later than the machine let them, as (seconds, of them it stood still, number of the message, its bound): {sorted(ours, key=lambda one: -one[0] / one[3])[:6]}")
  if len(late) - len(ours) > len(took) / (10 if strict else 2): wrong.append(f"the machine stood still at {len(late) - len(ours)} messages, so this says nothing: {late[:6]}")
  if plant:
    seen = any("lost" in one for one in wrong)
    probe.over = True
    print("the control is seen" if seen else f"FAULT the control is not seen: {wrong[:3]}")
    return not seen
  wrong += commands.result()
  middle = lambda got: (statistics.median(b - a for a, b in got["took"]), statistics.median(probe.bound(a, b, False) for a, b in got["took"]))
  try:
    beside, most = middle(ten := busy())
    seen, least = middle(busy(4 + 3 * most))  # longer than the machine lets a message take by then
    if beside > most: wrong.append(f"while ten agents worked the middle message showed as received after {beside:.2f} s, and the machine let it in {most:.2f} s")
    if seen <= least: wrong.append(f"the control is not seen, a session that takes a message only after the reply of an agent: {seen:.2f} s of {least:.2f} s")
    print(f"while ten agents got {ten['replies']} replies, {len(ten['took'])} messages showed as received after {beside:.2f} s for the middle one, of {most:.2f} s that the machine let it have, and after {seen:.2f} s where a message waits for a reply")
  except (AssertionError, OSError, sqlite3.Error) as why: wrong.append(f"the session with ten agents: {str(why)[:900]}")
  probe.over = True
  if "are lost" not in (said := control.communicate()[0]): wrong.append(f"the control is not seen, a proxy that loses one message and answers for the door: {said[-300:]!r}")
  if min(met.values(), default=0) < 1 or len(met) < 6: wrong.append(f"not each kind of cut was met: {dict(met)}")
  print(f"seed {seed}: {count} messages. {dict(met)}. Received after {took[len(took) // 2]:.2f} s at the median, {took[len(took) * 99 // 100]:.2f} s at 99 of 100 and {took[-1]:.2f} s at most, on a machine that takes {slow:.1f} times as long as alone, and {begins:.2f} s for a program that ends at once and a sync. The middle one took " + ", ".join(f"{statistics.median(those):.2f} s {what}" for what, kinds in (("where the daemon died", (1, 2)), ("where the link was cut or the window died", (0, 3))) if (those := [b - a for a, b, n in spans if n % 4 in kinds])) if took else "nothing was typed")
  print(*[f"FAULT {one}" for one in wrong] or [f"{count} messages stand once and in their order, each received within {bound:.1f} s, but for {len(late) - len(ours)} at which the machine itself stood still" + f" and {len(ours)} others" * bool(ours)], sep="\n")
  return bool(wrong)

if __name__ == "__main__": sys.exit(main())
