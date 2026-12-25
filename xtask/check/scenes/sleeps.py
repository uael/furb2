WORDS = 'say("heard")'
PLANT = '@complete("/")\ndef _(so): return []\n'

def sleeps(w):
  """A kit that is off is found behind a slash by its name and by that of each command of it, also when a file turned it off. enter turns it on and puts that command into the input."""
  w.resize(110, 40); w.until("to main +script"); w.type("go\r"); w.until("heard")
  w.type("/mcp now\r"); w.until("/mcp comes with the kit mcp, which is off"); w.type("\x15" * 2); w.rest(0.5)
  w.type("/mcp"); w.until("/mcp +Off now"); w.type("\r"); w.until("List MCP servers"); w.rest(0.5); w.type("\r"); w.until("No MCP server yet|MCP servers +\\d|Looking for your servers")
  w.until(r"(?s)\A(?!.*turning it on)"); w.rest(1); w.type("\x1b"); w.until(r"(?s)\A(?!.*esc ×)"); w.type("/config kits.web.on no\r"); w.until("kits.web.on was"); w.type("/search_w"); w.until("/search_web +Off now"); w.type("\r"); w.until("/search_web +Search the web")
