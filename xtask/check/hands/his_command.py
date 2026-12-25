from hands import Hand, K
import json, re

LINE = "/run await bash('make', ok=None, show=span())"
def said(h): return "\n".join(re.sub(r"<[^>]*>", "", json.dumps(node, ensure_ascii=False)) for i in h.own["items"] if (node := h.own["in_group"](i)))
def begins(h, line=LINE):
  """His command, with the call that it makes: their entries."""
  his = {"agent": "main", "row": (row := h.row + 1), "cause": "", "at": h.now[0], "said": ["command", "@ada", "main", line]}
  h.row += 2
  return his, {"agent": "main", "row": h.row, "cause": f"command{row}", "at": h.now[0], "line": f"command{row}:1", "said": ["bash", f"command{row}", "make", "", 600, "."]}

def runs_on(change):
  """A new window hears first what runs and then the past. An older way back in that past ends nothing that began after it."""
  h = Hand(change, ["shortcuts"])
  back = {"agent": "main", "row": 5, "cause": "", "at": h.now[0] - 60, "said": ["back", 2, "opus", ["back4"], {}]}
  h.row = 9
  his, runs = begins(h)
  h.line(open=[runs], rows={"main": 0}); h.line(past=[back, his, runs], view="main", before=0); h.step()
  assert not (a := h.own["calls"]["main", f"bash{h.row}"]).end, (a.end, a.error)
  assert "stop" in said(h), said(h)[-900:]

def stays(change):
  """What a command of his wrote stands below his line while it runs, and after a stop too, once."""
  h = Hand(change, ["shortcuts"]); his, runs = begins(h)
  h.line(entry=his); h.line(entry=runs); h.line(flow=["main", f"bash{h.row}", "one gear\ntwo gears\n"]); h.rests()
  assert "two gears" in said(h), said(h)[-900:]
  h.entry("stop", f"bash{h.row}", "@ada", cause=""); h.rests()
  assert said(h).count("two gears") == 1, said(h)[-900:]

LAWS = [(runs_on, None, {K: [('if not row or int(re.search(r"\\d+$", a.name)[0]) < row]', "]")]}), (stays, None, {K: [('.of = [*state("cut"', '.of = [] and [*state("cut"')]})]
