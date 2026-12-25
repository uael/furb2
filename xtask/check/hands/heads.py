from hands import Hand, W
import json, re

def plain(node): return "".join(re.findall(r'\["([^"]*)"', json.dumps(node, ensure_ascii=False)))
def talk(h, words): return next(i for i in h.own["items"] if i.sort == "talk" and words in i.text)

def one_head(change):
  """Each message of a talk with more than one agent begins with a gap, the name of who speaks and its hour in one row, on the page of each agent. A long answer of the first one had none, so another agent seemed to go on, and on the page of an agent an hour stood alone in a row. With one agent alone no name stands there."""
  h = Hand(change); h.line(agents={"kid": {"model": "opus/high"}})
  def says(who, words): h.line(entry={"agent": who, "row": 1 + len(h.own["items"]), "cause": "room", "at": h.now[0], "said": ["say", "room", "", "", words]})
  def rows(words): h.step(far=1); return h.own["show"]("talk", talk(h, words))[2]
  def head(words): gap, body, *_ = rows(words); first = json.dumps(body); return plain(gap), first[:first.index(words)]
  says("main", "The hook stands."); alone = head("The hook")[1]
  assert '"main"' not in alone, alone
  says("kid", "The lock holds.")
  for page in "main", "kid":
    h.own["view"].agent = page
    for who, words in ("main", "The hook"), ("kid", "The lock"):
      gap, first = head(words); assert gap in ("", "t") and f'[["{who}", "bold"]]' in first and '"right"' in first and first.count('["t"') == 2, (page, who, gap, first)

def one_size(change, kits=()):
  """How much an agent reads stands once and is one number: the side says it of the one in sight and the tip of a name of another one. Right after a compaction a tip still told the count of the answer before it."""
  h = Hand(change, kits); own = next(m[3].__globals__ for m in h.furb.made if m[0] == "compact" and hasattr(m[3], "__globals__")); h.line(agents={"main": {"model": "opus/high", "used": 269632}, "kid": {"model": "opus/high", "used": 269632}})
  own["read_by"] = lambda agent: {"system": "x"}; own["filled"] = lambda agent: (35500, True, 1000000, {}, "opus/high")
  tip = lambda kind, on: plain([["t", {}, [[*p] for p in h.own["sorts"]("tip")[kind](on)]]]); mine, other, model = tip("agent", "main"), tip("agent", "kid"), tip("model", "")
  assert "tokens" not in mine + model and "≈ 35.5k tokens" in other and "269" not in other, (mine, other, model)

def to_check(change, kits=()):
  """A wish whose steps are all done says that it waits for a check, and under the pointer who ends it. `7 of 7 steps` among what is open did not say what was missing."""
  h = Hand(change, kits); own = next(m[3].__globals__ for m in h.furb.made if m[0] == "wishes" and hasattr(m[3], "__globals__")); one = {"id": "wish1", "words": "Paint", "state": "open", "agent": "main", "steps": ["Sand it", "Paint it"], "reached": 1}
  own["those"] = lambda: [one]; before = own["far_"](one); one["reached"] = 2; h.step(far=1); after = own["asked_for"]()[0]
  assert before == "1 of 2 steps" and after[2] == "to be checked" and "once you say so" in after[4][0][0], (before, after)

LAWS = [(to_check, ["wishes"], {"kits/wishes/window.py": [("<= r.get(\"reached\", 0)", "< r.get(\"reached\", 0)")]}),
  (one_head, None, {W: [("(crowd() if person else several())", "(crowd() if person else i.who != view.agent)")]}),
  (one_size, ["compact", "agents"], {"kits/agents/window.py": [("show('context of', name) or ''", "agents[name]['used']")]})]
