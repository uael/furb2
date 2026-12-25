from hands import Hand, W
import json

def mends(change):
  """The row of several programs says nothing of a script that failed first and ran well after its repair, and names one that nobody ran again."""
  def told(second):
    h = Hand(change)
    for command, code in ("python3 weigh.py", 2), (second, 0):
      reply = h.entry("reply", "room", "opus/high", 0, [], []); h.row += 1
      h.line(entry={"agent": "main", "row": h.row, "cause": f"reply{reply}", "at": h.now[0], "line": f"reply{reply}:1", "said": ["bash", "room", command, "", 600, "."]}); ran = h.row; h.step()
      h.entry("done", f"bash{ran}", [code, "no such file" * bool(code)], None, cause=""); h.entry("done", f"reply{reply}", [f"await bash({command!r})", 1000, {}], None, cause="")
      if code: h.own["calls"]["main", f"reply{reply}"].printed = f'Traceback (most recent call last):\n  File "reply{reply}", line 1, in <module>\nfurb.Refused: exit 2: {command}'
    h.entry("say", "room", "", "", "It says 51."); h.step(); h.rests()
    return "".join(p if isinstance(p, str) else str(p[0]) for i in h.own["items"] if (node := h.own["in_group"](i)) for p in [json.dumps(node, ensure_ascii=False)])
  assert "weigh.py failed" in (said := told("python3 other.py")), said[:900]
  assert "failed" not in (said := told("python3 weigh.py --all")), said[:900]

LAWS = [(mends, None, {W: [("if not mended(a, acts)", "if 1")]})]
