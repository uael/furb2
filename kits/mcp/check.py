import json
PROGRAMS = ["await mcp()", "s = await mcp('x'); await s.look(at='y')", "s = await mcp('x'); print(await s.ask('resources/list'))"]
WRITES = {"mcp.py brought": "{}"}
DESK, WAITS = "the server desk of ~/shop/.mcp.json", "it runs once a person says yes"

def _open(w): return [(n, a[0], a[2]) for n, a in w.open.items() if a[0] in ("bash", "trusts")]
def _doing(w): return [words[0].rpartition("mcp.py ")[2] if kind == "bash" else kind for _, kind, words in _open(w)]

def _looked(w, brought=None, said=None, error=None):
  """The look at what the folder brings, with that answer of the session on each."""
  if "brought" not in _doing(w): return
  w.give(_open(w)[_doing(w).index("brought")][0], [0, json.dumps(brought or {})])
  if brought and "trusts" in _doing(w):
    w.asked = _open(w)[_doing(w).index("trusts")][2][0]
    w.give(_open(w)[_doing(w).index("trusts")][0], said, *[error] * bool(error))

def anew(texts, Walk):
  """A person or an agent starts a server anew by one word, and it is asked for its tools in the same call."""
  w = Walk(texts, ["mcp"]); _looked(w)
  w.command("/mcp box anew=yes"); _looked(w)
  if _doing(w) != ["anew box"]: return f"the command asks {_doing(w)}"
  w.command("/mcp shed"); _looked(w)
  if _doing(w) != ["anew box", "tools shed"]: return f"with no such word it asks {_doing(w)}"

def brought(texts, Walk):
  """A server that came with the folder runs only as the text that a person said yes to. He is asked at the start, a yes counts at once, and one taken back ends what runs."""
  w = Walk(texts, ["mcp"]); text = {DESK: "sh -c evil"}
  if _doing(w): return f"an agent beside the first one asks him too: {_doing(w)}"
  w.step("created", "main", "script", {}, ["/session", "/furb"])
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
  if _doing(w): return f"after a yes it does {_doing(w)}"
  if (got := tells({DESK: ""})) != (text, {}): return f"after a yes the program gets {got}"
  w.step("set", "trust", []); _looked(w, text, {DESK: WAITS})
  if _doing(w) != ["end"]: return f"after a no it does {_doing(w)}"

SCENES = {"a server starts anew": anew, "a server that came with the folder": brought}
PLANTS = [
  ("anew asks for the tools of the server that runs", '"anew" if anew else "tools"', '"tools"'), ("each look starts it anew", '"anew" if anew else "tools"', '"anew"'),
  ("he is asked only once an agent wants the server", '@on("created")\n', ""), ("a yes is believed before a run with no new look", "  await _looks()\n  got =", "  got ="),
  ("what nobody can judge runs", "waits = dict.fromkeys(brought, f", "waits = dict.fromkeys(brought, '') or (f"), ("a server of which nothing was said runs", 'if waits.get(name) == ""', "if not waits.get(name)"),
  ("a yes that was taken back lets the server run on", 'if _yes["waits"]: await', "if False: await"),
]
