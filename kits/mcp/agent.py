"""mcp: servers of the Model Context Protocol. `s = await mcp("sentry")` shows its tools, and `await s.search_issues(query="is:unresolved")` calls one."""
import json, shlex

def _ask(words, given, show=None):
  asked = {"servers": settings["servers"], "given": given, "file": getattr(me, "mcp", "")}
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
  got = await _ask(["sign-in" if sign_in else "anew" if anew else "tools", server] if server else ["servers"], {}, show or span())
  return Server(server, re.findall(r"(?m)^([\w./-]+)\(", got)) if server else got

# What follows is in no text that you read at your start. await read("furb://kits/mcp/agent.py", span()) shows it.
COMMANDS = {"mcp": ""}
