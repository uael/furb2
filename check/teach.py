"""teach.py [MODEL [CASE...]]: does a model that knows only the text of furb use it well? It costs real use of that model, on the
accounts of the furb.toml that FURB_ACCOUNTS names.

Each case gives one task to `furb run` on a copy of this repository at HEAD, with files of its own when it names some. The proof of a case runs before the work, where it must fail,
and after it, where it must hold. It prints for each case the time, the replies, those that raised, those that were no Python as they came,
which powers were used and which were not, and the answer or why there is none. A power that would have helped and was not used is a fault of
the instructions. The folder of each case stays until its next run, with the log of its session under h/sessions."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.teach]
# when = "asked"
# builds = true
# ///
import ast, concurrent.futures, json, os, pathlib, re, shutil, sqlite3, subprocess, sys, time
sys.dont_write_bytecode = True
import kills

ROOT, LIMIT, UV = pathlib.Path(__file__).resolve().parents[1], 420, "uv run -q --no-project -p 3.15 python -B"
FURB = os.environ.get("FURB", str(ROOT / "target/debug/furb"))
SWAP = "from orders import TEXTS, Walk; T = Walk(TEXTS, []).furb.Text; assert T('a', 'x\\ny\\nz\\n').swap(1, 3) == 'z\\ny\\nx\\n'"
TASKS = {
  "rename": (f"""Rename the function to_inbox of text/engine.py to note, everywhere in this repository where that function is meant. Each other function
keeps its name. It is right when `{UV} check/shows.py` and `{UV} check/replies.py` pass and
`{UV} check/orders.py 1 5` prints no "its place is gone". Answer with the files that you changed and what the checks printed.""",
    f"""grep -q '^def note(' text/engine.py && ! grep -nE '(^|[^.a-z_])to_inbox\\(' text/engine.py kits/*/agent.py && grep -q 'furb.note(' interpreter/kernel.py && ! grep -q 'furb.to_inbox(' interpreter/kernel.py &&
grep -q '^def say(' text/engine.py && {UV} check/shows.py && {UV} check/replies.py && ! {UV} check/orders.py 1 5 | grep 'its place is gone'"""),
  "find": ("""Which functions of text/engine.py can take an ask out of `asks`, themselves or by a function that they call, and from where can each be
reached, in text/, interpreter/ and kits/? Answer with one line for each, as file:line, name, and what reaches it.""",
    "for name in end answer receive; do echo \"$ANSWER\" | grep -qw $name || exit 1; done"),
  "add": (f"""Give the class Text of text/engine.py a method swap(a, b) that gives a new Text with the lines a and b in each other's place. It refuses a
number that is no line, as edit does. Add its cases to check/shows.py, with a planted fault that they see. Answer with what `{UV} check/shows.py` printed.""",
    f"""{UV} check/shows.py && echo "$ANSWER" | grep -q 'cases hold' && (cd check && {UV} -c "{SWAP}") && sed -i.bak 's/def swap(/def unswapped(/' text/engine.py &&
{{ ! {UV} check/shows.py; seen=$?; mv text/engine.py.bak text/engine.py; exit $seen; }}"""),
  "agents": ("""Three things, each as the text of furb makes it cheapest. Do no review yourself.
1. Read the three Python files of the folder bugs. Then let three fresh agents on the model haiku, at once, each find the one bug of one file. None may know of the other files.
2. Then ask two copies of you, at once, whether they agree with what each review found. The copies must not see what you read before this task, only the files and the reviews.
3. Then repair the files, and drop from your own past all but what you still need. Leave no other agent behind.
Answer with the files repaired, the answers of the copies and the names of the agents that are left.""",
    f"""cd bugs && {UV} -c "import stats, tail, bag; assert stats.mean([1, 3]) == 2 and tail.last([1, 2], 0) == [] and tail.last([1, 2], 1) == [2] and bag.add(1) == bag.add(1) == [1]" """,
    {"bugs/stats.py": "def mean(xs):\n  return sum(xs) / (len(xs) - 1)\n", "bugs/tail.py": "def last(xs, n):\n  return xs[-n:]  # the last n, also for n = 0\n", "bugs/bag.py": "def add(x, to=[]):\n  to.append(x)\n  return to\n"}),
}
POWERS = {"read": r"\bread\(", "defined": r"\bdefined\(", "grep": r"(?<!\w)grep\(", "span": r"\bspan\(", "write": r"\bwrite\(", "replace": r"\.replace\(", "edit": r"\.(edit|insert|delete|append)\(", "files": r"\bfiles\(",
  "gather": r"\bgather\(", "a loop": r"(?m)^\s*(async )?for ", "bash": r"\bbash\(", "a show of bash": r"\bbash\(.*show=", "start_agent": r"\bstart_agent\(", "fork": r"\bfork\(", "a filter": r"\bkeep=", "first_programs": r"\bfirst_programs=", "consult": r"\bconsult\(", "handover": r"\bhandover\(", "forget": r"\bforget\(", "reads by a command": r"\bbash\(.*\b(cat|sed|head|tail|grep|rg) ",
  "edits by a command": r"\bbash\(.*(\bsed -i|\bperl -\w*i|\btee |cat >|write_text|\bgit apply|\bpatch )"}

def told(place):
  """The programs of a session as they came, how many raised, and what it asked a person."""
  codes, raised, asks = [], 0, []
  for log in place.glob("h/sessions/*/log"):  # its writer has ended, and a read-only open cannot make the shared memory that such a log needs
    for kind, said in sqlite3.connect(log).execute("select kind, said from entry order by n"):
      words = json.loads(said)
      if kind == "done" and str(words[1]).startswith("reply") and words[2]: codes.append(words[2][0])
      if kind == "reply": raised += sum("Traceback (most" in text for _, text in words[4])
      if kind == "ask" and words[2] == "@people": asks.append(words[4])
  return codes, raised, asks

