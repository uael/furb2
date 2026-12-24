"""better.py [ASPECT...] [--all]: is furb better than the program that it replaces, on every aspect? It prints who wins each one, and exits 1
while furb loses one or nobody has measured one.

xtask/check/better.toml holds the aspects, from what the owner asked and from what went wrong before, and not from what is good here. The old side is a
number with its day, its revision and how it came, so nobody needs that program. The new side is measured at each run, by a command: `find`
takes its numbers from what the command prints and adds them, and with no `find` the number is 0 when the command holds and 1 when it does not.
A difference of `spread` or less is none. An aspect with `long` costs minutes, memory or a model: it is measured by its name or with --all, and until then it counts as not measured.

  python3 xtask/check/better.py --feel                     what a person feels: the start, a key, and what furb takes while it rests
  python3 xtask/check/better.py --feel PROGRAM READY [NAME=VALUE...]   the same of another program for a terminal, in a home of its own. READY is a
                                                     pattern that its screen shows once it takes keys. {base} in a VALUE names its folder"""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "tiktoken"]
# [tool.furb.better]
# when = "asked"
# builds = true
# ///
import functools, os, pathlib, re, shutil, signal, statistics, subprocess, sys, tempfile, time, tomllib
sys.dont_write_bytecode = True
ROOT = pathlib.Path(__file__).resolve().parents[2]
PLANT = {"about": "a planted loss", "unit": "s", "better": "less", "old": {"value": 1}, "new": "echo took 1.5 s", "find": r"took ([\d.]+)"}

def last(got):
  """The end of what a command printed, with no marks of a traceback."""
  return " / ".join([line.strip() for line in (got.stdout + got.stderr).splitlines() if line.strip(" ^~")][-2:])[-300:]

@functools.cache
def said(command): return subprocess.run(command, shell=True, cwd=ROOT, capture_output=True, text=True)

def number(row):
  """What a command says of an aspect now, or why it says nothing."""
  got = said(row["new"])
  if "find" not in row: return int(got.returncode != 0), "" if not got.returncode else last(got)
  found = re.findall(row["find"], got.stdout)
  return (sum(float(one.replace(",", "")) for one in found), "") if found else (None, f"it printed no number: {last(got)}")

def judged(row, value):
  """Who wins an aspect, as furb, equal, before or nobody."""
  old = row.get("old", {}).get("value")
  if value is None or old is None: return "nobody"
  if abs(value - old) <= row.get("spread", 0): return "equal"
  return "furb" if (value < old) == (row["better"] == "less") else "before"

def main(words):
  rows = tomllib.loads((ROOT / "xtask/check/better.toml").read_text())
  names = [word for word in words if word != "--all"]
  if unknown := {*names} - {*rows}: sys.exit(f"no aspect is named {sorted(unknown)}: {', '.join(rows)}")
  faults = []
  for name, row in rows.items():
    if names and name not in names: continue
    old = row.get("old", {})
    if row["new"] == "": value, why = None, "nothing measures it here"
    elif "long" in row and not (names or "--all" in words): value, why = None, f"not measured in this run: {row['long']}"
    else: value, why = number(row)
    won = judged(row, value)
    if "value" not in old: why = f"nobody measured it before: {old.get('why', '')}"
    show = lambda value: "?" if value is None else f"{value:,.10g}" if value == int(value) or value > 100 else f"{value:.3g}"
    print(f"{won:7} {name:16} {show(old.get('value')):>14} -> {show(value):<12} {row['unit']:24} {row['about']}", flush=True)
    if won in ("before", "nobody") or why: faults.append(f"FAULT {name}: {'furb loses: ' if won == 'before' else ''}{why or row['about']}{' (' + row['note'] + ')' if 'note' in row else ''}. Owner {row['owner']}")
  print(*faults, sep="\n")
  if (seen := judged(PLANT, number(PLANT)[0])) != "before": faults.append("x"); print(f"FAULT the control is missed: a planted loss is told as {seen}")
  else: print("the control is seen: a planted loss is told as one")
  print(f"{said.cache_info().currsize - 1} commands ran, {len(faults)} aspects are lost or not measured")
  return bool(faults)

