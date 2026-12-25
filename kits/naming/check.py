"""The first words of a person that name some work name the session once, beside the reply to them, and nothing that goes wrong there is told to the agent."""
import json, re, time
PROGRAMS = ["await rename_session('Red door')"]
COMMANDS = ["/rename_session Red door"]
LINES = {"/rename_session Red door": {"name": "Red door"}}
PLANTS = [
  ("a name is asked of the model that does the hard work", 'start_agent("naming", settings["model"]', 'start_agent("naming", ""'),
  ("a name that he gives ends with a line end", "(await _writes(name)).strip()", "await _writes(name)"),
  ("an agent names the session by its words", 'who[:1] != "@" or ', ""),
  ("what people say to each other names it", 'to[:1] == "@" or ', ""),
  ("each agent names the session", ' or "by" in getattr(me, "given", {})', ""),
  ("a session that has a name asks for one", ".code == 0:", ".code == 9:"),
  ("the name that a person gave meanwhile is lost", '_writes(name, "--made")', "_writes(name)"),
  ("a greeting is the end of it", 'elif now["last"] == text: return', 'else: now["tries"] = TRIES'),
  ("what he said meanwhile is never looked at", 'elif now["last"] == text: return', "else: return"),
  ("it asks for ever", '      now["tries"] += 1\n', ""),
  ("two are asked at once", ' and not now["asks"]', ""),
  ("a sentence is a name", "len(name) <= 48 and len(name.split()) <= 4 and ", ""),
  ("a number is a name", ' and re.search(r"[^\\W\\d_]", name)', ""),
  ("a model that fails is told as a fault", "except (Refused, TimeoutError)", "except TimeoutError"),
  ("a model that never answers holds it for good", "timeout(55)", "timeout(90000)"),
  ("a bad name is asked again with no word of why", "more + _BRIEF", "_BRIEF"),
  ("a bad name is the end of it", 'for more in "", "The last answer was no title of two to four words. ":', 'for more in [""]:'),
]

def _open(w, kind): return [name for name, call in w.open.items() if call[0] == kind]
def _hears(w, text, who="@ada", to=""): w.step("message", who, to, "", text)
def _begun(texts, Walk, *words, named=1):
  """A session whose person said these words, and whether it has a name already: 0 is yes."""
  w = Walk(texts, ["naming", "agents"])
  for text in words[:1]: _hears(w, text)
  if looks := _open(w, "bash"): w.give(looks[0], [named, ""])
  for text in words[1:]: _hears(w, text)
  return w
def _answers(w, name, error=None):
  """The agent that is asked for a name begins, answers and ends. This gives what it was asked, and the commands that came of it."""
  w.give(_open(w, "talk")[0], "naming"); [one] = _open(w, "ask"); asked = str(w.open[one][2])
  w.give(one, name, error)
  for end in [one for one in _open(w, "talk") if "end" in w.open[one][2][1]]: w.give(end, True)
  return asked, [w.open[one][2][0] for one in _open(w, "bash")]
def _asks(w): return _open(w, "talk") + _open(w, "ask") + _open(w, "bash")
def _reads(w): return [t for t in w.furb.history + w.furb.inbox if t[0][:1] != "@" and t[0] != "turn"]

def names(texts, Walk):
  w = _begun(texts, Walk, "Repair the login of the tracker")
  if not _open(w, "reply"): return "the reply to him waits for the name"
  if '"model": "cheap"' not in (one := json.dumps(w.open[_open(w, "talk")[0]][2])): return f"the name is asked by {one}"
  asked, made = _answers(w, ' "Red door." ')
  if "Repair the login" not in asked or "cheap" in asked: return f"the model is asked {asked}"
  if made != ["furb sessions rename --made \"${FURB_BY#*@}\" 'Red door'"]: return f"the name is written by {made}"
  w.give(_open(w, "bash")[0], [0, "ok"]); _hears(w, "And now the logout")
  if _asks(w) or _reads(w): return f"later words open {_asks(w)}, and the agent reads {_reads(w)}"

def greeted(texts, Walk):
  """A greeting names no work, and the next words do. Those said while it is asked count too, and it is asked five times at most."""
  w = _begun(texts, Walk, "Hello"); _, made = _answers(w, "")
  if made: return f"a greeting is named by {made}"
  _hears(w, "Repair the login"); w.give(_open(w, "bash")[0], [1, ""])
  _hears(w, "of the tracker")
  if len(_open(w, "talk")) != 1 or _open(w, "bash"): return f"two are asked at once: {_asks(w)}"
  asked, made = _answers(w, "")
  if made or len(_open(w, "talk")) != 1: return f"words that came meanwhile open {_asks(w)}"
  if "of the tracker" not in _answers(w, "")[0]: return "they are not what is asked"
  for n in range(9):
    _hears(w, f"Thanks {n}")
    for look in _open(w, "bash"): w.give(look, [1, ""])
    if _open(w, "talk"): _answers(w, "")
    elif n != 2: return f"it is asked {n + 3} times"
    else: return
  return "it is asked for ever"

