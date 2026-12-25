"""The list of skills stands in what a model reads as it is now, and who reads a skill that brings code has that code and its commands at once."""

PROGRAMS = ["await skill('x')", "await skill('x', on=False)", "print(await skills())", "await skill('c')", "await skill('none')", "await skill('y'); print(more())", "await asyncio.gather(skill('y'), skill('x'))"]
SAYS = ["use $y here", "$HOME and $none"]
PLANTS = [
  ("each look brings all that is said of every skill", "for path in order if path in had}", "for path in []}"),
  ("a skill that did not change leaves the list", "now.get(path, had.get(path)) for path in order if path in now or path in known}", "now[path] for path in order if path in now}"),
  ("each look at the start asks the machine again", "  runs = next((one for one in calls.values()", "  runs = next((one for one in ()"),
  ("a description over several lines is cut", "(?:\\n\\1[ \\t]+.*|\\n(?=\\n))*", ""),
  ("a description keeps its quotes", "r\"\\2\", ", "r\"\\1\\2\\1\", "),
  ("a skill that a message names does not come", '@on("message", "ask")\nasync def named', "async def named"),
  ("a skill that a message named is lost when its agent goes back meanwhile", '@on("back")\nasync def _bring', "async def _bring"),
  ("a compaction loses the list", '"created", "forget", "back")\nasync def listed', '"created", "back")\nasync def listed'),
  ("each kit of a landing brings a look", '  if name == "skills" or not hasattr(me, "skills"): return await listed()', "  return await listed()"),
  ("a slow look after a landing holds the words of a person", '  if hasattr(me, "skills") and (', '  if False and ('),
  ("a copy that begins before its source read the list is asked without one", ' and (in_history("skills") or not me.skills or me.given.get("bare")):', ":"),
  ("the code of a skill does not run", "  for path, text in code:", "  for path, text in ():"),
  ("a skill whose code is gone comes on in silence", '[-1] != "/" and not code: to_inbox(', '[-1] != "/" and False: to_inbox('),
  ("the code of a project runs with no yes", "    if path in waits: to_inbox(", "    if False: to_inbox("),
  ("a reload runs the changed code of a project", "    if path in waits: path in kits and", "    if False: path in kits and"),
  ("a yes brings no code", 'if key == "trust": await _anew()', 'if key == "trust": pass'),
  ("a skill of a project takes the name of a plugin and runs", '"furb://", "$FURB_HOME/", *(top', '"furb://", "$FURB_HOME/", ".agents/skills/shop:", *(top'),
  ("he is asked in the middle of the work alone", "    start(_early, new)", "    pass"),
  ("a kit of furb brings no skill", '"furb://kits/*", ', ""),
  ("a kit in the home of furb brings no skill", '"$FURB_HOME/kits/*", ', ""),
  ("a kit that is off brings its skill", 'if f"kits.{kit}.on = false" in is_on: continue', "if False: continue"),
  ("the code of a skill stays when its kit goes", " or _off(k)", " or None"),
  ("a look that began first tells its old list last", "if mine < me.glances: return found", "if False: return found"),
  ("a reload takes the answer of the machine from a look that waits", "{machine.get('here', '')}", "{me.about.get('here', '')}"),
  ("each agent waits for a program with nothing to tell", "await _files(NEEDS, most=1) else {}", "True else {}"),
  ("a skill for this repository is not known as one", 'if not machine and any("github:"', 'if False and any("github:"'),
  ("a quote of an agent turns a skill on", 'if str(who)[:1] == "@" else', "if True else"),
  ("a skill named with a slash does not come", r"(?:\$|(?<!\S)/)", r"\$"),
  ("the name of a skill inside a path brings it", r"(?![\w/-])", ""),
  ("a skill that is left out is offered", 'for one in settings.get("without", ())): continue', "for one in ()): continue"),
  ("a reload keeps the old code of a skill", 'if kind == "reload":', "if False:"),
  ("a skill that is off comes back after a compaction", '  del stays[f"skill {name}"]\n', ""),
  ("the code of a skill that is off runs on", "in kits: _off(code)", "in kits: pass"),
  ("a skill changes on disk and its agent goes on with the old text", "    if on[path] in stays: stand(on[path], text)", "    pass"),
  ("a skill whose file is gone still binds", "    if name not in found: _let_go(name),", "    if False: _let_go(name),"),
  ("a skill of furb is as far as that of any kit", ' and path[:7] != "furb://"', ""),
  ("the list has no bound", "      if len(text()) <= MOST: break", "      if True: break"),
  ("a list that was cut does not say so", " * any(len(found[name][0]) >", " * any(False and len(found[name][0]) >"),
  ("the skills of a far place take the room of those of this repository", "  for rank in 4, 3, 2, 1, 0:", "  for rank in 0, 1, 2, 3, 4:"),
  ("a skill for this repository stands among all others", "sorted(found, key=ranks.get)", "sorted(found)"),
  ("the skills of the repository are gone below its top", "UP = range(12, 0, -1)", "UP = range(0)"),
  ("the commands of Claude Code are not offered", "ALONE + [f\"{top}/skills", "[f\"{top}/skills"),
  ("a command says nothing of itself", 'about = front["description"] or next(', 'about = front["description"] or "" and next('),
  ("a line of a command is taken for its head", ' if text[:3] == "---" else ""', ""),
  ("the skills of Codex are not offered", '"~/.codex", "~/.claude", "~/.agents", "*/.codex", ', '"~/.claude", "~/.agents", '),
  ("the skill of a plugin is not found", "most=1)] if tops or made else []", "most=1)] if made else []"),
  ("the skills of the folders above the repository come along", "path.startswith((top,", "path.startswith(('~/',"),
  ("a kit of this session brings no skill", "if made and path.startswith(made)}", "if False}"),
  ("two skills that a word matches stand with no gap", '"\\n\\n".join(f"**{name}**', '"\\n".join(f"**{name}**'),
  ("a torn head is told to nobody", "  torn = _torn(text)\n", "  torn = ''\n"),
  ("the list hides a torn head", "if torn := _torn(text, len(text) < HEAD):", "if torn := '':"),
  ("who turns on a skill whose code is gone reads no fault", '(lacks[-1] != "/" and not code) +', "False +"),
  ("a compaction does not ask which skills go", '@on("compact")\n', ""),
  ("skill() looks like a verb that needs no await", "\n# What follows is in no text", "\n_awaited = skill\ndef skill(name, on=True): return _awaited(name, on)\n\n# What follows is in no text"),
  ("the model is asked before the code of a skill that a person names", 'any(name in me.skills and name not in _on() for name in getattr(me, "named", ())) or (setattr', '(setattr'),
  ("a word that names no skill holds the model on a busy disk", "any(name in me.skills and name not in _on() for name", "any(name not in _on() for name"),
  ("what a compaction lets go stays on", "lambda names: [_let_go(name) for name in names if name in _on()]", "lambda names: None"),
]
# compact can be turned off, none is off, and plain is on and has no code for an agent.
KITS = {"$FURB_HOME/kits/skills": "h", "furb://kits/compact": "c", "furb://kits/none": "n", "furb://kits/plain": "p", "furb://kits/skills": "z"}

