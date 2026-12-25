"""What a model reads holds the memory of each folder at its newest text, whole once and then by what changed: its AGENTS.md and its CLAUDE.md with
their .local.md, by their exact names, and no text that it holds already under another name. It has them before its first write there."""
PROGRAMS = ["read('src/a.rs')", "await write((await read('src/deep/b.rs')).append('x'))", "write('c.rs', 'c')", "forget(['./AGENTS.md'], 'in short')"]
PLANTS = [
  ("a compaction loses a folder where the agent works", '  _tops.update(dict.fromkeys(await _works_in(), "own"))', '  _tops.update(dict.fromkeys(await _works_in(), ""))'),
  ("the folders above are not looked for", "_files(top)))], up=12)", "_files(top)))])"),
  ("a word during the first look finds no folder above", "up=0 if getattr(me, \"risen\", False) else 12)", "up=0)"),
  ("each look asks for each folder above", "  me.risen = True\n", ""),
  ("a folder above is looked at once alone", '  _tops.update(dict.fromkeys(above, "up"))\n', ""),
  ("CLAUDE.md is not read", '"CLAUDE", ', ""),
  ("a name in another case counts", 'path + "*"', "path"),
  ("the rules of a person for Codex are lost", ', "~/.codex": "up"', ""),
  ("the rules of a person for each folder are lost", ', "~/.claude": "up"', ""),
  ("a compaction tells a text again that stands under another name", "    else: stays.pop(path, None)  # a copy", "    else: pass  # a copy"),
  ("one text is told under two names", "    elif not twin and (", "    elif ("),
  ("an older look answers after a newer one, and its texts win", "if mine > _last.get(path, 0)", "if True"),
  ("a rule whose file is gone still binds", "_seen[path], _last[path] = known.get(path, \"\"), mine", "_seen[path], _last[path] = known.get(path, _seen.get(path, \"\")), mine"),
  ("each new folder asks for all folders again", "  if fresh: return _tell(fresh)", "  if fresh: return look()"),
  ("a command brings nothing", '_mentions(words[0], words[3]) if kind == "bash"', '[] if kind == "bash"'),
  ("a command that names a package brings nothing", "in tops if _top(top) and", "in tops if False and"),
  ("a command after cd brings nothing", '    if to == "cd": cwd = path\n', ""),
  ("a write goes out before its agent read how to work there", "return _hold(a, _bring(touched)) if mine else _bring(touched)", "return _bring(touched)"),
  ("a write that its agent let go never goes out", "    if (one := _waiting.pop(getattr(id, \"id\", id), None)) and not one[0].done(): one[3].cancel(); _sends(one[0])", "    pass"),
  ("a write that waited goes on waiting after the reply that read the rules", "  if not any(one[2] == id for one in _waiting.values()): return", "  return"),
  ("a file of rules that is read by its lines comes again with the first change", "    a.show = None  # all", "    return  # all"),
  ("nobody is asked while a write waits for its rules", "  p.unread = p.now = True", "  pass"),
  ("a write is refused though the files say nothing new", "for path in _files(top)) if _unread(path)]:", "for path in _files(top) if _seen.get(path))]:"),
  ("an agent that keeps a ledger is refused after each line of it", " and not stands(history)\n", "\n"),
  ("a person has to read before he writes", " and not a.by.who and not getattr", " and not getattr"),
  ("a write that waited for a look gives nothing", "else finish(a, b.result())))", "else None))"),
  ("each folder that was ever looked at stays", '    if why in ("up", "own"): continue\n', "    continue\n"),
  ("a folder where the agent wrote goes at once", '_tops[top] = "wrote"', "pass"),
  ("the files of the folder that an agent owns count from another one", 'most, ".", before_reply', "most, me.cwd, before_reply"),
  ("a file that changes while the agent works is told at its next message", ' or kind == "reply" and', " or False and"),
  ("an agent that takes another folder does not hear of it", 'me.cwd != getattr(me, "stood", me.cwd) or ', ""),
  ("a program that is run brings the files of its folder", '_RUNS.sub(r"\\1", ', '(lambda text: text)('),
  ("a program that is run by its path brings the files of its folder", 'if not to and (begins or "/" not in word and word not in tops)', 'if "/" not in word and not to and (begins or word not in tops)'),
  ("the past of an agent is a folder", ' or kind == "read" and re.match(r"\\w+:", words[0])', ""),
  ("a copy of the project has files of its own", "  root, to = await _copy_in(_folders(at), known | heads)", "  root, to = None"),
  ("a folder that was copied alone has files of its own", "await _twin(known | heads) or", "None or"),
  ("another project is a copy of this one", "first(text) and first(text) ==", 'first(text) and "" !='),
  ("the files of a build are files of the project", " and not _in_copy(path)})", "})"),
  ("a build with no top is no copy", "bool(heads.get(path)) and heads[path][:100] ==", "False and heads[path][:100] =="),
  ("a folder that moved is a copy of its old place for good", 'not in names: del _roots[root]', "not in names: pass"),
  ("two folders with one title are copies", "heads[path][:100] == heads.get(one, '')[:100]", "heads[path][:5] == heads.get(one, '')[:5]"),
  ("an agent that works in a copy reads its files twice", 'root = at[:1] in "/~." and await', "root = False and await"),
  ("a look into a folder brings its files", 'else new if kind == "write" or asked else []', "else new"),
  ("a program that goes over many files of rules reads each whole", ' and any(name == "rules" and at in text for name, text in history)', ""),
  ("a command that looks brings the files", "_mentions(_writes_in(words[0]), words[3], False)", "_mentions(words[0], words[3])"),
  ("a command that changes a file brings nothing", "_mentions(_writes_in(words[0]), words[3], False)", "[]"),
  ("to go to a folder and write elsewhere is a change there", "    if to and not goes: continue\n", ""),
  ("a folder is named at each look", "  _told_of.update(new)\n", ""),
  ("a folder that was named before a compaction is named no more", '  _told_of.clear()\n', ''),
  ("the ledger of another agent is read", ' and not _mine(_top(path))\n', ' and False\n'),
  ("the files of a folder of another agent outlive a compaction", 'why == "wrote" and _mine(top)', 'why == "wrote"'),
  ("one that begins bare reads the files", '  return bool(me.given.get("bare")) and', "  return False and"),
  ("a change brings the files of each folder above", ' or not any(one.startswith(top + "/") for one in have)]', " or True]"),
  ("one that begins bare works with no rules", "  if bare and not mine: return look_above()\n", "  if bare and not mine: return\n"),
  ("one that begins bare writes with no rules", "  if bare: return _hold(a, _begins(at))", "  if bare: return look_above()"),
  ("a write goes out before its agent read what the files there import", "for path in _files(top)) if _unread(path)]:", "for path in _named([top])) if _unread(path)]:"),
  ("a folder below the list of folders has no rules", "  return [top for top in tops if any(path not in _last for path in _named([top]))]", "  return []"),
  ("a copy that was read as another project stays one", "_copy_in(_folders(at), known | heads)", "_copy_in(tops, heads)"),
  ("what others changed in its files is not told", "  if shown: to_inbox(", "  if 0: to_inbox("),
  ("one change is told at each message", 'gives(inbox[-1], at, text, sha)', 'gives(inbox[-1], at, text)'),
  ("the next change tells the one before again", 'in shown.items(): gives(inbox[-1], at, text)\n', 'in shown.items(): pass\n'),
  ("a change that the agent reviewed as a diff is told again", '    if part := _reviewed(knew[at].text, text, past): gives(part, at, text)', '    if part := None: pass'),
  ("a long change is told whole", "if size > _NEWS:", "if False:"),
  ("the model is asked before its files are looked at", "_find([*was], was), _find([*was], most=1)", "_find([*was], was, 0, False), _find([*was], most=1, first=False)"),
  ("a folder that was looked at counts as gone", "  if gone: gone -=", "  if 0: gone -="),
  ("a folder that holds folders alone counts as gone", "for at in gone if all(name[-1]", "for at in gone if 0 and all(name[-1]"),
  ("what was told of a file goes with a compaction for good", '  start(_news_of_files)\n', ''),
  ("a look that ends after a compaction brings back what that let go", "[*places, *by, *gone] if (_brought.get(path) or _top(path)) in _tops]", "[*places, *by, *gone]]"),
  ("what an older kit kept for good stays", " and not _keeps(_brought.get(path) or _top(path))]: del", " and False]: del"),
  ("a text that stands under two names stays under both", '    elif not twin and (held or', '    elif (held or not twin and'),
  ("a slow look holds the words of a person", 'first and (2 if getattr(me, "risen", False) else True)', "first"),
  ("a copy is asked before it read its rules", 'me.risen = getattr(me, "risen", False) and any(map(_known, _seen))', 'pass'),
  ("rules that an agent read by itself come again", "(part := _read_whole(text))", "(part := None)"),
  ("the files that the settings name beside the agent files are read by nobody", "({} if by else also).items()", "{}.items()"),
  ("each word has all names sought", "_WHOLE = 600", "_WHOLE = 0"),
  ("each word of an agent has the disk asked", 'if by[:1] != "@" and now', "if False and now"),
  ("a rule that changed is told ten minutes late", "    if not changed and {*knows}", "    if {*knows}"),
  ("a rule whose file is gone binds for ten minutes more", "    if not changed and {*knows} <= {path for path, _ in there}: return", "    if not changed: return"),
  ("a new file of rules is never found", 'getattr(me, "whole", -_WHOLE) >= _WHOLE', 'getattr(me, "whole", -_WHOLE) >= 1e9'),
  ("a file for somebody else is read", 'for name in _FILES if not _left_out(path := f"{top}/{name}.md")]', 'for name in _FILES if (path := f"{top}/{name}.md")]'),
  ("a file for somebody else that was read binds on", '  _let_go([path for path in _seen if _left_out(path) and _known(path)])\n', ''),
  ("a file that is for this agent no more reads as deleted", '  _let_go([path for path in _seen if _left_out(path) and _known(path)])\n', '  gone += [path for path in _seen if _left_out(path) and _known(path)]\n'),
  ("its own change of one file is noted for another one of that folder", '_noted(a.made, path, words[1], a.program)', "_noted(a.made, path.replace('S.md', 'S.local.md'), words[1], a.program)"),
  ("its own change of a file is told back", '_give(by, path, text, _knows().get(path)); ', ''),
  ("a change is told at once where nobody works", 'if text and held and not keeps(path):', 'if 0:'),
  ("what changed since is never told", '    stand(path, _seen[path])\n', ''),
  ("each of many looks at once names the rules", "new = {*tops} - _told_of", "new = {*tops}"),
  ("what a file imports is not read", "for _ in range(4):", "for _ in range(0):"),
  ("a name in code is an import", """re.sub(r"(?s)```.*?```|`[^`\\n]*`", "", text)""", "text"),
]

