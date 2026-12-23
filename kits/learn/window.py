"""learn in the window: that an agent wrote down what its work taught, or looked for what cost the most time, and which files it changed."""

@wrap("inner")
def _(below, a, whole=False):
  said = str(a.words[2])
  sort = 1 if "A line `captured until` names " in said else 2 if said[:11] == "Step back. " else 0
  if not sort: return below
  paths = [str(p) for p in a.value or ()]
  if whole: return column(*[text((p, ""), on=f"file {p}") for p in paths]) if paths else text(("Nothing had to change." if a.value is not None else "It has not answered yet.", "dim"))
  if a.end is None: return ["Writes down what its work taught" if sort == 1 else "Looks for what cost it the most time"]
  if a.error: return ["Did not write down what its work taught" if sort == 1 else "Did not find what cost it the most time"]
  return ["Wrote down what its work taught" if sort == 1 else "Looked for what cost it the most time", (f"  {many(len(paths), 'file')}" if paths else "  nothing new" if sort == 1 else "  nothing to change", "dim")]