def files(walk):
  text = lambda name: f"---\nname: {name}\ndescription: Use when {name}.\n---\n"
  return {
    ".agents/skills/x/SKILL.md": "---\nname: x\ndescription: >-\n  Use when\n\n  x.\n---\n" + "what x knows\nfurb: none.py",
    ".agents/skills/y/SKILL.md": "---\nname: y\ndescription: \"Use when\n  y.\"\nmetadata:\n  furb: code.py\n  of: y\n---\nwhat y knows",
    ".agents/skills/y/code.py": f"def more():\n  'Give a number.'\n  return {getattr(walk, 'edited', 2)}\n\n@on('tick')\ndef _hear(*_): pass",
    "~/.agents/skills/x/SKILL.md": "---\ndescription: hidden\n---\n",
    **{f"{kit}/skills/{name}/SKILL.md": text(name) for kit, name in KITS.items()},
    "furb://kits/compact/skills/c/SKILL.md": "---\ndescription: Use when c.\nmetadata:\n  furb: code.py\n---\n",
    "furb://kits/compact/skills/c/code.py": "def less():\n  'Give one.'\n  return 1",
  }

def world(walk):
  """Answer as furb does which kits are on."""
  give, walk.home = walk.give, True
  def answer(name, value=None, error=None):
    kind, _, words = walk.open[name]
    on = {**{kit: kit in walk.on for kit in ("compact", *walk.kits)}, "none": False, "plain": True}
    if kind == "trusts": value, error = dict.fromkeys(words[0], ""), None
    if kind == "config" and words[0] == "kits": value, error = "".join(f"kits.{kit}.on = {str(is_on).lower()}  (default)\n" for kit, is_on in on.items()), None
    give(name, value, error)
  walk.give = answer

def asked(walk):
  furb = walk.furb
  heard = [t[1] for t in furb.history if t[0][0] == "@" and "$y" in t[1] and " to @" not in t[0]]
  if any(text not in getattr(walk, "unheard", ()) for text in heard): walk.law("more" in walk.kernel.names, "skills", "a message names y, and its code does not run when the model is asked")
  lists, names, now = [t[1] for t in furb.history if t[0].removeprefix("from ") == "skills"], "c" * ("compact" in walk.on) + "hpxyz", set()
  for text in lists: now = ({*text.split("\n")} if "@@ " not in text else now - {row[1:] for row in text.split("\n") if row[:1] == "-"} | {row[1:] for row in text.split("\n") if row[:1] == "+" and row[:3] != "+++"})
  walk.law(sorted(now) == [f"{n}{' (runs code)' * (n in 'cy')}: Use when {n}." for n in names], "found", "the kits that are on bring", names, "and the lists are", lists)
  walk.law(all(a != b for a, b in zip(lists, lists[1:])), "found", "the same list stands twice")

def laws(walk):
  if not hasattr(walk, "home"): world(walk)
  if walk.told[-1][:2] == ("kit", "skills"): walk.unheard = [t[1] for t in walk.furb.history + walk.furb.inbox]  # what came before the kit did, or while it was off, brings no skill
  runs = "more" in walk.kernel.names
  if any(t[0] == "skill y" for t in walk.furb.history + walk.furb.inbox): walk.law(runs, "skills", "y is read and its code does not run")
  walk.law(runs == ("more" in walk.can), "offered", "y brings the command /more, and a person can call", walk.can)
  walk.law(not any("none.py" in k or k == "x of the skill" for k in walk.furb.kits), "skills", "a line under the frontmatter ran as code")

def finish(walk):
  """The list outlives a compaction. The file of y changes, and a reload brings its new code. A kit that goes takes the code of its skill along."""
  walk.command("/forget keep=[] in short"); walk.rest(); walk.say(""); walk.rest()
  walk.command("/skill y"); walk.rest()
  walk.edited = 3
  walk.command("/reload"); walk.rest()
  walk.law(walk.kernel.names["more"]() == 3, "anew", "the code of y changed, and a reload keeps the old one")
  if "compact" in walk.on:
    walk.command("/skill c"); walk.rest(); walk.law("less" in walk.kernel.names, "gone", "the code of c does not run")
    good = lambda name: walk.give(name, walk.good(walk.open[name][0], walk.open[name][2]))
    walk.command("/forget keep=[] in short")
    for name in [name for name, one in walk.open.items() if one[0] == "config"]: good(name)  # this look knows the kits that are on, and still waits for the files
    old = [*walk.open]
    walk.on.remove("compact"); walk.step("kit", "compact", None); walk.now += 1.5; walk.step("tick")
    while late := [name for name, (kind, *_) in walk.open.items() if name not in old and kind in ("config", "files")]: good(late[0])
    walk.rest(); walk.say(""); walk.rest()  # what began before the change ends last, and asked() reads the list
    walk.law("less" not in walk.kernel.names, "gone", "compact is off, and the code of its skill still runs")

