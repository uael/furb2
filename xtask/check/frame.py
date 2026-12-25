"""frame.py: what one frame of the window costs and which widget takes it, on the lines of a real session, in the Python of this machine.

  uv run -q --no-project xtask/check/frame.py keep LINES [ROOM] [seconds=40]   what a window that opens on the session of ROOM is told, each line with its time, and how much of each kind. It only reads,
                                                                         but the daemon sends all of the past for it, as for a window that opens
  uv run -q --no-project xtask/check/frame.py LINES [TREE]                     plays them into the widgets of TREE: the milliseconds of a step while the past comes, and those of a frame at rest,
                                                                         each with the functions that take them
  uv run -q --no-project xtask/check/frame.py more LINES NEW BEFORE WHAT       the function that takes more in the tree NEW than in BEFORE, for the `rest`, a `key`, the `wheel` or the `restart`: xtask/check/judged.py asks it

`sample` shows only the sandbox of a window that computes all the time, and this names the function. The sandbox takes some 2.5 times as long. LINES holds words of people: keep it out of the repository."""
# /// script
# requires-python = "==3.15.*"
# [tool.furb]  # no check: who changes the window calls it
# ///
import collections, cProfile, json, os, pathlib, pstats, select, subprocess, sys, time, tomllib, types

ROOT = pathlib.Path(__file__).resolve().parents[2]

