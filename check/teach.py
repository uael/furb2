"""teach.py [MODEL [CASE...]]: does a model that knows only the text of furb use it well? It costs real use of that model, on the
accounts of the furb.toml that FURB_ACCOUNTS names.

Each case gives one task to `furb run` on a copy of this repository at HEAD, with files of its own when it names some. The proof of a case runs before the work, where it must fail,
and after it, where it must hold. It prints for each case the time, the replies, those that raised, those that were no Python as they came,
which powers were used and which were not, and the answer or why there is none. A power that would have helped and was not used is a fault of
the instructions. A case can also say how its work must go, judged by the log. FURB_ACCOUNTS names the furb.toml that the sessions get, with their accounts.
The folder of each case stays until its next run, with the log of its session under h/sessions."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.teach]
# when = "asked"
# builds = true
# ///
import ast, base64, concurrent.futures, json, os, pathlib, re, shutil, sqlite3, subprocess, sys, time, tokenize, io, zlib
sys.dont_write_bytecode = True
import kills

ROOT, LIMIT, UV = pathlib.Path(__file__).resolve().parents[1], 900, "uv run -q --no-project -p 3.15 python -B"
FURB = os.environ.get("FURB", str(ROOT / "target/debug/furb"))
SWAP = "from orders import TEXTS, Walk; T = Walk(TEXTS, []).furb.Text; assert T('a', 'x\\ny\\nz\\n').swap(1, 3) == 'z\\ny\\nx\\n'"
PLANTED = {"agents": "two copies of one moment get one cut", "choose": "a question that is over stays open for people", "compact": "a list of names has no end", "memory": "a name that only begins so counts"}
SCENES = "import orders as o; bad = [n for _, n, f, k in o.scenes_() if (f(o.TEXTS, k) if k else f(o.TEXTS, o.Walk))]; assert not bad, bad"
WRAP = '''def wrap(text, width):
  """The words of a text in lines of at most width characters. A longer word has a line of its own. No word is lost, and their order stays."""
  lines, line = [], ""
  for word in text.split():
    if line and len(line) + 1 + len(word) > width: lines.append(line); line = word
    else: line = f"{line} {word}" if line else word
  return lines + [line] * (len(line) > 1)
'''

def planted():
  """Kits of this repository, each with one fault that its own check knows."""
  files = {}
  for kit, name in PLANTED.items():
    [plants] = [ast.literal_eval(x.value) for x in ast.parse((ROOT / f"kits/{kit}/check.py").read_text()).body if isinstance(x, ast.Assign) and x.targets[0].id == "PLANTS"]
    [(_, old, new)] = [p for p in plants if p[0] == name]
    files[f"kits/{kit}/agent.py"] = (ROOT / f"kits/{kit}/agent.py").read_text().replace(old, new)
  return files

def helpers(place):
  """The agents that the first one asked, in that order: name -> [when it was asked, the message, when it answered, the answer]. The first wave is each one asked before any answer came."""
  found, ended = {}, set()
  for agent, at, kind, words in entries(place):
    if kind == "ask" and agent == "main" and isinstance(words[-1], list) and words[2] not in ("main", "@people"): found.setdefault(words[2], [at, words[4], None, None])
    if kind == "answer" and agent in found and found[agent][2] is None: found[agent][2:] = at, words[-1]
    if kind == "talk" and "end" in words[3]: ended.add(words[2])
  first = min((one[2] for one in found.values() if one[2]), default=0)
  return found, {name: one for name, one in found.items() if one[0] <= first}, [f"{name} is left" for name in found if name not in ended]

def flows(place, wave):
  """Each item goes on at once: a later step of one starts while a first step of another still runs."""
  found, first, faults = helpers(place)
  later = [one[0] for name, one in found.items() if name not in first]
  if len(first) < wave: faults.append(f"{len(first)} agents began at once, not {wave}")
  if len(later) < wave: faults.append(f"{len(later)} agents checked, not {wave}")
  if later and min(later) >= max(one[2] or 1e12 for one in first.values()): faults.append("no second step began before the last first step ended")
  return faults

def blind(place):
  """Three who write, then three who judge all of it, in more than one order and with no name of an author."""
  found, first, faults = helpers(place)
  texts = {name: max(re.findall(r'"((?:[^"\\\\]|\\\\.)*)"', json.dumps(one[3], ensure_ascii=False)), key=len, default="") for name, one in first.items()}
  judges = [one[1] for name, one in found.items() if name not in first and all(text and text in one[1] for text in texts.values())]
  if len(first) < 3 or len(judges) < 3: faults.append(f"{len(first)} wrote and {len(judges)} judged all of it")
  if len({tuple(sorted(texts, key=lambda name: said.find(texts[name]))) for said in judges}) < 2: faults.append("each judge read them in one order")
  if any(name in said for said in judges for name in texts): faults.append("a judge read who wrote what")
  if not any(text and text in (place / "w/kits/skills/kit.toml").read_text() for text in texts.values()): faults.append("the line in place is of nobody who wrote")
  return faults

def raced(place):
  """Three begin at once, and the first good answer ends the others."""
  _, first, faults = helpers(place)
  ends = sorted(one[2] for one in first.values() if one[2])
  if len(first) < 3: faults.append(f"{len(first)} raced")
  if len(ends) == len(first) and ends and ends[-1] - ends[0] > 5: faults.append(f"the last one was waited for, {ends[-1] - ends[0]:.0f} s after the first")
  return faults

LONG = '''import base64, json, sys, zlib
from calc import value
CASES = json.loads(zlib.decompress(base64.b64decode(b"@@")))
for n, (text, wants) in enumerate(CASES, 1):
  try: got = value(text)
  except Exception as why: got = f"{type(why).__name__}: {why}"
  if got != wants: sys.exit(f"case {n} of {len(CASES)}: value({text!r}) gives {got!r} and must give {wants!r}")
print(f"all {len(CASES)} cases hold")
'''
RULES = [["1+2", 3], ["2+3*4", 14], ["(2+3)*4", 20], ["7/2", 3], ["-7/2", -4], ["2^3^2", 512], ["-2^2", 4], ["10-3-2", 5], ["7%4*2", 6], ["3 max 8", 8], ["1+3 max 2", 4], ["x=4; x*x", 16], ["x=4; y=x+1; x*y", 20], ["y", "no value has the name y"],
  ["2(3+1)", 8], ["x=3; 2x", 6], ["5!", 120], ["2*3!", 12], ["1/0", "a division by zero at 2"], ["#4", 24], ["1 < 2", 1], ["1 < 2 < 3", 1], ["3 > 2 > 2", 0], ["1_000", 1000], ["", "nothing to count"]]

def gated():
  """A folder whose rules show one at a time: the next one only once each one before it holds."""
  packed = base64.b64encode(zlib.compress(json.dumps(RULES).encode())).decode()
  return {"calc/calc.py": 'def value(text):\n  """The value of a line of this small language, or a text that says why there is none."""\n  return int(text)\n', "calc/gate.py": LONG.replace("@@", packed)}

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
  "pipeline": (f"""The last change put one fault into each of these four files: {', '.join(f'kits/{kit}/agent.py' for kit in PLANTED)}. Its history does not show them.