def others(texts, Walk):
  for who, to in ("main@1", ""), ("@ada", "@bob"):
    w = Walk(texts, ["naming", "agents"]); _hears(w, "Repair the login", who, to)
    if _asks(w): return f"words of {who} to {to or 'the agent'} open {_asks(w)}"
  w = _begun(texts, Walk, "Repair the login", named=0)
  if _asks(w): return f"a session with a name opens {_asks(w)}"
  w = Walk(texts, ["naming", "agents"]); w.copy({"by": "agent1"}); _hears(w, "Repair the login")
  if _asks(w): return f"an agent that another one began opens {_asks(w)}"

def wrong(texts, Walk):
  """What is no title of two to four words is asked once more, and a model that fails is not."""
  for name, error in ("The person wants to repair the login of the tracker", None), ("Repair the big tracker login", None), ("42", None), (None, "no model answers"):
    w = _begun(texts, Walk, "Repair the login"); _, made = _answers(w, name, error)
    if made or _reads(w): return f"{name or error} is written by {made}, and the agent reads {_reads(w)}"
    if bool(_open(w, "talk")) == bool(error): return f"after {name or error} there is open {_asks(w)}"
    if name == "42":
      asked, made = _answers(w, "Tracker login")
      if "no title of two to four words" not in asked or len(made) != 1: return f"after a number it is asked {asked!r}, and the name is written by {made}"
    elif name and (_answers(w, name)[1] or _asks(w)): return f"after {name} twice there is open {_asks(w)}"

def slow(texts, Walk):
  w = _begun(texts, Walk, "Repair the login"); w.give(_open(w, "talk")[0], "naming"); w.now += 56; w.step("tick")
  if _open(w, "ask") or not _open(w, "talk"): return f"after 56 s there is open {_asks(w)}"

def given(texts, Walk):
  """A person asks for a name: it is written as his, and the agent reads what the session is called now."""
  w = _begun(texts, Walk, "Call this Red door", named=0)
  w.give(_open(w, "reply")[0], ["print([await rename_session('Red door')])", 100])
  if (made := [w.open[one][2][0] for one in _open(w, "bash")]) != ["furb sessions rename \"${FURB_BY#*@}\" 'Red door'"]: return f"the name is written by {made}"
  w.give(_open(w, "bash")[0], [0, "Red door\n"])
  if not any("['Red door']" in t[1] for t in _reads(w)): return f"the agent reads {_reads(w)}"

SCENES = {"a person gives the name": given, "the first work of a person names the session": names, "a greeting names nothing": greeted, "who else speaks names nothing": others, "a model that names badly": wrong, "a model that never answers": slow}

def unnamed(w):
  """A model that never answers, and one that fails, give no name, and nothing of them stands in his talk or stops the reply to him."""
  toml, script = w.base / "home/furb.toml", w.base / "home/kits/script/script.py"
  w.until("to main +script"); w.kill()
  toml.write_text(toml.read_text().replace("kits.naming.on = false\n", "") + 'kits.naming.on = true\nkits.naming.model = "script"\n')
  code = script.read_text(); assert code.count("print(json.dumps") > 2 and code.count("words = open(") == 1
  plays = lambda does: script.write_text(code.replace("words = open(", f'if "you are naming" in str(ask["history"]): {does}\nwords = open('))
  plays('print(json.dumps({"text": "print(1)"})); print(json.dumps({"done": {"used": 1000}})); sys.exit()'); w.daemon(); w.open()
  asked = lambda: len([*w.base.glob("home/sessions/*/naming*/log")])
  w.until("to main +script"); w.type("/run [await asyncio.sleep(0.1) for _ in iter(lambda: 'nam' + 'ing' in kits, True)]; print('It is', 'there')\r"); w.until("It is there")  # a kit that was just turned on hears no words from before it came
  for says in "Repair the login", "Now the logout":
    before, end = asked(), time.monotonic() + 60
    w.type(says + "\r"); w.until(f"(?s){says}.*You are welcome")
    while asked() == before: assert time.monotonic() < end, "no model is asked for a name"; w.rest(0.2)
    w.rest(15); w.shown("unnamed"); assert not re.search("naming|stopped|Stopped|cannot go on", w.text()), w.text()
    plays('raise KeyError("no name")')

WINDOWS = {"unnamed": ('say("You are welcome.")', unnamed)}
WINDOW_PLANTS = {"unnamed": ('settings["model"], [_ALONE], bare=True', 'settings["model"], bare=True', "agent.py")}
