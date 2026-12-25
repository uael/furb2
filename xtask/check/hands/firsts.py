from hands import Hand, W
import json
HOME = "crates/furb-client/widgets/"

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

def moved(change):
  """Once an agent works in another folder, a name behind `@` is sought from there alone. A path that it had found from the folder before stood first, and enter took it."""
  h = Hand(change); h.line(agents={"main": {"folder": "harbor/docks"}}); h.types("@docks"); h.step()
  asked = json.dumps({"paths": "docks", "to": "main"}); h.line(seen=asked, paths=["../docks/"]); h.step(far=1)
  assert "../docks/" in [one[0] for one in h.own["found"]()], "the first folder is not listed"
  h.line(agents={"main": {"folder": "harbor"}}); h.step(far=1); assert not h.own["found"](), h.own["found"]()
  h.line(seen=asked, paths=["docks/"]); h.step(far=1)
  assert [one[0] for one in h.own["found"]()] == ["docks/"], h.own["found"]()

def newer(change):
  """A file that came while he wrote its name behind `@` was not in the list of a second ago: it shows with no further key, also when nothing else draws."""
  h = Hand(change); h.types("@READ"); h.step(far=1); asked = json.dumps({"paths": "READ", "to": "main"}); h.line(seen=asked, paths=[])
  asks = lambda: sum(one[0] == "send" and one[1].get("look") == asked for one in h.out)
  had = asks(); [h.step(far=0.5) for _ in range(6)]; assert had and asks() == had + 1, (had, asks())
  h.line(seen=asked, paths=["README.md"]); h.step(); assert [one[0] for one in h.own["found"]()] == ["README.md"], h.own["found"]()

LAWS = [(newer, None, {HOME + "window.py": [('or kind == "paths" and not one["got"] and me.now - me.near < 10', '')]}), (moved, None, {W: [("  if (here := (at, agents.get(view.agent, {}).get(\"folder\"))) != on_row.of", "  if (here := at) != on_row.of")]}), (moved, None, {HOME + "window.py": [('last_seen["paths"] = []; seen.update({', '({')]}), (firsts, None, {W: [("return first + sorted(rest, key=lambda one: one not in top)", "return [*first, *who, *rows]")]}), (firsts, None, {W: [("][:3]  # he answers", "][:0]  # he answers")]})]
