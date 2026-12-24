WORDS = 'say("heard")'
PLANT = '@complete("/")\ndef _(so): return []\n'

def sleeps(w):
  """A kit that is off is found behind a slash by its name, and enter turns it on and puts its command into the input."""
  w.resize(110, 40); w.until("to main +script"); w.type("go\r"); w.until("heard")
  w.type("/mcp"); w.until("/mcp +Off now"); w.type("\r"); w.until("List MCP servers"); w.rest(0.5); w.type("\r"); w.until("No MCP server yet|MCP servers +\\d|Looking for your servers")