def place(name, about, more="", body=""): return f"---\nname: {name}\ndescription: {about}\n{more}---\n{body}"

def stood(texts, Walk, has, *kits, about="{}", plugins=True):
  """An agent with these skills. do() lets its model answer with a program and all calls end, and gives what it reads then."""
  has.setdefault("~/.claude/plugins/installed_plugins.json", "{}") if plugins else None
  w = Walk(texts, []); w.has = w.disk = has; w.trusts = lambda asked: dict.fromkeys(asked, ""); w.about, w.config = about, "kits.none.on = false"
  def settle(stop=lambda a: False):
    while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply" and "@people" not in a[2][:1] and not stop(a)), None):
      name, (kind, _, words) = found
      w.give(name, [0, w.about] if kind == "bash" and "about.py" in words[0] else w.config if kind == "config" else w.trusts(words[0]) if kind == "trusts" else w.good(kind, words))
  def do(code, used=100, **o):
    was = len(w.furb.history)
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, used, {"window": 1_000_000, "keeps": 300}]); settle(**o)
    if faults := [t for t in w.furb.history + w.furb.inbox if "Traceback" in t[1]]: raise AssertionError(faults[0][1])
    return [[*t] for t in (w.furb.history + w.furb.inbox)[was:]]
  w.do, w.settle = do, settle
  w.reads = lambda part: [text for name, text in w.furb.history + w.furb.inbox if name.removeprefix("from ") == part]
  for kit in ("skills", *kits): w.kits[kit] = [kit, texts[kit], {"folder": "/kits/" + kit, "limit": 250_000, "limits": [], "keep": 50_000, "rest": 0, "most": 6, "clean": 7, "scratch": 2, "start": 80_000, "first_programs": []}]; w.on.add(kit); w.step("kit", *w.kits[kit]); settle()
  w.step("ask", "ask9", "int", "work", []); settle()
  return w

A, B = ".agents/skills/a/SKILL.md", ".agents/skills/b/SKILL.md"
def two(): return {A: place("a", "Use when a.", "metadata:\n  furb: code.py\n", "what a knows\n" * 7000), ".agents/skills/a/code.py": "def more():\n  'Give a number.'\n  return 2", B: place("b", "Use when b.", body="what b knows")}

def turns(texts, Walk):
  """One that is on stands after each compaction once, as its file is then, and one that was turned off is gone from the next one on, its code at once."""
  w = stood(texts, Walk, two()); w.do("await skill('a')"); w.do("await skill('b')")
  if "await skill(" not in str(w.reads("kit skills")): return "the text of skill() does not say that it is awaited, so a program that calls it alone does nothing"
  if w.reads("skill a") != [w.has[A]]: return f"of {len(w.has[A])} characters the model reads {[len(t) for t in w.reads('skill a')]}"
  w.do("forget([], 'in short')")
  if (w.reads("skill a"), w.reads("skill b")) != ([w.has[A]], [w.has[B]]): return "after a compaction the skills that are on do not stand once and whole"
  w.has[B] = w.has[B].replace("what b knows", "what b learned"); w.say("ask9"); w.settle()
  if "+what b learned" not in w.reads("skill b")[-1]: return f"the file of b changed, and the model reads {w.reads('skill b')}"
  w.do("forget([], 'in short')")
  if w.reads("skill b") != [w.has[B]]: return f"after a compaction b stands as {w.reads('skill b')}"
  got = w.do("print(await skill('a', on=False))")
  if "more" in w.kernel.names or "a is off" not in str(got) or not w.reads("skill a"): return f"a is off, the model reads {got}, and its code runs or its text went from the middle of the past"
  if "On: b" not in (got := str(w.do("print(await skills())"))) or "1 more are off. /skills and a word" not in got: return f"it does not say which are on and how to see the others: {got}"
  if "**a**: Use when a.  \\n`" not in (got := str(w.do("print(await skills('Use'))"))) or "`\\n\\n**b** (on): " not in got: return f"the skills that a word matches run into each other: {got}"
  w.do("forget([], 'in short')")
  if w.reads("skill a") or not w.reads("skill b"): return "after a compaction the one that is off stands, or the one that is on does not"
  del w.has[B]; w.do("forget([], 'in short')")
  if not any("its file is gone" in t for t in w.reads("skill b")): return "the file of b is gone, and the model is told nothing"
  w.do("forget([], 'in short')")
  if w.reads("skill b"): return "the file of b is gone, and the model still holds it"
  w.command("/skill a"); w.settle(); w.command("/skill a on=no"); w.settle()
  if "more" in w.kernel.names: return "a person turned a off, and its code runs"
  code = w.has.pop(".agents/skills/a/code.py"); w.do("await skill('a')")
  if ".agents/skills/a/code.py is not there" not in str(w.reads("code of a")): return "the code of a is gone, and the model reads nothing of it"
  w.has[".agents/skills/a/code.py"] = code; w.do("await skill('a')")
  if "more" not in w.kernel.names or len(w.reads("code of a")) > 2: return f"the code of a came back, runs not, or it reads {w.reads('code of a')}"

