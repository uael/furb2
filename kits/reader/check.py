"""What a person reads of the work, in the real window: a text behind a link, a program with its names and its thoughts, what a command colored, the whole talk, and where he stopped. What a name holds goes to each window once its program is over, and no secret with it."""
import base64, json, re

def colored(w):
  """An opened output keeps the parts that its program colored, each hue with an ink of its own that is told from plain words, and shows no sign that steers a terminal, in a narrow window too."""
  w.resize(100, 40); w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +It is over"); w.until("Done")
  w.press(*w.find("Ran")); w.until("sky by its parts"); w.press(*w.find("sky by its")); w.until("ERROR after it")
  shown = w.text().partition("└ plain words")[2]; assert shown and "[3" not in shown and "[0m" not in shown, "a sign of the terminal shows:\n" + w.text()
  seen = {}
  for name, at in dict(plain="└ plain", red="ERROR after", yellow="WARN a", green="PASS 12", blue="INFO it", orange="orange by", sky="sky by").items(): x, y = w.find(at); seen[name] = w.inks(y)[x + 1]
  w.shown("colored")
  assert len({seen[k] for k in ("plain", "red", "yellow", "green", "blue")}) == 5, f"two hues of the program have one ink: {seen}"
  assert seen["orange"] in (seen["red"], seen["yellow"]) and seen["sky"] == seen["blue"], f"a color by its number is not the nearest ink: {seen}"
  x, y = w.find("ERROR after it"); assert w.inks(y)[x + 6] == seen["plain"], "a color goes on behind its end"
  w.resize(60, 40); w.rest(1); w.until("(?m)^ +ERROR after it$"); x, y = w.find("ERROR after it"); assert w.inks(y)[x + 1] == seen["red"], "a narrow window has another ink"; w.shown("colored_narrow")


OUT = r"plain words first\n\033[31mERROR\033[0m after it\n\033[1;33mWARN\033[0m a limit is near\n\033[32mPASS\033[0m 12 tests\n\033[34mINFO\033[0m it listens\n\033[38;5;208morange\033[0m by a number\n\033[38;2;90;170;250msky\033[0m by its parts\nnear the end\n"


PROGRAMS = ["total = 6\nrows = await bash('one')"]
PLANTS = [
  ("a long word that can be a key stands in the log", '_LONG.sub("…", v[:400])', "v[:400]"),
  ("a name that says secret gives its value", "  if _SECRET.search(name): return kind\n", ""),
  ("a part whose name says secret gives its value", "_holds(k, x)[:120]", "_holds('', x)[:120]"),
  ("what a class says of itself runs", "else kind.__name__", "else repr(v)"),
  ("a reply that Python cannot read breaks it", "  except SyntaxError: pass", "  except KeyError: pass"),
  ("a program that waits is told as over", "  if task := running.get(id): await asyncio.wait([task])\n", ""),
]


def tells_once(texts, Walk):
  """What a program bound is told once, when it is over, and again for no later event. A key, a password and an object that has a __repr__ of its own give a type alone."""
  w, sent = Walk(texts, ["reader"]), []
  step = w.kernel.step
  def heard(*x): got = step(*x); sent.extend(one for one in (got if isinstance(got, dict) else json.loads(got))["calls"] if one[0] == "bound"); return got
  w.kernel.step = heard
  w.step("kit", "reader", texts["reader"], {}); w.step("ask", "ask99", "int", "work", [])
  code = "class Own:\n  def __repr__(self): raise SystemError('it ran')\ntotal, own, many = 6, Own(), [Own(), 'a']\ntree = {'in': [7], 'token': 'open'}\npassword = 'open'\nlong = 'x=' + 'a1' * 20\ndef f(): inner = 1\nrows = await bash('one')\n"
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  if sent: return f"a program that waits is told as over: {sent}"
  w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, "a\nb\n"]); w.step("tick"); w.step("done", "bash999", [0, ""], None)
  if len(sent) != 1: return f"a program that is over is told {len(sent)} times: {sent}"
  held = sent[0][-1]
  want = {"total": "int = 6", "own": "Own", "many": "list of 2 = [Own, 'a']", "many.": [["0", "Own"], ["1", "str = 'a'"]], "tree": "dict of 2 = {'in': [7], 'token': …}", "tree.": [["in", "list of 1 = [7]", [["0", "int = 7"]]], ["token", "str"]], "password": "str", "long": "str = '…'", "rows": "Out = exit 0, 2 lines"}
  if held != want: return f"it holds {held}"
  if fault := next((t[1] for t in w.furb.history + w.furb.inbox if "Error" in t[1] and t[0][:5] != "reply"), ""): return fault


