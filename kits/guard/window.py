"""guard in the window: a command that waited shows once, as the one that runs in its place, and one behind a wall as the agent wrote it."""
WALLED = re.compile(r"(?s)\A.*\nexec /usr/bin/sandbox-exec [^\n]* -o pipefail -c (.*)\Z")

def _own(run):
  """The command that the agent wrote, out of the one that _walled() made of it."""
  given = re.sub(WALLED, r"\1", run)
  return given if given == run or given[:1] != "'" else given[1:-1].replace("'\"'\"'", "'")

@on("line")
def _placed(said):
  for f in [said["entry"]] if "entry" in said else said.get("past") or said.get("open") or []:
    if f["said"][0] != "bash": continue
    a = calls.get((f["agent"], f"bash{f['row']}"))
    if a and (m := re.search(r"\n# in place of (bash\d+)$", str(a.words[0]))):
      was = calls.get((a.agent, m[1]))
      a.words[0] = _own(a.words[0][:m.start()])  # the one that waited can be on no page that this window has
      if was: was.replaced, a.line = True, was.line

@wrap("hides")
def _twice(below, a): return below or getattr(a, "replaced", False) or a.kind == "bash" and bool(re.search(r"/kept\.py'? looks$", str(a.words[0])))  # its own look at a path is no command of the agent
