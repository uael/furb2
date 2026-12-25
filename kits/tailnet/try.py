#!/usr/bin/env python3
"""try.py: does the node let in whom it should, and nobody else? Two machines of one person and a stranger meet in a tailnet of this machine alone: the stand-in for the
servers of Tailscale is the one with which Tailscale tests itself, in node/stand_test.go. The sessions are real ones of the furb in $FURB_BIN, with no model.

  try.py [CASE ..]    needs Go. No Tailscale, no login and no service of the person is touched"""
# /// script
# [tool.furb.tailnet]
# when = "after"
# on = "mac"
# builds = true
# reads = ["kits/tailnet", "kits/invite"]
# ///
import concurrent.futures, contextlib, gzip, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, threading, time
import build

HERE = pathlib.Path(__file__).resolve().parent
ROOT = next((one for one in HERE.parents if (one / "Cargo.toml").exists()), None)
sys.path.insert(1, str(ROOT / "xtask/check"))
import kills
FURB = os.environ.get("FURB_BIN") or str(ROOT / "target/ready/furb")
# In place of launchctl: it runs what the file of the service says, as the system does.
LAUNCHCTL = """#!/usr/bin/env python3
import os, plistlib, signal, subprocess, sys, time
act, pid = sys.argv[1], os.environ["PIDS"]
def lives():
  try: number = int(open(pid).read()); os.kill(number, 0); return number
  except (OSError, ValueError): return 0
if act == "print": sys.exit(not lives())
if act == "bootout" and lives(): os.kill(lives(), signal.SIGTERM)
if act == "bootstrap":
  said = plistlib.load(open(sys.argv[3], "rb"))
  run = subprocess.Popen(said["ProgramArguments"], env=said["EnvironmentVariables"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(said["StandardErrorPath"], "w"), start_new_session=True)
  open(pid, "w").write(str(run.pid))
"""

def until(holds, most=40):
  end = time.monotonic() + most
  while time.monotonic() < end:
    with contextlib.suppress(OSError, ValueError, KeyError, subprocess.CalledProcessError):
      if got := holds(): return got
    time.sleep(0.05)
  raise AssertionError(f"in {most} s this never came: {holds.__doc__ or f'line {holds.__code__.co_firstlineno}'}")

class Stand:
  def __init__(self, base, program):
    self.run = subprocess.Popen([program, "-test.run", "TestStand", "-test.timeout", "30m"], env={**os.environ, "STAND": "1"}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(base / "stand.log", "w"), text=True)
    self.url = self.hears()
  def hears(self):
    for line in self.run.stdout:
      if line.startswith("STAND "): return line.split()[1]
    raise AssertionError("the stand-in ended")
  def logins(self):
    self.run.stdin.write("logins\n"); self.run.stdin.flush()
    return json.loads(next(line for line in self.run.stdout if line.startswith("STAND "))[6:])
  def __call__(self, order):
    self.run.stdin.write(order + "\n"); self.run.stdin.flush()
    assert self.hears() == "true", f"the stand-in could not {order}"