def half(texts, Walk):
  """A reply that ends within a statement raises for the agent alone: this kit tells no window of it and does not fail."""
  w = Walk(texts, ["reader"]); w.step("ask", "ask99", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["total = 6\nrows = (", 100]); w.step("tick")
  read = [t for t in w.furb.history + w.furb.inbox if t[0] == "_bound"]
  if read: return f"the hook fails: {read}"

SCENES = {"what a program bound is told": tells_once, "a reply ends within a statement": half}


def leads(w):
  """The pointer on a name in a program tells its type, what it holds and the line that bound it, and of a def or a verb of furb how it is called and what it does. A press opens the parts of its value, and from there the way leads to that line, also into an older program that has scrolled away, and lights it. alt+left leads back."""
  w.resize(150, 40); w.until("to main +script")
  for words, came in (("one", "The first is over"), ("two", "Filler 59"), ("three", "The third is over")): w.type(words + "\r"); w.until(f"(?m)^ +{came}"); w.until("Done")
  w.press(*w.find("Ran echo tw")); w.until("rows.strip"); assert "Filler 2 " not in w.text() + " ", "the first program still shows, so a press proves nothing"
  w.point(*w.find("rows.strip")); w.until(r"rows: Out = exit 0, 2 lines +rows = await bash.* click to open"); w.shown("leads_tip")
  w.press(*w.find("tree = ")); w.until("▾ tree +dict of 2"); w.until("▸ first +dict of 1"); w.press(*w.find("▸ first")); w.until("deep +int = 7"); w.shown("leads_parts"); w.press(*w.find("tree = ")); w.until(r"(?s)\A(?!.*▾ tree)")
  w.press(*w.find("rows.strip")); w.until(r"▾ rows +Out = exit 0"); w.until("Go to definition +line 2 of"); w.press(*w.find(r"Go to definition +line 2 of \d\d:\d\d")); w.until("(?m)^ *2  rows = await bash"); w.shown("leads")
  x, y = w.find("rows = await"); assert w.fills(y)[x - 1] != w.fills(y)[x + 20], "the name that was bound is not lit"
  w.type("\x1b[1;3D"); w.until("→ forward"); w.until("rows.strip"); w.point(*w.find(r"tells\(rows")); w.until(r"tells\(text, most=4\) +Tells a text twice\. +click to go to line 1(?! of)"); w.shown("leads_def"); assert "failed" not in w.text(), w.text()
  w.point(*w.find('bash."echo " . rows')); w.until(r"bash\(command, stdin='', timeout=600.* Run a shell command in me\.cwd"); w.shown("leads_verb")
  w.point(*w.find("got = await")); w.until("got: Out = exit 0, 1 line"); w.shown("leads_value")
  w.press(*w.find(r"tells\(rows")); w.rest(1); x, y = w.find("tells.text"); assert w.fills(y)[x - 1] != w.fills(y)[x + 20], "the def is not lit"


def returns(w):
  """He looks elsewhere and comes back: a row says where the new things begin and since when. It is gone once he wrote something, and a short look elsewhere draws none."""
  kit = w.base / "home/kits/short"; kit.mkdir(parents=True)
  (kit / "agent.py").write_text('"""short"""\n'); (kit / "kit.toml").write_text('about = "short"\ndefault = true\n')
  (kit / "window.py").write_text('if state("since").least == 60: state("since").least = 2\n')
  w.until("to main +script"); w.type("go\r"); w.type("\x1b[O"); w.until("(?m)^ +Now the wall is dry"); w.type("\x1b[I"); w.rest(0.5)
  assert "New since" not in w.text(), w.text()
  w.type("\x1b[O"); w.rest(2.5); w.type("\x1b[I"); w.rest(0.5); assert "New since" not in w.text(), "nothing is new"
  other = type(w)(w.base); other.until("Now the wall is dry"); w.type("\x1b[O"); other.type("and the door?\r"); other.until("(?m)^ +The door too"); w.rest(2.5); w.type("\x1b[I")
  w.until(r"(?s)Now the wall is dry.*New since \d\d:\d\d +─+.*and the door\?.*The door too")
  w.type("thanks\r"); w.until(r"(?s)\A(?!.*New since)")


