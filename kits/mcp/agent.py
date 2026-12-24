"""mcp: servers of the Model Context Protocol. `s = await mcp("sentry")` shows its tools, and `await s.search_issues(query="is:unresolved")` calls one."""
import json, shlex

_yes = vars(me).setdefault("brought", {})  # of the servers that this folder brings, the text of each that a person said yes to, and why each other one waits

def _ask(words, given, show=None):
  asked = {"servers": settings["servers"], "given": given, "file": getattr(me, "mcp", ""), **_yes}
  return bash(f"python3 -B {shlex.quote(settings['folder'] + '/mcp.py')} {shlex.join(words)}", json.dumps(asked), show=show)

class Server:
  """A server. Each tool is a function of its own words, and s["a-tool"] calls one whose name is no name of Python. show picks what you read of its text."""
  def __init__(self, name, tools): self.name, self.tools = name, tools
  def __repr__(self): return f"{self.name}, with {len(self.tools)} tools"
  def __getitem__(self, tool):
    if tool not in self.tools: raise Refused(f"{self.name} has no tool {tool}. It has {', '.join(self.tools) or 'none'}")
    return lambda show=None, **words: _ask(["call", self.name, tool], words, show)
  def __getattr__(self, name):
    if name[:1] == "_": raise AttributeError(name)
    return self[next((t for t in self.tools if re.sub(r"\W", "_", t) == name), name)]
  def ask(self, method, **words):
    """Any other request, such as s.ask("resources/list"), for its JSON."""
    return _ask(["ask", self.name, method], words)

async def _given(file):
  """Take the servers of a file in the form of .mcp.json, for this agent and its copies alone, such as those that an editor names. No model is asked before each was tried."""
  me.mcp = file
  tried = _ask(["given"], {})
  tried.before_reply = True
  return f'Servers for you alone. await mcp("name") shows what the tools of one take.\n{await tried}'

async def mcp(server="", show=None, sign_in=False, anew=False):
  """Connect to a server and read what its tools take, for its Server. With no name: which servers there are. sign_in opens the browser of a person. anew starts it again first, as after a change of its code."""
  await _looks()
  got = await _ask(["sign-in" if sign_in else "anew" if anew else "tools", server] if server else ["servers"], {}, show or span())
  return Server(server, re.findall(r"(?m)^([\w./-]+)\(", got)) if server else got

# What follows is in no text that you read at your start. await read("furb://kits/mcp/agent.py", span()) shows it.
COMMANDS = {"mcp": ""}

async def _looks():
  """A server that came with the folder runs only as the text to which a person said yes. When nobody can tell, none of them runs."""
  brought = json.loads(await _ask(["brought"], {}) or "{}")
  try: waits = await call("trusts", brought) if brought else {}
  except Exception as why: waits = dict.fromkeys(brought, f"nobody can tell whether a person said yes to it, so it does not run: {why}")
  _yes.update(held={name: text for name, text in brought.items() if waits.get(name) == ""}, waits={name: why for name, why in waits.items() if why})

@on("created")
async def _first(*_):
  """The person is asked at the start, once for all that waits, and by one agent."""
  if me.name != "main": return
  try: await _looks()
  except (Refused, ValueError): pass  # who wants a server reads why

@on("set")
async def _said(key="", *_):
  if key != "trust" or not _yes: return
  await _looks()
  if _yes["waits"]: await _ask(["end"], {})
