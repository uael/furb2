"""interpreter.py [fresh] [WALKS]: prove that interpreter.wasm is one value: the same bytes from each build, and the same memory from the same events.

It makes both files with crates/furb-agent/interpreter/build.sh when they are missing. The proofs, each with a control that must break it:
  builds   two builds, in two folders that both start empty, give the same bytes; a third one that tells the compiler another date does not
  doors    the interpreter asks for a module, the time and chance, and for nothing else; with the clock or the chance of this machine its memory differs
  snapshot    the memory after each event, put in a new instance and played on, ends as a run from the first event does; with one event less it does not
  walks    the walks of orders.py get the same answer from the interpreter and from native Python at each step; with one other word in the text they do not
  fuel     a loop with no end stops with the same memory each time, the memory from before it goes on as if it never ran, and the stopped one
           does not; a clock stops it with another memory each time
  depth    what nests too deep is an error of Python that a word can read; on a small stack of the host it ends the interpreter
The three builds take minutes, so their result stays until an output changes: an edit that gives the same bytes costs one build. fresh makes
them again. WALKS is 50, and more of them find more. It exits 1 on a fault."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["wasmtime"]
# [tool.furb.interpreter]
# when = "asked"
# reads = ["crates/furb-agent/interpreter", "crates/furb-agent/text", "kits"]
# ///
import hashlib, json, os, pathlib, re, shutil, statistics, subprocess, sys, threading, time
import wasmtime, wasmtime._ffi as ffi
here = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(here / "xtask/check")); sys.dont_write_bytecode = True
import orders
CACHE = pathlib.Path.home() / ".cache/furb-v2/interpreter"
STACK, FUEL, PAGE = 64 << 20, 10 ** 13, 4096
WALKS = next((int(x) for x in sys.argv[1:] if x.isdecimal()), 50)
digest = lambda data: hashlib.sha256(data).hexdigest()

def engine(stack=STACK, clock=False, cache=True):
  """What the daemon must set too: each line here changes what a step gives, or where it ends."""
  c = wasmtime.Config()
  c.cranelift_nan_canonicalization, c.wasm_relaxed_simd, c.wasm_threads = True, False, False
  c.consume_fuel, c.epoch_interruption = not clock, clock
  if cache: c.cache = True
  ffi.wasmtime_config_async_stack_size_set(c.ptr(), 2 * STACK)  # the bound of max_wasm_stack, which the binding does not name
  c.max_wasm_stack = stack
  return wasmtime.Engine(c)

class Program:
  """interpreter.wasm as machine code, under one engine."""
  def __init__(self, **k): self.engine = engine(**k); self.module = wasmtime.Module.from_file(self.engine, str(CACHE / "interpreter.wasm")); self.clock = k.get("clock", False)

class Fault(Exception): pass

class Interpreter:
  """One instance. now and chance stand for the clock and the chance of this machine, which only a control gives."""
  def __init__(self, program, snapshot=b"", now=None, chance=None):
    self.at, self.row, self.draws, self.now, self.chance = 0.0, 0, 0, now, chance
    self.store, linker = wasmtime.Store(program.engine), wasmtime.Linker(program.engine)
    if program.clock: self.store.set_epoch_deadline(1)
    else: self.store.set_fuel(FUEL)
    for i in program.module.imports: linker.define(self.store, i.module, i.name, wasmtime.Func(self.store, i.type, getattr(self, i.name), access_caller=True))
    self.exports = linker.instantiate(self.store, program.module).exports(self.store); self.memory = self.exports["memory"]
    if snapshot:
      self.memory.grow(self.store, len(snapshot) - self.memory.data_len(self.store) >> 16); self.memory.write(self.store, snapshot, 0)
  def clock_time_get(self, caller, clock, precision, at): self.memory.write(caller, int((self.now() if self.now else self.at) * 1e9).to_bytes(8, "little"), at); return 0
  def random_get(self, caller, at, size):
    self.draws += 1; self.memory.write(caller, self.chance(size) if self.chance else hashlib.shake_128(f"{self.row} {self.draws}".encode()).digest(size), at)
    return 0
  def library(self, caller, at, size): return self.lend(caller, LIBRARY.get(bytes(self.memory.read(caller, at, at + size)).decode(), "").encode())
  def lend(self, store, data): self.memory.write(store, data, self.exports["room"](store, len(data))); return len(data)
  def ask(self, link, asked):
    size = self.exports[link](self.store, self.lend(self.store, asked)); at = self.exports["said"](self.store)
    got = bytes(self.memory.read(self.store, at, at + abs(size)))
    if size < 0: raise Fault(got.decode())
    return got
  def step(self, data): self.at, self.row, _ = json.loads(data); self.draws = 0; return self.ask("step", data.encode())
  @property
  def snapshot(self): return bytes(self.memory.read(self.store, 0, self.memory.data_len(self.store)))

def boot(program, engine=orders.TEXTS["engine"], kits=(), **k):
  g = Interpreter(program, **k); g.ask("boot", json.dumps([orders.KERNEL, engine, kits]).encode())
  return g

SCRIPT = [["created", "agent1", "script"], ["ask", "ask0", "int", "go", [], "@ada"],
  "import colorsys, os, time\nseen = [time.time(), random.random(), uuid.uuid4().hex, os.urandom(4), id(colorsys)]\nprint(seen)",
  "big = [str(i) * 3 for i in range(400000)]\nwait = asyncio.create_task(asyncio.sleep(5))\nprint(len(big))",
  "print(await bash('ls'))", ["done", "bash", [0, "src"], None], ["message", "@ada", "", "", "hello"],
  "del big\nprint(len({str(i / 7): i ** 0.5 for i in range(20000)}), float('inf') * 0)", "answer(1)"]

def play(interpreter, moves=SCRIPT):
  """Gives each event of a script its row and the names that the interpreter made. Returns them as the log would hold them, with the last answer."""
  log, names, row = [], {}, 0
  for move in moves:
    row += 1; event = ["done", names["reply"], [move, 100], None] if isinstance(move, str) else [names.get(x, x) if isinstance(x, str) else x for x in move]
    log.append(json.dumps([float(row), row, event]))
    got = interpreter.step(log[-1])
    for kind, *_ in json.loads(got)["calls"]: row += 1; names[kind] = f"{kind}{row}"
  return log, got

faults = []
def law(name, holds, seen, control, broken):
  """A proof holds when its law does and when its control breaks it."""
  faults.extend([name] * (not holds) + [f"control of {name}"] * (not broken))
  print(f"{name}: {'holds' if holds else 'FAULT'}: {seen}\n  control: {'breaks it' if broken else 'NOT SEEN'}: {control}", flush=True)

def builds(fresh):
  made = CACHE / "proof" / digest((CACHE / "interpreter.wasm").read_bytes() + (CACHE / "library.json").read_bytes())[:16]
  for old in (CACHE / "proof").glob("*"):
    if fresh or old != made: shutil.rmtree(old)
  seen = {}
  for name, date in ("one", 0), ("another/deeper/place", 0), ("late", 86400):
    at, note = made / name, made / f"{name.split('/')[0]}.json"
    if not note.exists():
      shutil.rmtree(at, ignore_errors=True); start = time.time()
      got = subprocess.run([here / "crates/furb-agent/interpreter/build.sh", at / "out", at / "work"], env={**os.environ, "EPOCH": str(date)}, capture_output=True, text=True)
      objects = [f.stat().st_mtime for f in (at / "work").glob("Python-*/**/*.o")]; archive = next((at / "work").rglob("libpython3.15.a"), None)
      if not archive or not (at / "out/library.json").exists(): sys.exit(f"the build in {at} failed: {got.stderr[-2000:]}")
      archive = archive.read_bytes()
      note.write_text(json.dumps({"code": got.returncode, "at": time.strftime("%F %T", time.localtime(start)), "seconds": round(time.time() - start), "objects": len(objects),
        "all newer": min(objects) >= start, "names its folder": str(at / "work").encode() in archive, "archive": digest(archive)[:16],
        "interpreter": digest((at / "out/interpreter.wasm").read_bytes())[:16], "library": digest((at / "out/library.json").read_bytes())[:16]}))
      shutil.rmtree(at)
    seen[name] = json.loads(note.read_text())
  a, b, late = seen.values()
  law("builds", a["code"] == b["code"] == 0 and (a["interpreter"], a["library"]) == (b["interpreter"], b["library"]) and a["archive"] != b["archive"]
    and all(x["all newer"] and x["names its folder"] for x in (a, b)), [a, b], late, late["code"] == 1 and late["interpreter"] != a["interpreter"])

def exports(program, base):
  names = sorted(f"{i.module}.{i.name}" for i in program.module.imports); ends = {}
  for name, k in ("the time of the event", {}), ("the clock of this machine", {"now": time.time}), ("the chance of this machine", {"chance": os.urandom}):
    ends[name] = [digest((play(g := boot(program, **k)), g.snapshot)[1])[:16] for _ in range(2)]
  a, *others = ends.values()
  law("doors", names == ["furb.library", "wasi_snapshot_preview1.clock_time_get", "wasi_snapshot_preview1.random_get"] and len(set(a)) == 1,
    [names, a], dict([*ends.items()][1:]), all(len(set(x)) == 2 for x in others))

def snapshots(program, base):
  g = Interpreter(program, base); log, _ = play(g); end = g.snapshot; g, kept = Interpreter(program, base), [base]
  for data in log: g.step(data); kept.append(g.snapshot)
  def on(snapshot, rest):
    h = Interpreter(program, snapshot); [h.step(data) for data in rest]
    return h.snapshot
  same = [on(kept[n], log[n:]) == end for n in range(len(log) + 1)]
  law("snapshot", all(same) and len(end) > len(base), f"{sum(same)} of {len(same)} prefixes end in {digest(end)[:16]}, and the memory went from {len(base) >> 10} to {len(end) >> 10} KB",
    f"with event {len(log) - 1} left out it ends in {digest(short := on(kept[-3], log[-1:]))[:16]}", short != end)

class Pair:
  """The kernel of orders.py as two that must agree."""
  steps = 0
  # In a traceback this machine names a module of the library by its file and shows its line. The interpreter has no file, so it names the module.
  frame = re.compile(r'File \\"' + re.escape(os.path.dirname(os.__file__)) + r'/([^"\\]+?)(?:/__init__)?\.py\\", (line \d+, in \S+?\\n)(?:    .*?\\n)*')
  def named(self, text): return self.frame.sub(lambda m: f'File \\"{m[1].replace("/", ".")}\\", {m[2]}', text)
  def __init__(self, native, interpreter): self.native, self.interpreter = native, interpreter
  def __getattr__(self, name): return getattr(self.native, name)  # the laws read the state of the native one
  def step(self, data):
    Pair.steps += 1; a, b = self.named(self.native.step(data).decode()).encode(), self.interpreter.step(data)
    if a != b:
      n = max(0, next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b))) - 80)
      raise Fault(f"at {data[:200]}: native ...{a[n:n + 300]} and interpreter ...{b[n:n + 300]}")
    return a

def walks(program, base):
  class Both(orders.Walk):
    snapshots = {}
    def step(self, *event):
      if not isinstance(self.kernel, Pair):
        kits = json.dumps(self.kits)
        if kits not in self.snapshots: self.snapshots[kits] = boot(program, self.word(self.engines[0]), [*self.kits.values()]).snapshot
        self.kernel = Pair(self.kernel, Interpreter(program, self.snapshots[kits]))
      super().step(*event)
    word = staticmethod(lambda text: text)
  orders.Walk = Both; hook, sys.unraisablehook = sys.unraisablehook, lambda *_: None  # words of a walk that is over
  seen = [orders.walk(orders.TEXTS, "interpreter", n)[0] for n in range(WALKS)]; steps, kinds = Pair.steps, len(Both.snapshots)
  Both.snapshots, Both.word = {}, staticmethod(lambda text: text.replace("Your turn", "Thy turn"))
  other = [orders.walk(orders.TEXTS, "interpreter", n)[0] for n in range(2)]; sys.unraisablehook = hook
  bad = [x for x in seen if x]
  law("walks", not bad and kinds > 1, f"{len(bad)} of {WALKS} walks differ, the first: {bad[0][:1200]}" if bad else f"{WALKS} walks on {kinds} snapshots, each with other kits, {steps} steps, each answer the same bytes",
    [(x or "")[:160] for x in other], all(x and "native" in x for x in other))

def fuel(program, base):
  g = Interpreter(program, base); log, _ = play(g, SCRIPT[:4]); before = g.snapshot; row = json.loads(log[-1])[1] + 2
  LOOP = json.dumps([90.0, row, ["done", f"reply{row - 1}", ["n, seen = 0, []\nwhile True:\n  n += 1\n  if n % 1000 == 0: seen.append(n)", 1], None]])
  NEXT = json.dumps([91.0, row + 1, ["message", "@ada", "", "", "still there?"]])
  def cut(program, snapshot, stop):
    h = Interpreter(program, snapshot); stop(h)
    try: h.step(LOOP); why = "it ended"
    except wasmtime.Trap as x: why = x.message.strip().splitlines()[-1].strip()
    return h, digest(h.snapshot)[:16], why
  def after(h):
    try: h.step(NEXT); return digest(h.snapshot)[:16]
    except (Fault, wasmtime.Trap) as x: return str(x).strip().splitlines()[-1].strip()
  a, b = (cut(program, before, lambda h: h.store.set_fuel(400_000_000)) for _ in range(2)); good, again = after(Interpreter(program, before)), after(Interpreter(program, before))
  a[0].store.set_fuel(FUEL); stopped = after(a[0]); timed = Program(clock=True)
  def alarm(h): threading.Timer(0.3, timed.engine.increment_epoch).start()
  c, d = (cut(timed, before, alarm)[1:] for _ in range(2))
  law("fuel", a[1:] == b[1:] and "fuel" in a[2] and good == again and len(good) == 16, f"both stop in {a[1]} by {a[2]!r}, and the next event on the memory before gives {good}",
    f"the next event on the stopped memory gives {stopped!r}; a clock stops it in {c} and {d}", stopped != good and c[0] != d[0] and "interrupt" in c[1])

def depth(program, base):
  words = {"free": "a = []\nfor _ in range(1000000): a = [a]\ndel a\nprint('freed')", "repr": "a = []\nfor _ in range(100000): a = [a]\nrepr(a)", "json": "json.loads('[' * 100000)", "sort": "def f(x): return sorted([1, 2], key=f)\nimport sys; sys.setrecursionlimit(10 ** 9); f(1)"}
  def tell(program, code):
    try: _, got = play(Interpreter(program, base), [*SCRIPT[:2], code])
    except wasmtime.Trap as x: return x.message.strip().splitlines()[-1].strip()
    return "RecursionError" if b"RecursionError: Stack overflow" in got else "freed" if b'"freed' in got else got.decode()[-300:]
  seen = {n: tell(program, c) for n, c in words.items()}; small = Program(stack=1 << 20); less = {n: tell(small, c) for n, c in words.items()}
  law("depth", seen == {"free": "freed", "repr": "RecursionError", "json": "RecursionError", "sort": "RecursionError"}, seen, less, all("stack exhausted" in x for x in less.values()))

def measure(program, base):
  def ms(f, n=1):
    took = []
    for _ in range(n): t = time.perf_counter(); f(); took.append((time.perf_counter() - t) * 1000)
    return round(statistics.median(took), 2)
  g = Interpreter(program, base); log, _ = play(g, SCRIPT[:4]); before = g.snapshot; row = json.loads(log[-1])[1] + 2; small = json.dumps([90.0, row, ["done", f"reply{row - 1}", ["x = 1\nprint(x)", 1], None]])
  took, used, h = [], [], None
  for _ in range(20): h = Interpreter(program, before); took.append(ms(lambda: h.step(small))); used.append(FUEL - h.store.get_fuel())
  now = h.snapshot; changed = [k for k in range(0, len(now), PAGE) if now[k:k + PAGE] != before[k:k + PAGE]]
  print(json.dumps({"interpreter.wasm bytes": (CACHE / "interpreter.wasm").stat().st_size, "library.json bytes": (CACHE / "library.json").stat().st_size, "modules": len(LIBRARY), "snapshot KB": len(base) >> 10,
    "a small step": {"ms": round(statistics.median(took), 2), "fuel": sorted(set(used)), "pages of 4 KB that differ": len(changed)},
    "ms": {"compile": ms(lambda: Program(cache=False)), "load the compiled module": ms(Program, 5), "boot": ms(lambda: boot(program), 3), "new instance from a snapshot": ms(lambda: Interpreter(program, base), 10)}}, indent=1))

def main():
  global LIBRARY
  got = subprocess.run([here / "crates/furb-agent/interpreter/build.sh"], capture_output=True, text=True)
  if got.returncode: faults.append("build.sh"); return print(got.stderr)
  LIBRARY = json.loads((CACHE / "library.json").read_text("utf-8")); program = Program(); base = boot(program).snapshot
  builds("fresh" in sys.argv)
  for proof in exports, snapshots, walks, fuel, depth, measure: proof(program, base)

if __name__ == "__main__":
  threading.stack_size(4 * STACK)  # a step runs on the stack of its thread
  def run():
    try: main()
    except BaseException as x: faults.append(repr(x)); sys.excepthook(*sys.exc_info())
  t = threading.Thread(target=run); t.start(); t.join()
  print("faults:", faults or "none"); sys.stdout.flush()
  os._exit(bool(faults))  # words that still wait must not run while Python ends
