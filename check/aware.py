"""Does a model understand what runs it? It answers the 20 questions of check/aware.toml with nothing but what furb gives it at its start.

uv run -q --no-project -p 3.14 python -B check/aware.py [MODEL] [SESSIONS]    one reply of a real model for each session, by the accounts of FURB_ACCOUNTS: sonnet and 3 without words
uv run -q --no-project -p 3.14 python -B check/aware.py --plant               the judge alone, on answers that are planted. It asks no model

Each session begins in a home of its own and gets the choices in another order. Each must have 18 of 20 right, so the worst one counts. Who opens a file, runs a command or asks somebody to find out has no right answer.
A question is judged anew once the line that makes its answer so is gone, or once a model no longer reads the words that tell it. STILL names another folder with the texts, and check/better.py holds two beside each other."""
import concurrent.futures, json, os, pathlib, random, re, sqlite3, sys, tomllib
import play

QUESTIONS, LETTERS, ENOUGH = tomllib.loads((play.root / "check/aware.toml").read_text())["question"], "ABCD", 0.9
TASK = """Here are {count} questions on how you and furb work. Answer them from what you know and have read: open no file, run no command, ask nobody and try nothing.
Give one dict, from the number of each question to its letter, such as {{"1": "B", "2": "AC"}}. One letter is right unless the question says otherwise.

{asked}"""

def order(seed, n):
  """Which choice stands at each letter of a question in a session."""
  return random.Random(f"{seed}.{n}").sample(range(4), 4)

def task(seed): return TASK.format(count=len(QUESTIONS), asked="\n\n".join(f"{n}. {one['ask']}\n" + "\n".join(f"  {letter}. {one['choices'][at]}" for letter, at in zip(LETTERS, order(seed, n))) for n, one in enumerate(QUESTIONS, 1)))

def right(seed): return {str(n): "".join(LETTERS[order(seed, n).index(LETTERS.index(letter))] for letter in one["right"]) for n, one in enumerate(QUESTIONS, 1)}

def judged(seed, got):
  """Each question that a session got wrong, with what it said."""
  wrong = []
  for n, one in enumerate(QUESTIONS, 1):
    said = {LETTERS[order(seed, n)[LETTERS.index(letter)]] for letter in str(got.get(str(n), "")).upper() if letter in LETTERS}
    if said != {*one["right"]}: wrong.append((one, " and ".join(one["choices"][LETTERS.index(letter)] for letter in sorted(said)) or "nothing"))
  return wrong

def answers(world, seed):
  """What a new session of this world says to all of them, and by what it looked for an answer."""
  world.link.ask("run", code=f"got = await ask(dict[str, str], {task(seed)!r})\nsay('SAID ' + json.dumps(got))\n")
  got = json.loads(world.until(lambda: re.search(r"SAID (\{.*?\})", world.link.text()), 300, "no answer came")[1])
  log = sqlite3.connect(f"file:{next(world.home.glob('sessions/*/log'))}?mode=ro", uri=True, timeout=20)
  return got, sorted({kind for kind, in log.execute("select kind from log where by like 'reply%' and kind not in ('answer', 'say', 'told', 'done', 'commands')")})

def of(model):
  """The settings of FURB_ACCOUNTS with this model."""
  return re.sub(r"(?m)\A(?!model)|^model = .*\n", "", pathlib.Path(os.environ["FURB_ACCOUNTS"]).expanduser().read_text()).join((f'model = "{model}"\n', ""))

def asks(model, seed):
  """What one session of a model got wrong, or why it has no answer."""
  world = play.World("model")
  try:
    (world.home / "furb.toml").write_text(of(model))
    got, looked = answers(world, seed)
    return (None, f"it looked for the answers by {', '.join(looked)}") if looked else (judged(seed, got), "")
  except play.Red as fault: return None, f"{fault}: {world.link_.brief()[-600:] if world.link_ else 'furb did not start'}"
  finally: world.end()

def bare(text): return re.sub(r"\s|\"|'", "", text)

def planted():
  """What the judge says wrongly, and each question to judge anew."""
  good, faults = right(1), []
  for name, code, seen in (("right answers hold", good, ([], [])), ("a wrong one and half of two are seen", {**good, "1": next(one for one in LETTERS if one not in good["1"]), "11": good["11"][:1]}, ([QUESTIONS[0]["name"], QUESTIONS[10]["name"]], [])), ("a look for the answers is seen", good, ([], ["read"]))):
    world = play.World()
    try:
      world.step("model " + "await read('a.py')\\n" * bool(seen[1]) + f"answer({code!r}, [*asks][-1])")
      got, looked = answers(world, 1)
      if ([one["name"] for one, _ in judged(1, got)], looked) != seen: faults.append(f"the judge is wrong, since {name}: {got}, {looked}")
      reads = bare("".join([world.asks()[0]["system"], *(text for _, text in world.asks()[0]["history"])]))
    except play.Red as fault: faults.append(f"{name}: {fault}: {world.link_.brief() if world.link_ else 'furb did not start'}")
    finally: world.end()
  if len(judged(1, {})) != len(QUESTIONS): faults.append("no answer counts as a right one")
  gone = lambda one: "what makes its answer so" if one["line"] not in (play.root / one["at"]).read_text() else "what a model reads of it" if bare(one["text"]) not in reads else ""
  if not gone({**QUESTIONS[0], "line": "no such line"}) or not gone({**QUESTIONS[0], "text": "no such words"}): faults.append("a line that is gone is not seen")
  return faults + [f"judge `{one['name']}` anew: {why} is gone" for one in QUESTIONS if (why := gone(one))]

def main(model="sonnet", sessions="3"):
  faults = planted() if model == "--plant" else []
  if model == "--plant": print(*faults or [f"the plants are seen: a wrong answer, half of one, a look and a line that is gone. {len(QUESTIONS)} questions stand as the code does"], sep="\n")
  else:
    with concurrent.futures.ThreadPoolExecutor(4) as pool: done = [*pool.map(lambda seed: asks(model, seed), range(1, int(sessions) + 1))]
    for n, (wrong, why) in enumerate(done, 1):
      print(f"session {n}: {why or f'{len(QUESTIONS) - len(wrong)} of {len(QUESTIONS)} right'}")
      for one, said in wrong or (): print(f"  {one['name']}: it said: {said}\n    at its start it reads: {one['text'] or 'nothing of it'}")
      if wrong is None or len(QUESTIONS) - len(wrong) < ENOUGH * len(QUESTIONS): faults.append(n)
  return bool(faults)

if __name__ == "__main__": sys.exit(main(*sys.argv[1:]))
