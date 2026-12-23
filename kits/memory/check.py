"""What a model reads holds the memory of each folder at its newest text, whole once and then by what changed: its AGENTS.md, or else its
CLAUDE.md, by their exact names, and no text that it holds already under another name."""
PROGRAMS = ["read('src/a.rs')", "await write((await read('src/deep/b.rs')).append('x'))", "write('c.rs', 'c')", "forget(['./AGENTS.md'], 'in short')"]
PLANTS = [
  ("a copy holds for read what only its source was told", "history): held[path] = old", "history): pass"),
  ("a compaction loses the rules", '"message", "forget")', '"message")'),
  ("a copy trusts what it never read", "    if not in_history(path): del held[path]\n", "    pass\n"),
  ("a compaction keeps a text and loses its change", '"from " * bool(old)', '"new " * bool(old)'),
  ("the rules are told twice", "if new != old and (old or", "if (old or"),
  ("CLAUDE.md is not read", '"CLAUDE", ', ""),
  ("CLAUDE.md is told beside AGENTS.md", 'path.replace("CLAUDE.", "AGENTS.")', "path"),
  ("a name in another case counts", 'path + "*"', "path"),
  ("a name that only begins so counts", "for path in places if path in there", "for path in there"),
  ("the rules of a person for each folder are lost", ', "~/.claude"', ""),
  ("one text is told under two names", "new not in held.values()", "True"),
  ("a text is taken as held while the one that gave it changes", "[*held, *paths]", "paths"),
  ("an older look answers after a newer one, and its texts win", " and mine > last.get(path, 0)", ""),
  ("a file that goes between the two looks is a fault", "seen.get(path)", "seen[path]"),
]

def stands(at):
  """The files at a rule. Each rule changes texts, takes one name away and brings another."""
  text = lambda of, rule=at: f"rule {rule} of {of}\nand one that stays"
  return {
    "~/.agents/agents.md": "rule in another case", "~/.agents/CLAUDE.md": text("a twin", (at + 1) // 2), "~/.claude/CLAUDE.md": text("a twin", at // 2),
    "~/.claude/CLAUDE.local.md": text("one that waits"), "./AGENTS.md": text("."), "./CLAUDE.md": "rule beside AGENTS.md", "./AGENTS.md.old": "rule of a copy", "./CLAUDE.local.md": text("this machine"),
    "src/AGENTS.md": text("src"), "src/deep/AGENTS.md": text("src", 0),
  } | ({"~/.agents/AGENTS.local.md": text("this machine")} if at else {"~/.claude/AGENTS.local.md": text("one that goes")})

def files(walk):
  """A disk that ignores the case of a name: a path with no star opens a file in any case."""
  names = [name for kind, _, words in walk.open.values() if kind == "files" for name in words[0] if "GENTS" in name or "LAUDE" in name]
  if names: walk.looked = {walk.rule} | (set() if "*" in names[0] else getattr(walk, "looked", set()))
  found = stands(walk.rule)
  return found | {name: found[path] for name in names if "*" not in name for path in found if path.lower() == name.lower()}

def judge(walk, at):
  """What the model knows is worked out from its turns alone."""
  texts, knows, law, tops = stands(at), {}, walk.law, [*map(str, walk.furb.me.memory[2] if hasattr(walk.furb.me, "memory") else getattr(walk.furb.me, "tops", getattr(walk.furb.me, "been", [])))]
  for name, text in walk.furb.history:
    path = name.removeprefix("from ")
    if path not in texts and path not in stands(0) and path not in stands(1) and "AGENTS.md" not in path: continue
    if text.startswith("rule"): law(path not in knows, "rules", path, "stands whole twice"); knows[path] = text
    elif path in knows:
      lines = text.split("\n")
      new = "\n".join([x[1:] for x in lines if x[:1] == "+" and x[:3] != "+++"] + [x for x in knows[path].split("\n") if f"-{x}" not in lines])
      law(new != knows[path], "twice", path, "is told with no change"); knows[path] = new
  must = ["~/.agents/CLAUDE.md", "~/.claude/CLAUDE.md", "./AGENTS.md", "./CLAUDE.local.md", "~/.claude/CLAUDE.local.md" if at else "~/.claude/AGENTS.local.md"]
  must += ["~/.agents/AGENTS.local.md"] * (at > 0) + [f"{top}/AGENTS.md" for top in ("src", "src/deep") if top in tops]
  law({"./CLAUDE.local.md", "~/.agents/AGENTS.local.md"} - {*knows}, "once", "one text is told under both names", [*knows])
  law(all(name != "look" for name, _ in walk.furb.history), "fault", [t for t in walk.furb.history if t[0] == "look"])
  for path in must: law(texts[path] in knows.values(), "newest", path, "is not known at", at, knows)
  for path in ["./CLAUDE.md", "./AGENTS.md.old", "~/.agents/agents.md", "~/.agents/AGENTS.md"] + ["~/.claude/CLAUDE.md", "~/.claude/CLAUDE.local.md", "src/deep/AGENTS.md"] * (walk.rule == 0): law(path not in knows, "never", path, "is told")

def asked(walk):
  """The files may change between the two looks of the kit. Then its next look counts."""
  if len(getattr(walk, "looked", ())) == 1: judge(walk, *walk.looked)

def finish(walk): judge(walk, walk.rule)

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

def forgets(texts, Walk):
  """An agent that forgets its past and goes on in the same step reads the rules again, though nobody spoke since."""
  w = Walk(texts, ["memory"])
  def settle():
    while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None): w.give(found[0], w.good(found[1][0], found[1][2]))
  w.say(""); settle()
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["forget([], 'in short')\nprint('and on')", 100]); settle()
  judge(w, w.rule)

def copied(texts, Walk):
  """A change that waits for the next turn of an agent is not read yet. A copy that begins there reads it too."""
  w = Walk(texts, ["memory"])
  def settle():
    while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None): w.give(found[0], w.good(found[1][0], found[1][2]))
  w.say(""); settle()  # a reply is asked, so its model reads the rules
  w.rule = 1; w.say(""); settle()
  if not any(name == "from ./AGENTS.md" for name, _ in w.furb.inbox): return f"no change waits for the next turn: {w.furb.inbox}"
  w.copy(); settle(); w.say(""); settle()
  judge(w, 1)

SCENES = {"a copy reads what its source had not read": copied, "an older look answers last": late, "rules outlive a compaction": forgets}