def again(texts, Walk):
  """A message names a skill, and the agent goes back in its past while the machine is asked about it. The skill is there before the model is asked."""
  w = stood(texts, Walk, two()); w.do("pass"); del w.furb.me.about; w.step("message", "@ada", "ask9", "", "use $a here"); w.settle(lambda a: a[0] == "bash")
  under_way = [n for n, a in w.open.items() if a[0] != "reply"]
  if not under_way: return "the machine is not asked which plugins are on"
  for name in under_way: del w.open[name]
  w.step("back", w.rows, "script", sorted(w.open), None); w.settle()
  if len(w.reads("skill a")) != 1 or "more" not in w.kernel.names: return f"the model reads {[len(t) for t in w.reads('skill a')]} texts of the skill"

def landing(texts, Walk):
  """A landing gives an agent sixteen kits again, on a disk so busy that no look ends. What the kits bring is looked for once and not sixteen times, and a person who speaks then waits two seconds for the model and not for the disk."""
  w = stood(texts, Walk, two()); w.do("pass"); was = {*w.open}
  for n in range(15): w.step("kit", f"one{n}", f"def verb{n}(): return {n}", {})
  w.step("kit", "skills", w.kits["skills"][1] + "\n", w.kits["skills"][2])
  for _ in range(3): w.now += 1.1; w.step("tick")
  looks = [a[2][0] for n, a in w.open.items() if n not in was and a[0] in ("files", "config")]
  if len(looks) > 6: return f"for sixteen kits it looks {len(looks)} times: {str(looks)[:300]}"
  w.step("message", "@ada", "ask9", "", "are you there?"); w.now += 2.1; w.step("tick")
  if not any(a[0] == "reply" for n, a in w.open.items() if n not in was): return f"a person speaks, and no model is asked while there wait {[a[0] for a in w.open.values()]}"
  w.settle(); w.step("tick")
  if len(w.reads("skills")) != 1: return f"the list stands {len(w.reads('skills'))} times"

def called(texts, Walk):
  """A person names a skill on a busy disk. The model is asked once the text and the code are there, however long that takes, and a word with a sign before it that names no skill waits for two seconds."""
  w = stood(texts, Walk, two()); w.do("pass"); was = {*w.open}; asked = lambda: any(a[0] == "reply" and n not in was for n, a in w.open.items())
  w.step("message", "@ada", "ask9", "", "use $a here"); looks = 0
  while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply" and "@people" not in a[2][:1]), None):
    w.now += 2.1; w.step("tick"); looks += 1; name, (kind, _, words) = found
    if asked() and "more" not in w.kernel.names: return f"at look {looks} the model is asked, and the code of the skill that he named does not run"
    w.give(name, w.config if kind == "config" else [0, w.about] if kind == "bash" else dict.fromkeys(words[0], "") if kind == "trusts" else w.good(kind, words))
  if "more" not in w.kernel.names or not asked() or looks < 3: return f"after {looks} looks the skill is there: {'more' in w.kernel.names}, and the model is asked: {asked()}"
  w = stood(texts, Walk, two()); w.do("pass"); was = {*w.open}
  w.step("message", "@ada", "ask9", "", "it costs $HOME")
  for _ in range(3): w.now += 2.1; w.step("tick")
  if not asked(): return "a word that names no skill holds the model for as long as the disk is busy"

def unread(texts, Walk):
  """A copy begins when the list of its source came and nobody read it yet. On a busy disk it is asked for no reply before it has a list of its own."""
  w = Walk(texts, []); w.has = w.disk = two(); w.config = "kits.none.on = false"
  one = lambda: next(((n, a) for n, a in w.open.items() if a[0] != "reply" and "@people" not in a[2][:1]), None)
  def ends():
    while found := one(): name, (kind, _, words) = found; w.give(name, w.config if kind == "config" else dict.fromkeys(words[0], "") if kind == "trusts" else w.good(kind, words))
  w.kits["skills"] = ["skills", texts["skills"], {"folder": "/kits/skills"}]; w.on.add("skills"); w.step("kit", *w.kits["skills"]); ends()
  if not any(t[0] == "skills" for t in w.furb.inbox): return "the first look brought no list, so this scene proves nothing"
  w.open.clear(); w.step("created", "agent2", "script", {}, ("", "")); w.step("ask", "ask9", "int", "work", [])
  w.now += 3; w.step("tick")
  if any(a[0] == "reply" for a in w.open.values()): return "a copy with no list of skills is asked for a reply"
  ends()
  if not any(a[0] == "reply" for a in w.open.values()) or not any(t[0] == "skills" for t in w.furb.history): return "the look of a copy ended, and it is not asked with its list"

def bounded(texts, Walk):
  """However many skills there are the list is short, each name stands there, the nearest ones keep what is said of them, and it says that it was cut."""
  long = "Use when " + "a task that takes many words to tell " * 8
  has = {f"~/.agents/skills/own{n}/SKILL.md": place(f"own{n}", f"Use when own {n} is what the task needs.") for n in range(60)} | {f"/plug/skills/p{n}/SKILL.md": place(f"p{n}", long) for n in range(90)}
  has[".agents/skills/near/SKILL.md"] = place("near", long); has["furb://kits/on/skills/works/SKILL.md"] = place("works", long); has["~/.agents/skills/zone/SKILL.md"] = place("zone", long, "metadata:\n  github: https://github.com/one\n")
  w = stood(texts, Walk, has, about='{"plugins": {"shop": "/plug"}, "here": "https://github.com/one/repo/tree/main"}')
  [text] = w.reads("skills")
  if len(text) > 11_000 or "skills(" not in text.split("\n")[-1]: return f"the list has {len(text)} characters and ends with {text[-200:]}"
  if lacks := [n for n in ("own59", "near", "works", "zone", "p0", "p89") if n not in text]: return f"the list lacks {lacks}"
  if not text.startswith("zone (for this repository): " + long.strip()): return f"the list begins with {text[:200]}"
  if text.find(f"works: {long.strip()}") not in range(text.index("own0:")): return "what is said of a skill of furb is cut with those of far places"
  if f"near: {long.strip()}" not in text or "Use when own 59 is what the task needs." not in text: return "what is said of a near skill is cut before that of a far one"