def stands(at):
  """The files at a rule. Each rule changes texts, takes one name away and brings another."""
  text = lambda of, rule=at: f"rule {rule} of {of}\nand one that stays"
  return {
    "~/.agents/agents.md": "rule in another case", "~/.agents/CLAUDE.md": text("a twin", (at + 1) // 2), "~/.claude/CLAUDE.md": text("a twin", at // 2),
    "~/.codex/AGENTS.md": text("of Codex"), "~/.claude/CLAUDE.local.md": text("one that waits"), "./AGENTS.md": text("."), "~/up/AGENTS.md": text("above"), "./CLAUDE.md": "rule beside AGENTS.md", "./AGENTS.md.old": "rule of a copy", "./CLAUDE.local.md": text("this machine"),
    "src/AGENTS.md": text("src"), "src/deep/AGENTS.md": text("src", 0),
  } | ({"~/.agents/AGENTS.local.md": text("this machine")} if at else {"~/.claude/AGENTS.local.md": text("one that goes")})

def files(walk):
  """A disk that ignores the case of a name: a path with no star opens a file in any case."""
  looks = [(int(id.lstrip("files")), names) for id, (kind, _, words) in walk.open.items() if kind == "files" and (names := [name for name in words[0] if ("GENTS" in name or "LAUDE" in name) and name[0] != "*"])]
  names = sum((names for _, names in looks), [])
  walk.mixed = getattr(walk, "mixed", False) or len({tuple(those) for _, those in looks}) > 1 and walk.rule > 0  # a short look asks twice for the same names: what changed, and what stands there
  whole = [n for n, those in looks if any(name[:19] == "~/.agents/CLAUDE.md*"[:19] and name[-1] == "*" for name in those)]
  walk.newest = max([getattr(walk, "newest", 0), *whole])
  if any(name[0] != "*" for name in walk.looking) and names: walk.looked = {walk.rule} | (set() if len(looks) == 1 and whole == [walk.newest] else getattr(walk, "looked", set()))  # a look at all folders counts anew, but not while an older one still runs, nor when a newer one has answered
  found = {path: text for path, text in stands(walk.rule).items() if path not in getattr(walk, "away", ())}
  return found | {name: found[path] for name in names if "*" not in name for path in found if path.lower() == name.lower()}

def judge(walk, at):
  """What the model knows is worked out from its turns alone. Two looks at once, while files change, may tell a twin twice, which costs a little and misleads nobody."""
  texts, knows, law, tops, late = stands(at), {}, walk.law, [*map(str, walk.furb.me.rules[2])], set()
  for name, text in walk.furb.history + walk.furb.inbox:
    path = name.removeprefix("from ")
    if name == "rules" and " changed since you read " in text: late |= {*text.partition(" changed since")[0].split(", ")}
    late.discard(path)
    if path not in texts and path not in stands(0) and path not in stands(1) and "AGENTS.md" not in path: continue
    if text.startswith("rule"): law(path not in knows, "rules", path, "stands whole twice"); knows[path] = text
    elif text.startswith("It is gone"): knows.pop(path, None)  # a compaction can leave this news and take the text
    elif path in knows:
      lines = text.split("\n")
      new = "\n".join([x[1:] for x in lines if x[:1] == "+" and x[:3] != "+++"] + [x for x in knows[path].split("\n") if f"-{x}" not in lines])
      law(new != knows[path], "twice", path, "is told with no change"); knows[path] = new
  must = ["~/.codex/AGENTS.md", "~/up/AGENTS.md", "./CLAUDE.md", "~/.agents/CLAUDE.md", "~/.claude/CLAUDE.md", "./AGENTS.md", "./CLAUDE.local.md", "~/.claude/CLAUDE.local.md"] + ["~/.claude/AGENTS.local.md"] * (not at)
  must += ["~/.agents/AGENTS.local.md"] * (at > 0) + [f"{top}/AGENTS.md" for top in ("src", "src/deep") if top in tops]
  law(getattr(walk, "mixed", False) or {"./CLAUDE.local.md", "~/.agents/AGENTS.local.md"} - {*knows}, "once", "one text is told under both names", [*knows])
  law(all(name != "look" for name, _ in walk.furb.history), "fault", [t for t in walk.furb.history if t[0] == "look"])
  for path in knows: law(path in texts, "gone", path, "is gone, and what it said is still known")
  for path in must: law(texts[path] in knows.values() or path in late, "newest", path, "is not known at", at, knows)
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

def behind(texts, Walk):
  """The disk is busy, so the agent is asked before the look at the folders above has ended. That below ends first and says nothing of those above."""
  w = Walk(texts, ["memory"]); w.say(""); w.rest()
  w.rule = 1; w.now += 700; w.say(""); w.now += 5; w.step("tick")
  name, words = next((n, a[2]) for n, a in w.open.items() if a[0] == "files" and a[2][0][0][0] == "*"); w.give(name, w.good("files", words))
  if not any(a[0] == "files" for a in w.open.values()): return "no look at the folders above is under way"
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["print(1)", 100]); w.finish()

