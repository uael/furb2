"""probe.py CASES.py [NAME]...: ask the real program of furb a question that no check answers yet, with no build and no model.

Write one function for each question, and return what you want to see. CASES.py needs no import:

  def show_raises(s):
    return model(s, "a", "await bash('echo x >> ran', show=lambda rows: rows.none)\\n---\\n" + SEEN), s.file("ran")

Each def without _ before its name is a case. It gets a session `s` of its own: `Play` in xtask/check/breaks.py names its methods, such as ask, send, said,
answer, until, rows, file, end (a SIGKILL of the daemon), begin_again. law(holds, *seen) breaks it. Beside them stand:
  model(s, key, replies)   ask the agent, whose replies are the parts of that text between lines of ---, the last one again and again, and give its answer
  words(s, replies)        the same replies, for a message or a command that you send yourself
  script(s, code)          another program in place of the model, which prints the lines of a provider, such as {"text": ...} and {"done": {...}}
  furb(s, *words)          the command furb in the folder of the session: its exit code, or None when it still waits, and what it said
  weighs(s)                the megabytes and the seconds of processor of the daemon
  SEEN                     a reply that answers with the last five turns that the agent read
It plays target/debug/furb, or the program that FURB names, on the texts of this tree, so an edit of crates/furb-agent/text/ or of a kit shows at once. A case that
proves a repair then goes into xtask/check/cases/<name>.py, where it is a case of xtask/check/breaks.py. It exits 1 when one breaks."""
import concurrent.futures, json, os, pathlib, shutil, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]
if sys.version_info < (3, 14): os.execvp("uv", ["uv", "run", "-q", "--no-project", "-p", "3.14", "python", "-B", *sys.argv])
sys.dont_write_bytecode = True
os.environ.setdefault("FURB_ROOT", str(ROOT)); sys.path.insert(0, str(ROOT / "xtask/check"))
import breaks, kills

SEEN = "answer([t for t in history if t[0] != 'turn'][-5:])"
def words(s, text): (s.folder / "h/kits/scripted/words").write_text(text)
def script(s, code): (s.folder / "h/kits/scripted/script.py").write_text(f"#!{sys.executable}\n{code}")
def model(s, key, text, to="main", most=20):
  words(s, text)
  [got] = s.send({"key": key, "to": to, "ask": key, "answer_type": "typing.Any"})
  return s.answer(f"ask{got['row']}", to, most)
def furb(s, *said, most=60):
  try: got = subprocess.run([kills.FURB, *said], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=most)
  except subprocess.TimeoutExpired: return None, ""
  return got.returncode, (got.stdout + got.stderr)[-1500:]
def weighs(s):
  size, spent = subprocess.run(["ps", "-o", "rss=,time=", "-p", str(s.daemon.pid)], capture_output=True, text=True).stdout.split()
  return int(size) // 1024, sum(float(part) * 60 ** n for n, part in enumerate(reversed(spent.replace("-", ":").split(":"))))

def main():
  if len(sys.argv) < 2: sys.exit(__doc__)
  path, names = sys.argv[1], sys.argv[2:]
  space = {k: v for k, v in {**vars(breaks), **globals()}.items() if k[:2] != "__"}
  exec(compile(pathlib.Path(path).read_text(), path, "exec"), space)
  cases = {k: v for k, v in space.items() if k[0] != "_" and getattr(getattr(v, "__code__", None), "co_filename", "") == path}
  if not cases or {*names} - {*cases}: sys.exit(f"{path} holds the cases {', '.join(cases) or 'none'}")
  def play(name):
    s = got = fault = None
    try: s = breaks.Play(f"p-{name}"); got = cases[name](s)
    except Exception as why: fault = f"{type(why).__name__}: {str(why)[:900]}"
    finally:
      if s: breaks.over(s)
      if s and not fault: shutil.rmtree(s.folder, ignore_errors=True)  # that of a case that breaks stays for an hour, to be read
    return name, got, fault
  with concurrent.futures.ThreadPoolExecutor(4) as pool: told = [*pool.map(play, names or cases)]
  for name, got, fault in told: print(f"## {name}: {'BREAKS ' + fault if fault else json.dumps(got, default=str, ensure_ascii=False)[:2500]}")
  return any(fault for *_, fault in told)

if __name__ == "__main__": sys.exit(main())