STAND_IN = """if not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "go")):
  for n, one in enumerate(["**Weigh** the two doors first. ", "Then look at the hall. ", "The red one is nearer to it."], 1): print(json.dumps({"thinks": one, "thought": 400 * n}), flush=True); time.sleep(0.1)
  while not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "go")): time.sleep(0.1)
"""

def thinks(w):
  """While a model thinks, one row tells its tokens and its last words, a click opens all of it, and the program that came of it keeps it once he opens that."""
  script = w.base / "home/kits/script/script.py"; said, at = script.read_text(), "text = words["
  assert said.count(at) == 1, "the script takes its words at another place"
  script.write_text(said.replace(at, STAND_IN + at))
  w.resize(90, 40); w.until("to main +script"); w.type("begin\r")
  w.until("Thinking +1,200 tokens +.*nearer to it"); assert "Weigh the two" not in w.text(), w.text()
  w.press(*w.find("1,200 tokens")); w.until("(?m)^ +Weigh the two doors first"); assert "**" not in w.text(), w.text()
  w.press(*w.find("1,200 tokens")); w.until(r"(?s)\A(?!.*Weigh the two)")
  w.rest(2.5); (script.parent / "go").touch()  # a second of thought is told from the first whole one that was drawn on
  w.until("(?m)^ +All is said"); w.rest(1); assert "Thought" not in w.text(), "a folded program is one row:\n" + w.text()
  w.press(*w.find("▸ Ran")); w.until("Thought +\\d+s +Weigh the two doors first"); w.press(*w.find("Thought +\\d+s")); w.until("(?m)^ +Weigh the two doors first.*\\n?.*nearer to it")


def invents(w):
  """Where a model wrote a result that never came, or called a tool that it lacks, one row below that program says so, folded or open, once the steps of the work are shown, and the next replies bear none."""
  w.resize(66, 40); w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +It is read"); w.until("Done"); w.press(*w.find("Ran 1 command, 1 failed"))
  result, tool = r"The model made up a result here\.\s+furb\s+cut\s+it", r"The model called a tool it does not have\.\s+furb\s+cut\s+it"
  w.until(result); w.until(tool); assert len(re.findall("The model", w.text())) == 2, w.text()
  w.press(*w.find("ran echo one")); w.until(r"(?s)print\(await bash.*" + result)  # it stays at the end of the program that is open


SAID = "The plan is [the plan](docs/plan.md:61), the code `src/door.py:90`, the old one [the old plan](docs/old.md), and [the drawing](docs/drawing.pdf)."

def reads_here(w):
  """Markdown opens at the line of its link, a link in it leads on, the wheel and the keys read all of it, and esc leads back to his draft. Only o and what is no text start a program."""
  import os
  tools, opened = w.base / "tools", w.base / "opened"
  tools.mkdir()
  for one in "open", "xdg-open": (tools / one).write_text(f'#!/bin/sh\necho "$1" >> {opened}\n'); (tools / one).chmod(0o755)
  for name, said in {"docs/plan.md": "# Plan of the garden\n\n" + "\n\n".join(f"Bed **{n}** gets water." for n in range(2, 100)) + "\n\nSee [the pump](pump.toml) last.\n",
    "docs/pump.toml": "[pump]\n\nlitres = 40\n", "docs/drawing.pdf": "no text", "src/door.py": "\n".join(f"def door{n}(): return {n}" for n in range(1, 200))}.items():
    (w.room / name).parent.mkdir(exist_ok=True); (w.room / name).write_text(said)
  w.until("to main +script"); w.kill(); w.daemon()
  w.env = {**w.env, "PATH": f"{tools}:{os.environ['PATH']}"}; w.open()
  w.until("to main +script"); w.type("go\r"); w.until("The plan is"); w.until("Done"); w.type("half a thought"); w.until("half a thought")
  w.press(*w.find("the plan")); w.until("plan.md  docs"); w.until("Bed 31 gets water"); w.shown("reads_here"); assert "**" not in w.text() and "Bed 3 gets" not in w.text(), w.text()
  w.point(20, 9, 65); w.until(r"\A(?![\s\S]*Bed 26 gets)"); w.type("\x1b[H"); w.until("Plan of the garden"); w.type("\x1b[F"); w.until("Bed 99 gets water"); w.until(r"plan.md  docs  100%"); assert "more row" not in w.text(), w.text()
  w.press(*w.find("the pump")); w.until("pump.toml  docs"); w.until(r"1  \[pump\].*\n.*\b2\b.*\n.*3  litres = 40"); w.type("\x1b"); w.until("Bed 99 gets water")
  w.type("\x1b"); w.until("The plan is"); w.until("half a thought")
  w.press(*w.find("src/door")); w.until("90  def door90"); w.shown("reads_code"); w.type("\x1b"); w.until("The plan is")
  w.press(*w.find("the old plan")); w.until("old.md is not there"); w.type("\x1b"); w.until("The plan is"); w.until("half a thought")
  assert not opened.exists(), f"a program of the system got {opened.read_text()}"
  w.press(*w.find("the drawing")); told(w, opened, "docs/drawing.pdf")
  w.press(*w.find("src/door")); w.until("90  def door90"); w.type("o"); told(w, opened, "src/door.py")