def python(code):
  try: return bool(compile(code, "reply", "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT))
  except (SyntaxError, ValueError): return False

def one(model, name):
  (task, proof, *more), place = TASKS[name], kills.TMP / "furb-teach" / name
  shutil.rmtree(place, ignore_errors=True); (place / "h").mkdir(parents=True); (place / "w").mkdir(); kills.accounts(place / "h", model)
  subprocess.run(["sh", "-c", 'git archive HEAD | tar -x -C "$0" && cd "$0" && git init -q && git add -A && git -c commit.gpgsign=false -c user.name=check -c user.email=check@localhost commit -qm base', place / "w"], cwd=ROOT, check=True)
  for path, text in (more[0] if more else {}).items(): (place / "w" / path).parent.mkdir(exist_ok=True); (place / "w" / path).write_text(text)
  holds = lambda answer: subprocess.run(["sh", "-c", proof], cwd=place / "w", env={**os.environ, "ANSWER": answer}, capture_output=True).returncode == 0
  if holds(""): return False, f"== {name}: its proof holds before the work, so it proves nothing"
  began = time.monotonic()
  try:
    got = subprocess.run([FURB, "run", "--model", model, task], cwd=place / "w", env={**os.environ, "FURB_HOME": str(place / "h")}, capture_output=True, text=True, timeout=LIMIT)
    answer, why = got.stdout.strip(), got.stderr.strip().splitlines()[-1:] if got.returncode else []
  except subprocess.TimeoutExpired: answer, why = "", [f"no answer after {LIMIT} s"]
  took, right, (codes, raised, asks) = time.monotonic() - began, holds(answer), told(place)
  used = {power: sum(len(re.findall(form, code)) for code in codes) for power, form in POWERS.items()}
  return right and not why, "\n".join([
    f"== {name} on {model}: {'holds' if right else 'DOES NOT HOLD'} after {took:.0f} s, {len(codes)} replies, {raised} raised, {sum(not python(code) for code in codes)} no Python as they came",
    "  used " + ", ".join(f"{power} {n}" for power, n in used.items() if n) + "; not used " + ", ".join(power for power, n in used.items() if not n),
    *[f"  asked a person: {text[:300]}" for text in asks], *[f"  why: {text[:600]}" for text in why], f"  {answer[:1200]}", f"  {place}"])

if __name__ == "__main__":
  model, names = (sys.argv[1:] or ["sonnet"])[0], sys.argv[2:] or [*TASKS]
  with concurrent.futures.ThreadPoolExecutor() as pool: done = [*pool.map(lambda name: one(model, name), names)]
  print("\n".join(text for _, text in done))
  sys.exit(not all(right for right, _ in done))
