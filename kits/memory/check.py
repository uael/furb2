"""What a model reads holds the memory of each folder at its newest text, whole once and then by what changed: its AGENTS.md and its CLAUDE.md with
their .local.md, by their exact names, and no text that it holds already under another name. It has them before its first write there."""
PROGRAMS = ["read('src/a.rs')", "await write((await read('src/deep/b.rs')).append('x'))", "write('c.rs', 'c')", "forget(['./AGENTS.md'], 'in short')"]
PLANTS = [
  ("a compaction loses a folder where the agent works", '_folders(me.cwd), "own"))\n  below', '_folders(me.cwd), ""))\n  below'),
  ("the folders above are not looked for", "await _tell([*_tops], up=12)", "await _tell([*_tops])"),
  ("a folder above is looked at once alone", '  _tops.update(dict.fromkeys(above, "up"))\n', ""),
  ("CLAUDE.md is not read", '"CLAUDE", ', ""),
  ("a name in another case counts", 'path + "*"', "path"),
  ("the rules of a person for each folder are lost", ', "~/.claude": "up"', ""),
  ("a compaction tells a text again that stands under another name", "    else: stays.pop(path, None)  # a copy", "    else: pass  # a copy"),
  ("one text is told under two names", "text and not twin and", "text and"),
  ("an older look answers after a newer one, and its texts win", "if mine > _last.get(path, 0)", "if True"),
  ("a rule whose file is gone still binds", "_seen[path], _last[path] = known.get(path, \"\"), mine", "_seen[path], _last[path] = known.get(path, _seen.get(path, \"\")), mine"),
  ("each new folder asks for all folders again", "return _tell(fresh)", "return look()"),
  ("a command brings nothing", '_mentions(words[0], words[3]) if kind == "bash"', '[] if kind == "bash"'),
  ("a command that names a package brings nothing", "in tops if _top(top) and", "in tops if False and"),
  ("a command after cd brings nothing", '    if to == "cd": cwd = path\n', ""),
  ("a write goes out before its agent read how to work there", 'if kind == "write" and unread and', 'if kind == "write" and False and'),
  ("a write is refused though the files say nothing new", "if names := [path for path in unread if _unread(path)]:", "if names := unread:"),
  ("an agent that keeps a ledger is refused after each line of it", " and not stands(history)\n", "\n"),
  ("a person has to read before he writes", " and not a.by.who:", ":"),
  ("a write that waited for a look gives nothing", "else finish(a, b.result())))", "else None))"),
  ("each folder that was ever looked at stays", '    if why in ("up", "own"): continue\n', "    continue\n"),
  ("a folder where the agent wrote goes at once", '_tops[top] = "wrote"', "pass"),
  ("the files of the folder that an agent owns count from another one", 'most, ".", before_reply', "most, me.cwd, before_reply"),
  ("a file that changes while the agent works is told at its next message", ' or kind == "reply" and', " or False and"),
  ("an agent that takes another folder does not hear of it", 'me.cwd != getattr(me, "stood", me.cwd) or ', ""),
  ("a program that is run brings the files of its folder", '_RUNS.sub(r"\\1", ', '(lambda text: text)('),
  ("a program that is run by its path brings the files of its folder", 'if not to and (begins or "/" not in word and word not in tops)', 'if "/" not in word and not to and (begins or word not in tops)'),
  ("the past of an agent is a folder", ' or kind == "read" and re.match(r"\\w+:", words[0])', ""),
  ("a copy for a try tells again what its agent holds", " and not _copied(path, text)", ""),
  ("another project in the folder for tries is a copy", ' and text.partition("\\n")[0] == held.partition("\\n")[0]', ""),
  ("a worktree is a copy for a try", "return bool(own) and any(own[1]", 'own = own or ["", path]; return any(own[1]'),
  ("a file for somebody else is read", 'for name in _FILES if not _left_out(path := f"{top}/{name}.md")]', 'for name in _FILES if (path := f"{top}/{name}.md")]'),
  ("a file for somebody else that was read binds on", " + [path for path in _seen if _left_out(path) and _holds(path)]", ""),
  ("what a file imports is not read", "for _ in range(4):", "for _ in range(0):"),
  ("a name in code is an import", """re.sub(r"(?s)```.*?```|`[^`\\n]*`", "", text)""", "text"),
]

