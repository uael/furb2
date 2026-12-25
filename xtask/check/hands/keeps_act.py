import json
from hands import Hand

def keeps_act(change, kits=("tasks",)):
  """The chosen act of an open task stays chosen when an agent takes the task up and one act above it goes, so enter on "It is done" never drops it."""
  h = Hand(change, kits); tasks = [{"id": f"t{n}", "title": f"Door {n}", "words": ["his words"], "at": 5, "changed": n, "agent": "main"} for n in range(3)]
  def told(those):
    for key in {c[1]["look"] for c in h.out if c[0] == "send" and "files" in str(c[1].get("look"))}: h.line(seen=key, files=[[".furb/tasks.jsonl", "".join(json.dumps(one) + "\n" for one in those)]])
    h.step(far=1)
  lit = lambda: h.own["dialogs"][-1].lit()
  h.types("/tasks"); h.key("enter"); h.step(far=1); told(tasks); told(tasks); view = h.own["dialogs"][-1]
  h.key("down"); was = view.rows()[lit()]["id"]; h.step(far=11); told([*tasks, {**tasks[0], "id": "t9", "changed": 99}]); assert view.rows()[0]["id"] == "t9" and view.rows()[lit()]["id"] == was, (was, view.rows()[lit()]["id"])
  h.key("enter", "down"); rows = view.rows(); assert [rows[0][0], rows[lit()][0]] == ["Work on it now", "It is done"], [one[0] for one in rows]
  h.entry("ask", "room", "main", "str", "Door 1: take it", []); h.step(); assert view.rows()[0][0] == "It is done", [one[0] for one in view.rows()]
  h.key("enter"); assert [s.get("command") for s in h.sent][-1:] == ["/end_task " + was], h.sent

LAWS = [(keeps_act, None, {"kits/tasks/window.py": [("those_.index(own.lit) if own.lit in those_ else own.pick", "own.pick")]})]
