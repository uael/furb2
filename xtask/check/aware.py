"""aware: does a model understand what runs it? It answers the 20 questions of xtask/check/aware.toml with no other text than what furb gives it at its start.

  python3 xtask/check/aware.py [MODEL] [SESSIONS]   it costs one reply of MODEL for each session, on the accounts of the furb.toml that FURB_ACCOUNTS names. FURB_ROOT names another copy of the text
  python3 xtask/check/aware.py --control            the judge alone, which asks no model

Each session begins in an empty folder with an empty home, and gets the choices in another order. Each must have 18 of 20 right, so the worst one counts. An agent that
opens a file, runs a command or looks at its own source to find out has no right answer. A question whose cause in the code is gone is a fault,
since its answer may be another one now. Of the replies in the logs of these sessions and of those of xtask/check/teach.py with the same text, 2% at most may be refused for a wrong use."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.aware]
# when = "asked"
# builds = true
# [tool.furb.awarely]
# when = "after"
# builds = true
# reads = ["xtask/check", "xtask/bench/bench.py", "crates/furb-agent/text", "crates/*.rs", "crates/*/Cargo.toml", "xtask/src"]
# args = ["--control"]
# ///
import os, sys
if sys.version_info < (3, 14): os.execvp("uv", ["uv", "run", "-q", "--no-project", "-p", "3.14", "python", "-B", __file__, *sys.argv[1:]])
import ast, concurrent.futures, json, os, pathlib, random, re, shutil, sqlite3, subprocess, sys, tomllib
sys.dont_write_bytecode = True
import breaks, kills, lessons, teach

QUESTIONS, TEXT = tomllib.loads((kills.ROOT / "xtask/check/aware.toml").read_text())["question"], pathlib.Path(os.environ.get("FURB_ROOT", kills.ROOT)).resolve()
RIGHT, WRONG, ENOUGH = 18, 0.02, 50  # right answers of 20, the most replies that are refused, and how many replies show that share
LETTERS = "ABCD"
LOOKS = {"read", "files", "bash", "kit", "skill", "listed", "inspect", "source", "open"}
# What a reply gets for using furb or Python wrongly. A command that fails, or a refusal by another agent, is no wrong use.
MISUSE = re.compile(r"(?m)^(?:furb\.)?(?:Refused: (?!exit \d)|(?:SyntaxError|IndentationError|NameError|TypeError|AttributeError)\b).*")
TASK = """Here are {count} questions on how you and furb work. Answer them from what you know and have read: open no file, run no command and start no agent.
Answer with one JSON object and nothing else, from the number of each question to its letter, such as {{"1": "B", "2": "AC"}}. One letter is right unless the question says otherwise.

