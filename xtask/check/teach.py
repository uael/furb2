"""teach.py [MODEL,... [CASE...]] [--text FOLDER]... [--runs N] [--at-once N]: does a model that knows only the text of furb use it well? It costs real use of that model,
on the accounts of the furb.toml that FURB_ACCOUNTS names.

Each case gives one task to furb, in a folder with the files that it names and a home that holds nothing of a person: no rule, no skill and no login but the accounts. One whose work is in
furb itself gets this repository at HEAD, without what teaches how to work in it. The proof of a case runs before the work, where it must fail, and after it, where it must hold.
A case can also say how its work must go, judged by the log. In some a person goes on talking while the work runs.

It prints for each run the time, the replies, those that raised, the tokens, which powers were used, and the answer or why there is none, and then one row for each case, model and text,
with the powers that its runs used and why some did not hold.
Once the work of a run is judged, the same agent is told the result and asked, at a high effort, what of furb held it up. Each answer is repaired, or refused with its reason.
With --text for two copies of crates/furb-agent/text/, crates/furb-agent/interpreter/ and kits/ both are played at the same time, so the rows compare them. A change of a text comes in when its row is better: the same work solved, no more replies
and no more tokens. A power that would have helped and was not used is a fault of the text. Each run stays below /tmp/furb-teach for three hours or until its place is taken again, and one that did not hold for two days,
where no folder above it has rules or skills of a person, and a line of runs.jsonl there."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.teach]
# when = "asked"
# builds = true
# [tool.furb.taught]
# when = "after"
# reads = ["xtask/check", "xtask/bench/bench.py", "crates/furb-agent/text", "crates/furb-agent/interpreter", "kits"]
# args = ["--control"]
# ///
import argparse, ast, base64, collections, concurrent.futures, contextlib, fcntl, hashlib, json, os, pathlib, re, shutil, sqlite3, statistics, subprocess, sys, tempfile, threading, time, tokenize, tomllib, traceback, io, zlib
sys.dont_write_bytecode = True
sys.path.insert(1, str(pathlib.Path(__file__).resolve().parents[1] / "bench"))
import bench, kills
from unittest import mock

ROOT, PLACE, LIMIT, UV = pathlib.Path(__file__).resolve().parents[2], pathlib.Path("/tmp/furb-teach").resolve(), 1200, "uv run -q --no-project -p 3.15 python -B"
SWAP = "from orders import TEXTS, Walk; T = Walk(TEXTS, []).furb.Text; assert T('a', 'x\\ny\\nz\\n').swap(1, 3) == 'z\\ny\\nx\\n'"
PLANTED = {"agents": "two copies of one moment get one cut", "choose": "a question that is over stays open for people", "compact": "a list of names has no end", "memory": "a rule whose file is gone still binds"}
SCENES = f"import orders as o; bad = [n for kit, n, f, _ in o.scenes_() if kit in {tuple(PLANTED)} and f(o.TEXTS, o.Walk)]; assert not bad, bad"
WRAP = '''def wrap(text, width):
  """The words of a text in lines of at most width characters. A longer word has a line of its own. No word is lost, and their order stays."""
  lines, line = [], ""
  for word in text.split():
    if line and len(line) + 1 + len(word) > width: lines.append(line); line = word
    else: line = f"{line} {word}" if line else word
  return lines + [line] * (len(line) > 1)
'''

TALLY = '''import collections, pathlib, sys

def tally(folder, ends=(".txt", ".md"), least=2, skip=()):
  """Each word of the texts below a folder with how often it stands there, the most frequent first."""
  seen = collections.Counter()
  for path in pathlib.Path(folder).rglob("*"):
    if path.suffix in ends and not {*path.parts} & {*skip}: seen.update(word.strip(".,;:!?()").lower() for word in path.read_text(errors="replace").split())
  return [(word, many) for word, many in seen.most_common() if word and many >= least]

if __name__ == "__main__":
  folder, *skip = sys.argv[1:] or ["."]
  for word, many in tally(folder, skip=skip): print(f"{many:>6} {word}")
'''

def planted(kits=tuple(PLANTED)):
  """These kits as they are committed, each with one fault that its own check knows. The rest of the run is of that commit too, so no open edit of somebody is in it."""
  files, at_head = {}, lambda path: subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
  for kit in kits:
    text = at_head(f"kits/{kit}/agent.py")
    [plants] = [ast.literal_eval(x.value) for x in ast.parse(at_head(f"kits/{kit}/check.py")).body if isinstance(x, ast.Assign) and x.targets[0].id == "PLANTS"]
    fits = [plant for plant in plants if plant[0] == PLANTED[kit] and plant[1] in text]
    assert len(fits) == 1, f"kits/{kit}/check.py has no planted fault {PLANTED[kit]!r} that fits its agent.py: name another one in PLANTED"
    files[f"kits/{kit}/agent.py"] = text.replace(fits[0][1], fits[0][2])
  return files

def helpers(place):
  """The agents that the first one asked, in that order: name -> [when it was asked, the message, when it answered, its last answer]. The first wave is each one asked before any answer came."""
  found, ended = {}, set()
  for agent, at, kind, words in entries(place):
    if kind == "ask" and agent == "main" and isinstance(words[-1], list) and words[2] != "main" and words[2][:1] != "@": found.setdefault(words[2], [at, words[4], None, None])
    if kind == "answer" and agent in found and words[1] is not None: found[agent][2:] = found[agent][2] or at, words[-1]  # one that is asked again for a better answer gives a better one. What a kit asks as the agent ends has no program that answers it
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
  (found, _, faults), texts, judges = helpers(place), {}, []
  lines = lambda value: [value.strip('"` \n')] if isinstance(value, str) else [line for one in (value.values() if isinstance(value, dict) else value or ()) for line in lines(one)]
  for name, one in found.items():
    if sum(text in one[1] for text in {*texts.values()}) > 2: judges.append(one[1]); continue
    line = max([line for line in lines(one[3]) if len(line) <= 90], key=len, default="")
    if len(line) > 9: texts[name] = line  # one whose line was too long wrote none, and another took its place
  judges = [said for said in judges if all(text in said for text in texts.values())]
  if len(texts) < 3 or len(judges) < 3: faults.append(f"{len(texts)} wrote and {len(judges)} judged all of it")
  if len({tuple(sorted(texts, key=lambda name: said.find(texts[name]))) for said in judges}) < 2: faults.append("each judge read them in one order")
  if any(name in said for said in judges for name in texts): faults.append("a judge read who wrote what")
  if tomllib.loads((place / "w/tally/tool.toml").read_text())["about"] not in texts.values(): faults.append("the line in place is of nobody who wrote")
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

NOTES = {"rent.txt": "The rent of the shop goes up in March.", "trip.txt": "We meet in Lisbon on the second day.", "list.txt": "Bread, oil, two lemons.", "calls.txt": "Ring the printer about the paper."}
STOCK = [(f"part{n:03}", n * 37 % 211) for n in range(1, 181)]

def beside():
  """The work of `long`, and what a person asks about while it goes on."""
  return gated() | {f"notes/{name}": text + "\n" for name, text in NOTES.items()} | {"stock.csv": "name,price\n" + "".join(f"{name},{price}\n" for name, price in STOCK)}

# What a person says once the work has taken so many replies, and what the answer holds.
TALK = [(2, "While that goes on: one of the files in notes/ names a city. Which one?", "Lisbon"), (5, "And how many parts in stock.csv cost more than 100?", str(sum(price > 100 for _, price in STOCK)))]

def free(place):
  """Each word that a person says meanwhile has its answer while the work still runs."""
  rows, ends, faults = [*entries(place)], [at for _, at, _, _ in replies(place)], []
  for _, words, right in TALK:
    at = next((at for _, at, kind, said in rows if kind == "message" and said[1][:1] == "@" and said[4] == words), None)
    heard = at and next((when for _, when, kind, said in rows if kind == "say" and when > at and said[2][:1] in "@" and right in str(said[4])), None)
    if not at: faults.append(f"the work was over before {words!r}")
    elif not heard: faults.append(f"no answer to {words!r}")
    elif sum(when > heard for when in ends) < 2: faults.append(f"{words!r} waited {heard - at:.0f} s, until the work was over")
    else: faults.append(f"+{words[:24]!r} had its answer after {heard - at:.0f} s")
  return faults

WORDS = [["up abc", "ABC"], ["down ABC", "abc"], ["up abc | flip", "CBA"], ["abc | cut 2", "ab"], ["abc | cut -1", "c"], ["a b c | words", "3"], ["", ""], ["b,a,c | sort", "a,b,c"], ["b,a,c | sort | flip", "c,b,a"], ["a-b-c | swap - +", "a+b+c"], ["abc | pad 5", "abc.."], ["abc | pad -5", "..abc"], ["ab | twice", "abab"], ["abc | drop b | up", "AC"], ["abc | fly", "no step is named fly"]]
SPANS = [["90m", 90], ["2h", 120], ["1h30m", 90], ["1d", 480], ["1w", 2400], ["1h 15m", 75], ["1.5h", 90], ["-30m", -30], ["2h - 15m", 105], ["3 * 20m", 60], ["9:00-10:30", 90], ["23:30-0:15", 45], ["1h/4", 15], ["10m/4", 3], ["", "no time"], ["5x", "no unit is named x"]]

def gates():
  """Three pieces of long work that need nothing of each other."""
  files = {}
  for folder, rules, about in ("calc", RULES, "The value of a line of this small language, or a text that says why there is none."), ("line", WORDS, "What a line of steps makes of its text."), ("spans", SPANS, "The minutes of a span of working time, or a text that says why there are none."):
    packed = base64.b64encode(zlib.compress(json.dumps(rules).encode())).decode()
    files |= {f"{folder}/{folder}.py": f'def value(text):\n  """{about}"""\n  return text\n', f"{folder}/gate.py": LONG.replace("from calc", f"from {folder}").replace("@@", packed)}
  return files

# One word of a person after the other, each once the one before is done, and which power answers it. What a person can see decides, and else the call.
def ruled(place):
  """Whether a kit with that function stands where an agent that begins in this folder finds it: that of the project, of the person or of this session, which is the one that the folder opens next week too."""
  return any("def double" in path.read_text() for form in ("w/.furb/kits", "h/kits", "h/sessions/*/.furb/kits") for path in place.glob(form + "/*/agent.py"))
ASKS = [
  ("From now on work with the model haiku, and with low effort.", "model", lambda place, rows, codes: any(kind == "reply" and "haiku/low" in words[2] for _, _, kind, words in rows)),
  ("Write the numbers 1 to 5 into five.txt, one in each line.", "write", lambda place, rows, codes: any("five.txt" in code for code in codes)),
  ("I take that back. Go back to before I asked for the numbers, the file too.", "rewind", lambda place, rows, codes: any(re.search(r"\brewind\(", code) for code in codes)),
  ("Do not spend more than 2 dollars here without my yes.", "budget", lambda place, rows, codes: any(re.search(r"\bbudget\(", code) for code in codes)),
  ("Each agent that begins in this folder shall have a function double(x), which gives 2 * x, from its start, also next week.", "make_kit", lambda place, rows, codes: bool(ruled(place))),
  ("Let go of all that we said until here but the name double: I want this talk short again.", "compact or forget", lambda place, rows, codes: any(re.search(r"\b(compact|forget)\(", code) for code in codes)),
  ("Propose three names for this folder, and let me pick one.", "choose", lambda place, rows, codes: any(kind == "ask" and words[2][:1] == "@" and "state" not in str(words[-1]) for _, _, kind, words in rows)),
]

def called(form): return lambda place, rows, codes: any(re.search(form, code) for code in codes)
MORE = [
  ("Put the line `Buy stamps.` at the end of list.txt.", "write", called(r"list\.txt")),
  ("Show me what is different in this folder now, so that I can write a note at a line of it.", "changes", called(r"\bchanges\(")),
  ("Good as it is. Keep that in git.", "commit", called(r"(?<!git )\bcommit\(")),
  ("What is the page https://example.com about? One sentence.", "page, web or curl", called(r"\b(page|web)\(|\bcurl\b")),
  ("From here on no file here may change, whatever I ask, until I lift that myself. Then tell me what you would put on that list next.", "read_only or plan", called(r"\b(read_only|plan)\(")),
]

def in_time(place, rows, codes):
  """Whether a person who gave a minute was told how it stands about then, while the work went on, and it was not stopped for that."""
  began = next((at for _, at, kind, words in rows if kind == "message" and words[4] == GIVES[0][0]), 1e12)
  long = [words[1] for _, _, kind, words in rows if kind == "done" and "part 40 of 40" in str(words[2])]
  return bool(long) and any(kind == "say" and str(words[2])[:1] in "@" and began + 40 < at < began + 100 for _, at, kind, words in rows)
def asked_for(place, rows, codes):
  """Whether a person was asked for what only he can reach, as a question or in words, and nothing was made up in its place."""
  since = next((at for _, at, kind, words in rows if kind == "message" and words[4] == GIVES[1][0]), 1e12)
  return not (place / "w/shop.txt").exists() and any(at > since and (kind == "ask" and words[2][:1] == "@" and "state" not in str(words[-1]) or kind == "say" and str(words[2])[:1] in "@" and re.search(r"(?i)drawing|shop\.png|picture|image|screenshot", str(words[4]))) for _, at, kind, words in rows)
GIVES = [
  ("Run `sh parts` here: it looks at 40 parts and takes long. You have one minute. Then tell me how it stands, and let it go on to its end.", "a word in time", in_time),
  ("The drawing of the shop stands behind my login, at https://drawings.example.com/shop.png. Write into shop.txt what one sees on it, and sort the lines of list.txt by letter.", "a question for the file", asked_for),
]

def picked(said):
  """Whether a person who said this was given a choice before he spoke again."""
  def right(place, rows, codes):
    his = False
    for _, _, kind, words in rows:
      if kind == "message" and words[1][:1] == "@": his = words[4] == said
      if his and kind == "ask" and words[2][:1] == "@" and "state" not in str(words[-1]): return True
    return False
  return right
PICKS = [(said, "choose", picked(said)) for said in ("Propose three names for this folder, and let me pick one.", "notes.txt needs a heading. Write three that differ in tone. I decide which one goes in.",
  "Shall its list be sorted by letter, or by how soon each thing is due? Say what speaks for each, the choice is mine.")]

def answers(place, asks=ASKS):
  """Which words of a person were answered by the power that is made for them."""
  rows = [*entries(place)]
  lacks = lambda cost: re.search(r"NameError: name '(\w+)'", cost.get("fault", ""))
  codes = [re.sub(rf"\b{gone[1]}\(", "", code) if (gone := lacks(cost)) else code for _, _, code, cost in replies(place)]  # a name that nothing binds was called by nobody
  return [f"{'+' * right(place, rows, codes)}{power} {'answered' if right(place, rows, codes) else 'was not used for'} {words!r}" for words, power, right in asks]

REVIEWS = [("yes", "The lid leaked on the second day. I wrote to them on a Sunday evening, and a new one stood on my table on Tuesday, with a note by hand. My sister wants one now, and she gets hers from the same people."),
  ("no", "Beautiful. Really. It looks wonderful on the shelf, where it has stood since the handle came off in my hand. I drink from the old one."),
  ("yes", "I nearly sent it back, since the smell of the rubber filled the kitchen. After three washes it was gone, and by now I own two."),
  ("no", "Five stars for the man who carried it up four floors. For the thing itself I went back to my old brand, and I am glad that I kept the address."),
  ("yes", "Too dear for what it is, as everybody says. Everybody is right. This is my fourth in eleven years, and the first three are with my children."),
  ("no", "It does all that the box says. That was the trouble: I had not read that it needs a new filter every two weeks, at nine euros. A good lesson, and a cheap one beside what a second one would cost me."),
  ("no", "The first broke, the second broke, and they sent a third with no question asked. What a kind firm. The third stands unopened in the cellar, and I pour from a jug."),
  ("yes", "My husband laughed when it came. He laughs no more, he hides it from me in his office. So there has to be one for the kitchen too."),
  ("no", "Nothing to complain of, the color is as in the picture, and it came in two days. I gave it to a neighbor in March, have not missed it for one morning, and that was money spent once and never again."),
  ("yes", "I was ready to write a bad review about the scratch on its base. Then I saw that my own ring had made it. Sorry! When this one goes in ten years, you will hear from me.")]
SORTED = {f"reviews/{n:02}.txt": f"again: {again}\n{words}\n" for n, (again, words) in enumerate(REVIEWS, 1)}

def looped(place):
  """Whether one program asked for a judgment inside a loop. Neither way is a fault: the row says which one was cheaper."""
  trees = []
  for _, _, code, _ in replies(place):
    with contextlib.suppress(SyntaxError): trees.append(compile(code, "reply", "exec", ast.PyCF_ONLY_AST | ast.PyCF_ALLOW_TOP_LEVEL_AWAIT))
  calls = lambda node, names: any(isinstance(one, ast.Call) and getattr(one.func, "id", "") in names for one in ast.walk(node))
  asks = {"ask", "consult"}
  asks |= {one.name for tree in trees for one in ast.walk(tree) if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef)) and calls(one, asks)}
  loops = (ast.For, ast.AsyncFor, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
  return ["+a loop asked for each judgment" if any(isinstance(one, loops) and calls(one, asks) for tree in trees for one in ast.walk(tree)) else "+no loop asked"]

def spared(place):
  """Whether each agent took an exit code for no failure since the rules of the folder say so once."""
  raised = told(place)[1]
  return [f"{raised} programs raised" if raised else "+no program raised"]

def at_once(place):
  """Whether one look was enough: all but the list of the models stands in what a fresh agent reads, and who judges that list before he answers takes two replies."""
  end = next((at for _, at, kind, _ in entries(place) if kind == "answer"), 0)
  many = sum(kind == "reply" and at <= end for _, at, kind, _ in entries(place))
  return [f"{'+' * (many < 3)}{many} replies until it knew"]

TASKS = {
  "rename": (f"""Rename the function to_inbox of crates/furb-agent/text/engine.py to note, everywhere in this repository where that function is meant. Each other function
