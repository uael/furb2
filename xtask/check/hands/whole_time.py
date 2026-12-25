from hands import Hand, W
import json

def whole_time(change):
  """A command that began while the reply was still written takes no longer than the row of its program says."""
  h = Hand(change); reply = h.entry("reply", "room", "opus/high", 0, [], []); h.row += 1
  h.line(entry={"agent": "main", "row": h.row, "cause": f"reply{reply}", "at": h.now[0], "line": f"reply{reply}:1", "said": ["bash", "room", "cargo build", "", 600, "."]}); ran = h.row; h.step(far=7)
  h.entry("done", f"reply{reply}", ["await bash('cargo build')", 1000, {}], None, cause=""); h.step(far=2)
  h.entry("done", f"bash{ran}", [0, "built"], None, cause=""); h.entry("say", "room", "", "", "It stands."); h.step(); h.rests()
  said = "".join(json.dumps(node, ensure_ascii=False) for i in h.own["items"] if i.sort == "program" and (node := h.own["show"]("program", i)))
  assert "9s" in said and "  2s" not in said, said[-900:]

LAWS = [(whole_time, None, {W: [("min([b.at for b in those] + [a.end])", "a.end")]})]
