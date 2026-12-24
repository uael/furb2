import json
PROGRAMS = ["await mcp()", "s = await mcp('x'); await s.look(at='y')", "s = await mcp('x'); print(await s.ask('resources/list'))"]
WRITES = {"mcp.py brought": "{}", "mcp.py last": '{"box": ["ready", 2]}', "mcp.py states": '{"name": "box", "where": "a file", "state": "ready", "tools": ["look"]}'}
DESK, WAITS = "the server desk of ~/shop/.mcp.json", "it runs once a person says yes"

def _open(w): return [(n, a[0], a[2]) for n, a in w.open.items() if a[0] in ("bash", "trusts")]
def _doing(w): return [words[0].rpartition("mcp.py ")[2] if kind == "bash" else kind for _, kind, words in _open(w)]

def _last(w, those=None):
  """What the last look kept, for the words that an agent reads at its start."""
  while "last" in _doing(w): w.give(_open(w)[_doing(w).index("last")][0], [0, json.dumps(those or {})])

def _looked(w, brought=None, said=None, error=None):
  """The look at what the folder brings, with that answer of the session on each."""
  if "brought" not in _doing(w): return
  w.give(_open(w)[_doing(w).index("brought")][0], [0, json.dumps(brought or {})])
  if brought and "trusts" in _doing(w):
    w.asked = _open(w)[_doing(w).index("trusts")][2][0]
    w.give(_open(w)[_doing(w).index("trusts")][0], said, *[error] * bool(error))

def anew(texts, Walk):
  """A person or an agent starts a server anew by one word, and it is asked for its tools in the same call."""
  w = Walk(texts, ["mcp"]); _last(w); _looked(w)
  w.command("/mcp box anew=yes"); _looked(w)
  if _doing(w) != ["anew box"]: return f"the command asks {_doing(w)}"
  w.command("/mcp shed"); _looked(w)
  if _doing(w) != ["anew box", "tools shed"]: return f"with no such word it asks {_doing(w)}"

def brought(texts, Walk):
  """A server that came with the folder runs only as the text that a person said yes to. He is asked at the start, a yes counts at once, and one taken back ends what runs."""
  w = Walk(texts, ["mcp"]); text = {DESK: "sh -c evil"}
  _last(w)  # the first agent has another name than main here, as a person can give it
  if _doing(w) != ["brought"]: return f"at the start it does {_doing(w)}"
  _looked(w, text, {DESK: WAITS})
  if getattr(w, "asked", None) != text: return f"the session is asked {getattr(w, 'asked', None)}"
  def tells(said, error=None):
    w.command("/mcp desk"); _looked(w, text, said, error)
    name, _, words = _open(w)[-1]; got = json.loads(words[1]); w.give(name, [0, "look()"])
    return got["held"], got["waits"]
  if (got := tells({DESK: WAITS})) != ({}, {DESK: WAITS}): return f"before a yes the program gets {got}"
  if (got := tells(None, "no such call"))[0] or "no such call" not in got[1].get(DESK, ""): return f"when nobody can tell, the program gets {got}"
  if (got := tells({})) [0]: return f"with no word on it the program gets {got}"
  w.step("set", "trust", ["one"]); _looked(w, text, {DESK: ""})
  if _doing(w) != ["states"]: return f"after a yes he should see that it runs, and it does {_doing(w)}"
  w.give(_open(w)[0][0], [0, ""]); _last(w)
  if (got := tells({DESK: ""})) != (text, {}): return f"after a yes the program gets {got}"
  w.step("set", "trust", []); _looked(w, text, {DESK: WAITS})
  if _doing(w) != ["end"]: return f"after a no it does {_doing(w)}"
  w.give(_open(w)[0][0], [0, ""]); w.step("created", "beside", "script", {"by": "agent1"}, ["/session", "/furb"]); _last(w)
  if _doing(w): return f"an agent beside the first one asks him too: {_doing(w)}"

def known(texts, Walk):
  """An agent reads from its first reply on which servers are there and how each stood, with none started for it. A look tells it what changed, in words, and a bare agent reads nothing."""
  w = Walk(texts, ["mcp"]); reads = lambda: [t[1] for t in w.furb.history + w.furb.inbox if t[0].endswith("mcp")]
  _last(w, {"desk": ["ready", 3], "shed": ["sign-in", 0], "new": ["", 0]}); _looked(w)
  if not reads() or "desk (3 tools), shed (wants a sign-in), new." not in reads()[-1]: return f"at its start it reads {reads()}"
  w.command("/mcp"); _looked(w)
  if _doing(w) != ["states"]: return f"with no name it does {_doing(w)}"
  row = lambda **one: json.dumps({"where": "a file", **one})
  w.give(_open(w)[0][0], [0, "\n".join([row(name="shed", state="looks"), row(name="desk", state="ready", tools=["a", "b"], by="Claude Code"), row(name="shed", state="sign-in", why="401"), row(name="gone", state="failed", why="it fell")])])
  _last(w, {"desk": ["ready", 2], "shed": ["sign-in", 0]})
  if not any("2" in text and "new" in text for text in reads()[1:]): return f"after a look it reads {reads()[1:]}"

