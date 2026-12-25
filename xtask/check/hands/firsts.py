from hands import Hand, W
import json

def firsts(change):
  """The first rows behind `@` hold files, folders and agents, however many agents there are, the agent to whom he writes comes after the others, and an agent that asks him before all. The count says how many names there are and that a letter finds more, and nothing of how many files the folder has."""
  h = Hand(change); h.line(agents={f"kid{n}": {"model": "opus/high"} for n in range(20)}); h.types("@"); h.step(far=1)
  asked = json.dumps({"paths": "", "to": "main"})
  def rows(): return [one[3] for one in h.own["found"]() ]
  few = rows(); h.line(seen=asked, paths=["docs/", "src/", "a.py", "b.py", "c.py", "d.py"]); h.step()
  own = h.own["found"](); first = [one[3] for one in own[:8]]
  assert few and len(few) <= 4 and {"file", "folder", "agent"} <= {*first}, f"{few}, then {first}"
  assert own[-1][0] == "main", [one[0] for one in own]
  assert "27 names   type to find more" in h.page and "4 files" not in h.page, h.page[-1500:]
  h.line(entry={"agent": "kid7", "row": 1, "cause": "created", "at": h.now[0], "said": ["ask", "room", "@people", "bool", "Shall I?", []]}); h.key("backspace"); h.step(far=1); h.types("@"); h.step()
  assert h.own["found"]()[0][0] == "kid7", h.own["found"]()[:3]

LAWS = [(firsts, None, {W: [("return first + sorted(rest, key=lambda one: one not in top)", "return [*first, *who, *rows]")]}), (firsts, None, {W: [("][:3]  # he answers", "][:0]  # he answers")]})]