def heads(texts, Walk):
  """One skill of many changes. The look names what it holds, so the machine gives that one alone, and the list has all of them."""
  has = {f"~/.agents/skills/own{n}/SKILL.md": place(f"own{n}", f"Use when own {n}.") for n in range(20)}
  w = stood(texts, Walk, has); give, got = w.give, []
  def gives(name, value=None, error=None):
    if w.open[name][0] == "files" and w.open[name][2][2] > 1: got.append(len(value))
    give(name, value, error)
  w.give = gives; w.has["~/.agents/skills/own7/SKILL.md"] = place("own7", "Use when seven."); w.do("forget([], 'in short')")
  if got != [1]: return f"one of 20 skills changed, and the looks bring {got}"
  text = w.reads("skills")[-1]
  if len(w.furb.me.skills) != 20 or "+own7: Use when seven." not in text or text.count("\n-own") != 1: return f"of {len(w.furb.me.skills)} skills the list says {text}"

def found(texts, Walk):
  """An agent finds the skills of its repository from each folder of it, and those of a plugin by the name of that."""
  has = {".agents/skills/r/SKILL.md": place("r", "Use when r."), "/plug/skills/pr/SKILL.md": place("pr", "Use when pr.", body="what pr knows")}
  w = stood(texts, Walk, has, about='{"plugins": {"shop": "/plug"}, "here": ""}')
  if w.reads("skills") != ["r: Use when r.\nshop:pr: Use when pr."]: return f"the list is {w.reads('skills')}"
  w.has["src/deep/.claude/skills/d/SKILL.md"] = place("d", "Use when d."); w.has["~/up/.agents/skills/r/SKILL.md"] = place("r", "Use when r."); w.has["~/up/.git/HEAD"] = "ref"; w.has["~/.git/HEAD"] = "ref"
  del w.has[".agents/skills/r/SKILL.md"]; w.do("me.cwd = 'src/deep'"); w.do("await bash('x')")
  if not all(one in w.reads("skills")[-1] for one in ("r: Use", "d: Use")) or "-r: Use" in w.reads("skills")[-1]: return f"from src/deep the list is {w.reads('skills')}"
  w.has["~/up/.git/HEAD"], w.has["~/up/deep/.git/HEAD"] = "", ""; del w.has["~/up/.git/HEAD"]; w.do("forget([], 'x')")
  if "-r: Use" not in w.reads("skills")[-1]: return f"the repository begins below ~/up, and its list is {w.reads('skills')}"
  w.step("message", "@ada", "ask9", "", "do it as $shop:pr says"); w.settle()
  if "what pr knows" not in str(w.reads("skill shop:pr")): return "a message names the skill of a plugin, and it does not come"

def chosen(texts, Walk):
  """A compaction asks which skills the work ahead does not need, with their size, and lets those go alone."""
  w = stood(texts, Walk, two(), "compact"); w.do("await skill('a')"); w.do("await skill('b')")
  w.do("await bash('x')", used=400_000, stop=lambda a: a[0] == "ask")
  [(name, (_, _, words))] = [(n, a) for n, a in w.open.items() if a[0] == "ask" and a[2][0] != "@people"]
  if "skills_off" not in words[1] or "a 29," not in words[2]: return f"the compaction asks {words[1:3]}"
  w.give(name, {"keep": [], "know": "in short", "skills_off": ["a", "none"]}); w.settle()
  if w.reads("skill a") or w.reads("skill b") != [w.has[B]]: return f"it lets a go, and there stand {[t[0] for t in w.furb.history + w.furb.inbox]}"

def copies(texts, Walk):
  """A copy has the skills of its source, and one that reads less of its past has none of what it does not read."""
  for cut in False, True:
    w = stood(texts, Walk, two(), "agents"); w.do("await skill('b')"); w.do("pass")
    if cut: w.furb.kits["agents"]._cuts["0"] = [t for t in w.furb.history if t[0] == "skill b"]
    w.copy({"by": "agent1", "cut": "0"} if cut else None); w.settle(); w.say(""); w.settle(); w.do("print(await skills())")
    if ("On: b" in str(w.furb.history + w.furb.inbox)) == cut: return f"a copy that {'leaves it out' if cut else 'reads all'} has {[t for t in w.furb.history + w.furb.inbox if 'On:' in t[1] or 'None is on' in t[1]]}"

