"""A kit from a repository comes, is renewed and goes, and one that an agent makes serves this session alone: its verbs, its commands and its part of the window."""
LINES = {"/make_kit tools on=no": {"name": "tools", "on": False}, "/install ada/kits kit=one": {"repository": "ada/kits", "kit": "one"}}
PROGRAMS = ["def helps(): return 1\nprint(await make_kit('tools', helps))", "print(await make_kit('tools', on=False))", "print(await install('ada/furb-kit'))", "await upgrade()", "await uninstall('kit')", "await install('ada/kits', kit='one', version='v1')"]
PLANTS = [
  ("a kit of this session runs in each session of the folder", "default = false", "default = true"),
  ("git sees what an agent makes for its session", '".gitignore": "*\\n", ', ""),
  ("a kit of the project is written over", 'if there and there.get(f"{folder}/.gitignore") != "*\\n":', "if False:"),
  ("a kit that came with furb loses its place", "if name in kits and not there:", "if False:"),
  ("a kit is on for all though it was for some", '"default" if to else "yes"', '"yes"'),
  ("code that changed reaches nobody", "  await reload()  # it ends", "  pass  # it ends"),
  ("two that change a kit at once are both refused", "        if tries == 3: raise", "        raise"),
  ("code that cannot run is given to each agent", 'compile(text, name, "exec")', "pass"),
  ("a kit that is taken back runs on", '  await config(key, "no", place="session")\n', ""),
  ("an agent goes on before the others have the kit", "  if to: await asyncio.gather(", "  if to: asyncio.gather("),
]

def makes(texts, Walk):
  """An agent makes a kit of its defs for this session, for some agents and then for all, changes it and takes it back. One that is not its own stays as it is."""
  w = Walk(texts, ["store"]); w.disk[".furb/kits/ours/kit.toml"] = "about = 'of the project'"; did = []
  w.step("ask", "ask9", "int", "work", [])
  def do(code, keep=()):
    did.clear(); was = len(w.furb.history)
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
    while found := next(((n, a) for n, a in w.open.items() if a[0] not in ("reply", *keep)), None):
      name, (kind, _, words) = found; did.append((kind, *words))
      w.give(name, True if kind == "ask" else w.good(kind, words))
    return "\n".join(text for _, text in (w.furb.history + w.furb.inbox)[was:])
  at, on = ".furb/kits/tools/", lambda value: ("config", "kits.tools.on", value, "session")
  got = do("def land(branch):\n  'Land a branch.'\n  return branch\nprint(await make_kit('tools', land))")
  if {k: v for k, v in w.disk.items() if at in k} != {at + ".gitignore": "*\n", at + "kit.toml": "about = \"What agent1 made for this session\"\ndefault = false\n", at + "agent.py": "def land(branch):\n  'Land a branch.'\n  return branch\n"}: return f"it makes {w.disk}, and reads {got}"
  if on("yes") not in did or did[-1] != ("reload",): return f"the kit is new, and there ran {did}"
  got = do("print(await make_kit('tools', 'def land(): return 2'))")
  if "return 2" not in w.disk[at + "agent.py"] or ("reload",) not in did: return f"its code changed, and there ran {did}"
  got = do("print(await make_kit('tools', 'def land(): return 2', to=['kid', me.name]))")
  if on("default") not in did or on("yes") in did or ("kit", "tools") not in did or not any(one[:2] == ("ask", "kid") and "await kit('tools')" in str(one[-1]) for one in did): return f"it is for two agents, and there ran {did}"
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["print(await make_kit('tools', 'def land(): return 2', to=['kid'])); print('gone on')", 100])
  while found := next(((n, a) for n, a in w.open.items() if a[0] not in ("reply", "ask")), None): w.give(found[0], w.good(found[1][0], found[1][2]))
  if any("gone on" in t[1] for t in w.furb.history + w.furb.inbox if t[0][:5] == "from "): return "it goes on before the other agent has the kit"
  w.give(next(n for n, a in w.open.items() if a[0] == "ask"), True)
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["me.cwd = 'src'; print(await make_kit('tools', 'def land(): return 3'))", 100]); raced = False
  while found := next(((n, a) for n, a in w.open.items() if a[0] != "reply"), None):
    if found[1][0] == "write" and not raced: w.disk[at + "agent.py"] = "def land(): return 4"; raced = True
    w.give(found[0], w.good(found[1][0], found[1][2]))
  if w.disk[at + "agent.py"] != "def land(): return 3" or not raced: return f"another agent changed it meanwhile, and there stands {w.disk[at + 'agent.py']}"
  got = do("print(await make_kit('tools', on=False))")
  if on("no") not in did: return f"it is taken back, and there ran {did}"
  for code, why in ("'ours', 'x = 1'", "is a kit of this project"), ("'store', 'x = 1'", "take another name"), ("'bad', 'def ('", "SyntaxError"), ("'none'", "give it code"), ("'none', on=False", "no kit none"):
    was = {**w.disk}; got = do(f"await make_kit({code})")
    if why not in got or w.disk != was: return f"make_kit({code}) reads {got[-300:]}"

SCENES = {"an agent makes a kit": makes}

def marks(w):
  """An agent adds a widget to the window of this session, changes it and takes it back, with no restart and with the draft in its place."""
  w.until("● script"); w.type("Mark it\r"); w.type("a draft"); w.until("MARK one"); w.until("it is there"); w.until("a draft"); w.shown("made")
  w.type("\x15" + "/run await make_kit('mark', window=mark.replace('one', 'two'))\r"); w.until("MARK two")
  w.type("\x15" + "/make_kit mark on=no\r"); w.rest(2)
  assert "MARK" not in w.text(), w.text()

WINDOWS = {"marks": ("""mark = "@wrap('foot')\\ndef _(below): return column(below, text('MARK one'))"\nawait make_kit('mark', window=mark)
say('it is ' + 'there')""", marks)}