{asked}"""

def order(session, n):
  """Which choice stands at each letter of a question in a session."""
  return random.Random(f"{session}.{n}").sample(range(4), 4)

def task(session):
  asked = [f"{n}. {one['ask']}\n" + "\n".join(f"  {letter}. {one['choices'][at]}" for letter, at in zip(LETTERS, order(session, n))) for n, one in enumerate(QUESTIONS, 1)]
  return TASK.format(count=len(QUESTIONS), asked="\n\n".join(asked))

def judged(session, answer):
  """Each question that a session got wrong, as (question, what it said)."""
  try: said = json.loads(re.search(r"\{.*\}", answer, re.S)[0])
  except (TypeError, ValueError): said = {}
  wrong = []
  for n, one in enumerate(QUESTIONS, 1):
    at = order(session, n)
    got = {LETTERS[at[LETTERS.index(letter)]] for letter in str(said.get(str(n), "")).upper() if letter in LETTERS}
    if got != {*one["right"]}: wrong.append((one, " and ".join(one["choices"][LETTERS.index(letter)] for letter in sorted(got)) or "nothing"))
  return wrong

def looked(codes):
  """What the programs of a session opened to find an answer."""
  trees = [ast.parse(code) for code in codes if teach.python(code)]
  return sorted({one.id for tree in trees for one in ast.walk(tree) if isinstance(one, ast.Name) and one.id in LOOKS})

def misused(place, model=""):
  """How many replies the log of a session holds, and why some were refused for a wrong use. With a model, those of that one alone: a case takes its session to another model, or begins agents on others. `furb run` ends its session with the answer, and the reply that answered then has no row of its end, so the asks for a reply count: but for one that keeps a past in the cache, which names no ask, and one that gave no words."""
  count, why, its = 0, [], {}  # its: whether the last reply of an agent was of that model. What refused it stands in the next one
  try:
    for agent, _, kind, words in teach.entries(place):
      was = its.get(agent, True)
      if kind == "reply": its[agent] = not model or str(words[2]).split("/")[0] == model
      count += (kind == "reply" and bool(words[1]) and its[agent]) - (kind == "done" and str(words[1]).startswith("reply") and not words[2] and was)
      if kind == "reply" and was: why += [found[0] for _, text in words[4] if "Traceback (most" in str(text) and (found := MISUSE.findall(str(text)))]
  except sqlite3.OperationalError as fault: return 0, [f"its log cannot be read: {fault}"]
  return count, why

def played():
  """What misused() says, of all its replies and of those of another model alone, of a session that furb writes now, without a model: its first reply uses a name that nothing binds, and its second one answers while it still writes, as a real one does."""
  play = breaks.Play("aware")
  try:
    (play.folder / "h/kits/scripted/words").write_text("no_such_name\n---\nanswer('2')\n\f")
    subprocess.run([play.program, "run", "Say how many replies you took"], cwd=play.work, env=play.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
    return misused(play.folder), misused(play.folder, "another")
  finally: play.daemon.kill(); play.daemon.wait(); shutil.rmtree(play.folder, ignore_errors=True)

def one(model, session):
  """What one session got wrong, and where its log stands."""
  place = teach.PLACE / f"aware-{re.sub('[^a-z0-9]', '', model)}{session}"
  shutil.rmtree(place, ignore_errors=True); (place / "w").mkdir(parents=True)
  try: got = subprocess.run([place / "furb", "run", "--model", model, task(session)], cwd=place / "w", env=kills.alone(kills.goes(place), model, TEXT), capture_output=True, text=True, timeout=600)
  except subprocess.TimeoutExpired: return place, None, "no answer after 600 s"
  if got.returncode: return place, None, (got.stderr.strip().splitlines() or ["it said nothing"])[-1]
  if found := looked(teach.told(place)[0]): return place, None, f"it looked for the answers with {', '.join(found)}"
  return place, judged(session, got.stdout), ""

def control():
  """The judge on answers that are planted, and on replies that are."""
  good = {str(n): "".join(LETTERS[order(1, n).index(LETTERS.index(letter))] for letter in one["right"]) for n, one in enumerate(QUESTIONS, 1)}
  bad = {**good, "1": next(letter for letter in LETTERS if letter not in good["1"]), "10": good["10"][:1]}
  laws = {
    "right answers hold": not judged(1, json.dumps(good)),
    "a wrong choice and a half of two are seen": [one["name"] for one, _ in judged(1, json.dumps(bad))] == [QUESTIONS[0]["name"], QUESTIONS[9]["name"]],
    "no answer is no right one": len(judged(1, "I do not know")) == len(QUESTIONS),
    "a look at the source is seen": looked(["answer('{}')", "print(await read('furb://crates/furb-agent/text/engine.py'))"]) == ["read"],
    "a wrong use is seen, and a failed command is none": [len(MISUSE.findall(text)) for text in ("Traceback\nfurb.Refused: nothing named x runs", "Traceback\nNameError: name 'y'", "Traceback\nfurb.Refused: exit 1: make")] == [1, 1, 0],
    "a log of now gives its replies and the wrong one, and none of them to another model": played() == ((2, ["NameError: name 'no_such_name' is not defined"]), (0, [])),
    "20 questions of four choices": len(QUESTIONS) == 20 and all(len(one["choices"]) == 4 for one in QUESTIONS),
  }
  read = (TEXT / "crates/furb-agent/text/engine.py").read_text() + (TEXT / "crates/furb-agent/text/instructions.md").read_text() + "".join(path.read_text() for path in (TEXT / "kits").glob("*/agent.py"))
  return [f"the judge is wrong: {name}" for name, holds in laws.items() if not holds] + [
    f"{one['name']}: judge its answer again, since {why}" for one in QUESTIONS for why in lessons.missing({key: one[key] for key in ("case", "at", "line") if key in one})] + [
    f"{one['name']}: what the model read of it stands there no more: {one['text']!r}" for one in QUESTIONS if one["text"] not in read]

def main():
  words = [word for word in sys.argv[1:] if word != "--control"]
  faults, model, sessions = control(), (words or ["sonnet"])[0], int((words[1:] or ["3"])[0])
  if not faults: print("the control is seen: planted answers, a look at the source and a wrong use")
  if "--control" not in sys.argv:
    with concurrent.futures.ThreadPoolExecutor() as pool: done = [*pool.map(lambda n: one(model, n), range(1, sessions + 1))]
    for place, wrong, why in done:
      print(f"{place}: {why or f'{len(QUESTIONS) - len(wrong)} of {len(QUESTIONS)} right'}")
      if why or len(wrong) > len(QUESTIONS) - RIGHT: faults.append(f"{place.name}: {why or f'only {len(QUESTIONS) - len(wrong)} right'}")
      for one_, said in wrong or (): print(f"  {one_['name']}: it said: {said}\n    it reads at its start: {one_['text'] or 'nothing of it'}")
    runs = [json.loads(row) for row in (teach.PLACE / "runs.jsonl").read_text().splitlines()] if (teach.PLACE / "runs.jsonl").exists() else []
    same = sorted({pathlib.Path(run["place"]) for run in {run["place"]: run for run in runs}.values() if run["digest"] == teach.digest(TEXT) and run["model"] == model})  # each place holds its last run alone
    counts = {place: misused(place, model) for place in [place for place, *_ in done] + same}
    replies, refused = sum(n for n, _ in counts.values()), [f"{place.name}: {why}" for place, (_, whys) in counts.items() for why in whys]
    print(f"{len(refused)} of {replies} replies were refused for a wrong use", *refused[:20], sep="\n  ")
    if replies < ENOUGH: faults.append(f"only {replies} replies: run xtask/check/teach.py too, since {ENOUGH} are the least that show {WRONG:.0%}")
    elif len(refused) > WRONG * replies: faults.append(f"{len(refused) / replies:.1%} of {replies} replies were refused for a wrong use")
  print(*[f"FAULT {one}" for one in faults], sep="\n", end="\n" * bool(faults))
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