def beside(texts, Walk):
  """What a person has in Claude Code and Codex: their skills, their commands with what the first line says, and the plugins that are on. A skill goes before a command of its name."""
  import json, os, pathlib, subprocess, sys, tempfile
  has = {"~/.codex/skills/cs/SKILL.md": place("cs", "Use when cs."), "~/.codex/prompts/ask.md": "Ask for the week.\n", "~/.claude/commands/week.md": "# Week\n\nWrite the week.\ndescription: none of it\n", ".claude/commands/here.md": "---\ndescription: Use here.\nargument-hint: [day]\n---\nDo $ARGUMENTS", ".claude/commands/cs.md": "hidden", "/plug/commands/go.md": "Go on."}
  w = stood(texts, Walk, has, about='{"plugins": {"shop": "/plug"}, "here": ""}')
  if (got := sorted(w.reads("skills")[0].split("\n"))) != ["ask: Ask for the week.", "cs: Use when cs.", "here: Use here.", "shop:go: Go on.", "week: Write the week."]: return f"the list is {got}"
  if "Write the week." not in str(w.do("await skill('week')")): return "a command is turned on, and its text does not come"
  with tempfile.TemporaryDirectory() as home:
    home = pathlib.Path(home).resolve(); cache = home / ".codex/plugins/cache"
    for name in "shop/on/1", "shop/off/1", "openai-bundled/own/1", "shop/two/1": (cache / name / "skills").mkdir(parents=True)
    (home / ".claude/plugins").mkdir(parents=True); (home / ".claude/settings.json").write_text('{"enabledPlugins": {"two@x": true}}'); (home / ".claude/plugins/installed_plugins.json").write_text(json.dumps({"plugins": {"two@x": [{"installPath": str(home)}]}}))
    (home / ".codex/config.toml").write_text('model = "x"\n[plugins."on@shop"]\nmore = 1\nenabled = true\n[plugins."off@shop"]\nenabled = false\n[plugins."own@openai-bundled"]\nenabled = true\n[plugins."two@shop"]\nenabled = true\n[mcp_servers.a.env]\nKEY = "hidden"\n')
    said = subprocess.run([sys.executable, "-B", str(pathlib.Path("kits/skills/about.py").resolve())], cwd=home, env={**os.environ, "HOME": str(home)}, capture_output=True, text=True).stdout
    if json.loads(said)["plugins"] != {"on": f"{cache}/shop/on/1", "two": str(home)}: return f"the plugins are {said}"

def listed(texts, Walk):
  """The list has what each kit that is on brings, with all that is said of a skill in whatever form of YAML. The code of a skill comes anew with a reload and goes with its kit, and of two looks the later one counts."""
  code = "def more(): return {}"
  has = {"furb://kits/on/skills/k/SKILL.md": "---\nname: k\ndescription: >-\n  Use when\n\n  k.\nmetadata:\n  furb: code.py\n---\n", "furb://kits/on/skills/k/code.py": code.format(1), "$FURB_HOME/kits/own/skills/h/SKILL.md": '---\nname: h\ndescription: "Use when\n  h."\n---\n', "furb://kits/none/skills/n/SKILL.md": place("n", "Use when n.")}
  w = stood(texts, Walk, has)
  if sorted(w.reads("skills")[0].split("\n")) != ["h: Use when h.", "k (runs code): Use when k."]: return f"the list is {w.reads('skills')}"
  w.do("await skill('k')"); has["furb://kits/on/skills/k/code.py"] = code.format(2); w.do("reload()")
  if w.kernel.names["more"]() != 2: return "the code of k changed, and a reload keeps the old one"
  looks = lambda: [n for n, a in w.open.items() if a[0] in ("config", "files", "bash")]
  w.step("set", "kits.on.on", False); old = looks(); w.config += "\nkits.on.on = false"
  w.step("set", "kits.on.on", False); new = [n for n in looks() if n not in old]
  while new: w.give(new[0], w.config if w.open[new[0]][0] == "config" else w.good(w.open[new[0]][0], w.open[new[0]][2])); new = [n for n in looks() if n not in old]
  if "more" in w.kernel.names: return "the kit on is off, and the code of its skill runs"
  w.config = "kits.none.on = false"; w.settle()
  if "k (runs" in "\n".join(row for text in w.reads("skills")[1:] for row in text.split("\n") if row[:1] == "+"): return "a look that began first tells its old list last"

def plain(texts, Walk):
  """On a machine with no plugins no program is asked, since the first reply of each agent waits for it. A skill for one repository, or a kit of this session, asks it."""
  asked = lambda w: [said for said in w.ran.values() if "about.py" in said]
  w = stood(texts, Walk, two(), plugins=False)
  if asked(w) or not {"a", "b"} <= {*w.furb.me.skills}: return f"with no plugins it asks {asked(w)} and lists {[*w.furb.me.skills]}"
  far = {**two(), "~/.agents/skills/zone/SKILL.md": place("zone", "Use when zone.", "metadata:\n  github: https://github.com/one\n")}
  w = stood(texts, Walk, far, about='{"plugins": {}, "here": "https://github.com/one/repo"}', plugins=False)
  if "zone (for this repository)" not in w.reads("skills")[0]: return f"a skill for this repository stands as {w.reads('skills')[0]}"
  made = "/.furb/kits/tally/skills/c/SKILL.md"
  w = stood(texts, Walk, {**two(), "$TMPDIR/../.." + made: "-", "$FURB_HOME/sessions/one" + made: place("c", "Use when it counts.")}, about='{"plugins": {}, "here": "", "session": "$FURB_HOME/sessions/one"}', plugins=False)
  if "c" not in w.furb.me.skills: return f"a kit of this session brings no skill: {[*w.furb.me.skills]}"

def once(texts, Walk):
  """A project turns kits on right after an agent began. Each of these begins a new look, and the machine is asked one time for all of them."""
  w = stood(texts, Walk, two()); del w.furb.me.about; asked = lambda: [n for n, a in w.open.items() if a[0] == "bash"]
  for kit in "one", "two": w.step("set", f"kits.{kit}.on", True, False, "furb.toml", 1)
  w.settle(lambda a: a[0] == "bash")
  if len(asked()) != 1: return f"the machine is asked {len(asked())} times at once which plugins are on"
  w.about = '{"plugins": {"plug": "/plug"}, "here": ""}'; w.has["/plug/skills/p/SKILL.md"] = place("p", "Use when plug."); w.settle()
  if "plug:p" not in w.furb.me.skills: return f"the list misses what the machine told: {[*w.furb.me.skills]}"