def stands(at):
  """The files at a rule. Each rule changes texts, takes one name away and brings another."""
  text = lambda of, rule=at: f"rule {rule} of {of}\nand one that stays"
  return {
    "~/.agents/agents.md": "rule in another case", "~/.agents/CLAUDE.md": text("a twin", (at + 1) // 2), "~/.claude/CLAUDE.md": text("a twin", at // 2),
    "~/.claude/CLAUDE.local.md": text("one that waits"), "./AGENTS.md": text("."), "~/up/AGENTS.md": text("above"), "./CLAUDE.md": "rule beside AGENTS.md", "./AGENTS.md.old": "rule of a copy", "./CLAUDE.local.md": text("this machine"),
    "src/AGENTS.md": text("src"), "src/deep/AGENTS.md": text("src", 0),
  } | ({"~/.agents/AGENTS.local.md": text("this machine")} if at else {"~/.claude/AGENTS.local.md": text("one that goes")})

def files(walk):
  """A disk that ignores the case of a name: a path with no star opens a file in any case."""
  looks = [(int(id.lstrip("files")), names) for id, (kind, _, words) in walk.open.items() if kind == "files" and (names := [name for name in words[0] if ("GENTS" in name or "LAUDE" in name) and name[0] != "*"])]
  names = sum((names for _, names in looks), [])
  walk.mixed = getattr(walk, "mixed", False) or len(looks) > 1 and walk.rule > 0
  whole = [n for n, those in looks if any(name[:19] == "~/.agents/CLAUDE.md*"[:19] and name[-1] == "*" for name in those)]
  walk.newest = max([getattr(walk, "newest", 0), *whole])
  if names: walk.looked = {walk.rule} | (set() if len(looks) == 1 and whole == [walk.newest] else getattr(walk, "looked", set()))  # a look at all folders counts anew, but not while an older one still runs, nor when a newer one has answered
  found = {path: text for path, text in stands(walk.rule).items() if path not in getattr(walk, "away", ())}
  return found | {name: found[path] for name in names if "*" not in name for path in found if path.lower() == name.lower()}

def judge(walk, at):
  """What the model knows is worked out from its turns alone. Two looks at once, while files change, may tell a twin twice, which costs a little and misleads nobody."""
  texts, knows, law, tops = stands(at), {}, walk.law, [*map(str, walk.furb.me.rules[2])]
  for name, text in walk.furb.history + walk.furb.inbox:
    path = name.removeprefix("from ")
    if path not in texts and path not in stands(0) and path not in stands(1) and "AGENTS.md" not in path: continue
    if text.startswith("rule"): law(path not in knows, "rules", path, "stands whole twice"); knows[path] = text
    elif text.startswith("It is gone"): knows.pop(path, None)  # a compaction can leave this news and take the text
    elif path in knows:
      lines = text.split("\n")
      new = "\n".join([x[1:] for x in lines if x[:1] == "+" and x[:3] != "+++"] + [x for x in knows[path].split("\n") if f"-{x}" not in lines])
      law(new != knows[path], "twice", path, "is told with no change"); knows[path] = new
  must = ["~/up/AGENTS.md", "./CLAUDE.md", "~/.agents/CLAUDE.md", "~/.claude/CLAUDE.md", "./AGENTS.md", "./CLAUDE.local.md", "~/.claude/CLAUDE.local.md"] + ["~/.claude/AGENTS.local.md"] * (not at)
  must += ["~/.agents/AGENTS.local.md"] * (at > 0) + [f"{top}/AGENTS.md" for top in ("src", "src/deep") if top in tops]
  law(getattr(walk, "mixed", False) or {"./CLAUDE.local.md", "~/.agents/AGENTS.local.md"} - {*knows}, "once", "one text is told under both names", [*knows])
  law(all(name != "look" for name, _ in walk.furb.history), "fault", [t for t in walk.furb.history if t[0] == "look"])
  for path in knows: law(path in texts, "gone", path, "is gone, and what it said is still known")
  for path in must: law(texts[path] in knows.values(), "newest", path, "is not known at", at, knows)
  for path in ["./AGENTS.md.old", "~/.agents/agents.md", "~/.agents/AGENTS.md"] + ["~/.claude/CLAUDE.md", "src/deep/AGENTS.md"] * (walk.rule == 0): law(path not in knows, "never", path, "is told")

def asked(walk):
  """The files may change between the two looks of the kit. Then its next look counts."""
  if len(getattr(walk, "looked", ())) == 1 and not hasattr(walk, "away"): judge(walk, *walk.looked)

def finish(walk):
  """The rules come again after a compaction, with no message of a person to call for them."""
  judge(walk, walk.rule)
  walk.command("/forget keep=[] in short"); walk.rest(); judge(walk, walk.rule)


def waits(texts, Walk):
  """An agent whose room rests, with the news of a file that changed since."""
  w = Walk(texts, ["memory"]); w.say(""); w.rest()
  w.rule += 1; w.step("kit", *w.kits["memory"]); w.rest()
  return w

def copied(texts, Walk): w = waits(texts, Walk); w.copy(); w.finish()
def forgot(texts, Walk): w = waits(texts, Walk); w.command("/forget keep=[] in short"); w.finish()

def twins(texts, Walk):
  """A copy is made before its source read a file, and finds the text of it under another name. A compaction of the copy tells it once."""
  w = Walk(texts, ["memory"])
  while found := next((n for n, a in w.open.items() if a[0] == "files"), None): w.give(found, w.good("files", w.open[found][2]))
  w.rule = 1; w.copy(); w.finish()

def late(texts, Walk):
  """Two looks run at once, the files change, and the answer of the older look comes last."""
  w = Walk(texts, ["memory"]); w.say("")
  asked = lambda: [n for n, (kind, *_) in w.open.items() if kind == "files"]
  for n in asked(): w.give(n, w.good("files", w.open[n][2]))
  old, new = asked()
  before = w.good("files", w.open[old][2]); w.rule = 1
  w.give(new, w.good("files", w.open[new][2])); w.give(old, before)
  told = [text for name, text in w.furb.history + w.furb.inbox if name.removeprefix("from ") == "./AGENTS.md"]
  if not told or "rule 0" in told[-1]: return f"the model reads of ./AGENTS.md at last {told[-1:]}"

def grows(texts, Walk):
  """Two looks run at once. Before the newer one a second name of a text comes, and before the answer of the older one the text changes: it is told once."""
  w = Walk(texts, ["memory"]); w.say("")
  asked = lambda: [n for n, (kind, *_) in w.open.items() if kind == "files"]
  for rule, n in enumerate(asked()): w.rule = rule; w.give(n, w.good("files", w.open[n][2]))
  old, new = asked()
  w.give(new, w.good("files", w.open[new][2])); w.rule = 2; w.give(old, w.good("files", w.open[old][2]))
  told = [name for name, text in w.furb.history + w.furb.inbox if name[:5] != "from " and "this machine" in text]
  if told != ["~/.agents/AGENTS.local.md"]: return f"one text is told whole as {told}"

def forgets(texts, Walk):
  """An agent that forgets its past and goes on in the same step reads the rules again, though nobody spoke since."""
  w = Walk(texts, ["memory"])
  def settle():
    while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None): w.give(found[0], w.good(found[1][0], found[1][2]))
  w.say(""); settle()
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["forget([], 'in short')\nprint('and on')", 100]); settle()
  judge(w, w.rule)