def told(w, opened, path):
  for _ in range(200):
    if opened.exists() and opened.read_text().strip().endswith(path): return
    w.read(0.05)
  raise AssertionError(f"no program got {path}: {opened.exists() and opened.read_text()}")


def exports(w):
  """The copy holds each message with who said it and each program, also those from before the page, and the window says how many."""
  w.until("to main +script")
  for n in range(3): w.type(f"question {n}\r"); w.until(f"answer to question {n}"); w.until("Done")
  w.type("/export\r"); w.until("copied \\d+ messages as Markdown")
  got = [base64.b64decode(one).decode() for one in re.findall(rb"\x1b\]52;c;([A-Za-z0-9+/=]+)\x07", bytes(w.raw))][-1]
  for one in ("question 0", "answer to question 0", "question 2", "```python", "## main ran"): assert one in got, f"the copy lacks {one}:\n{got[:2000]}"
  assert got.index("question 0") < got.index("answer to question 0") < got.index("question 2"), got[:2000]


WINDOWS = {
  "colored": (f"await bash({f"printf '{OUT}'"!r})\nsay('It is over.')", colored),
  "leads": ("""total = 6
rows = await bash("echo one; echo two")
say("The first is over.")
---
say("\\n\\n".join(f"Filler {n}" for n in range(60)))
---
async def tells(text, most=4):
  "Tells a text twice. Nothing more."
  return text
got = await bash("echo " + rows.strip()[-3:])
made = await tells(rows)
tree = {"first": {"deep": 7}, "second": 2}
say("The third is over.")""", leads),
  "returns": ('say("Now the wall is dry.") if len([one for one in history if one[0][:1] == "@"]) == 1 else say("The door too.")', returns),
  "thinks": ('await bash("echo one; echo two")\nsay("All is said.")', thinks),
  "invents": ('# made up result\nprint(await bash("echo one"))\n---\n# made up tool\nraise Refused("This reply began to call a tool, and it has none")\n---\nsay("It is read.")', invents),
  "reads_here": (f"me.went = getattr(me, 'went', 0) + 1\nsay({SAID!r})\nsay('Done')", reads_here),
  "exports": ('said = [t[1] for t in history if t[0][:1] == "@"][-1].split("\\n")[0]\nsay(f"answer to {said}")', exports),
}
WINDOW_PLANTS = {
  "colored": ('if "\\x1b[" not in raw: return made', "return made"),
  "leads": ("if not (found := bound(which)): return pressed(", "if not (found := None): return pressed("),
  "returns": ("if not new: return drawn", "return drawn"),
  "thinks": ("if not flow or not (flow.thinks or flow.thought): return below", "if flow is not None: return below"),
  "invents": ('.get("made_up")', '.get("nothing")'),
  "reads_here": ('if "://" in path or not is_text(path): return False', "return False"),
  "exports": ('if i.sort == "program" and i.call.value:', "if False:"),
}
