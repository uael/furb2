"""team in the window: a heavy command that waits for its place shows once, as he knows it. What team.py writes tells that it waits."""
SAYS = re.compile(r"\A\[waits for a place[^\n]*\]\n(\[has its place\]\n)?")

@on("line")
def _placed(said):
  for f in [said["entry"]] if "entry" in said else said.get("older") or said.get("open") or []:
    if f["said"][0] == "done" and (a := calls.get((f["agent"], f["said"][1]))) and getattr(a, "heavy", False) and isinstance(a.value, list): a.value = [a.value[0], SAYS.sub("", a.value[1]), *a.value[2:]]
    if f["said"][0] != "bash": continue
    a = calls.get((f["agent"], f"bash{f['row']}"))
    if not a or not re.search(r"/team\.py'? heavy \d", str(a.words[0])): continue
    a.words[0], a.heavy = json.loads(a.words[1])["command"], True
    was = max((b for b in calls.values() if b.agent == a.agent and b.kind == "bash" and b.words[0] == a.words[0] and not getattr(b, "heavy", False) and b.row < f["row"]), key=lambda b: b.row, default=None)
    if was: was.replaced, a.line = True, was.line

@wrap("hides")
def _twice(below, a): return below or getattr(a, "replaced", False)