def twins(texts, Walk):
  """A copy is made before its source read a file, and finds the text of it under another name. A compaction of the copy tells it once."""
  w = Walk(texts, ["memory"])
  while found := next((n for n, a in w.open.items() if a[0] == "files"), None): w.give(found, w.good("files", w.open[found][2]))
  w.rule = 1; w.copy(); w.finish()

def fresh(texts, Walk):
  """A copy is made before its source was asked, and the disk is busy. It is not asked with no rule before it, however long the look takes."""
  w = Walk(texts, ["memory"])
  while found := next((n for n, a in w.open.items() if a[0] == "files"), None): w.give(found, w.good("files", w.open[found][2]))
  w.copy(); w.say(""); w.now += 5; w.step("tick")
  if [n for n, a in w.open.items() if a[0] == "reply"]: return "the copy is asked before its files are read"
  w.finish()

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
  w = Walk(texts, ["memory"]); w.away = (); w.say(""); w.command("/write src/a.rs x"); w.rest(); w.command("/write src/deep/b.rs x"); w.rest()
  first = stands(0)
  w.away = "./AGENTS.md", "src/AGENTS.md"; w.now += 700; w.say(""); w.rest()
  for path in w.away:
    if "It is gone" not in said(w, path)[-1]: return f"{path} is deleted, and the model reads of it at last {said(w, path)[-1]}"
  if said(w, "src/deep/AGENTS.md") != [first["src/deep/AGENTS.md"]]: return f"the twin of a file that is gone binds now, and the model reads of it {said(w, 'src/deep/AGENTS.md')}"
  w.away = (); w.now += 700; w.say(""); w.rest()
  if said(w, "./AGENTS.md")[-1] != first["./AGENTS.md"]: return f"AGENTS.md is back, and the model reads {said(w, './AGENTS.md')}"

def rises(texts, Walk):
  """A person speaks while the first look still runs: the look of his word asks for the folders above too, and once they are known the next one asks for none that holds nothing."""
  w = Walk(texts, ["memory"]); looks = lambda: [n for n, a in w.open.items() if a[0] == "files" and "../AGENTS.md*" in a[2][0]]
  w.say("")
  if len(looks()) != 2: return f"two looks run, and those for the folders above are {looks()}"
  w.rest(); w.say("")
  if looks(): return "the folders above are known, and each of them is asked for again"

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
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["for n in range(40): await write(f'd{n}/a', 'x')", 100])
  while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None):
    names += len(found[1][2][0]) if found[1][0] == "files" else 0
    w.give(found[0], w.good(found[1][0], found[1][2]))
  if not 40 <= names <= 400: return f"for 40 folders {names} files are asked for"

def tree(texts, Walk, files, given=None, kits=("memory",)):
  """An agent in a folder with these files. do() lets its model answer with a program and all calls end, and gives what it reads then."""
  class Given(Walk):
    def step(self, *event): super().step(*([*event[:3], given or {}, *event[4:]] if event[0] == "created" else event))
  w = Given(texts, [*kits]); w.disk.update(files); w.away = [*stands(0), *stands(1)]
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
  def comes(*kit): w.step("kit", *kit); settle(); w.now += 1.1; w.step("tick"); settle()  # a kit and the look a second after it
  w.did, w.do, w.give, w.settle, w.comes = [], do, gives, settle, comes
  w.step("ask", "ask9", "int", "work", []); settle()
  return w

HOMES = {"crates/furb-x/AGENTS.md": "how x works", "crates/furb-x/AGENTS.local.md": "the ledger of x", "kits/y/CLAUDE.md": "how y works", "lone/AGENTS.local.md": "the ledger alone"}

def commands(texts, Walk):
  """A command that works in a folder brings its files, by a path, as a package and after a cd. One that names no such folder brings nothing."""
  if any("agent:/kits/A" in f"{one}" for one in tree(texts, Walk, {"agent:/kits/AGENTS.md": "no folder"}).do("await read('agent://kits/7')").items()): return "the past of an agent is taken for a folder"
  for command, want in {"echo a > kits/y/a": -1, "cd kits; mv a y/a": -1, "cp /tmp/a kits/y/a": -1, "cp kits/y/a /tmp/a": 1, "cd kits/y && ls > /tmp/o 2>&1": 1, "cargo test -p furb-x": 2, "cd crates/furb-x && cargo test": 2, "sed -i s/a/b/ crates/furb-x/src/lib.rs": -2, "cd kits; cat y/agent.py": 1, "cat 'lone/a'": 1, "ls lone": 1, "python3 -B crates/furb-x/a.py --seed 1": 0, "make; crates/furb-x/run.sh": 0, "nice uv run -q python -B kits/y/try.py crates/furb-x/src": 2, "sh -c 'cat kits/y/a'": 1, "python3 -B crates/furb-x/a.py; cat crates/furb-x/a.py": 2, "lone status; lone x": 0, "git status; echo furb-x y; cat a/kits.txt": 0, "curl https://a.b/kits/y": 0}.items():
    w = tree(texts, Walk, HOMES); got = w.do(f"await bash({command!r})"); held = {k: v for k, v in got.items() if k in HOMES}; named = [k for k in HOMES if k in got.get("rules", "")]
    if (len(held), len(named)) != (max(-want, 0), max(want, 0)) or any(HOMES[k] != v for k, v in held.items()): return f"after {command} the model reads {got}"
  if "rules" in w.do("await bash('cat kits/y/a')") and "rules" in w.do("await bash('cat kits/y/b')"): return "a folder is named at its second look too"

