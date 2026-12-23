"""guard in the window: a command that waited shows once, as the one that runs in its place."""

@on("line")
def _placed(said):
  for f in [said["entry"]] if "entry" in said else said.get("older") or said.get("open") or []:
    if f["said"][0] != "bash": continue
    a = calls.get((f["agent"], f"bash{f['row']}"))
    if a and (m := re.search(r"\n# in place of (bash\d+)$", str(a.words[0]))):
      was = calls.get((a.agent, m[1]))
      a.words[0] = was.words[0] if was else a.words[0][:m.start()]
      if was: was.replaced, a.line = True, was.line

@wrap("hides")
def _twice(below, a): return below or getattr(a, "replaced", False)
