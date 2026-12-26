"""compact: while the agent chooses what stays of its past, one row says so."""
@draws("talk")
def _(below, s):
  if not (row_ := below()) or s.own or s.to != "itself" or not (past_ := re.match(r"Your past has ([\d,]+) tokens and is cut now\.", s.text)): return row_
  return column("", text(*shine("Choosing what stays"), (f"  of {past_[1]} tokens", "dim"), left=2, inset=2, cut=True))