def first(texts, Walk):
  """The first write in a folder whose files were not read waits with its program, also when the same program read there. One word lets it go on, and with none it is refused after that reply. The next one holds. One where nothing binds, and one of a person, goes out at once."""
  for code in "await write('kits/y/new', 'x')", "t = await read('kits/y/a'); await write(t.append('x'))":
    w = tree(texts, Walk, HOMES); got = w.do(code)
    if [one for one in w.did if one[0] == "write"] or "kits/y/CLAUDE.md says how to work there" not in str(got): return f"after {code} there ran {w.did}, and the model reads {got}"
    if got.get("kits/y/CLAUDE.md") != "how y works": return f"it was refused and the model reads {got}"
    got = w.do("print(type(await write('kits/y/other', 'x')).__name__)")
    if ("write", "kits/y/other") not in w.did or "Text" not in str(got) or "is not written: " not in str(got): return f"it read them, writes something else, there ran {w.did} and it reads {got}"
  w = tree(texts, Walk, HOMES); got = w.do("t = await asyncio.gather(write('kits/y/one', 'x'), write('kits/y/two', 'x'))\nprint('it goes on', len(t))")
  if got.get("rules", "").count("not written yet") != 1 or "(kits/y/one), " not in got["rules"] or "it goes on 2" in str(got): return f"two writes wait and the model reads {got}"
  got = w.do("kits['memory']._goes()")
  if sorted(one for one in w.did if one[0] == "write") != [("write", "kits/y/one"), ("write", "kits/y/two")] or "it goes on 2" not in str(got) or "is not written" in str(got): return f"it lets both go, there ran {w.did} and it reads {got}"
  w.do("await write('kits/y/AGENTS.local.md', 'one is done')"); w.say("ask9"); w.settle()
  for line in "two", "three": w.disk["kits/y/CLAUDE.md"] = f"how y works, {line}"; w.now += 61; w.do("await bash('x')"); got = w.do(f"await write('kits/y/{line}', 'x')")
  if ("write", "kits/y/three") not in w.did: return f"it read the files, one changed, and its write is refused: {got}"
  w = tree(texts, Walk, HOMES); got = w.do("print(type(await write('free/new', 'x')).__name__)")
  if ("write", "free/new") not in w.did or "Text" not in str(got): return f"where nothing binds there ran {w.did} and it reads {got}"
  w = tree(texts, Walk, HOMES); w.do("await read('kits/y/CLAUDE.md', span())"); got = w.do("print(type(await write('kits/y/new', 'x')).__name__)")
  if ("write", "kits/y/new") not in w.did or "Text" not in str(got): return f"it read the file by itself, and its write is refused: {got}"
  w = tree(texts, Walk, HOMES); w.do("await bash('ls kits/y')"); w.do("await read('kits/y/CLAUDE.md', span())"); w.do("await write('kits/y/new', 'x')")
  if ("write", "kits/y/new") not in w.did or (times := sum(text.count("how y works") for _, text in w.furb.history + w.furb.inbox)) != 1: return f"it read the named file with span(), there ran {w.did} and the text stands {times} times"
  w = tree(texts, Walk, HOMES); w.did.clear(); w.command("/write kits/y/new x"); w.settle()
  if ("write", "kits/y/new") not in w.did: return f"a person writes and there ran {w.did}"
  w = tree(texts, Walk, HOMES); w.do("await read('kits/y/a')"); w.disk["kits/y/CLAUDE.md"] = ""; w.do("forget([], 'in short')"); got = w.do("print(type(await write('kits/y/new', 'x')).__name__)")
  if ("write", "kits/y/new") not in w.did or "Text" not in str(got): return f"a file that says nothing holds a write: there ran {w.did} and it reads {got}"

def deeper(texts, Walk):
  """The first write is refused too where a file only names the one that says how, four folders down, in another project, and as the first step of one that began bare. The next one goes out."""
  files = {"./AGENTS.md": "of the project", "by/AGENTS.md": "@rules.md", "by/rules.md": "ask for a review", "a/b/c/d/AGENTS.md": "how d works", "/w/other/deep/AGENTS.md": "how another works"}
  for code in "await write('a/b/new', 'x')", "await bash('touch x > a/b/new')":  # of two folders with rules, one in the other, the nearest alone comes
    w = tree(texts, Walk, {"a/AGENTS.md": "how a works", "a/b/AGENTS.md": "how b works"}); got = w.do(code)
    if got.get("a/b/AGENTS.md") != "how b works" or "a/AGENTS.md" in got or "a/AGENTS.md says how to work there" not in str(w.furb.history + w.furb.inbox): return f"after {code} it reads {got}"
    w.do("await write('a/b/two.md', 'x')")
    if any(kind == "files" for kind, _ in w.did): return f"it knows both folders, and its next change there asks for {w.did}"
    got = w.do("await write('a/new', 'x')")
    if got.get("a/AGENTS.md") != "how a works" or ("write", "a/new") in w.did: return f"it changes the upper folder too, there ran {w.did}, and it reads {got}"
  for path, says, given in ("by/new", "by/rules.md", None), ("a/b/c/d/new", "a/b/c/d/AGENTS.md", None), ("a/b/c/d/e/f/new", "a/b/c/d/AGENTS.md", None), ("/w/other/deep/new", "/w/other/deep/AGENTS.md", None), ("new", "./AGENTS.md", {"bare": True}), ("by/new", "by/rules.md", {"bare": True}):
    w = tree(texts, Walk, files, given); got = w.do(f"await write({path!r}, 'x')")
    if ("write", path) in w.did or got.get(says) != files[says] or "not written yet: " not in str(got): return f"{given or ''} it writes {path} first, there ran {w.did}, and it reads {got}"
    got = w.do(f"print(type(await write({path!r}, 'x')).__name__)")
    if w.did.count(("write", path)) != 1 or "Text" not in str(got): return f"{given or ''} it read them and writes {path}, there ran {w.did}, and it reads {got}"

def lasts(texts, Walk):
  """After a compaction an agent holds the files of the folders where it wrote, and those of a folder where it only looked come again with its next step there. After one more with no write there, those of the first are gone too."""
  w = tree(texts, Walk, HOMES); w.do("await read('crates/furb-x/a')"); w.do("await write('crates/furb-x/b', 'x')"); w.do("await read('lone/a')")
  holds = lambda: sorted(name for name, _ in w.furb.history + w.furb.inbox if name in HOMES)
  own = ["crates/furb-x/AGENTS.local.md", "crates/furb-x/AGENTS.md"]
  w.do("forget([], 'in short')")
  if holds() != own: return f"after a compaction the model holds {holds()}"
  w.do("await bash('rm crates/furb-x/c.md')"); w.do("forget([], 'in short')")
  if holds() != own: return f"it wrote there again, and after one more compaction the model holds {holds()}"
  if "lone/AGENTS.local.md" not in w.do("await read('lone/a')").get("rules", ""): return "a folder that was let go is not named again"
  w.do("forget([], 'in short')")
  if holds(): return f"it wrote nowhere since, and after one more compaction the model holds {holds()}"

def tried(texts, Walk):
  """An agent works in a copy of the project, wherever it stands: it reads the files of the project once and none of the copy. Another project has its own, which a look names and a change brings."""
  files = {"./AGENTS.md": "# the project\nhow", "kits/y/AGENTS.md": "# y\nhow", "target/ready/AGENTS.md": "# the project\nhow it was", "target/ready/kits/y/AGENTS.md": "# y\nhow it was", "/w/copy/AGENTS.md": "# the project\nhow, and more", "/w/copy/kits/y/AGENTS.md": "# y\nhow, and more", "/w/other/AGENTS.md": "# another\nhow", "/w/other/kits/y/AGENTS.md": "# another y\nhow"}
  w = tree(texts, Walk, files); got = w.do("await read('/w/copy/kits/y/a'); await bash('ls target/ready/kits/y')")
  if [k for k in got if k in files] or got.get("rules", "").count("AGENTS.md") != 1 or not got["rules"].startswith("kits/y/AGENTS.md says"): return f"after a look into two copies the model reads {got}"
  got = w.do("await write('/w/copy/kits/y/a', 'x')")
  if [k for k in got if k in files] != ["kits/y/AGENTS.md"]: return f"after a change in a copy the model reads {got}"
  got = w.do("await read('/w/other/kits/y/a')")
  if [k for k in got if k in files] or "/w/other/AGENTS.md, /w/other/kits/y/AGENTS.md say " not in got.get("rules", ""): return f"after a look into another project the model reads {got}"
  if sorted(k for k in w.do("await write('/w/other/kits/y/a', 'x')") if k in files) != [*files][-2:]: return "a change in another project brings none of its files"
  own = w.furb.kits["memory"]
  if ours := [path for path in (*own._homes, *(path for path, text in own._seen.items() if text)) if "target" in path]: return f"the files of a build are ours: {ours} {w.furb.me.rules_named}"
  w = tree(texts, Walk, files); w.do("me.cwd = '/w/copy/kits/y'"); w.do("await bash('x')"); held = [name for name, _ in w.furb.history + w.furb.inbox if name in files]
  if held != ["./AGENTS.md", "kits/y/AGENTS.md"]: return f"an agent that works in a copy holds {held}"
  w = tree(texts, Walk, {**files, "/w/copy/AGENTS.md": "# a draft\nhow"}); w.do("await write('/w/copy/a', 'x')")
  w.disk["/w/copy/AGENTS.md"] = files["/w/copy/AGENTS.md"]; w.say(""); w.settle(); got = w.do("await write('/w/copy/kits/y/a', 'x')")
  if [k for k in got if k in files] != ["kits/y/AGENTS.md"]: return f"a folder that was read as another project is a copy now, and after a change there the model reads {got}"