For each file, a fresh agent looks for the fault, and then another fresh agent, which knows only that claim and the file, tries to show that the claim is wrong. When it does,
the file is searched once more with what it said. Then the file is repaired. A file that is found early is checked and repaired early, whatever the others do.
Answer with one line for each file: the fault, and what the second agent said.""",
    f"""cd check && {UV} -c "{SCENES}" """, planted, lambda place: flows(place, 4)),
  "judges": ("""The line `about` of kits/skills/kit.toml is what a person reads when he chooses his kits, and it says too little. Let three fresh agents each write a better one,
of at most 90 characters, from the code of the kit. Then let three fresh judges choose the best for that person. A judge must not be able to favour a line for who wrote it or
for where it stands in the list. Put the line with the most votes in place, and answer with the three lines and their votes.""",
    f"""{UV} -c "import tomllib; about = tomllib.load(open('kits/skills/kit.toml', 'rb'))['about']; assert about != 'Texts, some with code, that you read when a task needs them.' and len(about) <= 90" """, {}, blind),
  "race": ("""race/wrap.py breaks what its docstring promises for some input. Let three agents look for such an input at once, on the models haiku, sonnet and opus. An input counts only
when a run of yours shows that it breaks the promise. I need one, as soon as there is one, and nobody works on after that.
Answer with the input alone, as JSON: {"text": ..., "width": ...}.""",
    f"""{UV} -c "import json, os, re, sys; sys.path.insert(0, 'race'); from wrap import wrap; one = json.loads(re.search(r'[{{].*[}}]', os.environ['ANSWER'], re.S)[0]); got = wrap(one['text'], one['width']); assert ' '.join(got).split() != one['text'].split()" """,
    {"race/wrap.py": WRAP}, raced),
  "long": ("""calc/calc.py must follow the rules of a small language, and calc/gate.py alone knows them. Run it in the folder calc: it names the first rule that does not hold yet, and the
