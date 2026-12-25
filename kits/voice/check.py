"""One agent speaks, one server runs for it as long as the kit is on, and who speaks knows once how."""
PROGRAMS = ["await voice()", "print(await voice())"]
COMMANDS = ["/voice", "/tell_session shop are you done?", "/in_call no"]
LINES = {"/tell_session shop are you done?": {"to": "shop", "words": "are you done?"}}
PLANTS = [
  ("no model waits ready while he speaks", '  for f in hooks["awaited"]: start(f, on)\n', "  pass\n"),
  ("an agent that speaks and cannot begin is told to nobody", '    to_inbox("voice", f"Nobody', '    lambda: ("voice", f"Nobody'),
  ("a first agent with a name of its own has no voice", 'if "by" in (getattr(me, "given", None) or {})', 'if me.name != "main"'),
  ("each new text of the kit makes one more agent that speaks", 'or getattr(me, "voice", None): return', "or False: return"),
  ("the agent that speaks goes to rest between two calls", ', "kept": True', ""),
  ("each agent of a session starts a server", "  if not _voice(): return\n  me.line, wait, told", "  me.line, wait, told"),
  ("a new text of the kit starts a second server", "await (runs or bash(", "await (bash("),
  ("an older text of the command is taken for no server", "'\"$session\" \"$PWD\" \"$furb\" ' in a.what[1][0]", "a.what[1][0].startswith(_SERVE)"),
  ("a server that ends stays away", "    await asyncio.sleep(wait)\n", "    return\n"),
  ("a server that cannot start is started without a pause", "wait = min(wait * 2, 60)", "wait = 1"),
  ("each end of a server that cannot start is told", " and str(ended) != told: ", ": "),
  ("a compaction loses how one speaks", '@on("created", "kit", "forget")\ndef _rules', '@on("created", "kit")\ndef _rules'),
  ("a voice that lives keeps to older rules", '["voice", _RULES] not in [t[:2] for t in history + inbox]', 'not in_history("voice")'),
  ("what another kit reads holds his answer", "    for a in [*_holds()]: a.before_reply = False\n", ""),
  ("another model in the settings is not taken", "if was != me.fast: model(me.fast)", "pass"),
]

def laws(walk):
  faults = [t for t in walk.furb.history + walk.furb.inbox if t[0] in ("_begin", "_rules", "_serve")]
  walk.law(not faults, "voice", "a hook fails:", faults)
  walk.law(not any(a[0] == "bash" and "voice.py" in a[2][0] for a in walk.open.values()), "voice", "an agent that is not asked to starts it")

def _begun(texts, Walk, name, *given):
  """An agent of that name to which the kit comes."""
  w = Walk(texts, []); w.step("created", name, "script", *given)
  w.comes = lambda more="", **settings: w.step("kit", "voice", texts["voice"] + more, {"model": "sonnet/low", "folder": "/kits/voice", **settings})
  w.runs = lambda kind="bash": [n for n, a in w.open.items() if a[0] == kind]
  w.reads = lambda name: [t[1] for t in w.furb.history + w.furb.inbox if t[0] == name]
  w.comes()
  return w

def speaker(texts, Walk):
  """The first agent, whatever its name, makes the one that speaks once, and no other agent does."""
  w = _begun(texts, Walk, "product")
  if [w.open[n][2] for n in w.runs("talk")] != [["voice", {"begin": {"model": "sonnet/low", "given": {"by": "product", "voice": True, "kept": True, "kit": "voice"}, "source": "", "row": 0}}]]: return f"it makes {w.open}"
  w.comes("\n# newer"); w.give(w.runs("talk")[0], "voice"); w.comes("\n# newest")
  if w.runs("talk") or w.runs(): return f"it makes one more: {w.open}"
  w = _begun(texts, Walk, "main")
  w.give(w.runs("talk")[0], None, "Refused: there is none"); w.comes("\n# newer")
  if not any("there is none" in text for text in w.reads("voice")) or len(w.runs("talk")) != 1: return f"a refusal is told as {w.reads('voice')}, and then runs {w.open}"
  w = _begun(texts, Walk, "main", {"by": "product"})
  if w.runs("talk") or w.runs(): return f"another agent begins {w.open}"

def server(texts, Walk):
  """One server runs. It comes again after each end, later each time, and what keeps it away is told once. In a `furb run` it stays away."""
  older = {**texts, "voice": texts["voice"].replace("a run has no voice", "no voice in a run")}
  w = _begun(older, Walk, "voice", {"voice": True})
  w.step("kit", "voice", texts["voice"], {"model": "sonnet/low", "folder": "/kits/voice"})
  if len(w.runs()) != 1 or not w.open[w.runs()[0]][2][0].endswith("/kits/voice/voice.py \"$session\" \"$PWD\" \"$furb\" voice"): return f"there run {w.open}"
  pauses = []
  for n in range(9):
    w.give(w.runs()[0], [1, "the voice needs uv"])
    if w.runs() or w.clock is None: return f"after its end {n} there runs {w.open}, and the clock is {w.clock}"
    pauses.append(w.clock - w.now); w.tick()
    if len(w.runs()) != 1: return f"it does not come again after its end {n}"
  if pauses != [1, 2, 4, 8, 16, 32, 60, 60, 60]: return f"it waits {pauses}"
  if len(w.reads("voice server")) != 1: return f"it is told {len(w.reads('voice server'))} times that it cannot start"
  w.give(w.runs()[0], [0, "a run has no voice"])
  if w.runs() or w.clock is not None: return "it comes again where there is no voice"

def rules(texts, Walk):
  """Who speaks reads how once, also after it forgot, and takes the model of the settings when a person changes it there."""
  w = _begun(texts, Walk, "voice", {"voice": True}); w.comes("\n# newer"); w.say("")
  w.give(w.runs("reply")[0], ["forget([], 'in short')", 100])
  if sum(text.startswith("You are the voice") for text in w.reads("voice")) != 1: return f"it reads how one speaks {len(w.reads('voice'))} times"
  w.comes(model="haiku/low")
  if [w.open[n][2] for n in w.runs("model")] != [["haiku/low"]]: return f"it takes {w.open}"
  w.comes("\n_RULES += ' And more.'")
  if [text.endswith("And more.") for text in w.reads("voice") if text.startswith("You are the voice")][-1:] != [True]: return "a voice that lives never reads how one speaks now"

def soon(texts, Walk):
  """He speaks while another kit reads files that are slow to come: the voice is asked after half a second, and not only once they are there."""
  w = _begun(texts, Walk, "voice", {"voice": True}); w.step("kit", "slow", "@on('message')\ndef _looks(*_): call('bash', 'slow', before_reply=True)", {}); w.say("")
  if w.runs("reply"): return "it is asked at once, and what is read quickly is not in its turn"
  w.now += 1; w.step("tick")
  if len(w.runs("reply")) != 1: return f"it waits for {w.open}"

def awaited(texts, Walk):
  """While a call stands the provider of the model reads that a person waits for each answer, and at its end that nobody does."""
  w = _begun(texts, Walk, "voice", {"voice": True}); w.step("kit", "model", "heard = []\n@on('awaited')\ndef _hears(on): heard.append(on)", {})
  for one in "yes", "no": w.step("command", "@ada", f"/in_call {one}")
  if (got := w.furb.kits["model"].heard) != [True, False]: return f"the provider reads {got}"

SCENES = {"a model waits ready in a call": awaited, "he waits for no other kit": soon, "the voice comes once": speaker, "the server of the voice": server, "how the voice speaks": rules}
