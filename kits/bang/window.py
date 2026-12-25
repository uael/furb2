"""bang: `!` before a command runs it in the folder of the agent at once. It goes the way of /run, so he sees what it wrote, it ends as each command does, and the agent reads it with its next turn."""
import ast, re, types
draft = state("draft", text="", caret=0)

def line_of(said):
  """The command behind `!`, or "" for words. A message that begins with an image is no command."""
  return "" if me.may != "command" or getattr(draft, "python", False) or re.match(r"!\[[^\]\n]*\]\(", said) else said[1:].strip() if said[:1] == "!" else ""

@wrap("says")
def _(below, said):
  now_ = below or said
  if "say" not in now_ or not (line := line_of(now_["say"])): return below
  return {**{k: v for k, v in now_.items() if k != "say"}, "command": f"/run await bash({line!r}, ok=None, show=span())"}

@wrap("found")
def _(below): return [] if line_of(draft.text) else below  # `$HOME` and `@scope/name` are words of the shell behind it, so no list opens

@wrap("input")
def _(below):
  """The sign stands in the ink of what acts."""
  if not line_of(draft.text): return below
  def put(x):
    if not isinstance(x, list): return x
    return ["e", {**x[1], "inks": [[0, 1, "bold accent"], *(x[1].get("inks") or [])]}, *x[2:]] if len(x) == 4 and x[0] == "e" else [put(y) for y in x]
  return put(below)

@wrap("talk")
def _(below, i):
  """His line stands in the talk as he wrote it, and not as the Python that ran it."""
  if not below or not (m := re.fullmatch(r"/run await bash\((['\"].*), ok=None, show=span\(\)\)", i.text)): return below
  its = types.SimpleNamespace(done=False)
  def put(x):
    if not isinstance(x, (list, tuple)): return x
    if len(x) > 2 and x[0] == "t" and isinstance(x[1], dict) and x[1].get("char") and not its.done: its.done = True; return ["t", {k: v for k, v in x[1].items() if k != "char"}, [["!", "bold accent"], [ast.literal_eval(m[1]), ""]], *x[3:]]
    return [put(y) for y in x]
  return put(below)

@wrap("foot")
def _(below):
  """Enter runs it, so its key says that, and no sign that means nothing in a command stands there."""
  if me.tip or not line_of(draft.text): return below
  def put(x): return x.replace(" send ", " run it ") if isinstance(x, str) else [put(y) for y in x] if isinstance(x, (list, tuple)) else x
  below = put(below)
  if below and below[0] == "r": below[2] = [x for x in below[2] if x[0] != "t" or x[1].get("on") not in ("key type @", "key type !")]
  return below