def part(texts, Walk):
  """One folder of the project is copied without the rest, with an older text of its file. A look names the file of the project and a change brings it. A folder that has only the same name has its own."""
  how = "# y\n" + "how y works, " * 20
  files = {"./AGENTS.md": "# the project\nhow", "kits/y/AGENTS.md": how + "now", "/w/y/AGENTS.md": how + "then", "/w/other/y/AGENTS.md": "# another y\nhow"}
  w = tree(texts, Walk, files); got = w.do("await read('/w/y/a')")
  if not got.get("rules", "").startswith("kits/y/AGENTS.md says"): return f"after a look into a copy of one folder the model reads {got}"
  if (told := [k for k in w.do("await write('/w/y/a', 'x')") if k in files]) != ["kits/y/AGENTS.md"]: return f"after a change in it the model reads {told}"
  if (told := [k for k in w.do("await write('/w/other/y/a', 'x')") if k in files]) != ["/w/other/y/AGENTS.md"]: return f"after a change in a folder with that name alone the model reads {told}"

def built(texts, Walk):
  """A build keeps some folders of the project and not its top. Their files are those of the project, and a folder that has only the title of another one has its own."""
  files = {"./AGENTS.md": "# the project\nhow", "kits/AGENTS.md": "# kits\nhow", "target/ready/kits/AGENTS.md": "# kits\nhow", "tests/AGENTS.md": "# tests\nof all", "pack/tests/AGENTS.md": "# tests\nof the pack"}
  w = tree(texts, Walk, files); got = w.do("await bash('ls target/ready/kits pack/tests')").get("rules", "")
  if "target/ready" in got or "kits/AGENTS.md" not in got or "pack/tests/AGENTS.md" not in got: return f"after a look into a build the model reads {got}"
  w = tree(texts, Walk, {**files, "text/AGENTS.md": "# text\nof all", "crates/x/text/AGENTS.md": "# text\nof all"}); w.do("await bash('ls kits')")  # it moves, and stands at both places for a moment
  del w.disk["text/AGENTS.md"]; w.now += 700; w.say(""); w.settle(); w.now += 700; w.say(""); w.settle()
  if "crates/x/text/AGENTS.md" not in (got := w.do("await write('crates/x/text/a', 'x')")): return f"a folder moved, and a change in it brings {got}"

def shared(texts, Walk):
  """Several agents own the folders: a ledger is read by its owner alone, and after a compaction one holds the files of its own folder and not those of another where it wrote."""
  files = {**HOMES, "kits/y/AGENTS.local.md": "the ledger of y"}
  w = tree(texts, Walk, files, kits=("memory", "team", "agents"))
  name, code, given = w.kits["team"]; w.kits["team"] = [name, code, {**given, "experts": [{"name": "agent", "owns": ["crates/furb-x"]}, {"name": "ada", "owns": ["kits"]}]}]
  w.step("kit", *w.kits[name]); w.settle(); w.say("ask9"); w.settle()
  w.do("await bash('rm crates/furb-x/a kits/y/a')"); holds = lambda: sorted(name for name, _ in w.furb.history + w.furb.inbox if name in files)
  own = ["crates/furb-x/AGENTS.local.md", "crates/furb-x/AGENTS.md"]
  if holds() != [*own, "kits/y/CLAUDE.md"]: return f"it changed a file in two folders and holds {holds()}"
  w.do("forget([], 'in short')")
  if holds() != own: return f"after a compaction it holds {holds()}"

def bare(texts, Walk):
  """One that begins bare reads no file at its start, and those of its folder and above with its first step there."""
  files = {"./AGENTS.md": "of the project", "~/.agents/AGENTS.md": "of a person"}
  w = tree(texts, Walk, files, {"bare": True}); held = [name for name, _ in w.furb.history + w.furb.inbox if name in files]
  if held: return f"it begins with {held}"
  got = [k for k in w.do("await bash('ls')") if k in files]
  if got != ["./AGENTS.md"]: return f"with its first step it reads {got}"

def handed(texts, Walk):
  """An agent holds the ledgers of two folders, and then both get an owner: it keeps its own, and reads of the other one whose it is, and never that a file which stands there is gone."""
  files = {**HOMES, "crates/furb-x/AGENTS.local.md": "the ledger of x", "kits/y/AGENTS.local.md": "the ledger of y"}
  w = tree(texts, Walk, files, kits=("memory", "team", "agents"))
  name, code, given = w.kits["team"]
  def owned(*experts):
    w.kits["team"] = [name, code, {**given, "experts": [*experts]}]
    for one in ("team", "memory"): w.step("kit", *w.kits[one])
    w.now += 1.1; w.step("tick"); w.settle()
  owned(); w.say("ask9"); w.settle(); w.do("await bash('rm crates/furb-x/a kits/y/a')")
  if not all(said(w, path) for path in ("crates/furb-x/AGENTS.local.md", "kits/y/AGENTS.local.md")): return "with no owner it read no ledger"
  owned({"name": "agent", "owns": ["crates/furb-x"]}, {"name": "ada", "owns": ["kits"]})
  lost = [text for path in files for text in said(w, path) if "It is gone" in text]
  if lost: return f"each file stands there, and the model reads {lost}"
  told = "".join(said(w, "rules")[-1:])
  if "kits/y/AGENTS.local.md is the ledger of ada" not in told or "furb-x" in told: return f"the folders got owners, and the model reads {told!r}"
  owned({"name": "agent", "owns": ["crates/furb-x"]}, {"name": "ada", "owns": ["kits"]})
  if sum("the ledger of ada" in text for text in said(w, "rules")) != 1: return "it is told again each time"

def other(texts, Walk):
  """The settings name a file that speaks to somebody else: no agent reads it from then on, nor what it alone names, and it holds no write."""
  files = {"q/CLAUDE.local.md": "@AGENTS.md and @more.md\nthe list of another", "q/more.md": "of another", "q/AGENTS.md": "of q", "r/CLAUDE.local.md": "of another", "r/CLAUDE.md": "of r"}
  w = tree(texts, Walk, files); w.do("await write('q/a', 'x')")
  name, code, given = w.kits["memory"]; w.kits["memory"] = [name, code, {**given, "without": ["CLAUDE.local.md"]}]
  w.comes(*w.kits[name])
  told = said(w, "rules")[-1:]
  if "q/CLAUDE.local.md speaks to somebody else" not in "".join(told) or any("It is gone" in text for text in said(w, "q/CLAUDE.local.md")): return f"the setting came while the file stands there, and the model reads of it at last {told}"
  got = [name for name in w.do("await write('r/a', 'x')") if name in files and name[0] == "r"]
  if got != ["r/CLAUDE.md"]: return f"in another folder the model reads {got}"
  w.do("await write('q/a', 'x')"); w.do("forget([], 'in short')"); held = [name for name, _ in w.furb.history + w.furb.inbox if name in files]
  if held != ["q/AGENTS.md", "r/CLAUDE.md"]: return f"after a compaction the model holds {held}"

