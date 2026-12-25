"""compact in the window: that a context was compacted, by how much, and the summary that its agent works from."""
def thousands(n): return f"{n / 1000:.1f}k" if n < 10_000 else f"{n / 1000:.0f}k"

@once
def limits(): return {k["key"][13:]: k["value"] for k in me.config["keys"] if k["key"][:13] == "kits.compact."}
@widget("compacts at")
def _(model, window):
  """At how many tokens an agent with this model compacts by itself, as _most() of agent.py reckons it."""
  own = [one for one in limits().get("limits") or [] if one.get("limit") and any(fnmatch.fnmatchcase(model, one.get("name", "") + end) for end in ("", "/*"))]
  return min(max(own, key=lambda one: len(one["name"]))["limit"] if own else limits().get("limit") or 250_000, 0.6 * window)

@on("line")
def _(said):
  """A past that was cut with no question, by the agent itself or since the model took no more of it."""
  for f in [said["entry"]] if "entry" in said else said.get("past") or ():
    match f["said"]:
      case ["forget", by, _, text, *_] if by or text[:12] == "The request ":
        if not (by or "").startswith("command"): put("note", f["at"], f"{f['agent']}.{f['row']}", f["agent"], text="The context was too long for the model. Only its newest part was kept." if text[:12] == "The request " else "Compacted the context", style="dim", parts=True)

def mine(a): return "'keep'" in str(a.words[1]) and "'know'" in str(a.words[1])

NEAR = 1000  # rows
def answered(agent, rows):
  """What the first of these rows that asked a model says of how much it read. A row that is not near is not known here, and all of them, some 60,000, ended the sandbox."""
  return next((one.value[1] for r in rows[:NEAR] if (one := calls.get((agent, f"reply{r}"))) and one.value and one.value[1]), 0)

def sizes(a):
  """How long the past was before a choice and after it, in tokens, and the parts that stay word for word. The later size comes with the next answer of the model."""
  if hasattr(a, "sizes"): return a.sizes
  row, last = int(a.name[3:]), me.last.get(a.agent, 0)
  cut = next((r for r in range(row, last + 1)[:NEAR] if (a.agent, f"forget{r}") in calls), None) if a.value else None
  if a.value and not cut: return 0, 0, []
  got = answered(a.agent, range(cut or row, 0, -1)), answered(a.agent, range(cut, last + 1)) if cut else 0, calls[a.agent, f"forget{cut}"].words[0] if cut else []
  if got[1]: a.sizes = got
  return got

@wrap("parts")
def _(below, a): return below or mine(a) and bool(a.value)

@wrap("inner")
def _(below, a, whole=False):
  if not mine(a): return below
  had, has, stay = sizes(a)
  if not whole:
    size = [(f"  {thousands(had)} to {thousands(has)} tokens" if has else f"  {thousands(had)} tokens{' before' * bool(a.value)}", "dim")] * bool(had and (a.value or a.end is None))  # until its end is known here, no size is said
    return ["Compacting the context" if a.end is None else "Could not compact the context" if a.error else "Compacted the context", *size]
  if not a.value: return text((str(a.words[2]), "dim"), most=12)
  kept = [name for name in a.value["keep"] if name in stay]
  return column(text(("Summary", "bold")), markdown(str(a.value["know"])), "",
    text((f"{many(len(kept), 'part')} {'was' if len(kept) == 1 else 'were'} kept word for word.", "dim")) if kept else None, text(("The agent works from this summary now. You can still read everything above.", "dim")))
known_as("compact", "summarize")