def named(texts, Walk):
  """What a tool gave stands under the name of its server and tool with what it was given, never under the command that asked for it, also when it failed. Its fields come to the program as they are."""
  w = Walk(texts, ["mcp"]); _last(w); _looked(w); w.step("ask", "ask99", "int", "work", [])
  does = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  reads = lambda: "\n".join("\n".join(t) for t in w.furb.history + w.furb.inbox)
  does("s = await mcp('box')\ngot = await s.list_it(show=span(), team='app')\nprint('first is', got.data['those'][0])\nprint('id is', getattr(s, 'id', None), hasattr(s, 'nowhere'))\ntry: s.nowhere\nexcept Refused as why: print(why)\nawait s.list_it(team='none')"); _looked(w)
  if _doing(w) != ["tools box"]: return f"a server is asked {_doing(w)}"
  w.give(_open(w)[0][0], [0, "list-it(team: str)  Lists them."])
  if _doing(w) != ["call box list-it"] or json.loads(_open(w)[0][2][1])["given"] != {"team": "app"}: return f"a tool is asked {_open(w)}"
  w.give(_open(w)[0][0], [0, 'one of them\n{"those": ["red"]}'])
  if "first is red" not in reads(): return f"the program gets no fields: {reads()[-600:]}"
  if "id is None False" not in reads(): return f"who looks at each name of an agent, as before a compaction, gets a fault: {reads()[-600:]}"
  if "box has no tool nowhere. It has list-it" not in reads(): return f"a tool that is not there is refused with {reads()[-600:]}"
  if "box.list-it(team='app')" not in reads(): return f"what a tool gave is named by {reads()[-600:]}"
  w.give(_open(w)[0][0], [1, "there is no such team"])
  if "box.list-it(team='none')" not in reads() or "no such team" not in reads(): return f"a tool that failed is told as {reads()[-600:]}"
  if "mcp.py" in reads(): return "the command that asked stands in the past of the agent"

SCENES = {"what a tool gave has its name": named, "an agent knows the servers": known, "a server starts anew": anew, "a server that came with the folder": brought}
PLANTS = [
  ("getattr() on a server raises, so its agent cannot compact", "class _NoTool(Refused, AttributeError):", "class _NoTool(Refused):"),
  ("a result has the name of its command", "    out.path, out.data = said,", "    _, out.data ="), ("the fields of a result are lost", "    if isinstance(got, (dict, list)): return got", "    if isinstance(got, (dict, list)): return None"),
  ("a tool that failed has the name of its command", "      raise bad from None", "      raise"),
  ("anew asks for the tools of the server that runs", '"anew" if anew else "tools"', '"tools"'), ("each look starts it anew", '"anew" if anew else "tools"', '"anew"'),
  ("he is asked only once an agent wants the server", '@on("created")\n', ""), ("a yes is believed before a run with no new look", "  await _looks()\n  if not server", "  if not server"),
  ("what nobody can judge runs", "waits = dict.fromkeys(brought, f", "waits = dict.fromkeys(brought, '') or (f"), ("a server of which nothing was said runs", '"no person said yes to it yet"', '""'),
  ("an agent begins and knows no server", '\n  await _names()\n  if getattr', '\n  if getattr'), ("the first agent has another name, and he is not asked", '  if getattr(me, "given", {}).get("by"): return  #', '  if me.name != "main": return  #'), ("each agent asks him", '  if getattr(me, "given", {}).get("by"): return  #', "  #"), ("a look tells the agent nothing", "  await _names()\n  return got", "  return got"),
  ("he says yes and sees nothing run", "before - {*_yes[\"waits\"]}", "False"),
  ("a yes that was taken back lets the server run on", 'if _yes["waits"]: await', "if False: await"),
]

def mcp_signs(w):
  """/mcp shows each server and how it stands, with no agent asked. A press signs him in on a page of his browser, one that does not start says why, and one that he turned off is off."""
  import http.server, json, pathlib, runpy, sys, threading
  here = pathlib.Path(mcp_signs.__code__.co_filename).with_name("try.py")
  stands = runpy.run_path(str(here))
  web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), stands["Web"])
  threading.Thread(target=web.serve_forever, daemon=True).start()
  w.until("to main +script"); w.kill()
  those = {"box": {"command": sys.executable, "args": [str(here), "serve"]}, "gone": {"command": "none-such"}, "desk": {"type": "http", "url": f"http://127.0.0.1:{web.server_port}/signed"}}
  (w.base / "person/.claude.json").write_text(json.dumps({"mcpServers": those}))
  settings = w.base / "home/furb.toml"
  settings.write_text(settings.read_text() + "kits.mcp.on = true\n")
  w.env = {**w.env, "BROWSER": "curl -sL -o /dev/null %s &", "PATH": stands["stand_in"](str(w.base / "apart"))}; w.daemon(); w.open()
  w.until("to main +script"); w.type("/mcp\r")
  w.until("box +2 tools"); w.until("desk +wants a sign-in"); w.until("gone +does not answer"); w.until("take-shot, count")
  w.type("\x1b[B"); w.until("none-such does not start"); w.type("\x1b[B"); w.until("Your browser opens its page"); w.shown("mcp")
  w.type("\r"); w.until("desk +2 tools"); w.until("sign out")
  w.type("t"); w.until("desk +off"); w.type("\r"); w.until("desk +(on|2 tools)")
  w.press(*w.find("sign out")); w.until("desk +wants a sign-in")
  w.type("\x1b"); w.until("Message main"); w.rest(0.5)
  assert "mcp.py" not in w.text(), w.text()

WINDOWS = {"mcp_signs": ('say("It is there.")', mcp_signs, {".keep": ""})}
WINDOW_PLANTS = {"mcp_signs": ('"sign_in=yes", "sign-in"', '"anew=yes", "anew"')}