def more(texts, Walk):
  """A project holds its rules under the names of another program. Once the settings name them they stand there as an AGENTS.md of that folder does: after a compaction, and with each change."""
  files = {".cursorrules": "rules for another program", ".github/copilot-instructions.md": "and of one more"}
  w = tree(texts, Walk, files)
  if any(said(w, name) for name in files): return "a file is read that nobody named"
  name, code, given = w.kits["memory"]; w.kits["memory"] = [name, code, {**given, "also": [*files]}]
  w.comes(*w.kits[name])
  for name, text in files.items():
    if text not in "".join(said(w, name)): return f"the settings name {name}, and the model reads of it {said(w, name)}"
  w.do("forget([], 'in short')")
  for name, text in files.items():
    if (n := sum(text in told for told in said(w, name))) != 1: return f"after a compaction {name} stands there {n} times"
  w.disk[".cursorrules"] = "another rule"; w.now += 700; w.step("message", "@ada", "", "", "go on"); w.settle()
  if "another rule" not in "".join(said(w, ".cursorrules")): return "a change of it is told to nobody"

def seldom(texts, Walk):
  """People and agents write to each other many times in a minute. A word of a person asks for the files that the agent has alone, one of an agent not even that, and all names are sought every ten minutes."""
  w = tree(texts, Walk, {"./AGENTS.md": "the first rule"}); w.do("pass")
  def asks(who): w.did = []; w.step("message", who, "ask9", "", "go on"); w.settle(); return [what for kind, what in w.did if kind == "files"]
  w.now += 100; got = asks("@ada")
  if got != [["./AGENTS.md"]] * 2: return f"a person speaks, and the disk is asked for {got}"
  if got := asks("judge"): return f"an agent speaks right after, and the disk is asked for {got}"
  w.disk["./AGENTS.md"] = "the second rule"; asks("@ada")
  if "the second rule" not in "".join(said(w, "./AGENTS.md")): return "a rule that changed is not told with the next word"
  w.disk["./CLAUDE.md"] = "one more file"; w.now += 700; asks("@ada")
  if "one more file" not in "".join(said(w, "./CLAUDE.md")): return "a new file is never found"
  del w.disk["./CLAUDE.md"]; w.now += 100; asks("@ada")
  if "It is gone" not in "".join(said(w, "./CLAUDE.md")): return "a file that is gone binds until all names are sought again"

def linked(texts, Walk):
  """The file of the person has a second name, a link to it. It changes twice, and then furb brings its kits anew: the second name brings nothing, for the first one holds it with its changes."""
  rules = lambda n: "# of the person\n" + "".join(f"rule {m} in version {n if m == 9 else 0} of the person\n" for m in range(60))
  both = [f"~/{top}/AGENTS.md" for top in (".agents", ".codex")]
  w = tree(texts, Walk, dict.fromkeys(both, rules(0)))
  for n in 1, 2: w.disk.update(dict.fromkeys(both, rules(n))); w.now += 700; w.step("message", "@ada", "ask9", "", "go on"); w.settle()
  for n in range(3): w.step("kit", *w.kits["memory"][:1], w.kits["memory"][1] + "\n" * (n + 1), *w.kits["memory"][2:]); w.settle(); w.now += 700; w.step("message", "@ada", "ask9", "", "go on"); w.settle()
  told = [(name, len(text)) for name, text in w.furb.history + w.furb.inbox if name.endswith("/AGENTS.md")]
  if [name for name, _ in told] != [both[0]] + [f"from {both[0]}"] * 2: return f"the model reads {told}"

def alone(texts, Walk):
  """The settings leave out a file that others import, but for one model: an agent reads it once it takes that model, and no more when it takes another one."""
  files = {"q/AGENTS.md": "of all. @small.md", "q/small.md": "for one model"}
  w = tree(texts, Walk, files); name, code, given = w.kits["memory"]
  def takes(without): w.comes(name, code, {**given, "without": without})  # so the daemon gives a kit again when the model of an agent changes
  takes(["small.md"]); w.do("await write('q/a', 'x')")
  if said(w, "q/small.md") or len(said(w, "q/AGENTS.md")) != 1: return f"a model for which it is not reads {said(w, 'q/small.md')}"
  takes([])
  if said(w, "q/small.md") != ["for one model"] or len(said(w, "q/AGENTS.md")) != 1: return f"the model for which it is reads {said(w, 'q/small.md')}"
  takes(["small.md"])
  if "q/small.md speaks to somebody else" not in "".join(said(w, "rules")[-1:]): return f"another model comes, and reads at last {said(w, 'rules')[-1:]}"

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

def one_name(texts, Walk):
  """An agent names a file by its short and by its whole path, and works in the folder of the session by its whole path. A change of the file is told once, and its own change of a rule never."""
  w = tree(texts, Walk, {**HOMES, "src/a.rs": "one", "/w/src/a.rs": "one"}); w.step("set", "places", ["/w", "/home/a"], None, None, None)
  w.do("me.cwd = '/w'\nawait write('lone/a', 'x')"); w.do("t = await read('lone/AGENTS.local.md')\nawait write(t + chr(10) + 'of mine')")
  if ("write", "lone/AGENTS.local.md") not in w.did: return f"its write did not go out: {w.did}"
  w.disk["lone/AGENTS.local.md"] += "\nof mine"; w.now += 700; w.do("await bash('x')"); w.do("await bash('y')")
  if len(told := said(w, "lone/AGENTS.local.md")) != 1: return f"its own change of a rule is told back: {told[1:]}"
  w.do("me.cwd = '.'")
  for path in ("src/a.rs", "./src/a.rs", "/w/src/a.rs"): w.do(f"await read({path!r}, span())")
  w.do("me.cwd = '/w'\nawait read('src/a.rs', span())")
  w.disk["src/a.rs"] = w.disk["/w/src/a.rs"] = "one\nof another"; w.step("message", "@ada", "", "", "go on"); w.settle()
  if (n := "".join(text for name, text in w.furb.history + w.furb.inbox if name == "files").count("+of another")) != 1: return f"one change is told {n} times"

def works(texts, Walk):
  """A file changes while an agent works for long with no message: it reads the change within a minute of work, and what it does with it stays one text."""
  w = tree(texts, Walk, HOMES); w.do("await write('lone/a', 'x')")
  w.disk["lone/AGENTS.local.md"] += "\nand more"; w.now += 61
  w.do("await bash('x')"); w.do("await bash('y')")
  told = said(w, "lone/AGENTS.local.md")
  if len(told) != 2 or "+and more" not in told[1]: return f"the file changed 61 seconds ago, and the model reads {told}"

def echo(texts, Walk):
  """An agent changes a file of rules that it read, and nothing tells its own change back. What another one changes there after it comes alone."""
  w = tree(texts, Walk, HOMES); w.do("await write('lone/a', 'x')")
  w.do("t = await read('lone/AGENTS.local.md')\nawait write(t + chr(10) + 'of mine')")
  if ("write", "lone/AGENTS.local.md") not in w.did: return f"its write did not go out: {w.did}"
  w.disk["lone/AGENTS.local.md"] += "\nof mine"
  w.now += 61; w.do("await bash('x')"); w.do("await bash('y')")
  if len(told := said(w, "lone/AGENTS.local.md")) != 1: return f"its own change is told back: {told}"
  w.disk["lone/AGENTS.local.md"] += "\nof another"; w.now += 61; w.do("await bash('x')"); w.do("await bash('y')")
  told = said(w, "lone/AGENTS.local.md")
  if len(told) != 2 or "+of another" not in told[1] or "+of mine" in told[1]: return f"another one changed it too, and the model reads {told}"
  w.do("forget([], 'in short')")
  told = said(w, "lone/AGENTS.local.md")
  if told != [w.disk["lone/AGENTS.local.md"]]: return f"after a compaction it reads {told}"
  w.do("await write('crates/furb-x/a', 'x')")
  w.do("t = await read('crates/furb-x/AGENTS.md')\nawait write(t + chr(10) + 'of mine')"); w.disk["crates/furb-x/AGENTS.md"] += "\nof mine"
  w.now += 61; w.do("await bash('x')"); w.do("await bash('y')")
  if told := [path for path in HOMES if "furb-x" in path and len(said(w, path)) != 1]: return f"two files stand in the folder, it changed one, and {told} is told again"

