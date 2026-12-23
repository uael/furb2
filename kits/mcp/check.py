PROGRAMS = ["await mcp()", "s = await mcp('x'); await s.look(at='y')", "s = await mcp('x'); print(await s.ask('resources/list'))"]

def anew(texts, Walk):
  """A person or an agent starts a server anew by one word, and it is asked for its tools in the same call."""
  w = Walk(texts, ["mcp"])
  asked = lambda: [a[2][0] for a in w.open.values() if a[0] == "bash"]
  w.command("/mcp box anew=yes")
  if [one.rpartition("mcp.py ")[2] for one in asked()] != ["anew box"]: return f"the command asks {asked()}"
  w.command("/mcp shed")
  if [one.rpartition("mcp.py ")[2] for one in asked()] != ["anew box", "tools shed"]: return f"with no such word it asks {asked()}"

SCENES = {"a server starts anew": anew}
PLANTS = [("anew asks for the tools of the server that runs", '"anew" if anew else "tools"', '"tools"'), ("each look starts it anew", '"anew" if anew else "tools"', '"anew"')]