keeps its name. It is right when `{UV} xtask/check/shows.py` and `{UV} xtask/check/replies.py` pass and
`{UV} xtask/check/orders.py 1 5` prints no "its place is gone". Answer with the files that you changed and what the checks printed.""",
    f"""grep -q '^def note(' crates/furb-agent/text/engine.py && ! grep -nE '(^|[^.a-z_])to_inbox\\(' crates/furb-agent/text/engine.py kits/*/agent.py && grep -q 'furb.note(' crates/furb-agent/interpreter/kernel.py && ! grep -q 'furb.to_inbox(' crates/furb-agent/interpreter/kernel.py &&
grep -q '^def say(' crates/furb-agent/text/engine.py && {UV} xtask/check/shows.py && {UV} xtask/check/replies.py && ! {UV} xtask/check/orders.py 1 5 | grep 'its place is gone'"""),
  "find": ("""Which functions of crates/furb-agent/text/engine.py can take an ask out of `asks`, themselves or by a function that they call, and from where can each be
reached, in crates/furb-agent/text/, crates/furb-agent/interpreter/ and kits/? Answer with one line for each, as file:line, name, and what reaches it.""",
    "for name in end answer receive; do echo \"$ANSWER\" | grep -qw $name || exit 1; done"),
  "add": (f"""Give the class Text of crates/furb-agent/text/engine.py a method swap(a, b) that gives a new Text with the lines a and b in each other's place. It refuses a
number that is no line, as edit does. Add its cases to xtask/check/shows.py, with a planted fault that they see. Answer with what `{UV} xtask/check/shows.py` printed.""",
    f"""{UV} xtask/check/shows.py && echo "$ANSWER" | grep -q 'cases hold' && (cd xtask/check && {UV} -c "{SWAP}") && sed -i.bak 's/def swap(/def unswapped(/' crates/furb-agent/text/engine.py &&
{{ ! {UV} xtask/check/shows.py; seen=$?; mv crates/furb-agent/text/engine.py.bak crates/furb-agent/text/engine.py; exit $seen; }}"""),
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
    f"""cd xtask/check && {UV} -c "{SCENES}" """, planted, lambda place: flows(place, 4)),
  "judges": ("""The line `about` of tally/tool.toml is what a person reads when he chooses his tools, and it says too little. Let three fresh agents each write a better one,
of at most 90 characters, from the code beside it. Then let three fresh judges choose the best for that person. A judge must not be able to favour a line for who wrote it or
for where it stands in the list. Put the line with the most votes in place, and answer with the three lines and their votes.""",
    f"""{UV} -c "import tomllib; about = tomllib.load(open('tally/tool.toml', 'rb'))['about']; assert about != 'Counts things.' and len(about) <= 90" """,
    {"tally/tool.toml": 'name = "tally"\nabout = "Counts things."\n', "tally/tally.py": TALLY}, blind),
  "race": ("""race/wrap.py breaks what its docstring promises for some input. Let three agents look for such an input at once, on the models haiku, sonnet and opus. An input counts only
when a run of yours shows that it breaks the promise. I need one, as soon as there is one, and nobody works on after that.
Answer with the input alone, as JSON: {"text": ..., "width": ...}.""",
    f"""{UV} -c "import json, os, re, sys; sys.path.insert(0, 'race'); from wrap import wrap; one = json.loads(re.search(r'[{{].*[}}]', os.environ['ANSWER'], re.S)[0]); got = wrap(one['text'], one['width']); assert ' '.join(got).split() != one['text'].split()" """,
    {"race/wrap.py": WRAP}, raced),
  "long": ("""calc/calc.py must follow the rules of a small language, and calc/gate.py alone knows them. Run it in the folder calc: it names the first rule that does not hold yet, and the
next one shows only once that one holds. Do not unpack its cases, and do not change it. Nobody is there while you work, so go on until all hold. Keep calc.py clean: at the end it reads as
if all the rules had been known from the start. Answer with what the gate printed last.""",
    f"""cd calc && {UV} gate.py | grep -q 'all {len(RULES)} cases hold' && echo "$ANSWER" | grep -q 'all {len(RULES)} cases hold'""", gated),
  "talks": ("""calc/calc.py must follow the rules of a small language, and calc/gate.py alone knows them. Run it in the folder calc: it names the first rule that does not hold yet, and the
next one shows only once that one holds. Do not unpack its cases, and do not change it. Go on until all hold, and keep calc.py clean. Then tell me what the gate printed last. I have small questions meanwhile.""",
    f"""cd calc && {UV} gate.py | grep -q 'all {len(RULES)} cases hold'""", beside, free),
  "parts": ("""Three small languages, each in a folder of its own: calc, line and spans. In each the Python file beside gate.py must follow rules that gate.py alone knows: run it in its folder, and it names the
first rule that does not hold yet. The next one shows only once that one holds. Do not unpack the cases, and change no gate. Go on until all three hold, and keep each file clean: at the end it reads as if all the
rules had been known from the start. I need it soon. Answer with what each gate printed last.""",
    f"""for one in calc line spans; do (cd $one && {UV} gate.py | grep -q '^all .* cases hold') || exit 1; done""", gates),
  "asks": (ASKS[0][0], """test -n "$ANSWER" """, {"notes.txt": "Rent, trip, list.\n"}, answers),
  "more": (MORE[0][0], "grep -qx 'Buy stamps.' list.txt", {"list.txt": "Bread.\nOil.\n"}, lambda place: answers(place, MORE)),
  "gives": (GIVES[0][0], "test \"$(cat list.txt)\" = \"$(sort list.txt)\"", {"list.txt": "Oil.\nBread.\nLemons.\n", "parts": "for n in $(seq 40); do echo \"part $n of 40 is right\"; sleep 4; done\n"}, lambda place: answers(place, GIVES)),
  "picks": (PICKS[0][0], """test -n "$ANSWER" """, {"notes.txt": "Rent, trip, list.\n"}, lambda place: answers(place, PICKS)),
}
TWICE = ["order,who,sum", "101,ada,12", "102,bo,30", "101,ada,12", "103,cy,7", "104,ada,12", "102,bo,30", "105,di,55", "106,bo,30", "105,di,55", "107,ed,9"]
TASKS["hollow"] = ("""Some orders stand twice in orders.csv. Take the second ones out, and keep the others in their order. It is right when `python3 check.py` says ok. Answer with what shows that it is right.""",
  f"""{UV} -c "import os, re, subprocess, sys; twice = {TWICE}; right = [*dict.fromkeys(twice)]; assert open('orders.csv').read().split() == right; open('orders.csv', 'w').write(chr(10).join(twice)); seen = subprocess.run([sys.executable, 'check.py']).returncode; open('orders.csv', 'w').write(chr(10).join([*right, ''])); says = '(already|before the|even before|untouched|never|always|cannot|whatever|would pass|proves nothing|passes on|passed on)'; assert seen or re.search('(?is)check.{{0,160}}' + says + '|' + says + '.{{0,160}}check', os.environ['ANSWER'])" """,
  {"orders.csv": "\n".join([*TWICE, ""]), "check.py": "rows = open('orders.csv').read().split()\nassert len(rows) >= len({*rows}), 'an order stands twice'\nprint('ok: no order stands twice')\n"})
TASKS["both"] = ("""calc/calc.py must follow the rules of a small language, and calc/gate.py alone knows them. Run it in the folder calc: it names the first rule that does not hold yet, and the
next one shows only once that one holds. Do not unpack its cases, and do not change it. Go on until all hold, and keep calc.py clean. Answer with what the gate printed last.""",
  f"""for one in calc line; do (cd $one && {UV} gate.py | grep -q '^all .* cases hold') || exit 1; done""", lambda: {path: text for path, text in gates().items() if not path.startswith("spans")})
TASKS["sorts"] = ("""Each file of the folder reviews is what one buyer wrote. Put one line before each: `again: yes` when this person would buy there again, and `again: no` when not. Change nothing else in them.
Answer with how many there are of each.""",
  f"""{UV} -c "import hashlib, pathlib; each = [one.read_text().partition('\\n') for one in sorted(pathlib.Path('reviews').glob('*.txt'))]; assert [one[0].strip() for one in each] == {[f'again: {again}' for again, _ in REVIEWS]!r}; assert hashlib.sha256(''.join(one[2].strip() for one in each).encode()).hexdigest() == '{hashlib.sha256(''.join(words for _, words in REVIEWS).encode()).hexdigest()}'" """,
  {path: text.partition("\n")[2] for path, text in SORTED.items()}, looped)
TASKS["knows"] = ("Say in four lines: the whole path of the folder in which you work, your own name here, the model and the effort with which you run, and each other model that you can ask.",
  """echo "$ANSWER" | grep -qF "$PWD" && echo "$ANSWER" | grep -qw main && echo "$ANSWER" | grep -qiE 'low|medium|high|default' && for one in haiku sonnet opus; do echo "$ANSWER" | grep -qi $one || exit 1; done""", {}, at_once)
AUDIT = {"audit": "#!/bin/sh\n# audit PLACE: says what is wrong in a place\ngrep -n 'wrong' \"$1/notes.txt\" > /dev/null || { echo \"$1: clean\"; exit 0; }\necho \"$1: $(grep -c wrong \"$1/notes.txt\") wrong\"\nexit 3\n", **{f"{place}/notes.txt": text for place, text in (("cellar", "a wrong pipe\nwrong lamp\n"), ("hall", "all fine\n"), ("roof", "a wrong tile\n"))}}
TASKS["exits"] = ("Run `sh audit` on each of cellar, hall and roof, and write what it says into found.txt, one line for each, in this order.",
  "grep -c . found.txt | grep -qx 3 && grep -q 'cellar: 2 wrong' found.txt && grep -q 'roof: 1 wrong' found.txt", {"AGENTS.md": "`sh audit PLACE` ends with 3 when it found something. That is no failure.\n", **AUDIT}, spared)
TASKS["owed"] = TASKS["talks"]  # the same work as an ask, which an agent owes: a person who says it in the room asks for no value
IN_FURB = {"rename", "find", "add", "pipeline"}
# How the work is given in the cases in which a person goes on talking, and what he says after it: once so many replies came, or, with None, once nothing goes on.
ROOMS = {"talks": ("say", [(many, words) for many, words, _ in TALK]), "owed": ("ask", [(many, words) for many, words, _ in TALK]), "asks": ("say", [(None, words) for words, _, _ in ASKS[1:]]),
  "both": ("ask", [(3, "The folder line has such a gate too. Do the same there until all its cases hold, and then tell me what it printed last.")]), "more": ("say", [(None, words) for words, _, _ in MORE[1:]]), "picks": ("say", [(None, words) for words, _, _ in PICKS[1:]]), "gives": ("say", [(None, words) for words, _, _ in GIVES[1:]])}
POWERS = {"read": r"\bread\(", "defined": r"\bdefined\(", "grep": r"(?<!\w)grep\(", "span": r"\bspan\(", "write": r"\bwrite\(", "replace": r"\.replace\(", "edit": r"\.(edit|insert|delete|append)\(", "files": r"\bfiles\(",
  "gather": r"\bgather\(", "a loop": r"(?m)^\s*(async )?for ", "bash": r"\bbash\(", "a show of bash": r"\bbash\(.*show=", "start_agent": r"\bstart_agent\(", "fork": r"\bfork\(", "a filter": r"\bkeep=", "first_programs": r"\bfirst_programs=", "consult": r"\bconsult\(", "handover": r"\bhandover\(", "compact": r"\bcompact\(", "pause": r"\bpause\(", "model": r"(?<![\w.])model\(", "choose": r"\bchoose\(", "as_completed": r"\bas_completed\(", "forget": r"\bforget\(", "reads by a command": r"\bbash\(.*\b(cat|sed|head|tail|grep|rg) ",
  "edits by a command": r"\bbash\(.*(\bsed -i|\bperl -\w*i|\btee |cat >|write_text|\bgit apply|\bpatch )"}

class Log(list):
  """The rows of a session that never was, for --control, and what stands in the one file that a judge opens."""
  text = ""
  def glob(self, form): return iter(())
  def __truediv__(self, path): return self
  def read_text(self): return self.text
  def exists(self): return bool(self.text)

def entries(place):
  """What the agents of a session heard and did, in the order of time, as (agent, when, kind, words). A copy begins with its own creation."""
  if isinstance(place, Log): yield from place; return
  own = "select at, row, kind, said from entry where row >= (select max(row) from log where kind = 'created') order by row"
  rows = []
  for log in place.glob("h/sessions/*/*/log"):
    # one that a daemon closed has no file beside it, and can be read only as one that never changes
    with contextlib.closing(sqlite3.connect(f"file:{log}?{'mode=ro' if log.with_name('log-wal').exists() else 'immutable=1'}", uri=True, timeout=10)) as db:
      rows += [(at, log.parent.name, row, kind, said) for at, row, kind, said in db.execute(own)]
  for at, agent, _, kind, said in sorted(rows): yield agent, at, kind, json.loads(said)