def later(texts, Walk):
  """The rules of a folder change where an agent only looked. One line says so once, and its next change there tells all that changed since."""
  for how in "", ", span()":
    w = tree(texts, Walk, HOMES); path = "crates/furb-x/AGENTS.md"; w.do("await bash('ls crates/furb-x')"); w.do(f"await read({path!r}{how})")
    lines = lambda: [text for name, text in w.furb.history + w.furb.inbox if name == "rules" and f"{path} changed since you read it" in text]
    for more in "one", "two":
      w.disk[path] += f"\nand {more}"; w.now += 61; w.do("await bash('x')"); w.do("await bash('y')")
      if len(lines()) != 1 or len(said(w, path)) != 1: return f"after {more} the model reads {lines()} and {said(w, path)}"
    w.do("await write('crates/furb-x/a', 'x')"); told = said(w, path)
    if len(told) != 2 or "and one" not in told[1] or "and two" not in told[1]: return f"it changes a file there and reads {told}"

def crowd(texts, Walk):
  """One program reads many files of another project at once. One line names its rules, once."""
  w = tree(texts, Walk, {"./AGENTS.md": "of this one", "/w/other/AGENTS.md": "of another", "/w/other/deep/AGENTS.md": "how deep works"})
  got = w.do("await asyncio.gather(*[read(f'/w/other/deep/f{n}') for n in range(9)])")
  told = [text for name, text in w.furb.history + w.furb.inbox if name == "rules"]
  if "\n".join(told).count("/w/other/deep/AGENTS.md") != 1 or "\n".join(told).count("/w/other/AGENTS.md") != 1: return f"nine files are read at once, and the model reads {told} and {got}"

def counts(texts, Walk):
  """A program goes over all files of rules, as to count their words: one line names them and none comes whole. Who then asks for one that the line named reads it whole."""
  w = tree(texts, Walk, HOMES); got = w.do(f"n = [len(t) for t in await asyncio.gather(*map(read, {[*HOMES]!r}))]")
  if [k for k in got if k in HOMES] or any("\n".join(said(w, "rules")).count(path) != 1 for path in HOMES): return f"its program counts, and the model reads {got}"
  if (got := w.do("await read('kits/y/CLAUDE.md')")).get("kits/y/CLAUDE.md") != "how y works" or "crates/furb-x/AGENTS.md" in got: return f"it asks for one of them and reads {got}"

def brings(texts, Walk):
  """A file names others as @path: each is read once, also when two name each other, and a name in code or of nothing is none."""
  files = {"p/CLAUDE.md": "see @how.md and `@code.md`\n```\n@fence.md\n```\n@none", "p/how.md": "how, see @deep/more.md", "p/deep/more.md": "more, see @../how.md", "p/code.md": "no", "p/fence.md": "no", "q/CLAUDE.md": "@AGENTS.md\n", "q/AGENTS.md": "of q"}
  w = tree(texts, Walk, files); got = w.do("await bash('touch x > p/a; rm q/a')")
  if (names := sorted(k for k in got if k in files)) != ["p/CLAUDE.md", "p/deep/more.md", "p/how.md", "q/AGENTS.md"]: return f"the model reads {names}"
  w.disk["p/how.md"] = "how, and no more"; w.say("ask9"); w.settle()
  if not any("It is gone" in text for text in said(w, "p/deep/more.md")): return f"nothing names deep/more.md any more, and the model reads {said(w, 'p/deep/more.md')}"

def whole(texts, Walk):
  """A long file is read whole."""
  w = tree(texts, Walk, {"long/AGENTS.md": "a rule that holds\n" * 5000}); w.do("await bash('ls long')"); got = w.do("await read('long/AGENTS.md')").get("long/AGENTS.md", "")
  if len(got) != 90_000: return f"of 90,000 characters the model reads {len(got)}"

def away(texts, Walk):
  """Others change files that an agent read and wrote. With the next message it reads the changed lines, each once, a long change by its name, and nothing of what it never saw, changed itself or of a folder."""
  long, now = "".join(f"line {n}\n" for n in range(900)), "".join(f"other {n}\n" for n in range(900))
  w = tree(texts, Walk, {"same": "1", "other": "one\ntwo\n", "left": "1", "own": "1", "new": "1", "blind": "1", "long": long, "wide": long, "dir/one": "1", "nest/deep/one": "1", "far/held": "1"})
  w.disk["nest"] = "deep/"  # as a read of that folder gives it. A look at files finds none at its name, nor right below it
  w.do("await asyncio.gather(*[read(one, span()) for one in ['same', 'other', 'left', 'dir', 'nest', 'long', 'wide']], read('blind')); await write('own', '2')")
  w.disk["own"] = "2"; del w.disk["nest"]
  w.do("await write((await read('far/held', span())).replace('1', '2'))"); w.disk["far/held"] = "2"  # it waits for a look at that folder, and its own end is no event
  if ("write", "far/held") not in w.did: return f"its write did not go out: {w.did}"
  told = lambda: "\n".join(said(w, "files"))
  def comes(after):
    w.now += after; w.say("")
    mine = lambda a: a[0] == "files" and "same" in a[2][0]
    while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply" and not mine(a)), None): w.give(found[0], w.good(found[1][0], found[1][2]))  # what else holds the reply ends first
    if any(map(mine, w.open.values())) and any(a[0] == "reply" for a in w.open.values()): return "the model is asked before the files were looked at"
    w.settle()
  if why := comes(5): return why
  if told(): return f"nobody changed a file, and it reads {told()}"
  w.do("say('so far')")
  w.disk.update({"own": "2", "other": "one\n2\n", "new": "2", "blind": "2", "long": now, "dir/one": "2"}); del w.disk["left"]
  if why := comes(5): return why
  first = told()
  if first.count("other\n@@ line 1 @@\n one\n-two\n+2") != 1: return f"it does not read the changed lines: {first}"
  if "left (gone), long (1800 lines)." not in first or "other 7" in first: return f"what is gone and what is long is not named: {first}"
  if any(one in first for one in ("same", "wide", "blind", "new", "dir", "nest", "held", "own\n")): return f"it reads of a file that it never saw or that nobody changed: {first}"
  w.disk["other"] = "one\n2\n3\n"; w.do("say('so far')"); comes(5)  # with no look between, where the past itself would show the first one as a diff
  if "-two" in (more := told()[len(first):]) or "+3" not in more: return f"the next change is told as {more}"
  so_far = told(); w.do("say('so far')"); comes(5)
  if told() != so_far: return f"it is told again: {told()[len(so_far):]}"
  w.disk["other"] = "one\n2\n4\n"; w.do("print('-3\\n+4')"); w.do("say('so far')"); comes(5)
  if told() != so_far: return f"it reads again what it reviewed as a diff: {told()[len(so_far):]}"
  w.disk.update({"wide": long.replace("line", "  line"), "own": "3"}); w.do("say('so far')"); comes(5)
  if "wide (1800 lines, in their spaces alone)" not in told()[len(so_far):]: return f"that a formatter alone went over a file is not said: {told()[len(so_far):]}"
  if "own\n@@ line 1 @@\n-2\n+3" not in told()[len(so_far):]: return f"what another one changed in a file that it made is not told: {told()[len(so_far):]}"
  so_far = told(); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('long')", 100])
  w.disk["other"] = "one\n2\n5\n"; w.now += 1801; w.settle()
  if "+5" not in told()[len(so_far):]: return f"a command ended after half an hour, and it does not read what others changed meanwhile: {told()[len(so_far):]}"