def said(w, path): return [text for name, text in w.furb.history + w.furb.inbox if name.removeprefix("from ") == path]

def goes(texts, Walk):
  """A rule file is deleted and comes back. What said the same in another folder is told in its place."""
  w = Walk(texts, ["memory"]); w.away = (); w.say(""); w.command("/read src/deep/b.rs"); w.rest()
  first = stands(0)
  w.away = "./AGENTS.md", "src/AGENTS.md"; w.say(""); w.rest()
  for path in w.away:
    if "It is gone" not in said(w, path)[-1]: return f"{path} is deleted, and the model reads of it at last {said(w, path)[-1]}"
  if said(w, "src/deep/AGENTS.md") != [first["src/deep/AGENTS.md"]]: return f"the twin of a file that is gone binds now, and the model reads of it {said(w, 'src/deep/AGENTS.md')}"
  w.away = (); w.say(""); w.rest()
  if said(w, "./AGENTS.md")[-1] != first["./AGENTS.md"]: return f"AGENTS.md is back, and the model reads {said(w, './AGENTS.md')}"

def upward(texts, Walk):
  """A folder above the working folder holds rules, under its real name, and they change before a person speaks again."""
  w = Walk(texts, ["memory"]); w.say(""); w.rest()
  for rule in 0, 1:
    w.rule = rule; w.say(""); w.rest()
    if f"rule {rule} of above" not in "".join(said(w, "~/up/AGENTS.md")[-1:]): return f"at rule {rule} the model reads of the folder above {said(w, '~/up/AGENTS.md')}"