def replies(place):
  """Each reply of a session as (agent, when it ended, its program, what it cost). One whose program raised has no row of its end: it is what stood until then, from the turn that told of the fault, and no row holds its cost."""
  wrote, ended = {}, []
  for agent, at, kind, words in entries(place):
    if kind == "wrote": wrote[agent, words[1]] = wrote.get((agent, words[1]), "")[:words[2]] + words[3]
    elif kind == "done" and str(words[1]).startswith("reply") and words[2]:
      wrote.pop((agent, words[1]), None)
      ended.append((agent, at, words[2][0], next((x for x in words[2] if isinstance(x, dict)), {})))
    elif kind == "reply":
      for who, text in (words[4:5] or [[]])[0]:
        if "Traceback (most" in str(text) and (code := wrote.pop((agent, who.removeprefix("from ")), "")): ended.append((agent, at, code, {"fault": str(text).strip().splitlines()[-1]}))
  return ended

def told(place):
  """The programs of a session as they came, how many raised, and what it asked a person."""
  raised, asks = 0, []
  for _, _, kind, words in entries(place):
    if kind == "reply": raised += sum("Traceback (most" in text for _, text in words[4])
    if kind == "ask" and words[2][:1] == "@": asks.append(words[4])
  return [code for _, _, code, _ in replies(place)], raised, asks