class Link:
  """A stream to a machine, as a client holds one."""
  def __init__(self, machine, to, first):
    self.run = subprocess.Popen([machine.node, "dial", machine.home, to], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
    self.lines, self.over = [], False
    threading.Thread(target=self.reads, daemon=True).start(); self.says(first)
  def reads(self):
    for line in self.run.stdout: self.lines.append(line)
    self.over = True
  def says(self, said): self.run.stdin.write(json.dumps(said) + "\n"); self.run.stdin.flush()
  def hears(self, pattern, most=40):
    try: return until(lambda: next((line for line in self.lines if re.search(pattern, line)), None), most)
    except AssertionError: raise AssertionError(f"{pattern!r} never came: {self.lines[-3:]} {self.run.poll()}") from None
  def ends(self): until(lambda: self.over); return self.lines[-1] if self.lines else self.run.stderr.read()

class Device(Link):
  """A device with no furb, such as a phone, or that of a stranger."""
  def __init__(self, world, name, to):
    self.name = name; at = world.base / f"device-{name}"; at.mkdir(exist_ok=True)
    for one in world.kids:
      if one.name == name: one.run.kill(); one.run.wait()
    self.run = subprocess.Popen([world.program, "-test.run", "TestDevice"], env={**os.environ, "DEVICE_DIALS": to, "DEVICE_NAME": name, "DEVICE_DIR": str(at), "FURB_TAILNET_CONTROL": world.stand.url}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
    self.lines, self.over = [], False; world.kids.append(self)
    threading.Thread(target=self.reads, daemon=True).start()
  def says(self, said): self.run.stdin.write((said if isinstance(said, str) else json.dumps(said)) + "\n"); self.run.stdin.flush()

class Machine:
  def __init__(self, world, name):
    self.world, self.name = world, name
    self.at = world.base / name; self.home = self.at / "furb"; self.room = self.at / "room"
    for one in self.home, self.room: one.mkdir(parents=True)
    (self.at / ".cache").mkdir(); (self.at / ".cache/furb-v2").symlink_to(world.ready)  # what a first start makes, once for all homes
    (self.home / "furb.toml").write_text("kits.invite.on = true\n")
    (self.home / "furb").symlink_to(FURB); (self.home / "tailnet").mkdir(mode=0o700)
    self.node = str(self.home / "tailnet/node"); shutil.copy2(world.node, self.node)
    (self.home / "tailnet/node.of").write_text(world.digest)
    self.env = {"HOME": str(self.at), "PATH": f"{world.tools}:{os.environ['PATH']}", "SHELL": "/bin/sh", "FURB_HOME": str(self.home), "FURB_TAILNET_CONTROL": world.stand.url, "FURB_TAILNET_NAME": name, "PIDS": str(self.at / "pid"), "PYTHONDONTWRITEBYTECODE": "1", "FURB_INTERPRETER": os.environ.get("FURB_INTERPRETER") or os.path.expanduser("~/.cache/furb-v2/interpreter"), **{one: os.environ[one] for one in ("FURB_ROOT",) if one in os.environ}}
    self.run, self.texts = None, HERE
  def kit(self, *words):
    got = subprocess.run([sys.executable, self.texts / "tailnet.py", *words], env=self.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
    return got.stdout + got.stderr
  def furb(self, *words, **more): return subprocess.run([FURB, *words], cwd=self.room, env={**self.env, **more}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
  def serves(self):
    self.run = subprocess.Popen([self.node, "serve", self.home], env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(self.at / "node.log", "a")); return self
  def asks(self, **words): return json.loads(subprocess.run([self.node, "ask", self.home, json.dumps(words)], capture_output=True, text=True, check=True).stdout)
  def runs(self):
    until(lambda: self.asks(status=True)["state"] == "Running"); return self
  def sees(self, *names): until(lambda: {one["name"] for one in self.asks(status=True)["machines"]} >= {*names}); return self

class World:
  def __init__(self, base, built):
    self.base, self.tools = base, base / "tools"; self.tools.mkdir()
    self.node, stand = str(built / "node"), str(built / "stand")
    self.digest, self.ready = build.digest(), built / "ready"
    (self.tools / "launchctl").write_text(LAUNCHCTL); (self.tools / "launchctl").chmod(0o755)
    self.program, self.stand, self.all, self.kids = stand, Stand(base, stand), {}, []
  def machine(self, name): self.all[name] = one = Machine(self, name); return one
  def logins(self): return self.stand.logins()
  def ends(self):
    for one in self.kids: one.run.kill()
    for one in self.all.values():
      if one.run: one.run.kill()
      with contextlib.suppress(OSError, ValueError): os.kill(int((one.at / "pid").read_text()), signal.SIGKILL)
    self.stand.run.kill()
    kills.after.over([str(self.base)], True)  # a command can outlive its daemon, name neither and still write into the folder

ROOM = {"open": "~/room"}
def pair(w):
  mini, mac = w.machine("mini").serves().runs(), w.machine("mac").serves().runs()
  mac.sees("mini"); mini.sees("mac")
  return mini, mac

def lets_in(w):
  """Another machine of his opens a session there as its owner, speaks, reads the list and the machines, and a program stands in ways for each."""
  mini, mac = pair(w)
  at = time.monotonic(); link = Link(mac, "mini", ROOM); link.hears('"opened"'); print(f"  the session opened after {time.monotonic() - at:.2f} s")
  link.says({"window": True, "view": "main", "most": 10}); you = json.loads(link.hears('"you"')); assert you["may"] == "command", you
  link.says({"key": "k1", "to": "main", "say": "Wash the car"}); link.hears('"kept": ?"k1"')
  each = []
  for n in range(50):
    at = time.perf_counter(); link.says({"look": f"p{n}", "people": True}); link.hears(f'"seen": ?"p{n}"'); each.append(time.perf_counter() - at)
  print(f"  a look there and back in {sorted(each)[25] * 1e3:.0f} ms, by looks each 50 ms")
  (mini.at / "shop").mkdir(); id = until(lambda one=Link(mac, "mini", {"sessions": ["new", "~/shop"]}): one.over and one.lines[-1].strip()); assert re.fullmatch("[0-9a-f]{12}", id), id
  got = Link(mac, "mini", {"sessions": ["rename", "nobody", "x"]}).hears("refused"); assert "nobody" in json.loads(got)["why"], got
  rows = json.loads(Link(mac, "mini", {"sessions": True}).hears('"sessions"'))["sessions"]; assert {one["first"] for one in rows} >= {"Wash the car"} and id in [one["id"] for one in rows], rows
  assert [one["name"] for one in json.loads(Link(mac, "mini", {"machines": True}).hears("machines"))["machines"]] == ["mac"]
  way = until(lambda: (mac.home / "ways/mini").read_text() and mac.home / "ways/mini", 10)
  got = subprocess.run([way], input=json.dumps({"machines": True}) + "\n", capture_output=True, text=True, timeout=20).stdout; assert '"mac"' in got, got
  assert "furb-mini" not in (mini.at / "node.log").read_text() + (mac.at / "node.log").read_text(), "the log names a machine"

def refuses(w):
  """A stranger, a device with a tag and a guest who asks for more get one line that says why, whatever they claim. A guest whom the owner invited gets in as himself, and a phone of his own login as the owner."""
  mini, mac = pair(w)
  mini.furb("say", "Wash the car")
  guests = mini.home / "tailnet/guests.json"
  to = mini.asks(status=True)["name"] + ":7433"
  def came(name, first, tag=False, same=False):
    w.stand("same " + ("yes" if same else "no")); one = Device(w, name, to); one.hears("^UP")
    if tag: w.stand("tag " + name); time.sleep(1)
    one.says("go"); one.says(first); return one
  def refused(one, kind): said = json.loads(one.hears("refused")); assert said.get("kind") == kind, said; assert not any('"opened"' in line for line in one.lines), one.lines
  phone = came("phone", ROOM, same=True); phone.hears('"opened"'); phone.says({"window": True, "view": "main", "most": 10}); assert json.loads(phone.hears('"you"'))["may"] == "command"
  for first in ROOM, {**ROOM, "login": "", "owner": True}, {"login": "bob"}, {"sessions": True}, {"machines": True}, {"to": "voice"}: refused(came(f"eve{len(w.kids)}", first), "invite")
  refused(came("server", ROOM, tag=True, same=True), "tag")
  bob = came("bob", ROOM); refused(bob, "invite")
  login = next(one["login"] for one in w.logins() if one["name"] == "bob"); got = mini.furb("say", f"/invite bob tailnet:{login.upper()} may=read"); assert guests.exists() and json.loads(guests.read_text()) == {login: "bob"}, got.stdout + got.stderr
  def again(first): one = Device(w, "bob", to); one.hears("^UP"); one.says("go"); one.says(first); return one
  for first in {"sessions": True}, {"machines": True}, {"to": "voice"}: refused(again(first), "invite")
  bob = again(ROOM); bob.hears('"opened"'); bob.says({"window": True, "view": "main", "most": 10}); you = json.loads(bob.hears('"you"')); assert (you["you"], you["may"]) == ("@bob", "read"), you
  bob.says({"key": "b1", "to": "main", "say": "Open the door"}); bob.hears('"refused": ?"b1"')
  (mini.at / "other").mkdir(); one = again({"open": "~/other"}); one.hears("nobody invited bob")
  ports = subprocess.run(["lsof", "-nP", "-a", "-p", str(mini.run.pid), "-iTCP", "-sTCP:LISTEN"], capture_output=True, text=True).stdout; assert not ports, f"a port of the machine is open: {ports}"
  assert (mini.home / "tailnet/socket").stat().st_mode & 0o077 == 0 and (mini.home / "tailnet").stat().st_mode & 0o077 == 0

def ends_one(w):
  """A device that is ended loses its open windows at once, with a line that says why, stays out also after the node began again, and comes in again once he lets it."""
  mini, mac = pair(w)
  link = Link(mac, "mini", ROOM); link.hears('"opened"'); link.says({"window": True, "view": "main", "most": 10}); link.hears('"you"')
  told = mini.kit(); assert re.search(r"furb-mac .*1 open now", told), told
  at = time.monotonic(); told = mini.kit("end", "furb-mac"); assert "ended." in told, told
  last = json.loads(link.ends()); assert last["kind"] == "ended", last
  print(f"  its window ended {time.monotonic() - at:.2f} s after the press")
  mini.run.terminate(); mini.run.wait(); mini.serves().runs()
  until(lambda: "ended" in Link(mac, "mini", ROOM).ends())
  mini.kit("let", "furb-mac"); Link(mac, "mini", ROOM).hears('"opened"')

def comes_back(w):
  """The node is killed under an open window. The next stream goes on in the same session, and the daemon never ended."""
  mini, mac = pair(w)
  link = Link(mac, "mini", ROOM); link.hears('"opened"'); link.says({"key": "k1", "to": "main", "say": "Wash the car"}); link.hears('"kept": ?"k1"')
  mini.run.kill(); mini.run.wait(); mini.serves().runs()
  def opens():
    """a stream to the node that began again"""
    with contextlib.suppress(AssertionError): return (one := Link(mac, "mini", ROOM)).hears('"opened"', 5) and one  # what goes to the one that was killed is lost, so a client tries anew
  again = until(opens, 60)
  again.says({"key": "k1", "to": "main", "say": "Wash the car"}); again.hears('"kept": ?"k1"')

def turned_on(w):
  """/tailnet on asks him to sign in, then shows the code. The same word again changes nothing, and off leaves no service, no socket and no way."""
  if sys.platform != "darwin": return
  w.stand("asks yes"); one = w.machine("mini")
  assert "/tailnet on turns it on" in one.kit()
  told = one.kit("on"); url = re.search(r"on this page: (\S+)", told); assert url, told
  w.stand("signs " + url[1]); one.runs(); told = one.kit(); assert "\u2588" in told and "furb-mini" in told, told
  was = (one.at / "pid").read_text(); one.kit("on"); assert (one.at / "pid").read_text() == was, "a second on began it anew"
  assert (one.home / "tailnet").stat().st_mode & 0o077 == 0
  assert url[1] not in "".join(path.read_text(errors="replace") for path in (one.home / "tailnet").glob("*") if path.is_file() and path.name != "node"), "the address of the sign-in stands in a file"
  told = one.kit("off"); assert "not in your tailnet" in told, told
  assert not [*(one.at / "Library/LaunchAgents").glob("*")] and not (one.home / "tailnet/socket").exists()

def ends_soon(w):
  """The sign-in of a machine ends after 180 days. He is told it before, signs in anew while the old one serves, and one that ended comes back the same way."""
  if sys.platform != "darwin": return
  one = w.machine("mini"); one.kit("on"); one.runs(); w.stand("asks yes"); assert "sign-in ends" not in one.kit()
  def anew():
    told = one.kit("on"); url = re.search(r"on this page: (\S+)", told); assert url, told
    return "signs " + url[1]
  w.stand("ends 200"); until(lambda: "/tailnet on signs it in anew" in one.kit())
  page = anew(); assert one.asks(status=True)["state"] == "Running"; w.stand(page); until(lambda: "sign-in ends" not in one.kit() and "furb-mini" in one.kit())
  w.stand("ends -1"); until(lambda: "/tailnet on signs it in again" in one.kit())
  w.stand(anew()); one.runs(); until(lambda: "\u2588" in one.kit())

def brought_along(w):
  """The node that a release brings beside the kit is taken, where Go could build none: it has no module of others there, and may fetch none. Without that file the older node goes on."""
  if sys.platform != "darwin": return
  one = w.machine("mini"); one.texts = one.at / "kit"; shutil.copytree(HERE, one.texts)
  one.env |= {"GOPROXY": "off", "GOTOOLCHAIN": "local"}
  def digest():
    with open(one.texts / "node/main.go", "a") as file: file.write("// another text\n")
    return subprocess.run([sys.executable, "-Bc", "import build; print(build.digest())"], cwd=one.texts, capture_output=True, text=True, check=True).stdout.strip()
  now = digest(); pathlib.Path(one.node).write_bytes(b"an older one")
  (one.texts / f"node/{now}.gz").write_bytes(gzip.compress(pathlib.Path(w.node).read_bytes()))
  told = one.kit("on"); assert (one.home / "tailnet/node.of").read_text() == now and one.asks(status=True)["state"], told
  digest(); told = one.kit("on"); assert "nothing changed" in told, told
  assert (one.home / "tailnet/node.of").read_text() == now and one.asks(status=True)["state"]

CASES = lets_in, refuses, ends_one, comes_back, turned_on, ends_soon, brought_along
def main():
  built = pathlib.Path(tempfile.mkdtemp(prefix="tn"))
  for got in build.built(built / "node"), build.ran("test", "-c", "-o", built / "stand", "."):
    if got.returncode: sys.exit(got.stdout)
  (built / "ready").mkdir()
  def plays(case):
    """Each case has a tailnet, homes and sessions of its own, so they play beside each other."""
    world, begun = World(kills.goes(pathlib.Path(tempfile.mkdtemp(dir="/tmp", prefix="furb-tn")).resolve()), built), time.monotonic()
    try: case(world); print(f"{case.__name__}: holds, {time.monotonic() - begun:.0f} s", flush=True)
    except Exception as why: print(f"{case.__name__}: FAULT {type(why).__name__} {str(why)[:1500]}", flush=True); return 1
    finally: world.ends()
    return 0
  with concurrent.futures.ThreadPoolExecutor(4) as beside: bad = sum(beside.map(plays, [case for case in CASES if not sys.argv[1:] or case.__name__ in sys.argv[1:]]))
  shutil.rmtree(built)
  print(f"{len(sys.argv[1:]) or len(CASES)} cases, {bad} faults"); sys.exit(bool(bad))
main()
