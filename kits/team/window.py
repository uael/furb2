"""team in the window: a heavy command that waits for its place shows once, as he knows it. What team.py writes tells that it waits."""
SAYS = re.compile(r"\A(?:\[waits for a place[^\n]*\]\n)+(\[has its place\]\n)?|\n?\[it waited [^\n]*\]\n?\Z")

def _placed(a):
  """A heavy command stands under the words that its agent wrote, and what it wrote stands without those of its wait."""
  if a.kind != "bash": return
  if re.search(r"/team\.py'? heavy \d", str(a.words[0])):
    a.words[0], a.heavy = json.loads(a.words[1])["command"], True
    was = max((b for b in calls.values() if b.agent == a.agent and b.kind == "bash" and b.words[0] == a.words[0] and not getattr(b, "heavy", False) and b.row < a.row), key=lambda b: b.row, default=None)
    if was: was.replaced, a.line = True, was.line
  if getattr(a, "heavy", False) and isinstance(a.value, list): a.value = [a.value[0], SAYS.sub("", a.value[1]), *a.value[2:]]

@on("line")
def _(said):
  for f in [said["entry"]] if "entry" in said else said.get("past") or said.get("open") or []:
    if f["said"][0] in ("bash", "done") and (a := calls.get((f["agent"], f"bash{f['row']}" if f["said"][0] == "bash" else f["said"][1]))): _placed(a)

@wrap("queued")
def _(below, b):
  """What a heavy command waits for while it has no place: the head of its program says the words before the colon in place of running, and its row those behind it."""
  flow = live.get((b.agent, b.name)) if getattr(b, "heavy", False) else None
  why = re.findall(r"(?m)^\[waits for a place: (.*)\]$", flow.text) if flow and flow.text.startswith("[waits for a place") and "\n[has its place]" not in flow.text else []
  return below or why and f"waiting for a place: {why[-1]}"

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

for a in [*calls.values()]: _placed(a)  # a project that turns this kit on gives it to a window whose calls stand there already

@lasting
def _landed(a):
  """The title of what a command brought to where all use it, by the setting `land`."""
  land = next((k["value"] for k in me.config["keys"] if k["key"] == "kits.team.land"), "")
  got = land and a.kind == "bash" and a.value and a.value[0] == 0 and re.search(re.escape(land) + r"""\s+(['"])(.+?)(?:\1|\n)""", str(a.words[0]))
  return got[2] if got else ""

@wrap("served")
def _(below, acts, before): return [title for a in acts if (title := _landed(a))] or below