def many(texts, Walk):
  """A program reads a file in each of 40 folders. The files that are asked for grow with the folders, and not with their square."""
  w = Walk(texts, ["memory"]); w.say(""); w.rest(); w.say(""); names = 0
  while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None): w.give(found[0], w.good(found[1][0], found[1][2]))
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["for n in range(40): await read(f'd{n}/a')", 100])
  while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None):
    names += len(found[1][2][0]) if found[1][0] == "files" else 0
    w.give(found[0], w.good(found[1][0], found[1][2]))
  if not 40 <= names <= 400: return f"for 40 folders {names} files are asked for"

def tree(texts, Walk, files):
  """An agent in a folder with these files. do() lets its model answer with a program and all calls end, and gives what it reads then."""
  w = Walk(texts, ["memory"]); w.disk.update(files); w.away = [*stands(0), *stands(1)]
  def settle():
    while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None): w.give(found[0], w.good(found[1][0], found[1][2]))
  def do(code):
    was = len(w.furb.history); w.did = []
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100]); settle()
    return {name.removeprefix("from "): text for name, text in (w.furb.history + w.furb.inbox)[was:]}
  give = w.give
  def gives(name, value=None, error=None):
    if name in w.open: w.did.append((w.open[name][0], w.open[name][2][0]))
    give(name, value, error)
  w.did, w.do, w.give, w.settle = [], do, gives, settle
  w.step("ask", "ask9", "int", "work", []); settle()
  return w

HOMES = {"crates/furb-x/AGENTS.md": "how x works", "crates/furb-x/AGENTS.local.md": "the ledger of x", "kits/y/CLAUDE.md": "how y works", "lone/AGENTS.local.md": "the ledger alone"}

def commands(texts, Walk):
  """A command that works in a folder brings its files, by a path, as a package and after a cd. One that names no such folder brings nothing."""
  if any("agent:" in name for name in tree(texts, Walk, {"agent:kits/AGENTS.md": "no folder"}).do("await read('agent:kits/7')")): return "the past of an agent is taken for a folder"
  for command, want in {"cargo test -p furb-x": 2, "cd crates/furb-x && cargo test": 2, "sed -i s/a/b/ crates/furb-x/src/lib.rs": 2, "cd kits; cat y/agent.py": 1, "cat 'lone/a'": 1, "ls lone": 1, "python3 -B crates/furb-x/a.py --seed 1": 0, "make; crates/furb-x/run.sh": 0, "nice uv run -q python -B kits/y/try.py crates/furb-x/src": 2, "sh -c 'cat kits/y/a'": 1, "python3 -B crates/furb-x/a.py; cat crates/furb-x/a.py": 2, "lone status; lone x": 0, "git status; echo furb-x y; cat a/kits.txt": 0, "curl https://a.b/kits/y": 0}.items():
    w = tree(texts, Walk, HOMES); got = {k: v for k, v in w.do(f"await bash({command!r})").items() if k in HOMES}
    if len(got) != want or any(HOMES[k] != v for k, v in got.items()): return f"after {command} the model reads {got}"