def keep(out, room=".", seconds="seconds=40"):
  most, room, began = float(seconds.removeprefix("seconds=")), os.path.realpath(room), time.monotonic()
  p = subprocess.Popen([os.environ.get("FURB_BIN", ROOT / "target/ready/furb"), "socket"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=room)
  def give(line): p.stdin.write(json.dumps(line).encode() + b"\n"); p.stdin.flush()
  give({"open": room, "session": None})
  rows, left, size, many = [], b"", collections.Counter(), collections.Counter()
  while (now := time.monotonic() - began) < most:
    if not select.select([p.stdout], [], [], 0.2)[0]: continue
    if not (got := os.read(p.stdout.fileno(), 1 << 20)): break
    *lines, left = (left + got).split(b"\n")
    if lines and not rows: give({"window": True, "entries": {}, "last": 0, "view": "main", "most": 300}); give({"look": "agents", "agents": True})
    rows += [(now, line) for line in lines]
  p.terminate()
  pathlib.Path(out).write_bytes(b"".join(b"%.4f %s\n" % row for row in rows))
  for _, line in rows:
    kind = next(iter(said := json.loads(line)), "")
    if kind == "entry": kind = " ".join(["entry", said["entry"]["said"][0], *[str(name).rstrip("0123456789") for name in said["entry"]["said"][1:2] if said["entry"]["said"][0] == "done"]])
    size[kind] += len(line); many[kind] += 1
  print(f"{len(rows)} lines, {sum(size.values()) / 1e6:.1f} MB\n" + "\n".join(f"{n / 1e6:9.2f} MB {many[k]:6} lines: {k}" for k, n in size.most_common(12)))

def costs(what, p):
  print(f"\n{what}")
  stats = pstats.Stats(p, stream=sys.stdout).sort_stats("cumulative")
  stats.print_stats("window|widgets|side|context|" + "|".join(path.parent.name for path in ROOT.glob("kits/*/window.py")), 25)

def begun(lines, tree):
  """The widgets of a tree in the Python of this machine, before the first line: their names, a step, and the lines."""
  tree = pathlib.Path(tree)
  sys.modules["_furb"] = types.SimpleNamespace(library=lambda name: None)
  sys.modules["kernel"] = kernel = types.ModuleType("kernel")
  exec(compile((tree / "crates/furb-agent/interpreter/kernel.py").read_text() + (tree / "crates/furb-client/widgets/kernel.py").read_text(), "kernel", "exec"), kernel.__dict__)
  own = sorted((p for p in (tree / "crates/furb-client/widgets").glob("*.py") if p.name not in ("kernel.py", "window.py")), key=lambda p: (p.name != "widgets.py", p.name))
  kits = [p for p in sorted(tree.glob("kits/*/window.py")) if tomllib.loads((p.parent / "kit.toml").read_text()).get("default")]
  kernel.begin((tree / "crates/furb-client/widgets/window.py").read_text(), [["furb", "".join(f"\x0c{p.name}\n{p.read_text()}" for p in own)], *[[p.parent.name, p.read_text()] for p in kits]], {})
  furb, now, rows = kernel.furb, [time.time(), 0], [json.loads(line.partition(b" ")[2]) for line in open(lines, "rb") if b"{" in line]
  def step(*events, far=0.12):
    now[:] = now[0] + far, now[1] + 1
    began = time.process_time(); kernel.step(json.dumps([*now, events])); return (time.process_time() - began) * 1000
  own = sorted((p for p in (tree / "crates/furb-client/widgets").glob("*.py") if p.name not in ("kernel.py", "window.py")), key=lambda p: (p.name != "widgets.py", p.name))
  step(["open", {"id": "x", "session": "x", "folder": "~/room", "zone": "+0000", "width": 200, "height": 57, "opened": "", "anew": False, "far": False, "words": []}, None])
  furb.seen.update({row["seen"]: {"at": 0, "got": []} for row in rows if "seen" in row})
  return furb, step, rows

def more(lines, new, before, what):
  """The function that takes more in one tree than in another, for a frame at `rest`, a `key`, a turn of the `wheel` or the `restart`, as JSON. What it asks of a library counts as its own."""
  spent = []
  for tree in (new, before):
    furb, step, rows = begun(lines, tree)
    took, stack, last = collections.Counter(), [], 0
    def look(frame, kind, _):
      nonlocal last
      code = frame.f_code
      if kind not in ("call", "return") or not (path := PLACES.get(code.co_filename) or (f"kits/{code.co_filename}/window.py" if code.co_filename in furb.sys_kits else "")): return
      now = time.process_time_ns()
      if stack: took[stack[-1]] += now - last
      if kind == "call": stack.append((path, code.co_name, code.co_firstlineno))
      elif stack: stack.pop()
      last = time.process_time_ns()
    furb.sys_kits = {p.parent.name for p in pathlib.Path(tree).glob("kits/*/window.py")}
    events, times = {"rest": [], "key": [["type", "x"]], "wheel": [["wheel", "wheelup", ""]], "restart": []}[what], 20
    feed = lambda: [step(*[["line", row] for row in rows[at:at + 40]], far=0.01) for at in range(0, len(rows), 40)]
    if what != "restart": feed(); step()
    sys.setprofile(look)
    if what == "restart": feed(); step()
    else: [step(*events) for _ in range(times)]
    sys.setprofile(None)
    spent.append({(path, name): (ns / 1e6 / (1 if what == "restart" else times), line) for (path, name, line), ns in took.items()})
  now, was = spent
  (path, name), (cost, line) = max(now.items(), key=lambda one: one[1][0] - was.get(one[0], (0, 0))[0])
  old = was.get((path, name), (0, 0))[0]
  print(json.dumps({"path": path, "name": name, "line": line, "new": cost, "before": old} if cost > 1.2 * old + 0.05 else None))
PLACES = {"window": "crates/furb-client/widgets/window.py", **{p.name: f"crates/furb-client/widgets/{p.name}" for p in (ROOT / "crates/furb-client/widgets").glob("*.py") if p.name not in ("window.py", "kernel.py")}}

def play(lines, tree=ROOT):
  furb, step, rows = begun(lines, tree)
  took, at, p = [], 0, cProfile.Profile()
  while at < len(rows) and len(took) < 260:  # as they come: what fits in one read of the pipe
    batch, size = [], 0
    while at < len(rows) and size < 1 << 16: batch.append(["line", rows[at]]); size += len(str(rows[at])); at += 1
    if len(took) == 200: p.enable()
    took.append(step(*batch, far=0.01))
  p.disable()
  print(f"{at} of {len(rows)} lines in {len(took)} steps: {sorted(took)[len(took) // 2]:.1f} ms at the median, {max(took):.0f} at most, with {len(furb.calls)} calls, of which {len(furb.running())} run")
  if len(took) > 200: costs("a step while the past comes, each count over 60 of them", p)
  if at < len(rows): step(*[["line", row] for row in rows[at:]])
  took = sorted(step() for _ in range(40)); (p := cProfile.Profile()).enable()
  for _ in range(40): step()
  p.disable()
  print(f"\na frame at rest: {took[20]:.1f} ms at the median, {took[-1]:.1f} at most, with {len(furb.calls)} calls, of which {len(furb.running())} run")
  costs("a frame at rest, each count over 40 of them", p)

if len(sys.argv) < 2: sys.exit(__doc__)
{"keep": keep, "more": more}[sys.argv[1]](*sys.argv[2:]) if sys.argv[1] in ("keep", "more") else play(*sys.argv[1:])