def feel(program="", ready="to main +script", *env):
  """Measure a program in a terminal. The load of the machine stands beside the times, since they grow with it."""
  import window
  base = window.stage("better") if not program else pathlib.Path(tempfile.mkdtemp(prefix="better-", dir="/tmp")).resolve()
  if program:
    (base / "room").mkdir()
    shutil.copytree(pathlib.Path(program).resolve().parent, base / "bin")
  class Side(window.Window):
    def __init__(self):
      super(window.Window, self).__init__()
      self.base, self.size, self.room, self.who = base, (100, 30), base / "room", "ada"
      self.furb = str(base / "bin" / pathlib.Path(program).name) if program else window.FURB
      self.words, self.env = [self.furb], {**os.environ, **dict(one.replace("{base}", str(base)).split("=", 1) for one in env)}
      self.open()
  def its(field):
    """A field of each process of this side: its window, and what names its folder."""
    rows = [line.split(None, 2) for line in subprocess.run(["ps", "-axo", f"pid=,{field}=,args="], capture_output=True, text=True).stdout.splitlines()]
    return {int(pid): got for pid, got, args in rows if int(pid) == w.pid or str(base) in args}
  def cpu(): return sum(sum(float(part) * 60 ** n for n, part in enumerate(reversed(got.replace("-", ":").split(":")))) for got in its("time").values())
  def held():
    """The memory of its processes in MB, with what macOS compressed: the resident size leaves that out, and falls while nothing is freed."""
    if sys.platform != "darwin": return sum(int(kb) for kb in its("rss").values()) / 1024
    told = "".join(subprocess.run(["footprint", str(pid)], capture_output=True, text=True).stdout for pid in its("pid"))
    return sum(float(n) * {"KB": 1 / 1024, "MB": 1, "GB": 1024}[unit] for n, unit in re.findall(r"^\S.*Footprint: ([\d.]+) (KB|MB|GB)", told, re.M))
  def size(): return sum(p.lstat().st_size for p in base.rglob("*") if p.is_file() and p.relative_to(base).parts[0] != "bin") / 1e6
  def end():
    for pid in its("pid"):
      try: os.kill(pid, signal.SIGKILL)
      except ProcessLookupError: pass
    w.kill()
  w, starts = None, []
  try:
    for n in range(6):
      began = time.monotonic(); w = Side(); w.until(ready); starts.append(time.monotonic() - began)
      if n < 5: w.rest(0.5); end()
    w.rest(5)
    keys = []
    for n in range(1, 41): w.type("x"); keys.append(w.until("x" * n + "(?!x)")); w.rest(0.03)
    w.rest(5); w.raw = b""
    before, began = cpu(), time.monotonic()
    w.rest(20)
    print(f"the first start {starts[0]:.2f} s, a start {statistics.median(starts[1:]):.3f} s at the median of 5, {max(starts[1:]):.3f} s at most, at a load of {os.getloadavg()[0]:.0f}")
    print(f"a key {statistics.median(keys) * 1000:.1f} ms at the median of 40, {max(keys) * 1000:.1f} ms at most")
    print(f"at rest {(cpu() - before) / (time.monotonic() - began) * 100:.2f} % of a core, and {len(w.raw)} bytes to the terminal in 20 s")
    print(f"memory {held():.0f} MB in {len(its('pid'))} processes")
    print(f"disk {size():.1f} MB")
    w.type("\x15hello\r"); w.rest(15)
    print(f"after a message {(one := held()):.0f} MB, and {size():.1f} MB on the disk")
    if not program:
      w.type("\x15/run [start_agent(f'more{n}') for n in range(20)] and None\r"); w.rest(20)
      print(f"each more agent {(held() - one) / 20:.1f} MB")
  finally:
    if w: end()
    shutil.rmtree(base, ignore_errors=True)

if __name__ == "__main__":
  words = sys.argv[1:]
  sys.exit(feel(*words[1:]) if words[:1] == ["--feel"] else main(words))
