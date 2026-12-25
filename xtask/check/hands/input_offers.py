from hands import Hand, W
import json

KIT = "kits/shortcuts/window.py"

def quotes_what_was_said(change):
  """/quote offers what an agent said to him, and neither what his own command gave nor what a message for after the work was answered with."""
  h = Hand(change, ("shortcuts",)); h.entry("say", "room", "", "", "Paint the door."); h.step()
  for line, gave in ("/run await bash('wc')", "$ wc, 4 orders"), ("/queue oil it", "done"):
    row = h.entry("command", "@ada", line, cause=""); h.entry("say", "room", "", f"command{row}", gave)
  h.entry("say", "room", "", "", "Sand the wall."); h.step()
  h.types("/quote"); h.key("enter"); h.step(); assert "points of main" in h.page, h.page[-900:]
  seen = []
  for _ in range(4):
    seen.append(next(one for one in ("$ wc, 4 orders", "done", "Paint the door.", "Sand the wall.") if f'["{one}", "bold"]' in h.page)); h.key("left"); h.step()
  assert seen == ["Sand the wall.", "Paint the door.", "Paint the door.", "Paint the door."], seen

def finds_each_picture(change):
  """:umb finds the umbrella with rain, one that is a letter by itself comes with the sign that makes it a picture, and what is no picture is not offered."""
  h = Hand(change, ("shortcuts",)); found = lambda word: [one[0] for one in h.own["found"]()] if not h.key("ctrl+u") and not h.types(word) else 0
  got = found(":umb"); assert {"\u2614", "\u2602\ufe0f", "\U0001f302"} <= {*got}, got
  for word, sign in (":heart", "\u2764\ufe0f"), (":warning", "\u26a0\ufe0f"), (":airplane", "\u2708\ufe0f"), (":rocket", "\U0001f680"): assert sign in found(word), (word, found(word))
  for word in ":hexagram", ":digit": assert not found(word), found(word)

def leaves_it_for_later(change):
  """While the agent works and he writes, the foot names the key that leaves the message for after the work, also in a window of 110 columns with the side in it."""
  h = Hand(change, ("shortcuts",)); h.step(["size", 110, 38]); h.line(commands={"main": [{"name": "queue", "kit": "shortcuts", "label": "", "about": "Leave it.", "words": [{"name": "message", "type": "text", "must": True}]}]})
  reply = h.entry("reply", "room", "opus/high", 0, [], []); h.row += 1
  h.line(entry={"agent": "main", "row": h.row, "cause": f"reply{reply}", "at": h.now[0], "line": f"reply{reply}:1", "said": ["bash", "room", "sleep 40", "", 600, "."]}); h.types("Bring the umbrella"); h.rests()
  foot = json.dumps(h.own["show"]("foot"), ensure_ascii=False); places = [foot.find(word) for word in ('" send', "after the work", "new line")]
  assert -1 not in places and places == sorted(places), foot

LAWS = [(quotes_what_was_said, None, {KIT: [('not getattr(i, "answers", False) and i.to in', "i.to in")]}), (finds_each_picture, None, {KIT: [("range(0x20000)", "range(0x1f300, 0x20000)")]}), (leaves_it_for_later, None, {W: [("*sends_, *writes_[1:]", "*writes_[1:]")]})]