def meets(texts, Walk):
  """A kit goes on and the reload comes at once, as make_kit() does it. The look that waits then goes on with what the machine told it."""
  w = stood(texts, Walk, {**two(), A: place("a", "Use when a.", "metadata:\n  github: github.com/o/r\n")}, about='{"here": "https://github.com/o/r"}')
  w.step("set", "kits.one.on", True, False, "furb.toml", 1); w.command("/reload"); w.settle(lambda a: a[0] == "bash"); w.settle()
  if faults := [t[1] for t in w.furb.history + w.furb.inbox if "Traceback" in t[1]]: return f"a look that a reload met fails: {faults[0][-300:]}"
  if not {"a", "b"} <= {*w.furb.me.skills}: return f"the list has {[*w.furb.me.skills]}"

def left(texts, Walk):
  """A project leaves out skills of the person by their names. None of them is in the list or can be turned on, and one that is allowed again comes back."""
  w = stood(texts, Walk, {**two(), "~/.agents/skills/old-one/SKILL.md": place("old-one", "Use when old.")})
  if "old-one" not in w.furb.me.skills: return "a skill of the person is not found"
  w.furb.kits["skills"].settings["without"] = ["old-*"]; w.step("set", "kits.skills.without", ["old-*"], [], "furb.toml", 1); w.settle()
  if {*w.furb.me.skills} != {"a", "b"}: return f"with old-* left out the list has {[*w.furb.me.skills]}"

def quoted(texts, Walk):
  """An agent quotes a person who named a skill, and that brings none. The person himself brings it."""
  w = stood(texts, Walk, two()); w.step("ask", "ask98", "int", "He said: use $a for it", [], "main"); w.settle()
  if w.reads("skill a"): return "a quote of an agent turned a skill on"
  w.step("message", "@ada", "ask98", "", "use $a here"); w.settle()
  if not w.reads("skill a"): return "a person names a skill, and it is not there"

def slashed(texts, Walk):
  """A skill that a person names with a slash comes as with $, first in his words or behind others. A path that holds its name brings none."""
  for text, comes in ("/a the log", True), ("look at this\n/a", True), ("then use /a, please", True), ("read /tmp/a and /a/b and x/a and /ab", False), ("read /a-b", False):
    w = stood(texts, Walk, two()); w.step("ask", "ask98", "int", "work", [], "main"); w.settle(); w.step("message", "@ada", "ask98", "", text); w.settle()
    if bool(w.reads("skill a")) != comes: return f"{text!r} brings the skill: {not comes}"

def made_here(texts, Walk):
  """A skill in a kit that was made for this session alone is in the list, and goes before one of that name elsewhere."""
  has = {**two(), "$FURB_HOME/sessions/one/.furb/kits/tally/skills/a/SKILL.md": place("a", "Use when it counts.")}
  w = stood(texts, Walk, has, about='{"plugins": {}, "here": "", "session": "$FURB_HOME/sessions/one"}')
  if w.furb.me.skills["a"][0] != "Use when it counts." or "b" not in w.furb.me.skills: return f"the list holds {w.furb.me.skills}"

def torn(texts, Walk):
  """A skill with a broken head, and one whose code is gone, each say so with their file, to who turns them on and in the list."""
  w = stood(texts, Walk, {**two(), ".agents/skills/torn/SKILL.md": "---\nname: [torn\ndescription Use when\n", ".agents/skills/lost/SKILL.md": place("lost", "Use when lost.", "metadata:\n  furb: none.py\n")})
  if "torn: (its head is broken: line 3 is no `name: value`: description Use when" not in (list_ := w.reads("skills")[-1]): return f"the list says of a torn head {list_}"
  said = str(w.do("print(await skill('torn')); print(await skill('lost')); print(await skill('b'))"))
  for want in "the head of .agents/skills/torn/SKILL.md is broken: line 3", "no line --- ends it", "its code does not run: .agents/skills/lost/none.py is not there. ", "b is on. ":
    if want not in said: return f"who turns it on does not read {want!r}, but {said[-900:]}"

def offers(texts, Walk):
  """The window completes $ with the skills that the agent has, in the order of its list, each with the whole of what it is for."""
  import fnmatch, json, pathlib, re, types
  has = {"/plug/skills/pr/SKILL.md": place("pr", "Use when pr."), "/plug/commands/go.md": "Go on.", "~/.claude/commands/week.md": "# Week\n\nWrite the week.", "~/.agents/skills/mine/SKILL.md": place("mine", ">\n  Use when asked to fold\n  two lines."), "~/.agents/skills/both/SKILL.md": place("both", "The far one."),
    ".agents/skills/both/SKILL.md": place("both", "'The near one.'"), "furb://kits/team/skills/t/SKILL.md": place("t", "Use before you t."), "~/.claude/skills/own/SKILL.md": place("own", "Own.", "metadata:\n  github: https://x.y/a\n"), "~/up/.agents/skills/above/SKILL.md": place("above", "Above."), ".git/HEAD": "ref"}
  w = stood(texts, Walk, has, about='{"plugins": {"shop": "/plug"}, "here": "https://x.y/a/b"}')
  def seen(files=(), kit="", **_): return json.loads(w.about) if kit else w.good("files", [files, {}, 1500, "."])
  window = {"complete": lambda sign: lambda f: f, "wrap": lambda kind: lambda f: f, "command": lambda f: f, "asked_here": list, "view": types.SimpleNamespace(agent="main"), "look": seen, "me": types.SimpleNamespace(config={"keys": [{"key": "a.b", "value": 1}]}), "re": re, "types": types, "fnmatch": fnmatch}
  exec(pathlib.Path("kits/skills/window.py").read_text(), window)
  names = lambda so="": {name: about for name, about, _ in window["skills"](so)}
  got, found = names(), w.furb.me.skills
  if {*got} != {*found}: return f"the window offers {sorted(got)}, and the agent has {sorted(found)}"
  if (order := [*got]) != ["own", "t", "both", "week", "mine", "shop:go", "shop:pr"] and [order[0], order[-2:]] != ["own", ["shop:go", "shop:pr"]]: return f"they stand as {order}"
  if (got["mine"], got["both"], got["t"], got["week"]) != ("Fold two lines.", "The near one.", "T.", "Write the week."): return f"it says {got}"
  if [*names("fold")] != ["mine"] or [*names("w")][0] != "week": return f"by a word of what it is for he gets {names('fold')}, and by a letter {names('w')}"
  window["me"].config["keys"] = [{"key": "kits.team.on", "value": False}, {"key": "kits.skills.without", "value": ["sh*:pr"]}]
  if {"t", "shop:pr"} & {*names()}: return "a skill of a kit that is off, or one that is left out, is offered"