def first(texts, Walk):
  """The first write in a folder whose files were not read is refused, also when the same program read there, and the next one holds. One where nothing binds, and one of a person, goes out at once."""
  for code in "await write('kits/y/new', 'x')", "t = await read('kits/y/a'); await write(t.append('x'))":
    w = tree(texts, Walk, HOMES); got = w.do(code)
    if [one for one in w.did if one[0] == "write"] or "kits/y/CLAUDE.md says how to work there" not in str(got): return f"after {code} there ran {w.did}, and the model reads {got}"
    if got.get("kits/y/CLAUDE.md") != "how y works": return f"it was refused and the model reads {got}"
    got = w.do("print(type(await write('kits/y/new', 'x')).__name__)")
    if ("write", "kits/y/new") not in w.did or "Text" not in str(got): return f"it read them, writes, there ran {w.did} and it reads {got}"
  w.do("await write('kits/y/AGENTS.local.md', 'one is done')"); w.say("ask9"); w.settle()
  for line in "two", "three": w.disk["kits/y/CLAUDE.md"] = f"how y works, {line}"; w.now += 61; w.do("await bash('x')"); got = w.do(f"await write('kits/y/{line}', 'x')")
  if ("write", "kits/y/three") not in w.did: return f"it read the files, one changed, and its write is refused: {got}"
  w = tree(texts, Walk, HOMES); got = w.do("print(type(await write('free/new', 'x')).__name__)")
  if ("write", "free/new") not in w.did or "Text" not in str(got): return f"where nothing binds there ran {w.did} and it reads {got}"
  w = tree(texts, Walk, HOMES); w.did.clear(); w.command("/write kits/y/new x"); w.settle()
  if ("write", "kits/y/new") not in w.did: return f"a person writes and there ran {w.did}"
  w = tree(texts, Walk, HOMES); w.do("await read('kits/y/a')"); w.disk["kits/y/CLAUDE.md"] = ""; w.do("forget([], 'in short')"); got = w.do("print(type(await write('kits/y/new', 'x')).__name__)")
  if ("write", "kits/y/new") not in w.did or "Text" not in str(got): return f"a file that says nothing holds a write: there ran {w.did} and it reads {got}"

def lasts(texts, Walk):
  """After a compaction an agent holds the files of the folders where it wrote, and those of a folder where it only looked come again with its next step there. After one more with no write there, those of the first are gone too."""
  w = tree(texts, Walk, HOMES); w.do("await read('crates/furb-x/a')"); w.do("await write('crates/furb-x/b', 'x'); await read('lone/a')")
  holds = lambda: sorted(name for name, _ in w.furb.history + w.furb.inbox if name in HOMES)
  own = ["crates/furb-x/AGENTS.local.md", "crates/furb-x/AGENTS.md"]
  w.do("forget([], 'in short')")
  if holds() != own: return f"after a compaction the model holds {holds()}"
  if "lone/AGENTS.local.md" not in w.do("await read('lone/a')"): return "a folder that was let go does not come again"
  w.do("forget([], 'in short')")
  if holds(): return f"it wrote nowhere since, and after one more compaction the model holds {holds()}"

def tried(texts, Walk):
  """An agent works in a copy of its folder that it made for a try: what it holds is not told again, and what is no copy is."""
  tmp = f"/home/.furb/sessions/s1/{Walk(texts, []).furb.me.name}/tmp"
  files = {"kits/y/AGENTS.md": "# y\nhow", f"{tmp}/copy/kits/y/AGENTS.md": "# y\nhow, and more", f"{tmp}/copy/kits/z/AGENTS.md": "# z\nhow", f"{tmp}/other/kits/y/AGENTS.md": "# another y\nhow", "/home/sessions/copy/kits/y/AGENTS.md": "# y\nin a worktree"}
  w = tree(texts, Walk, files); w.do("await read('kits/y/a')")
  got = [name for name in w.do(f"await write('{tmp}/copy/kits/y/a', 'x'); await read('{tmp}/copy/kits/z/a'); await read('{tmp}/other/kits/y/a'); await read('/home/sessions/copy/kits/y/a')") if name in files]
  if sorted(got) != sorted([*files][2:]): return f"beside the folder that it knows the model reads {got}"

