"""What the one row of finished work says that it was for: counts alone look alike, so he finds no work by them."""
from hands import Hand, W
import json, re

GIT, TEAM, AGENTS = (f"kits/{name}/window.py" for name in ("git", "team", "agents"))
def plain(node): return "".join(re.findall(r'\["((?:[^"\\]|\\.)*)", "', json.dumps(node, ensure_ascii=False)))
def opens(change, *kits):
  h = Hand(change, kits); h.own["me"].whole = h.own["me"].known = True; h.step(["size", 170, 40])
  return h
def ran(h, command, by="room", code=0):
  """One program of a command, which ended a minute ago."""
  reply = h.entry("reply", by, "opus/high", 0, [], []); h.row += 1; name = f"bash{h.row}"
  h.line(entry={"agent": "main", "row": h.row, "cause": f"reply{reply}", "at": h.now[0], "line": f"reply{reply}:1", "said": ["bash", by, command, "", 600, "."]}); h.step(far=30)
  h.entry("done", name, [code, ""], None, cause=""); h.entry("done", f"reply{reply}", [f"await bash({command!r})", 1000, {}], None, cause=""); h.step(far=60)
def rows(h): h.rests(); return [plain(h.own["in_group"](i)) for i in h.own["items"] if i.key in h.own["gathers"]()[0]]
def says(h, words): h.entry("say", "room", "", "", words); h.step()

def lands(change):
  """Work that ended in a commit or a landing says its title, the last one of several, and a landing before the commits in it. One that failed, or a commit of one word, stays with its counts."""
  h = opens(change, "git", "team"); h.line(config={"keys": [{"key": "kits.team.land", "type": "text", "value": "make land", "default": "", "about": "", "title": "", "fields": [], "file": None, "from": None}], "wrong": []})
  ran(h, "git commit -m 'The hinge turns'"); ran(h, "git add a.py && git commit -qm 'The door closes by itself'"); says(h, "One.")
  ran(h, "git commit -m 'The bell rings once'"); ran(h, 'make land "The lamp goes out at night" a.py'); says(h, "Two.")
  ran(h, "make land 'It never came' a.py", code=1); ran(h, "git commit -m 'Too soon'", code=1); ran(h, "git commit -m Work"); ran(h, "git merge x && git commit -m 'Merge main'"); says(h, "Three.")
  one, two, three = rows(h)
  assert "The door closes by itself and 1 more  ran 2 commands" in one, one
  assert "The lamp goes out at night  ran 2 commands" in two, two
  assert "Ran 4 commands" in three and "never" not in three and "soon" not in three and "Merge" not in three, three

def serves(change):
  """Work that went back to an older question says which one, once: neither right below the question nor below more work for it."""
  h = opens(change, "agents"); h.line(agents={"bob": {"model": "opus/high"}})
  asked = "ask7000"; h.entry("ask", asked, "str", "Does the lock hold in rain? Look at each door.", [], "bob", cause="")
  for words, by in ("I looked.", asked), ("The lamp stands.", "room"), ("More.", asked), ("Dry.", asked): ran(h, "make test", by); ran(h, "make lamp", by); says(h, words)
  got = rows(h)
  assert ["Does the lock hold in rain?  ran" in row for row in got] == [False, False, True, False], got

LAWS = [(lands, None, {GIT: [("(title := _commits(a))] or below", "(title := '')] or below")]}), (lands, None, {TEAM: [("(title := _landed(a))] or below", "(title := '')] or below")]}), (lands, None, {GIT: [("a.value[0] == 0", "a.value")]}),
  (serves, None, {AGENTS: [("id(before) == id(acts) or ", "")]}), (serves, None, {W: [("  if aims: counts", "  if 0: counts")]})]
