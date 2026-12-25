from hands import Hand, W
import json

def firsts(change):
  """The first rows behind `@` hold files, folders and agents, however many agents there are, the agent to whom he writes comes after the others, and the count tells how many of each kind stand there."""
  h = Hand(change); h.line(agents={f"kid{n}": {"model": "opus/high"} for n in range(20)}); h.types("@"); h.step(far=1)
  asked = json.dumps({"paths": "", "to": "main"})
  def rows(): return [one[3] for one in h.own["found"]() ]
  few = rows(); h.line(seen=asked, paths=["docs/", "src/", "a.py", "b.py", "c.py", "d.py"]); h.step()
  own = h.own["found"](); first = [one[3] for one in own[:8]]
  assert few and len(few) <= 4 and {"file", "folder", "agent"} <= {*first}, f"{few}, then {first}"
  assert own[-1][0] == "main", [one[0] for one in own]
  assert "1 of 27: 4 files, 2 folders, 21 agents" in h.page, h.page[-1500:]

LAWS = [(firsts, None, {W: [("return sorted([*rows, *who], key=lambda one: one not in top)", "return [*who, *rows]")]})]