def other(texts, Walk):
  """The settings name a file that speaks to somebody else: no agent reads it from then on, nor what it alone names, and it holds no write."""
  files = {"q/CLAUDE.local.md": "@AGENTS.md and @more.md\nthe list of another", "q/more.md": "of another", "q/AGENTS.md": "of q", "r/CLAUDE.local.md": "of another", "r/CLAUDE.md": "of r"}
  w = tree(texts, Walk, files); w.do("await read('q/a')")
  name, code, given = w.kits["memory"]; w.kits["memory"] = [name, code, {**given, "without": ["CLAUDE.local.md"]}]
  w.step("kit", *w.kits[name]); w.settle()
  if "It is gone" not in said(w, "q/CLAUDE.local.md")[-1]: return f"the setting came, and the model reads of the file at last {said(w, 'q/CLAUDE.local.md')[-1]}"
  got = [name for name in w.do("await read('r/a')") if name in files and name[0] == "r"]
  if got != ["r/CLAUDE.md"]: return f"in another folder the model reads {got}"
  w.do("await write('q/a', 'x')"); w.do("forget([], 'in short')"); held = [name for name, _ in w.furb.history + w.furb.inbox if name in files]
  if held != ["q/AGENTS.md"]: return f"after a compaction the model holds {held}"

def owner(texts, Walk):
  """An agent whose work is one folder has its files from its start and over each compaction, under one name wherever it stands."""
  w = tree(texts, Walk, HOMES); w.do("me.cwd = 'crates/furb-x'"); w.do("await bash('x')")
  holds = lambda: sorted(name for name, _ in w.furb.history + w.furb.inbox if name in HOMES)
  own = ["crates/furb-x/AGENTS.local.md", "crates/furb-x/AGENTS.md"]
  if holds() != own: return f"it works in crates/furb-x and holds {holds()}"
  parts = [t for t in w.furb.history + w.furb.inbox if t[0] in own]
  for _ in range(2): w.do("forget([], 'in short')")
  if holds() != own or any(all(t is not part for t in w.furb.history) for part in parts): return f"after two compactions it holds {holds()}, and pays for them anew"
  got = w.do("await write('b', 'x')")
  if ("write", "b") not in w.did: return f"its write is refused: {got}"

def works(texts, Walk):
  """A file changes while an agent works for long with no message: it reads the change within a minute of work, and what it does with it stays one text."""
  w = tree(texts, Walk, HOMES); w.do("await read('lone/a')")
  w.disk["lone/AGENTS.local.md"] += "\nand more"; w.now += 61
  w.do("await bash('x')"); w.do("await bash('y')")
  told = said(w, "lone/AGENTS.local.md")
  if len(told) != 2 or "+and more" not in told[1]: return f"the file changed 61 seconds ago, and the model reads {told}"

def brings(texts, Walk):
  """A file names others as @path: each is read once, also when two name each other, and a name in code or of nothing is none."""
  files = {"p/CLAUDE.md": "see @how.md and `@code.md`\n```\n@fence.md\n```\n@none", "p/how.md": "how, see @deep/more.md", "p/deep/more.md": "more, see @../how.md", "p/code.md": "no", "p/fence.md": "no", "q/CLAUDE.md": "@AGENTS.md\n", "q/AGENTS.md": "of q"}
  w = tree(texts, Walk, files); got = w.do("await read('p/a'); await read('q/a')")
  if (names := sorted(k for k in got if k in files)) != ["p/CLAUDE.md", "p/deep/more.md", "p/how.md", "q/AGENTS.md"]: return f"the model reads {names}"
  w.disk["p/how.md"] = "how, and no more"; w.say("ask9"); w.settle()
  if not any("It is gone" in text for text in said(w, "p/deep/more.md")): return f"nothing names deep/more.md any more, and the model reads {said(w, 'p/deep/more.md')}"

def whole(texts, Walk):
  """A long file is read whole."""
  w = tree(texts, Walk, {"long/AGENTS.md": "a rule that holds\n" * 5000}); got = w.do("await read('long/a')").get("long/AGENTS.md", "")
  if len(got) != 90_000: return f"of 90,000 characters the model reads {len(got)}"

SCENES = {"a copy that finds a text under another name": twins, "a command works in a folder": commands, "the first write in a folder": first, "what stays of the folders": lasts, "an agent owns a folder": owner, "a copy of the project for a try": tried, "a file is for somebody else": other, "a file changes while an agent works": works, "a file imports others": brings, "a long file": whole,
  "rules above the working folder change": upward, "a second name comes between two looks": grows, "a rule file goes and comes back": goes, "many folders in one program": many, "a copy before the news of a change was read": copied, "a compaction before the news of a change was read": forgot,
  "an older look answers last": late, "rules outlive a compaction": forgets}