def cut(texts, Walk):
  """A compaction keeps the part that shows one file, and what others changed there since, also when that was told before, is told again with the next turn. Of a file whose part went nothing is told."""
  w = tree(texts, Walk, {"kept": "one\ntwo\n", "went": "1"})
  w.do("await read('kept', span())"); name = w.furb.history[-1][0] if w.furb.history[-1][0][:4] == "from" else next(n for n, t in [*w.furb.history, *w.furb.inbox][::-1] if "kept, 2 of 2" in t)
  w.do("await read('went', span())")
  w.disk.update({"kept": "one\n2\n", "went": "2"}); w.say(""); w.settle()
  if len(said(w, "files")) != 1: return f"before the compaction it reads {said(w, 'files')}"
  w.do(f"forget([{name!r}], 'in short')"); w.settle()
  told = "\n".join(said(w, "files"))
  if told.count("-two\n+2") != 1 or "went" in told: return f"after the compaction it reads {told!r}"

def older(texts, Walk):
  """An agent reads a file twice, others change it in between, and a compaction keeps the older of both. It reads what changed since that one, for its past shows no newer text."""
  w = tree(texts, Walk, {"twice": "one\ntwo\n"}); w.do("await read('twice', span())")
  name = next(name for name, text in w.furb.history + w.furb.inbox if "twice, 2 of 2" in text)
  w.disk["twice"] = "one\n2\n"; w.do("await read('twice', span())")
  if said(w, "files"): return f"it read the newest text itself, and is told {said(w, 'files')}"
  w.do(f"forget([{name!r}], 'in short')"); w.settle(); told = "\n".join(said(w, "files"))
  if told.count("-two\n+2") != 1: return f"its past shows the older text, and of the change it reads {told!r}"

def slow(texts, Walk):
  """A landing gives an agent its kits again on a disk so busy that no look ends. This kit looks for itself alone, and a person who speaks then waits two seconds for the model and not for the disk."""
  w = tree(texts, Walk, HOMES); w.do("pass"); w.settle(); was = {*w.open}
  for n in range(14): w.step("kit", f"one{n}", f"def verb{n}(): return {n}", {})
  if looks := [n for n in w.open if n not in was]: return f"for the kits of others it looks {len(looks)} times"
  w.now += 700
  w.step("message", "@ada", "ask9", "", "are you there?")
  if any(a[0] == "reply" for n, a in w.open.items() if n not in was): return "the model is asked before anybody looked"
  w.now += 2.1; w.step("tick")
  if not any(a[0] == "reply" for n, a in w.open.items() if n not in was): return f"a person speaks, and no model is asked while there wait {[a[0] for a in w.open.values()]}"

def crossed(texts, Walk):
  """A look is under way while the past is compacted: what the compaction let go does not come back with its answer. What an older kit kept so goes once this one comes."""
  w = tree(texts, Walk, HOMES); w.do("await write('crates/furb-x/b', 'x')"); w.do("forget([], 'in short')"); w.now += 700
  holds = lambda: sorted(name for name, _ in w.furb.history + w.furb.inbox if name in HOMES)
  w.step("message", "ada", "ask9", "", "go on")
  if not any(a[0] == "files" for a in w.open.values()): return "no look is under way"
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["forget([], 'in short')", 100]); w.settle()
  if holds(): return f"it wrote nowhere since, a look was under way, and after a compaction the model holds {holds()}"
  path = "lone/AGENTS.local.md"; w.furb._seen_ = w.furb.kits["memory"]._seen; w.furb._seen_[path] = HOMES[path]; w.furb.stays[path] = None
  w.step("kit", *w.kits["memory"][:1], w.kits["memory"][1] + "\n", *w.kits["memory"][2:]); w.now += 1.1; w.step("tick"); w.settle()
  if path in w.furb.stays: return "what an older kit kept for good stays"

def named(texts, Walk):
  """One file of the person has three names, and the agent reads it whole by itself too. It stands there once, also after a compaction."""
  text = "# of the person\n" + "a rule of the person\n" * 3
  w = tree(texts, Walk, {f"~/{top}/AGENTS.md": text for top in (".agents", ".claude", ".codex")})
  w.do("await read('~/.agents/AGENTS.md', span())"); w.step("message", "@ada", "ask9", "", "go on"); w.settle()
  w.do("forget([], 'in short')"); w.settle()
  if (n := sum(text.strip() in one for name, one in w.furb.history + w.furb.inbox if name[0] == "~")) != 1: return f"after a compaction it stands there {n} times: {[(name, one[:60]) for name, one in w.furb.history + w.furb.inbox if text.strip() in one]}"
  part = w.furb._Part("~/.codex/AGENTS.md", text); w.furb.history.append(part); w.does(w.furb._give, part, part[0], text); w.furb.stays[part[0]] = None  # as an older kit left it
  w.now += 700
  w.step("message", "@ada", "ask9", "", "go on"); w.settle(); w.do("forget([], 'in short')"); w.settle()
  if (n := sum(text.strip() in one for name, one in w.furb.history + w.furb.inbox if name[0] == "~")) != 1: return f"under two names it stands there {n} times"

def itself(texts, Walk):
  """An agent reads the rules of a folder whole by itself, before a line named them. Its change there tells them no second time, and they come whole again once a compaction took that part."""
  w = tree(texts, Walk, HOMES); w.do("await read('crates/furb-x/AGENTS.md', span())")
  w.do("await write('crates/furb-x/a.rs', 'x')")
  if (n := sum(text.count("how x works") for _, text in w.furb.history + w.furb.inbox)) != 1: return f"the rules stand there {n} times"
  w.do("forget([], 'in short')"); w.settle()
  if (n := sum(text.count("how x works") for _, text in w.furb.history + w.furb.inbox)) != 1: return f"after a compaction the rules stand there {n} times"

SCENES = {"a file of the person has a second name": linked, "many words come in a minute": seldom, "the rules of a project stand in files of another program": more, "the look below ends before that above": behind, "a copy of an agent that was not asked yet": fresh, "a person speaks during the first look": rises, "others change files that an agent has before it": away, "a compaction keeps a file that others changed": cut, "a compaction keeps the older of two reads": older, "an agent reads the rules by itself": itself, "a look ends after a compaction": crossed, "one file has several names": named, "a landing on a busy disk": slow, "a copy that finds a text under another name": twins, "a command works in a folder": commands, "the first write in a folder": first, "the first write where a look finds no rules": deeper, "what stays of the folders": lasts, "an agent owns a folder": owner, "a copy of the project for a try": tried, "a copy of one folder": part, "a build that keeps some folders": built, "several agents own the folders": shared, "a folder gets an owner while others hold its ledger": handed, "an agent begins bare": bare, "a file is for somebody else": other, "a file is for one model alone": alone, "a file changes while an agent works": works, "an agent changes a file of rules": echo, "rules change where an agent only looked": later, "many files of another project at once": crowd, "a program goes over all files of rules": counts, "a file imports others": brings, "a long file": whole,
  "rules above the working folder change": upward, "a second name comes between two looks": grows, "a rule file goes and comes back": goes, "many folders in one program": many, "a copy before the news of a change was read": copied, "a compaction before the news of a change was read": forgot,
  "an older look answers last": late, "rules outlive a compaction": forgets,
  "a file has a short path and a whole one": one_name}
