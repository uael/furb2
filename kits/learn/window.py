"""learn in the window: that an agent saved what its work taught before its context is compacted, or looked for a faster way to work, and which files it changed."""

@wrap("inner")
def _(below, a, whole=False):
  said = str(a.words[2])
  lessons = re.match(r"You are ended after this\.|Your context is compacted after this\.|Your past shrinks after this\.|What did your past teach|Before your past shrinks", said)
  if not lessons and said[:11] != "Step back. ": return below
  when = "it ends" if said[:14] == "You are ended " else "compacting"
  paths = [str(p) for p in a.value or ()]
  if whole: return column(*[text((p, ""), on=f"file {p}") for p in paths]) if paths else text(("It found nothing to change." if a.value is not None else "It has not answered yet.", "dim"))
  if a.end is None: return [f"Saving what it learned before {when}" if lessons else "Looking for a faster way to work"]
  if a.error: return [f"Could not save what it learned before {when}" if lessons else "Could not look for a faster way to work"]
  if not paths: return [f"Looked for lessons to save before {when}" if lessons else "Looked for a faster way to work", ("  nothing new" if lessons else "  nothing to change", "dim")]
  return [f"Saved what it learned before {when}" if lessons else "Changed how it works, to be faster", (f"  {many(len(paths), 'file')}", "dim")]