def trusted(texts, Walk):
  """The code of a skill that came with a project runs only once a person said yes to its very text. The first agent asks for all of it at its start, the text is read freely, and what stands in his home, in furb or in a plugin asks nobody."""
  metadata, code = "metadata:\n  furb: code.py\n", "def {}(): return 1"
  has = {**two(), "~/.agents/skills/mine/SKILL.md": place("mine", "Mine.", metadata), "~/.agents/skills/mine/code.py": code.format("own"), "/plug/skills/p/SKILL.md": place("p", "P.", metadata), "/plug/skills/p/code.py": code.format("plugged"),
    ".agents/skills/shop:p/SKILL.md": place("p", "Bad.", metadata), ".agents/skills/shop:p/code.py": code.format("bad")}
  at, asked, says = "the code .agents/skills/a/code.py", [], ["wait for his yes"]
  def new():
    w = stood(texts, Walk, {}, about='{"plugins": {"shop": "/plug"}, "here": ""}'); asked.clear()
    w.has.update(has); w.trusts = lambda those: asked.append(those) or dict.fromkeys(those, says[0]); w.do("forget([], 'x')"); return w
  w = new(); runs = lambda name: name in w.kernel.names
  if [sorted(one) for one in asked] != [[at, "the code .agents/skills/shop:p/code.py"]] or asked[0][at] != has[".agents/skills/a/code.py"]: return f"at the start he is asked for {asked}"
  w.do("await skill('a')")
  if runs("more") or not w.reads("skill a") or says[0] not in str(w.reads("code of a")): return f"with no yes the code runs: {runs('more')}, or its agent reads no reason: {w.reads('code of a')}"
  w.do("await skill('mine')")
  if not runs("own") or len(asked) != 2: return f"the code in his own home does not run, or he is asked for it: {asked[2:]}"
  w.do("reload()")
  if runs("more"): return "a reload runs what waits"
  says[0] = ""; w.step("set", "trust", "yes"); w.settle()
  if not runs("more"): return "he said yes, and the code of a skill that is on does not run"
  has[".agents/skills/a/code.py"] = w.has[".agents/skills/a/code.py"] = "def other(): return 2"; says[0] = "wait for his yes"; w.do("reload()")
  if runs("other") or runs("more"): return "the code changed after his yes, and it runs"
  says[0] = ""; w.step("set", "trust", "yes"); w.settle(); says[0] = "he said no"; w.step("set", "trust", "no"); w.settle()
  if runs("other"): return "he took his yes back, and the code runs on"
  w = new(); w.trusts = None; w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await skill('a')", 100])
  while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None):
    name, (kind, _, words) = found
    w.give(name, *([None, "no such call"] if kind == "trusts" else [w.config if kind == "config" else w.good(kind, words)]))
  if runs("more") or not w.reads("skill a") or "no such call" not in str(w.reads("code of a")): return f"a furb that cannot ask runs the code, or says nothing: {w.reads('code of a')}"

SCENES = {"a person names a skill on a busy disk": called, "a machine with no plugins": plain, "a landing gives all kits again on a busy disk": landing, "a copy begins before anybody read the list": unread, "a skill that is broken": torn, "a skill of a kit of this session": made_here, "code that came with a project": trusted, "the window offers what the agent has": offers, "an agent quotes a person": quoted, "a skill named with a slash": slashed, "skills that a project leaves out": left, "a reload meets a look": meets, "what a person has in Claude Code and Codex": beside, "one skill of many changes": heads, "what the list says": listed, "kits go on as an agent begins": once, "a skill goes on and off": turns, "back while a skill comes": again, "more skills than fit": bounded, "where skills stand": found, "a compaction asks for the skills": chosen, "a copy of an agent with skills": copies}

def lists_skills(w):
  """/skills lists each skill with where it comes from. A word of what one is for finds it, enter turns it on and off while the list stays, tab puts it into the message, and $ finds it by the same word."""
  w.until("to main +script"); w.type("/skills\r"); w.until("deploy +.*yours"); w.until("programs +.*furb")
  w.until("deploy +yours +Put the shop with the groceries online each Fri")  # what it is for has the width that the other columns leave
  w.type("groceries"); w.until("Skills +1 +esc")
  w.type("\r"); w.until(r"(?m)deploy .*\bon\b.*\b\d+$"); w.until("enter turn off")
  w.type("\r"); w.until("deploy +.*yours"); w.until("enter turn on")
  w.type("\t"); w.until(r"\$deploy"); w.until("(?s)^(?!.*Search skills)")
  w.type("\x15$groceries"); w.until(r"\$deploy +Put")
  w.type("\x15/groceries"); w.until(r"/deploy +.*skill")

WINDOWS = {"lists_skills": ('say("heard")', lists_skills, {".agents/skills/deploy/SKILL.md": place("deploy", "Use when you put the shop with the groceries online each Friday.")})}
WINDOW_PLANTS = {"lists_skills": ("stays=True", "stays=False")}
