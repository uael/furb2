"""better.py [ASPECT... | due]: is furb better than the program that it replaces, on every aspect? It prints who won each one when it was last measured, in a second and with no build, and exits 1
while furb loses one, or while nobody has measured one in the last week.

  better.py                 reads what stands, and says of each aspect that is missing or older than a week the command that measures it
  better.py ASPECT...       measures these on what landed last, and writes the value, the day, the build and the load into `last` of better.toml, which goes along with your next landing
  better.py due             the same for each aspect that is missing or older than a week, but for those with `long`. It takes minutes, so give it a moment in which the machine is quiet

xtask/check/better.toml holds the aspects, from what the owner asked and from what went wrong before, and not from what is good here. The old side is a
number with its day, its revision and how it came, so nobody needs that program. The new side comes from the command `new`: `find`
takes its numbers from what the command prints and adds them, and with no `find` the number is 0 when the command holds and 1 when it does not.
A difference of `spread` or less is none. An aspect with no `new` is judged by people or models, who write `last` by hand. One with `long` costs hours, memory or a model, so only its name measures it.
A plain run measured all of them once: it took 13 minutes at a load of 200, nobody waited for it, and the losses that it told came from the load. With FURB_ROOT another folder is measured, and nothing is written.

  uv run -q --no-project xtask/check/better.py --feel                     what a person feels: the start, a key, and what furb takes while it rests
  uv run -q --no-project xtask/check/better.py --feel PROGRAM READY [NAME=VALUE...]   the same of another program for a terminal, in a home of its own. READY is a
                                                     pattern that its screen shows once it takes keys. {base} in a VALUE names its folder

  uv run -q --no-project xtask/check/better.py --pairs COUNT PROGRAM READY [NAME=VALUE...]   the start of furb and of that program in turn, with the ratio of each pair, which says who is faster also on a busy machine

For furb-land: --feel <a folder with nothing but it>/furb-land 'Write below|Ask for a change' 'FURB_CONFIG_DIR={base}/conf' 'FURB_HOME={base}/furb' 'HOME={base}'. In a second folder it opens on its home page,
which shows the second of these words. Play the two in turn, three times each: the start of furb alone went from 0.36 to 1.19 s with the load. Until 25 December its daemon was never ended and
never counted, since it is known by the folder in which it works alone: its older numbers are those of a start beside it and of the memory of its window. A session of it opens from `<record>.snapshot`, and replays its whole record without that file: 95 to 263 s for two agents of 29 replies each at a load of 150 to 300, so look whether the file stands before you compare an opening. An aspect that nobody measures is a loss that nobody sees: --feel had ended by a fault of its own for a day, and behind that furb took five times the memory of furb-land."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "tiktoken"]
# [tool.furb.better]
# when = "asked"
# ///
import collections, contextlib, datetime, fcntl, functools, math, os, pathlib, random, re, shutil, signal, statistics, struct, subprocess, sys, tempfile, time, tomllib
sys.dont_write_bytecode = True
ROOT = pathlib.Path(__file__).resolve().parents[2]
ASPECTS = ROOT / "xtask/check/better.toml"
WEEK, GIVEN = 7, os.environ.get("FURB_ROOT")
PLANT = {"about": "a planted loss", "unit": "s", "better": "less", "old": {"value": 1}, "new": "echo took 1.5 s", "find": r"took ([\d.]+)"}

def last(got):
  """The end of what a command printed, with no marks of a traceback."""
  return " / ".join([line.strip() for line in (got.stdout + got.stderr).splitlines() if line.strip(" ^~")][-2:])[-300:]

@functools.cache
def said(command): return subprocess.run(command, shell=True, cwd=ROOT, capture_output=True, text=True)

def number(row):
  """What the command of an aspect says now, or why it says nothing."""
  got = said(row["new"])
  if "find" not in row: return int(got.returncode != 0), "" if not got.returncode else last(got)
  found = re.findall(row["find"], got.stdout)
  return (sum(float(one.replace(",", "")) for one in found), "") if found else (None, f"it printed no number: {last(got)}")

def standing(name, row):
  """What an aspect was at its last measure, or why that says nothing of now."""
  how = f"better.py {name} measures it{', but ' + row['long'] if 'long' in row else ''}" if row.get("new") else "judges say it" if "new" not in row else "nothing measures it here"
  if "last" not in row: return None, f"nobody measured it here yet: {how}"
  if (days := (datetime.date.today() - row["last"]["at"]).days) >= WEEK: return None, f"it was {row['last']['value']} {days} days ago, which is too long: {how}"
  return row["last"]["value"], ""

def kept(name, value, revision):
  """Writes what was measured beside the aspect. Another run can write at the same time, so the file is read anew under its lock."""
  line = f'last = {{ value = {value:.10g}, at = {datetime.date.today()}, revision = "{revision}", load = {os.getloadavg()[0]:.0f} }}\n'
  with open(ASPECTS, "r+") as file:
    fcntl.flock(file, fcntl.LOCK_EX); parts = re.split(r"(?m)^(?=\[)", file.read())
    n = next(n for n, part in enumerate(parts) if part.startswith(f"[{name}]\n"))
    parts[n] = re.sub(r"(?m)^(?=owner = )", lambda _: line, re.sub(r"(?m)^last = .*\n", "", parts[n]), count=1)
    file.seek(0); file.write("".join(parts)); file.truncate()

def judged(row, value):
  """Who wins an aspect, as furb, equal, before or nobody."""
  old = row.get("old", {}).get("value")
  if value is None or old is None: return "nobody"
  if abs(value - old) <= row.get("spread", 0): return "equal"
  return "furb" if (value < old) == (row["better"] == "less") else "before"

@contextlib.contextmanager
def landed():
  """What landed last, in a copy that stays the same while this runs, for each command that measures the new side. FURB_ROOT names another folder to judge."""
  if GIVEN: yield; return
  place = ROOT / "target" / f"better-{os.getpid()}"
  subprocess.run(["cp", "-RL", ROOT / "target/ready", place], check=True)
  os.environ.update(FURB=str(place / "furb"), FURB_BIN=str(place / "furb"), FURB_ROOT=str(place))
  try: yield
  finally: shutil.rmtree(place, ignore_errors=True)

def main(words):
  rows = tomllib.loads(ASPECTS.read_text()); names = [name for name, row in rows.items() if row.get("new") and "long" not in row and standing(name, row)[0] is None] if words == ["due"] else words
  if unknown := {*names} - {*rows}: sys.exit(f"no aspect is named {sorted(unknown)}: {', '.join(rows)}")
  if none := [name for name in names if not rows[name].get("new")]: sys.exit(f"no command measures {', '.join(none)}")
  now, why = {}, {}
  if names:
    with landed():
      for name in names:
        now[name], why[name] = number(rows[name])
        if now[name] is not None and not GIVEN: kept(name, now[name], os.path.basename(os.path.realpath(ROOT / "target/ready")))
  faults, wins = [], collections.Counter()
  for name, row in rows.items():
    if names and name not in names: continue
    old = row.get("old", {}); value, note = (now[name], why[name]) if name in now else standing(name, row)
    won = judged(row, value); wins[won] += 1
    if "value" not in old: note = f"nobody measured it before: {old.get('why', '')}"
    show = lambda value: "?" if value is None else f"{value:,.10g}" if value == int(value) or value > 100 else f"{value:.3g}"
    print(f"{won:7} {name:16} {show(old.get('value')):>14} -> {show(value):<12} {row['unit']:24} {row['about']}", flush=True)
    if won in ("before", "nobody") or note: faults.append(f"FAULT {name}: {'furb loses: ' if won == 'before' else ''}{note or row['about']}{' (' + row['note'] + ')' if 'note' in row else ''}. Owner {row['owner']}")
  print(*faults, sep="\n")
  aged = {"last": {"value": 0, "at": datetime.date.today() - datetime.timedelta(WEEK)}, "new": "true"}
  if (seen := judged(PLANT, number(PLANT)[0])) != "before" or standing("aged", aged)[0] is not None: faults.append("x"); print(f"FAULT the control is missed: a planted loss is told as {seen}, and a number of a week ago as {standing('aged', aged)[0]}")
  else: print("the control is seen: a planted loss is told as one, and a number of a week ago as none")
  print(f"Of {wins.total()} aspects furb wins {wins['furb']}, {wins['equal']} are equal, it loses {wins['before']}, and {wins['nobody']} are not measured")
  return bool(faults)

def sides(program, env):
  """What opens one program in a terminal, in a home of its own: its folder, its window, a field of each of its processes, and what ends them all."""
  import window
  base = window.stage("better") if not program else pathlib.Path(tempfile.mkdtemp(prefix="better-", dir="/tmp")).resolve()
  if not program and (stands := pathlib.Path(window.FURB).resolve().parent).joinpath("kits").exists():  # as the installer puts it there, and what stands in its folder is measured by the aspect `program`
    shutil.copytree(stands, base / "ready", symlinks=True, ignore=shutil.ignore_patterns("snapshots")); (base / "ready/snapshots").mkdir()
  if program:
    shutil.copytree(pathlib.Path(program).resolve().parent, base / "bin"); window.FURB = base / "bin" / pathlib.Path(program).name
  class Side(window.Window):
    def __init__(self, folder="room"): self.folder = folder; super().__init__(base, env=dict(one.replace("{base}", str(base)).split("=", 1) for one in env))
    def open(self):
      self.room = base / self.folder; self.room.mkdir(exist_ok=True)
      if program: self.words = [str(self.furb)]
      super().open()
  def its(w, field):
    """A field of each process of this side: its window, what names its folder, and what works in it or runs a program that stands there: the daemon of furb-land names none and runs from another place, so it was never ended, and each of its starts counted as one without a daemon."""
    if sys.platform == "darwin": there = {int(pid) for pid, at in re.findall(r"^p(\d+)\n((?:[fn].*\n)*)", subprocess.run(["lsof", "-w", "-a", "-d", "txt,cwd", "-Fpn"], capture_output=True, text=True).stdout, re.M) if f"\nn{base}/" in "\n" + at}
    else: there = {int(p.parent.name) for p in pathlib.Path("/proc").glob("[0-9]*/*") if p.name in ("exe", "cwd") and os.path.realpath(p).startswith(f"{base}/")}
    rows = [line.split(None, 2) for line in subprocess.run(["ps", "-axo", f"pid=,{field}=,args="], capture_output=True, text=True).stdout.splitlines()]
    return {int(pid): got for pid, got, args in rows if int(pid) in {w.pid, *there} or str(base) in args}
  def end(w):
    for pid in {*its(w, "pid")} - {w.pid}:  # its own child is ended and waited for by kill()
      try: os.kill(pid, signal.SIGKILL)
      except ProcessLookupError: pass
    with contextlib.suppress(OSError): w.kill()  # one that never came is gone, and what it said is the fault to read
  return base, Side, its, end

def pairs(count, program, ready, *env):
  """The start of furb beside that of another program in turn, A B B A, with no daemon of either. Each pair falls within some seconds, so the load of the machine falls on both, and the ratio of each pair counts."""
  both = {"furb": (*sides("", ()), "to main +script"), "the other": (*sides(program, env), ready)}; rows = []
  def start(name):
    base, Side, its, end, ready = both[name]; began = time.monotonic(); w = Side()
    try:
      w.until(ready); shown = time.monotonic() - began; w.type("zqz"); w.until("zqz"); typed = time.monotonic() - began; w.type("\x15"); w.rest(0.3)
    finally: end(w)
    return shown, typed
  try:
    for name in both: start(name)  # the first one of a home makes what later ones find
    for n in range(int(count)): rows.append({name: start(name) for name in [*both][::1 - n % 2 * 2]}); print(" ".join(f"{name} {shown:.2f} {typed:.2f}" for name, (shown, typed) in sorted(rows[-1].items())), f"load {os.getloadavg()[0]:.0f}", flush=True)
  finally:
    for base, *_ in both.values(): shutil.rmtree(base, ignore_errors=True)
  for at, what in enumerate(("the window shows", "it shows what is typed at once")):
    logs = [math.log(row["furb"][at] / row["the other"][at]) for row in rows]; drawn = sorted(statistics.mean(random.Random(n).choices(logs, k=len(logs))) for n in range(4000))
    print(f"until {what}: furb {statistics.median(row['furb'][at] for row in rows):.3f} s, the other {statistics.median(row['the other'][at] for row in rows):.3f} s at the median of {len(rows)} pairs, furb over it {math.exp(statistics.mean(logs)):.2f} [{math.exp(drawn[100]):.2f} {math.exp(drawn[3899]):.2f}]")

def feel(program="", ready="to main +script", *env):
  """Measure a program in a terminal. The load of the machine stands beside the times, since they grow with it."""
  base, Side, each, ends = sides(program, env); its, end = lambda field: each(w, field), lambda: ends(w)
  def cpu(): return sum(sum(float(part) * 60 ** n for n, part in enumerate(reversed(got.replace("-", ":").split(":")))) for got in its("time").values())
  def held():
    """The memory of its processes in MB, with what macOS compressed: the resident size leaves that out, and falls while nothing is freed."""
    if sys.platform != "darwin": return sum(int(kb) for kb in its("rss").values()) / 1024
    told = "".join(subprocess.run(["footprint", str(pid)], capture_output=True, text=True).stdout for pid in its("pid"))
    return sum(float(n) * {"KB": 1 / 1024, "MB": 1, "GB": 1024}[unit] for n, unit in re.findall(r"^\S.*Footprint: ([\d.]+) (KB|MB|GB)", told, re.M))
  def own(furb=False): return [p for p in base.rglob("*") if p.is_file() and not p.is_symlink() and (at := p.relative_to(base).parts[0]) != "bin" and (at == "ready") is furb]
  def size(furb=False):
    """What its files take on the disk, in MB, or those of furb itself. macOS says where each part of a file stands, so what a clone shares with its source counts once."""
    if sys.platform != "darwin": return sum(p.lstat().st_size for p in own(furb)) / 1e6
    os.sync(); parts, total, last = [], 0, 0
    for path in own(furb):
      with contextlib.suppress(FileNotFoundError), path.open("rb") as file:
        at, whole = 0, path.stat().st_size
        while at < whole:
          try: _, many, place = struct.unpack("<Iqq", fcntl.fcntl(file, 65, struct.pack("<Iqq", 0, whole - at, at)))  # F_LOG2PHYS_EXT
          except OSError: many, place = 4096, -1  # a hole takes none
          if place >= 0: parts.append((place, place + many))
          at += max(many, 4096)
    for lo, hi in sorted(parts): total += max(0, hi - max(lo, last)); last = max(last, hi)
    return total / 1e6
  def most(stood):
    """The largest files that came, with their MB."""
    def large(path):
      with contextlib.suppress(FileNotFoundError): return path.lstat().st_size / 1e6  # a file of a moment, such as the end of a job, goes while this looks
      return 0
    came = sorted(((large(p), str(p.relative_to(base))) for p in own() if p not in stood), reverse=True)
    return ", ".join(f"{place} {large:.1f}" for large, place in came[:7])
  w, starts, typed, beside, common, rounds = None, [], [], [], [], int(os.environ.get("STARTS", 5))
  try:
    for n in range(rounds + 1):
      began = time.monotonic(); w = Side(); w.until(ready); starts.append(time.monotonic() - began)
      w.type("zqz"); w.until("zqz"); typed.append(time.monotonic() - began); w.type("\x15"); w.rest(0.5)  # a window can draw what it knows from before, and take no key yet
      began = time.monotonic(); subprocess.run([sys.executable, "-I", "-c", "import asyncio, http.client, json, sqlite3"], check=True); common.append(time.monotonic() - began)
      if n < rounds: end()
    for n in range(rounds): w.kill(); began = time.monotonic(); w = Side(); w.until(ready); beside.append(time.monotonic() - began); w.rest(0.5)
    print(f"the first start {starts[0]:.2f} s, a start {statistics.median(starts[1:]):.3f} s at the median of {rounds}, {min(starts[1:]):.3f} to {max(starts[1:]):.3f} s, at a load of {os.getloadavg()[0]:.0f}", flush=True)
    print(f"what is typed at once shows {statistics.median(typed[1:]):.3f} s after a start. Each start {' '.join(f'{one:.2f}' for one in starts)}, and each key {' '.join(f'{one:.2f}' for one in typed)}", flush=True)
    print(f"beside a daemon that runs {statistics.median(beside):.3f} s, {min(beside):.3f} to {max(beside):.3f} s. A Python with four modules, to compare two machines: {statistics.median(common):.3f} s, {min(common):.3f} to {max(common):.3f} s", flush=True)
    if os.environ.get("ONLY") == "start": return  # two programs in turn, each for less than a minute, meet the same load
    w.rest(5)
    keys = []
    for n in range(1, 41): w.type("x"); keys.append(w.until("x" * n + "(?!x)")); w.rest(0.03)
    w.rest(5); w.raw = b""
    before, began = cpu(), time.monotonic()
    w.rest(20)
    print(f"a key {statistics.median(keys) * 1000:.1f} ms at the median of 40, {max(keys) * 1000:.1f} ms at most")
    print(f"at rest {(cpu() - before) / (time.monotonic() - began) * 100:.2f} % of a core, and {len(w.raw)} bytes to the terminal in 20 s")
    print(f"memory {held():.0f} MB in {len(its('pid'))} processes")
    print(f"disk {size():.1f} MB")
    w.type("\x15hello\r"); w.rest(15)
    print(f"after a message {(one := held()):.0f} MB, and {size():.1f} MB on the disk")
    print("the largest there: " + most(()))
    if not program:
      print(f"its own folder then takes {size(True):.1f} MB")
      w.type("\x15/run [start_agent(f'more{n}') for n in range(20)] and None\r"); w.rest(75)  # an agent gives its memory back 10 s after its last event, and on a full machine the last of them begins late: 20 s told 12.6 MB at a load of 198 and 1.5 at 124, and 45 s told 2.5 at 179
      print(f"each more agent {(held() - one) / 20:.1f} MB")
    end(); before, stood = size(), {*base.rglob("*")}; w = Side("other"); w.until(ready); w.type("hello\r"); w.rest(15)
    print(f"a second session, in another folder, {size() - before:.1f} MB on the disk, most of it " + most(stood))
  finally:
    if w: end()
    shutil.rmtree(base, ignore_errors=True)

if __name__ == "__main__":
  words = sys.argv[1:]
  if words[:1] == ["--pairs"]:
    with landed(): sys.exit(pairs(*words[1:]))
  if words[:1] != ["--feel"]: sys.exit(main(words))
  with contextlib.nullcontext() if words[1:] or os.environ.get("FURB") else landed(): sys.exit(feel(*words[1:]))  # by hand it once waited 7 minutes for its place, and then took a program of target/debug that was older than its source
