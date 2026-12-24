"""mcp: servers of the Model Context Protocol. `s = await mcp("sentry")` shows its tools, and `await s.search_issues(query="is:unresolved")` calls one."""
import json, shlex

class Server:
  """A server. Each tool is a function of its own words, and s["a-tool"] calls one whose name is no name of Python. It gives its text, whose .data holds the fields, if it has any. show picks what you read of it."""
  def __init__(self, name, tools): self.name, self.tools = name, tools
  def __repr__(self): return f"{self.name}, with {len(self.tools)} tools"
  def __getitem__(self, tool):
    if tool not in self.tools: raise _NoTool(f"{self.name} has no tool {tool}. It has {', '.join(self.tools) or 'none'}")
    return lambda show=None, **words: _ask(["call", self.name, tool], words, show)
  def about(self, tool):
    """All that the server says of one tool: before you call one that changes or sends something."""
    return _ask(["about", self.name, tool], {}, span())
  def __getattr__(self, name):
    if name[:1] == "_": raise AttributeError(name)
    return self[next((t for t in self.tools if re.sub(r"\W", "_", t) == name), name)]
  def ask(self, method, **words):
    """Any other request, such as s.ask("resources/read", uri="..") or s.ask("prompts/get", name=".."), for its text, or its JSON when it has none."""
    return _ask(["ask", self.name, method], words)

async def _given(file):
  """Take the servers of a file in the form of .mcp.json, for this agent and its copies alone, such as those that an editor names. No model is asked before each was tried."""
  me.mcp = file
  tried = _ask(["given"], {})
  tried.before_reply = True
  return f'Servers for you alone. await mcp("name") shows what the tools of one take.\n{await tried}'

async def mcp(server="", show=None, sign_in: bool = None, anew=False):
  """Connect to a server and read what its tools take, for its Server. With no name: each server that there is, and how it stands. sign_in opens the browser of a person, and sign_in=False signs out. anew starts it again first, as after a change of its code."""
  await _looks()
  if not server: return await _states(show)
  try: got = await _ask(["sign-in" if sign_in else "sign-out" if sign_in is False else "anew" if anew else "tools", server], {}, show or span())
  finally:
    if sign_in is not None or anew: await _names()
  return got if sign_in is False else Server(server, re.findall(r"(?m)^([\w./-]+)\(", got))

# What follows is in no text that you read at your start. await read("furb://kits/mcp/agent.py", span()) shows it.
COMMANDS = {"mcp": "List MCP servers and sign in. What each server gives the agent, and a page to sign in where one asks for it"}

class _NoTool(Refused, AttributeError):
  """Refused for who reads it, and an AttributeError for getattr() and hasattr(), by which others look at each name of an agent."""

WORDS = {"mcp": {"server": "server"}}
_yes = vars(me).setdefault("brought", {})  # of the servers that this folder brings, the text of each that a person said yes to, and why each other one waits

def _ask(words, given, show=None):
  """Run mcp.py. What comes has the name of its server and tool, and not that of the command, which tells nobody anything and is read again at each reply."""
  asked = {"servers": settings["servers"], "given": given, "file": getattr(me, "mcp", ""), "off": settings["off"], **_yes}
  a = bash(f"python3 -B {shlex.quote(settings['folder'] + '/mcp.py')} {shlex.join(words)}", json.dumps(asked), show=show)
  made, what, *those = a.made, *words
  said = shorten(f"{those[0]}.{those[1]}({', '.join(f'{key}={value!r:.60}' for key, value in given.items())})", 200) if what == "call" else " ".join(["mcp", what, *those])
  def named(got):
    try: out = made(got)
    except Refused as why:
      if not hasattr(why, "out"): raise
      bad = Refused(f"{said}\n{shorten(why.out.strip(), 8000)}")
      bad.out = why.out
      raise bad from None
    out.path, out.data = said, _fields(out) if what in ("call", "ask") else None
    return out
  a.made = named
  return a

def _fields(text):
  """The JSON that a result is, or that its last line is, behind the words for a reader."""
  for part in text, text.strip().rpartition("\n")[2]:
    try: got = json.loads(part)
    except ValueError: continue
    if isinstance(got, (dict, list)): return got

_STANDS = {"ready": "{} tools", "sign-in": "wants a sign-in", "failed": "did not answer", "waits": "waits for the yes of a person"}

def _rows(text):
  """The lines of `states` as an agent reads them. The window reads them as they are, each as it comes."""
  those = {one.get("name", ""): one for one in map(json.loads, (line for line in text.splitlines() if line[:1] == "{"))}
  if not those: return text or "No server is known. Name one in the setting kits.mcp.servers, or in .mcp.json of the project"
  def how(name, one):
    if not name: return one["note"]
    said = {"ready": f"{len(one.get('tools', []))} tools" + f", through {one.get('by')}" * bool(one.get("by")), "sign-in": "wants a sign-in, which a person begins with /mcp", "off": "a person turned it off",
      "waits": _yes.get("waits", {}).get(one["where"]) or "waits for the yes of a person"}.get(one["state"]) or one.get("why", one["state"])
    return f"{name}: {said} ({one['where']})"
  return "\n".join(how(*one) for one in those.items())

async def _states(show=None):
  """How each server stands, after a try of each."""
  a = _ask(["states"], {}, show or span())
  made = a.made
  a.made = lambda got: made([got[0], _rows(got[1]), *got[2:]])
  got = await a
  await _names()
  return got

async def _names():
  """An agent knows from its start which servers are there and how each stood at the last look, wherever that was. None is started for it."""
  a = _ask(["last"], {})
  a.before_reply = True
  try: those = json.loads(await a)
  except (Refused, ValueError): return
  one = lambda name, how, tools: name + (f" ({_STANDS[how].format(tools)})" if how in _STANDS else "")
  stand("mcp", f'Servers of MCP here, as each stood at the last look: {", ".join(one(name, *how) for name, how in those.items())}. `s = await mcp("name")` gives the tools of one as functions.' if those else "")

async def _looks():
  """A server that came with the folder runs only as the text to which a person said yes. When nobody can tell, none of them runs."""
  brought = json.loads(await _ask(["brought"], {}))
  try: waits = await call("trusts", brought) if brought else {}
  except Exception as why: waits = dict.fromkeys(brought, f"nobody can tell whether a person said yes to it, so it does not run: {why}")
  waits = {name: waits.get(name, "no person said yes to it yet") for name in brought}
  _yes.update(held={name: text for name, text in brought.items() if not waits[name]}, waits={name: why for name, why in waits.items() if why})

@on("created")
async def _first(*_):
  """The person is asked at the start, once for all that waits, and by one agent."""
  if getattr(me, "given", {}).get("bare"): return
  await _names()
  if getattr(me, "given", {}).get("by"): return  # the first agent, whatever its name
  try: await _looks()
  except (Refused, ValueError): pass  # who wants a server reads why

@on("set")
async def _said(key="", *_):
  if key != "trust" or not _yes: return
  before = {*_yes["waits"]}
  await _looks()
  if _yes["waits"]: await _ask(["end"], {})
  if not getattr(me, "given", {}).get("by") and before - {*_yes["waits"]}: await _states()  # he said yes, so he sees that they run