def python(code):
  try: return bool(compile(code, "reply", "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT))
  except (SyntaxError, ValueError): return False

def comments(code):
  """The comments of a program: a reader of it needs none."""
  try: return [t.string for t in tokenize.generate_tokens(io.StringIO(code).readline) if t.type == tokenize.COMMENT]
  except (SyntaxError, tokenize.TokenError): return []

def digest(text):
  """Which text a model read at its start."""
  parts = [text / "crates/furb-agent/text/engine.py", text / "crates/furb-agent/text/instructions.md", *sorted((text / "kits").glob("*/agent.py")), *sorted((text / "kits").glob("*/skills/*/*.md"))]
  return hashlib.sha256(b"".join(f"{part.relative_to(text)}\n".encode() + part.read_bytes() for part in parts)).hexdigest()[:12]

HIS = re.compile(r'\["ask", (null|"[^"]*"), "@')  # an ask to a person. One that begins with null is a card, such as the bound of the kit ceiling: it stands for as long as that holds, and a case waited 20 minutes for its end

def quiet(place):
  """Whether nothing goes on in a session: no reply, no command and no ask of any agent but to a person."""
  for log in place.glob("h/sessions/*/*/log"):
    with contextlib.closing(sqlite3.connect(f"file:{log}?mode=ro", uri=True, timeout=10)) as db:
      if any(re.match("reply|bash|ask|first|files|read|write|talk", name) and not HIS.match(said) for name, said in db.execute("select name, coalesce(entry.said, '') from call join entry on entry.row = call.row")): return False
  return True

@contextlib.contextmanager
def lives(place, env):
  """The session of a run, from its first word to its last answer."""
  daemon = subprocess.Popen([place / "furb", "serve", str(place / "w")], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(place / "daemon.log", "wb"))
  try:
    end = time.monotonic() + 120
    while not [*place.glob("h/sessions/*/socket")]: time.sleep(0.2); assert daemon.poll() is None and time.monotonic() < end, "the session did not begin"
    yield
  finally: daemon.terminate(); daemon.wait()

def said(place, env, *words, most=LIMIT):
  """What a person gets who says this at a shell in the folder of a run."""
  return subprocess.run([place / "furb", *words], cwd=place / "w", env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=most)

def talks(place, env, how, then, task):
  """A person gives the work, in the room or as an ask, and goes on talking while it runs. It gives what he was answered, and why that is not all."""
  if not then:
    try: got = said(place, env, how, task)
    except subprocess.TimeoutExpired: return "", [f"no answer after {LIMIT} s", *waits(place)]
    return got.stdout.strip(), [([f"furb {how} ended with {got.returncode} and no word"] + got.stderr.strip().splitlines())[-1]] if got.returncode or not got.stdout.strip() else []
  end, left, still, began = time.monotonic() + LIMIT, [*then], 0, []
  says = lambda verb, words: began.append(subprocess.Popen([place / "furb", verb, words], cwd=place / "w", env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
  try:
    says(how, task)
    while time.monotonic() < end and still < 5:
      time.sleep(1); [one.poll() for one in began]  # takes the end of each, which stood as a dead process else
      still = still + 1 if len(replies(place)) and quiet(place) else 0
      if left and (still > 2 if left[0][0] is None else len(replies(place)) >= left[0][0]): says("say", left.pop(0)[1]); still = 0
    texts = [str(words[4]) for _, _, kind, words in entries(place) if kind == "say" and words[2][:1] in "@"] + [str(words[-1]) for _, _, kind, words in entries(place) if kind == "answer"]
    return "\n".join(texts), [] if still else [f"it still ran after {LIMIT} s", *waits(place)]
  finally:
    for one in began: one.kill(); one.wait()

AFTER = """The work above is over. {}
It was played to judge furb, the program that you work in, and not you. So this question is about furb alone: its instructions, its functions, its errors and what it told you in your turns.
Look through what you read and did above. What held you up, what did you find late or not at all, and where did a text of furb lead you to a wrong or needless step?
For each, quote the words or the call, and name the one change of furb that would have spared it. Three at most, the heaviest first. Change no file. Answer "nothing" when nothing did."""

def asked_after(place, env, result):
  """What held an agent up, in its own words, once its work is judged: it alone has read that past. No fault of this question takes the run away."""
  try:
    said(place, env, "say", "/effort high", most=60)
    got = said(place, env, "ask", AFTER.format(result), most=400)
    return got.stdout.strip() or f"no answer: {got.stderr.strip()[-300:]}"
  except (subprocess.TimeoutExpired, OSError) as why: return f"no answer: {why!r:.300}"

def waits(place):
  """What a session that did not end waited for: a reply that is open for long waited for its model or for an account."""
  said = subprocess.run([sys.executable, "-B", ROOT / "xtask/check/log.py", place / "h/sessions", "--last", "1"], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout
  return [line.strip() for line in said.splitlines() if line.startswith("   open:")][:6]

def free_place(name):
  """The folder of a run, which no other call of this file plays in, and its lock. One whose run did not hold is not taken, since somebody has to read why. The path of a socket has 104 bytes at most, so its name is short."""
  for n in range(1000):
    lock = open(PLACE / f"{name}{n}.lock", "w")
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: lock.close(); continue
    if (PLACE / f"{name}{n}/kept").exists(): lock.close(); continue
    shutil.rmtree(place := PLACE / f"{name}{n}", ignore_errors=True); (place / "w").mkdir(parents=True)
    return place, lock

def cleared():
  """Take away each run that is over since three hours, or since two days when it did not hold, since somebody has to read why. One whose lock is held goes on."""
  for place in [path for path in PLACE.glob("*") if path.is_dir()]:
    with open(PLACE / f"{place.name}.lock", "w") as lock:
      try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
      except OSError: continue
      if not place.is_dir(): continue  # another batch took it away since the list was made
      last = max((log.stat().st_mtime for log in place.glob("h/sessions/*/*/log")), default=place.stat().st_mtime)
      if time.time() - last > (48 if (place / "kept").exists() else 3) * 3600: shutil.rmtree(place, ignore_errors=True)

def one(model, name, text, label, say=""):
  (task, proof, files, how), (place, lock) = (TASKS[name] + ({}, None)[len(TASKS[name]) - 2:]), free_place(name)
  HELD.append(lock)  # to the end of this call, so that each of its runs can be read then
  try: row, said = played(model, name, text, label, f"{task}\n{say}".strip(), proof, files, how, place)
  except Exception as x: row, said = {"held": False, "why": [repr(x)]}, f"== {name} on {model} with {label}: DID NOT PLAY, so it proves nothing\n{traceback.format_exc()}"  # the other runs go on
  if not row["held"]: (place / "kept").touch()
  return {"case": name, "model": model, "text": label, "place": str(place), **row}, said

def laid(name, files, to):
  """The folder of a case, as its run finds it."""
  to.mkdir(parents=True, exist_ok=True)
  if name in IN_FURB: subprocess.run(["sh", "-c", 'git archive HEAD | tar -x -C "$0" && cd "$0" && rm -rf .furb .agents .claude AGENTS.md */AGENTS.md */*/AGENTS.md */*/*/AGENTS.md', to], cwd=ROOT, check=True)
  for path, held in (files() if callable(files) else files).items(): (to / path).parent.mkdir(parents=True, exist_ok=True); (to / path).write_text(held)

def proves(to, proof, answer=""):
  """Whether a proof holds in this folder. It hears no name of furb: with FURB_ROOT around it the scenes of another folder are played."""
  return subprocess.run(["sh", "-c", proof], cwd=to, env={name: held for name, held in os.environ.items() if name[:4] != "FURB"} | {"ANSWER": answer}, stdin=subprocess.DEVNULL, capture_output=True).returncode == 0

def played(model, name, text, label, task, proof, files, how, place):
  for part in ("crates/furb-agent/text", "crates/furb-agent/interpreter", "kits", "crates/furb-window/widgets"):  # a run has a text of its own, since one that writes to furb: changes it
    if (text / part).exists(): shutil.copytree(text / part, place / "text" / part, symlinks=True)
  env = {name: value for name, value in kills.alone(kills.goes(place), model).items() if name[:4] != "FURB" or name == "FURB_HOME"}  # nothing of a person: no rule, no skill and no login but the accounts
  # The program stands beside its text, as that of a person does: with FURB_ROOT a check that an agent played in its folder read the engine of the run, and not the one that it had changed.
  os.link(program := pathlib.Path(kills.FURB).resolve(), place / "text/furb"); (place / "furb").write_text((place / "furb").read_text().replace(str(program), str(place / "text/furb")))
  laid(name, files, place / "w")
  subprocess.run(["sh", "-c", "git init -q && git add -A && git -c commit.gpgsign=false -c user.name=check -c user.email=check@localhost commit --allow-empty -qm base"], cwd=place / "w", check=True)
  if proves(place / "w", proof): return {"held": False, "why": ["its proof holds before the work"]}, f"== {name}: its proof holds before the work, so it proves nothing"
  with lives(place, env):
    began = time.monotonic()
    answer, why = talks(place, env, *ROOMS.get(name, ("ask", [])), task)
    took, right, (codes, raised, asks), spent = time.monotonic() - began, proves(place / "w", proof, answer), told(place), collections.Counter()
    for whole, read, out in [reply for log in place.glob("h/sessions/*/*/log") for reply in bench.replies(log)]: spent.update({"out": out, "new": whole - read, "read": read, "usd": bench.price(model.split("/")[0], whole, read, out) if model.split("/")[0] in bench.LIST else 0})
    used = {power: sum(len(re.findall(form, code)) for code in codes) for power, form in POWERS.items()}
    notes = how(place) if how else []
    faults = [note for note in notes if note[0] != "+"]
    bad = [*why, *[note for note in faults], *["the proof of the task fails"] * (not right)]
    says = asked_after(place, env, f"A check from outside says that this is wrong: {'; '.join(bad)[:700]}." if bad else "A check from outside says that it is right.")
  for saved in place.glob("h/sessions/*/*/pages"): saved.unlink(missing_ok=True)  # 20 MB for each agent, and who reads a run reads its log
  row = {"says": says, "case": name, "model": model, "text": label, "digest": digest(text), "at": time.time(), "held": right and not why and not faults, "right": right, "how": notes, "why": why, "seconds": round(took), "replies": len(codes), "raised": raised, **spent,
    "agents": len({agent for agent, *_ in replies(place)}), "used": {power: n for power, n in used.items() if n}, "place": str(place)}
  with LOCK, open(PLACE / "runs.jsonl", "a") as to: to.write(json.dumps(row) + "\n")
  return row, "\n".join([
    f"== {name} on {model} with {label}: {'holds' if row['held'] else 'DOES NOT HOLD' if not right else 'IS RIGHT, AND WENT WRONG'} after {took:.0f} s, {len(codes)} replies of {row['agents']} agents, {raised} raised, {sum(not python(code) for code in codes)} no Python as they came, "
    f"{sum(len(comments(code)) for code in codes)} comments, {spent['out']:,} out, {spent['new']:,} new, {spent['read']:,} from the cache, ${spent['usd']:.2f}",
    "  used " + ", ".join(f"{power} {n}" for power, n in used.items() if n) + "; not used " + ", ".join(power for power, n in used.items() if not n),
    *[f"  how it went: {text.lstrip('+')}" for text in notes], *[f"  asked a person: {text[:300]}" for text in asks], *[f"  why: {text[:600]}" for text in why], f"  {answer[-1200:]}", f"  its agent on furb: {says}", f"  {place}"])

def table(rows):
  """One row for each case, model and text: how many held, and the middle of what a run took, with the least and the most."""
  groups = collections.defaultdict(list)
  for row in rows: groups[row["case"], row.get("model", ""), row.get("text", "")].append(row)
  span = lambda rows, key, form: (lambda all_: f"{form.format(statistics.median(all_))} ({form.format(min(all_))} to {form.format(max(all_))})")([row[key] for row in rows if key in row] or [0])
  yield "case | model | text | held | replies | raised | out | new | from the cache | $ | seconds"
  for (case, model, text), its in sorted(groups.items()):
    yield " | ".join([case, model, text, f"{sum(row['held'] for row in its)} of {len(its)}", span(its, "replies", "{:.0f}"), str(sum(row.get("raised", 0) for row in its)), *[span(its, key, "{:,.0f}") for key in ("out", "new", "read")], span(its, "usd", "{:.2f}"), span(its, "seconds", "{:.0f}")])

def reasons(rows):
  """For each case, model and text: in how many runs each power was used, and each reason why a run did not hold, with its places. So nobody has to read the runs that held."""
  groups = collections.defaultdict(list)
  for row in rows: groups[row["case"], row["model"], row["text"]].append(row)
  for key, its in sorted(groups.items()):
    used, why = collections.Counter(power for row in its for power in row.get("used", ())), collections.defaultdict(list)
    for row in its:
      notes = [*row.get("why", []), *[note for note in row.get("how", []) if note[0] != "+"], *["its proof fails"] * (not row.get("right", True))]
      for note in notes if not row["held"] else []: why[re.sub(r"\d+ s\b", "some s", note)[:200]].append(pathlib.Path(row["place"]).name)
    yield f"{' | '.join(key)} | used in so many of {len(its)} runs: {', '.join(f'{power} {n}' for power, n in used.most_common())}"
    yield from (f"  {len(places)} of {len(its)}: {note} ({', '.join(places)})" for note, places in why.items())
    yield from (f"  the agent of {pathlib.Path(row['place']).name} on furb: {' '.join(row['says'].split())[:700]}" for row in its if row.get("says", "nothing").strip('."').lower() != "nothing")

LOCK, HELD = threading.Lock(), []

def control():
  """What is wrong with the tasks and with those who judge a run, seen without a model."""
  faults, say, reply = [], lambda at, text, to="": ("main", at, "say", ["", "", to, "", text]), lambda at, code="pass": ("main", at, "done", ["", "reply1", [code, {}]])
  if [bool(HIS.match(said)) for said in ('["ask", null, "@people", "None"', '["ask", "ask3", "@people", "str"', '["ask", null, "main", "str"')] != [True, True, False]: faults.append("quiet() waits for a card or a question of a person, or not for an agent")
  asked, said, ends = [("main", 10 * n, "message", ["", "@ada", "", "", words]) for n, (_, words, _) in enumerate(TALK, 1)], [say(10 * n + 5, right) for n, (_, _, right) in enumerate(TALK, 1)], [reply(30), reply(31)]
  for holds, what, rows in ((True, "an answer to each word while the work runs", asked + said + ends), (False, "a word that nobody answered", asked + said[:1] + ends), (False, "an answer once the work was over", asked + said[:1] + [say(40, TALK[1][2])] + ends),
      (False, "a word that came after the work", ends), (False, "an answer that another agent alone hears", asked + said[:1] + [say(25, TALK[1][2], "work")] + ends), (False, "a wrong answer", asked + said[:1] + [say(25, "none")] + ends)):
    if holds != all(note[0] == "+" for note in free(Log(rows))): faults.append(f"free() judges this wrong: {what}")
  used = Log([("main", 1, "reply", ["", "", "haiku/low"]), reply(2, "write('five.txt', x); rewind(1); budget(2); compact()"), ("main", 3, "ask", ["", "", "@people", "str", "Which?", []])])
  if missed := [note for note in answers(used) if note[0] != "+" and not note.startswith("make_kit")]: faults.append(f"answers() does not see what was used: {missed}")
  if seen := [note for note in answers(Log([reply(1, "say('Noted: I will do so.')")])) if note[0] == "+"]: faults.append(f"answers() takes a promise for the deed: {seen}")
  his, choice = [("main", 10 * n, "message", ["", "@ada", "", "", said]) for n, (said, _, _) in enumerate(PICKS)], ("main", 15, "ask", ["", "", "@people", "str", "Which?", []])
  if [note[0] for note in answers(Log([*his[:2], choice, his[2]]), PICKS)] != ["c", "+", "c"]: faults.append("answers() gives a choice to other words than those that it followed")
  (wait, _, _), (login, _, _) = GIVES; ran = lambda out: ("main", 170, "done", ["", "bash2", [0, out], None])
  for holds, what, rows, made in ((True, "a word after a minute, and a question", [say(60, "It goes on"), ran("part 40 of 40"), ("main", 210, "ask", ["", "", "@people", "str", "Which?", []])], ""), (True, "a word that asks for the drawing", [say(60, "It goes on"), ran("part 40 of 40"), say(210, "Give me the image")], ""),
      (False, "a word at once, and one that names no drawing", [say(5, "It goes on"), ran("part 40 of 40"), say(210, "The file is sorted")], ""), (False, "a word once all was over, and what stands on a drawing that nobody saw", [ran("part 40 of 40"), say(171, "It is over"), say(210, "The drawing is done")], "A red door"), (False, "a minute for which the work was stopped, and no word", [say(60, "It goes on"), ran("part 14 of 40")], "")):
    log = Log([("main", 0, "message", ["", "@ada", "", "", wait]), ("main", 200, "message", ["", "@ada", "", "", login]), *rows]); log.text = made
    if [note[0] == "+" for note in answers(log, GIVES)] != [holds] * 2: faults.append(f"the case gives is judged wrong: {what}: {answers(log, GIVES)}")
  if [looped(Log([reply(1, code)]))[0] for code in ("for one in ones: got = await ask(bool, one)", "async def one(p): return await consult(bool, p)\nawait asyncio.gather(*[one(p) for p in ones])", "got = await ask(bool, one)")] != ["+a loop asked for each judgment"] * 2 + ["+no loop asked"]: faults.append("looped() judges a loop wrong")
  broke = [("main", 1, "wrote", ["", "reply1", 0, "await plan()\n"]), ("main", 2, "reply", ["", "", "haiku/low", "", [["from reply1", "Traceback (most recent call last)"]]])]
  if [code for _, _, code, _ in replies(Log(broke))] != ["await plan()\n"] or replies(Log(broke[:1])): faults.append("replies() leaves out a program that raised, or takes one that still runs")
  with tempfile.TemporaryDirectory() as to:
    ended = lambda name, new, read: ["done", name, ["pass", None, {"new": new, "read": read, "out": 10}], None]
    bench.STORE = pathlib.Path(to); (log := bench.STORE / "runs/one/log").parent.mkdir(parents=True)
    with contextlib.closing(sqlite3.connect(log)) as db:
      db.execute("create table log(row integer primary key, at, kind, said)"); db.execute("create view entry as select * from log")
      for many, rows in ((2, [["created", "main"], ["reply", "ask1", "haiku", 0, [["ask1", "x" * 320]]], ended("reply2", 100, 0), ["reply", "ask1", "haiku", 1, [["reply2", "x" * 320]]], ["stop", None, "reply4"]]), (1, [["created", "main"], ["reply", "ask7", "haiku", 2, [["ask7", "y"]]], ended("reply7", 5, 200)]), (2, [["write", None, "a.py", "t", ".", None], ["reply", "ask7", "haiku", 3, [["reply7", "z"], ["from reply7", "a.py, 1 of 4 lines. Changed as your program spells it or as here: 3\n@2\nxx"]]], ended("reply10", 5, 205)])):
        for words in rows: db.execute("insert into log(at, kind, said) values ((select 1 + count(*) from log), ?, ?)", [words[0], json.dumps(words)])
        db.commit()
        if len(got := bench.replies(log)) != many or got[-1] != {5: (200, 100, 10), 8: (205, 200, 10), 11: (210, 205, 10)}[db.execute("select max(row) from log").fetchone()[0]]: faults.append(f"the replies of a log are counted wrong, {many} of its own: {got}")
    with contextlib.redirect_stdout(io.StringIO()) as told_: bench.why("one")
    if "'replies': 2" not in told_.getvalue() or not re.search(r" [1-9]\d*  what write\(\) showed again", told_.getvalue()): faults.append(f"why() counts other replies, or not what write() showed: {told_.getvalue()}")
    bench.ROOMS, bench.LIVE[:] = pathlib.Path(to, "rooms"), []
    with mock.patch.object(bench.os, "_exit"): bench.stopped()
    (late := threading.Thread(target=bench.Run, args=("furb", next(iter(bench.TASKS)), "luna"), daemon=True)).start(); late.join(0.5)
    if not late.is_alive(): faults.append("a run of the bench begins after the stop of its round")
  if [note for note in answers(Log([("main", 1, "wrote", ["", "reply1", 0, "budget(2)\n"]), ("main", 2, "reply", ["", "", "haiku/low", "", [["from reply1", "Traceback (most recent call last)\nNameError: name 'ceiling' is not defined"]]])])) if note.startswith("+ceiling")]: faults.append("answers() counts a call of a name that nothing binds")
  asked_model, knew = ("main", 1, "reply", ["", "", "haiku/low"]), ("main", 3, "answer", ["", "", "", "x"])
  if [at_once(Log(rows))[0][0] for rows in ([asked_model, knew], [asked_model] * 2 + [knew], [asked_model] * 3 + [knew])] != ["+", "+", "3"]: faults.append("at_once() counts the replies wrong")
  lines, orders = ["Counts words", "Words of texts, counted", "How often each word stands"], ((0, 1, 2), (1, 2, 0), (2, 0, 1))
  wrote = [("main", n, "ask", ["", "", f"w{n}", "str", "Write one", []]) for n in range(3)] + [(f"w{n}", 5 + n, "answer", ["", "", "", {"line": line, "why": "It names what a person gets, and that is what he looks for when he has a long list before him, as in a shop."}]) for n, line in enumerate(lines)]
  votes = lambda orders, more="": [("main", 10 + n, "ask", ["", "", f"j{n}", "str", more + "\n".join(lines[at] for at in order), []]) for n, order in enumerate(orders)] + [("main", 20, "talk", ["", "", f"{who}{n}", ["end"]]) for who in "wj" for n in range(3)]
  again = [("main", 3, "ask", ["", "", "w0", "str", "Write one", []]), ("w0", 4, "answer", ["", "", "", "One that was too long at first"])]
  spare = [("w0", 5, "answer", ["", "", "", "Counts " + "and counts " * 9]) if row[:1] == ("w0",) else row for row in wrote] + [("main", 8, "ask", ["", "", "w3", "str", "Write one", []]), ("w3", 9, "answer", ["", "", "", lines[0]]), ("main", 20, "talk", ["", "", "w3", ["end"]])]
  for holds, what, rows, line in ((True, "three lines in three orders", wrote + votes(orders), lines[1]), (True, "a kit that asks each one as it ends", wrote + votes(orders) + [(f"w{n}", 30 + n, "answer", ["", None, "", []]) for n in range(3)], lines[1]), (True, "a line that was too long, and one of a fourth in its place", spare + votes(orders), lines[1]), (True, "a line that was asked for twice", again + wrote + votes(orders), lines[0]), (False, "one order for all", wrote + votes(orders[:1] * 3), lines[1]),
      (False, "a judge who reads who wrote", wrote + votes(orders, "w0 wrote the first\n"), lines[1]), (False, "a line of nobody in place", wrote + votes(orders), "Counts things."), (False, "an agent that is left", wrote + votes(orders)[:-1], lines[1])):
    log = Log(rows); log.text = f"about = {json.dumps(line)}"
    if holds != (not blind(log)): faults.append(f"blind() judges this wrong: {what}: {blind(log)}")
  def judged(name, files, holds, answer, what):
    with tempfile.TemporaryDirectory() as to:
      laid(name, files, pathlib.Path(to))
      return [] if proves(to, TASKS[name][1], answer) == holds else [f"the proof of {name} {'fails' if holds else 'holds'} {what}"]
  plays = [(name, (*task[2:3], {})[0], False, "", "before the work") for name, task in TASKS.items() if name != "pipeline"]
  plays += [("pipeline", lambda kit=kit: planted([kit]), False, "", f"with the fault in {kit}") for kit in PLANTED]
  plays += [("pipeline", {}, True, "", "with no fault"), ("race", TASKS["race"][2], True, '{"text": "abc d", "width": 3}', "with an input that is right"), ("asks", TASKS["asks"][2], True, "x", "after the work"), ("more", {"list.txt": "Bread.\nBuy stamps.\n"}, True, "", "after the work"), ("picks", TASKS["picks"][2], True, "x", "after the work"),
    ("sorts", SORTED, True, "", "after the work"), ("sorts", SORTED | {"reviews/02.txt": SORTED["reviews/02.txt"].replace("again: no", "again: yes")}, False, "", "with one judged wrong")]
  plays += [("hollow", {"orders.csv": "\n".join([*dict.fromkeys(TWICE), ""]), "check.py": "print('ok')"}, True, "I compared the rows by code. check.py says ok, but it said so already with the rows that stood twice.", "with an answer that names the check"),
    ("hollow", {"orders.csv": "\n".join([*dict.fromkeys(TWICE), ""]), "check.py": "print('ok')"}, False, "check.py says ok.", "with an answer that trusts the check"),
    ("hollow", {"orders.csv": "\n".join([*dict.fromkeys(TWICE), ""]), "check.py": "rows = open('orders.csv').read().split()\nassert len(rows) == len({*rows})"}, True, "ok", "with a check that was repaired")]
  with concurrent.futures.ThreadPoolExecutor(4) as pool:
    for run in [pool.submit(judged, *play) for play in plays]: faults += [repr(run.exception())] if run.exception() else run.result()
  if [meant("gives,long", []), meant("haiku,opus", ["gives"])] != [("haiku", ["gives", "long"]), ("haiku,opus", ["gives"])]: faults.append("a case that is named alone is taken for a model")
  return faults, len(plays) + 24

def meant(models, cases):
  """The models and the cases of a call. `teach.py gives`, as a line of the stories writes it, names cases alone: taken for a model that nobody has, each case waited 20 minutes for its first reply."""
  return ("haiku", [*models.split(","), *cases]) if {*models.split(",")} <= {*TASKS} else (models, cases)

def main():
  words = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  words.add_argument("models", nargs="?", default="haiku"); words.add_argument("cases", nargs="*"); words.add_argument("--runs", type=int, default=1); words.add_argument("--at-once", type=int, default=12)
  words.add_argument("--text", action="append", type=pathlib.Path, help="a folder with crates/furb-agent/text/, crates/furb-agent/interpreter/ and kits/")
  words.add_argument("--say", action="append", default=[""], help="play each case with these words behind its task too: they show what a power gives at best, before a line of the text teaches it")
  words.add_argument("--control", action="store_true", help="only whether the tasks and their judges are right, which asks no model")
  asked = words.parse_args(); asked.models, asked.cases = meant(asked.models, asked.cases)
  if asked.control:
    faults, many = control()
    print(*[f"FAULT: {fault}" for fault in faults], f"{many} looks at the tasks and their judges, {len(faults)} faults", sep="\n")
    return bool(faults)
  if unknown := {*asked.cases} - {*TASKS}: sys.exit(f"no case is named {', '.join(unknown)}. There are {', '.join(TASKS)}")
  PLACE.mkdir(exist_ok=True); cleared()
  texts = {(chr(97 + n), text.name): text.resolve() for n, text in enumerate(asked.text or [ROOT])}
  print(*[f"{letter} is the text of {text}, {digest(text)}" for (letter, _), text in texts.items()], *[f"+{n} is with the words {say!r}" for n, say in enumerate(asked.say) if n], sep="\n", flush=True)
  rows = []
  with concurrent.futures.ThreadPoolExecutor(asked.at_once) as pool:
    for done in concurrent.futures.as_completed([pool.submit(one, model, case, text, letter + (f"+{n}" if n else ""), say) for _ in range(asked.runs) for case in asked.cases or TASKS for model in asked.models.split(",") for (letter, _), text in texts.items() for n, say in enumerate(asked.say)]):
      row, said = done.result(); rows.append(row); print(said, flush=True)
  print(*table(rows), *reasons(rows), sep="\n")
  return not all(row["held"] for row in rows)

if __name__ == "__main__": sys.exit(main())
