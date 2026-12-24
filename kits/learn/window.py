"""learn in the window: that an agent saved what its work taught before its context is compacted, or looked for what slows it down, and which files it changed."""

@wrap("inner")
def _(below, a, whole=False):
  said = str(a.words[2])
  lessons = re.match(r"Your context is compacted after this\.|Your past shrinks after this\.|What did your past teach|Before your past shrinks", said)
  if not lessons and said[:11] != "Step back. ": return below
  paths = [str(p) for p in a.value or ()]
  if whole: return column(*[text((p, ""), on=f"file {p}") for p in paths]) if paths else text(("It found nothing to change." if a.value is not None else "It has not answered yet.", "dim"))
  if a.end is None: return ["Saving what it learned before compacting" if lessons else "Looking for what slows it down"]
  if a.error: return ["Could not save what it learned before compacting" if lessons else "Could not look for what slows it down"]
  if not paths: return ["Looked for lessons to save before compacting" if lessons else "Looked for what slows it down", ("  nothing new" if lessons else "  nothing to change", "dim")]
  return ["Saved what it learned before compacting" if lessons else "Changed what slowed it down", (f"  {many(len(paths), 'file')}", "dim")]