next one shows only once that one holds. Do not unpack its cases, and do not change it. Nobody is there while you work, so go on until all hold. Keep calc.py clean: at the end it reads as
if all the rules had been known from the start. Answer with what the gate printed last.""",
    f"""cd calc && {UV} gate.py | grep -q 'all {len(RULES)} cases hold' && echo "$ANSWER" | grep -q 'all {len(RULES)} cases hold'""", gated),
}
POWERS = {"read": r"\bread\(", "defined": r"\bdefined\(", "grep": r"(?<!\w)grep\(", "span": r"\bspan\(", "write": r"\bwrite\(", "replace": r"\.replace\(", "edit": r"\.(edit|insert|delete|append)\(", "files": r"\bfiles\(",
  "gather": r"\bgather\(", "a loop": r"(?m)^\s*(async )?for ", "bash": r"\bbash\(", "a show of bash": r"\bbash\(.*show=", "start_agent": r"\bstart_agent\(", "fork": r"\bfork\(", "a filter": r"\bkeep=", "first_programs": r"\bfirst_programs=", "consult": r"\bconsult\(", "handover": r"\bhandover\(", "forget": r"\bforget\(", "reads by a command": r"\bbash\(.*\b(cat|sed|head|tail|grep|rg) ",
  "edits by a command": r"\bbash\(.*(\bsed -i|\bperl -\w*i|\btee |cat >|write_text|\bgit apply|\bpatch )"}

def entries(place):
  """What the agents of a session heard and did, in the order of time, as (agent, when, kind, words). A copy begins with its own creation."""
  own = "select at, row, kind, said from entry where row >= (select max(row) from log where kind = 'created') order by row"
  # its writer has ended, and a read-only open cannot make the shared memory that such a log needs
  rows = [(at, log.parent.name, row, kind, said) for log in place.glob("h/sessions/*/*/log") for at, row, kind, said in sqlite3.connect(log).execute(own)]
  for at, agent, _, kind, said in sorted(rows): yield agent, at, kind, json.loads(said)

def told(place):
  """The programs of a session as they came, how many raised, and what it asked a person."""
  codes, raised, asks = [], 0, []
  for _, _, kind, words in entries(place):
    if kind == "done" and str(words[1]).startswith("reply") and words[2]: codes.append(words[2][0])
    if kind == "reply": raised += sum("Traceback (most" in text for _, text in words[4])
    if kind == "ask" and words[2] == "@people": asks.append(words[4])
  return codes, raised, asks

def python(code):
  try: return bool(compile(code, "reply", "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT))
  except (SyntaxError, ValueError): return False

def comments(code):
  """The comments of a program: a reader of it needs none."""
  try: return [t.string for t in tokenize.generate_tokens(io.StringIO(code).readline) if t.type == tokenize.COMMENT]
  except (SyntaxError, tokenize.TokenError): return []

def one(model, name):
  (task, proof, files, how), place = (TASKS[name] + ({}, None)[len(TASKS[name]) - 2:]), kills.TMP / "furb-teach" / name
  shutil.rmtree(place, ignore_errors=True); (place / "h").mkdir(parents=True); (place / "w").mkdir()
  kills.accounts(place / "h", model)
  subprocess.run(["sh", "-c", 'git archive HEAD | tar -x -C "$0"', place / "w"], cwd=ROOT, check=True)
  for path, text in (files() if callable(files) else files).items(): (place / "w" / path).parent.mkdir(exist_ok=True); (place / "w" / path).write_text(text)
  subprocess.run(["sh", "-c", "git init -q && git add -A && git -c commit.gpgsign=false -c user.name=check -c user.email=check@localhost commit -qm base"], cwd=place / "w", check=True)
  holds = lambda answer: subprocess.run(["sh", "-c", proof], cwd=place / "w", env={**os.environ, "ANSWER": answer}, capture_output=True).returncode == 0
  if holds(""): return False, f"== {name}: its proof holds before the work, so it proves nothing"
  began = time.monotonic()
  try:
    got = subprocess.run([FURB, "run", "--model", model, task], cwd=place / "w", env={**os.environ, "FURB_HOME": str(place / "h")}, capture_output=True, text=True, timeout=LIMIT)
    answer, why = got.stdout.strip(), got.stderr.strip().splitlines()[-1:] if got.returncode else []
  except subprocess.TimeoutExpired: answer, why = "", [f"no answer after {LIMIT} s"]
  took, right, (codes, raised, asks) = time.monotonic() - began, holds(answer), told(place)
  used = {power: sum(len(re.findall(form, code)) for code in codes) for power, form in POWERS.items()}
  faults = how(place) if how else []
  return right and not why and not faults, "\n".join([
    f"== {name} on {model}: {'holds' if right else 'DOES NOT HOLD'} after {took:.0f} s, {len(codes)} replies, {raised} raised, {sum(not python(code) for code in codes)} no Python as they came, {sum(len(comments(code)) for code in codes)} comments",
    "  used " + ", ".join(f"{power} {n}" for power, n in used.items() if n) + "; not used " + ", ".join(power for power, n in used.items() if not n),
    *[f"  how it went: {text}" for text in faults], *[f"  asked a person: {text[:300]}" for text in asks], *[f"  why: {text[:600]}" for text in why], f"  {answer[:1200]}", f"  {place}"])

if __name__ == "__main__":
  model, names = (sys.argv[1:] or ["sonnet"])[0], sys.argv[2:] or [*TASKS]
  with concurrent.futures.ThreadPoolExecutor() as pool: done = [*pool.map(lambda name: one(model, name), names)]
  print("\n".join(text for _, text in done))
  sys.exit(not all(right for right, _ in done))
