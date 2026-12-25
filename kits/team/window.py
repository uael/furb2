"""team in the window: a heavy command that waits for its place shows once, as he knows it. What team.py writes tells that it waits."""
SAYS = re.compile(r"\A(?:\[waits for a place[^\n]*\]\n)+(\[has its place\]\n)?|\n?\[it waited [^\n]*\]\n?\Z")

@on("line")
def _placed(said):
  for f in [said["entry"]] if "entry" in said else said.get("past") or said.get("open") or []:
    if f["said"][0] == "done" and (a := calls.get((f["agent"], f["said"][1]))) and getattr(a, "heavy", False) and isinstance(a.value, list): a.value = [a.value[0], SAYS.sub("", a.value[1]), *a.value[2:]]
    if f["said"][0] != "bash": continue
    a = calls.get((f["agent"], f"bash{f['row']}"))
    if not a or not re.search(r"/team\.py'? heavy \d", str(a.words[0])): continue
    a.words[0], a.heavy = json.loads(a.words[1])["command"], True
    was = max((b for b in calls.values() if b.agent == a.agent and b.kind == "bash" and b.words[0] == a.words[0] and not getattr(b, "heavy", False) and b.row < f["row"]), key=lambda b: b.row, default=None)
    if was: was.replaced, a.line = True, was.line

@wrap("queued")
def _queued(below, b):
  """Whether a heavy command has no place yet: then the head of its program says that it waits, and not that it runs."""
  flow = live.get((b.agent, b.name))
  return below or getattr(b, "heavy", False) and flow and flow.text.startswith("[waits for a place") and "\n[has its place]" not in flow.text and "waiting for a place"

@once
def _owns(): return {one["name"]: one.get("owns", []) for k in me.config["keys"] if k["key"] == "kits.team.experts" for one in k["value"] or []}
@wrap("purpose")
def _(below, agent):
  """An expert is there for what it owns, whatever it was asked first."""
  owns = _owns().get(agent)
  return ", ".join(owns[:3]) + f" and {len(owns) - 3} more" * (len(owns) > 3) if owns else below

@wrap("hides")
def _twice(below, a): return below or getattr(a, "replaced", False)

@wrap("inner")
def _(below, a, whole=False):
  """What an expert was asked after an hour that ended nothing."""
  if not re.match(r"You worked for \d+ minutes and ended nothing", str(a.words[2])): return below
  got = a.value if isinstance(a.value, dict) else {}
  if whole: return column(*[text((f"{name}  ", "dim"), str(got[key])) for name, key in (("Why", "cause"), ("Changed", "changed")) if got.get(key)]) if got else text(("It has not answered yet.", "dim"))
  return ["Looking for what holds it up"] if a.end is None else ["Changed what held it up"] if got else ["Could not look for what holds it up"]
