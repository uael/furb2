"""Past the limit exactly one compaction is asked, also in a copy, and at rest one comes before the cache ends."""
import re
CHOICE = "answer({k: 'in short' if k == 'know' else [] for k in asking.get().answer_type})"
LINES = {"/remember land what it is for": {"name": "land", "about": "what it is for"}}
BEGUN = "some = [1]"  # what each door of remember() names
PROGRAMS = [CHOICE, CHOICE.replace("else []", "else [t[0] for t in history[:4]] if k == 'keep' else []"), "await compact()", "mine = [1]; remember('mine', 'a list')", "remember('mine', on=False)"]
PLANTS = [
  ("what a kit does for a compaction goes on once that is stopped", "      if work: work.cancel()\n", ""),
  ("a copy never compacts", "def _begun(*_): me.compact, me.floor, me.must = None, 0, []", "def _begun(*_): pass"),
  ("a choice that a person stopped comes again at each reply", 'max(size, getattr(me, "floor", None) or 0)', "size"),
  ("a small window has the limit of a large one", '(getattr(me, "window", None) or 1e9)', "1e9"),
  ("the cache ends while an agent rests", "if getattr(me, \"asked\", asked) == asked and", "if False and"),
  ("an agent that works is told to rest", "if getattr(me, \"asked\", asked) == asked and", "if"),
  ("a past that is still too long keeps as much", "6 // me.over ** 2", "6"),
  ("a second compaction leaves two lists of names", 'if t[0] != "names"]', "if True]"),
  ("a name that the agent keeps is told as any other", "isinstance(about, str) and name in names]", "False]"),
  ("all names that an agent ever kept stand there with their use", "NAMES = 6000", "NAMES = 10**9"),
  ("what others asked at length passes the bound of a start", "if t[0] in asks and len(t[1]) > 1500)", "if False)"),
  ("a name that is kept no more is still told", "  if not on: return stays.pop(name, None)\n", "  if not on: return\n"),
  ("what is named in the choice is not remembered", "and name not in stays: _remember(name)", "and False: _remember(name)"),
  ("the choice names no def that it could keep", "{_few([_shown(name) for name in bound], 2000)}", ""),
  ("other work goes on while the past must shrink", "asks[id].first = True", "pass"),
  ("a reply from before a compaction says how long the past is after it", 'if id in getattr(me, "stale", ()) and', "if False and"),
  ("what people said fills the past", "(left := left - _words(t)) > 0", "True"),
  ("words of people go and nobody says where they are", '  if old := sum(', '  if False and sum('),
  ("older words of people are looked for where they are gone", "@{row}', grep(r'^#@', 3)) finds them", "', grep(r'^#@', 3)) finds them"),
  ("a past that was cut in need is looked for where it is gone", 'f"{me.name}@{loop().row}"', "me.name"),
  ("a past of 200,000 tokens shrinks", 'min(_limit(), SHARE', 'min(_limit() - 60_000, SHARE'),
  ("a past goes on to 300,000 tokens", 'min(_limit(), SHARE', 'min(_limit() + 60_000, SHARE'),
  ("what stays word for word passes the bound of a start", ', SURE * _start() - _fixed()))', ", 1e9))"),
  ("the limit of the model before holds for the next one", "me.window = max(has", "max(has"),
  ("another model of the same service says how much this one reads", " if is_(whole)]", "]"),
  ("the parts of a past stand on another scale than its size", "share = me.used /", "share = 1 or me.used /"),
  ("a model that reads less begins with as much as a large one", 'min(settings["start"], round(0.6 * _most()))', 'settings["start"]'),
  ("a start is filled up to its bound by sizes that are only estimated", "SURE = 0.9 ", "SURE = 1 "),
  ("skills that pass the bound of a start stay on", "_lighten(shorten(text, 40000))", "shorten(text, 40000)"),
  ("an image counts as the few letters of its line", "IMAGE = 1200 ", "IMAGE = 0 "),
  ("each image that a person ever showed is read at every reply", "len(shown_) <= SHOWN", "True"),
  ("an image that went is looked for in vain", "  if faded := _fade(): text", "  if False and _fade(): text"),
  ("what kits say behind each cut comes on top of a start", "me.behind, me.cut = _tokens(", "me.behind, me.cut = 0 * _tokens("),
  ("a start that is too large is told to nobody", "    _weighs()\n", ""),
  ("it is told at each reply that a start is too large", '  me.told_size = whole\n', ""),
  ("each small text that stays tells it again", "1.1 * told", "told"),
  ("a reply from before a compaction says what stands before the first turn", "isinstance(value, list): me.used = 0; return", "isinstance(value, list): me.used, me.base = 0, value[1]; return"),
  ("a past that was cut in need is asked its old questions", "and not one.done(): one.cancel()", "and False: one.cancel()"),
  ("a kit that comes late looks at nothing", '  await _grown("")', "  pass"),
  ("all that is chosen stays, however long", "if _size(name) <= left:", "if True:"),
  ("an owner with many skills keeps nothing of its work", "max(20000, settings", "max(5000, settings"),
  ("what did not fit is told to nobody", "* bool(gone)", "* False"),
  ("a fault of another kit keeps the past from shrinking", "except Exception as e: to_inbox", "except ZeroDivisionError as e: to_inbox"),
  ("two compactions at once ask twice", 'if not (one := getattr(me, "compact", None)) or one.done(): one', "if True: one"),
  ("a long message of a person goes whole", "  if _clip(): text", "  if False: text"),
  ("what somebody says must stay is in no question", "{'; '.join(must)}", ""),
  ("what is said after the choice is lost", "for one in late)))", "for one in ())))"),
  ("what was said to stay is said again at the next compaction", "me.must = getattr(me, \"must\", [])[len(must):], []", "me.must = getattr(me, \"must\", [])[len(must):], must"),
  ("what fills a past names no part", "for size, name in largest)", "for size, name in ())"),
  ("a key that was seen in the work is kept", "row, text = loop().row, _hides(text)", "row = loop().row"),
  ("a key stays in what is kept word for word", "history[n] = _Part(name, safe, _gives(history[n]))", "pass"),
  ("a question of a compaction stays with no answer behind it", " - {t[0] for t in history if _own_question(t)}", ""),
  ("a task that ended stands there as one that waits", "_OVER * bool(", "_OVER * False * bool("),
  ("a list of names has no end", "+ 2 * len(kept) > most", "< 0"),
  ("the limit of one model holds for each", "and any(_fnmatch(", "and any(True or _fnmatch("),
  ("a name with no star fits no model with an effort", 'for end in ("", "/*")', 'for end in ("",)'),
  ("the shortest name that fits gives the limit", "return max(own", "return min(own"),
]

def laws(walk):
  me, last = walk.furb.me, walk.told[-1]
  asked = [n for n, (kind, by, words) in walk.open.items() if kind == "ask" and by is None and ("'keep'" in words[1] or "your past teach" in words[2])]
  chosen = any(kind == "ask" and ("'keep'" in words[1] or "your past teach" in words[2]) for kind, _, words in walk.open.values())
  limit = max(min(getattr(walk, "limit", 250_000), 0.6 * (getattr(me, "window", None) or 1e9)), getattr(me, "floor", None) or 0)
  walk.law(len(asked) == 1 or me.used <= limit or chosen, "compact", "at", me.used, "tokens of", limit, "the compactions are", asked)
  replies = any(kind in ("reply", "first_programs") for kind, *_ in walk.open.values())
  if last[0] == "done" and last[1].startswith("reply") and last[2] and last[2][2:]:
    ends = getattr(me, "asked", walk.now) + (last[2][2]["keeps"] or 0) - 30
    walk.ends = ends if ends >= walk.now else None
  if replies or last[0] in ("created", "kit"): walk.ends = None
  if last[0] == "tick" and not replies and not chosen and me.used > max(150_000, getattr(me, "floor", None) or 0) and (len(walk.furb.asks) > 1 or any(t[0][0] == "@" for t in walk.furb.history)):
    walk.law(getattr(walk, "ends", None) is None or walk.now < walk.ends, "rest", "the cache ends at", me.used, "tokens and nothing shrinks")

def rests(texts, Walk):
  """An agent that goes on asking is never told to rest, and one that rests is asked once, 30 seconds before its cache ends."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  spent = {"window": 1_000_000, "keeps": 300}
  for n in range(6):
    [name] = [n for n, a in w.open.items() if a[0] == "reply"]
    w.now += 100; w.give(name, [f"await bash('{n}')", 200_000, spent])
    if any(a[0] == "ask" for a in w.open.values()): return "an agent that works shrinks"
    if n < 5: [w.give(b, [0, str(n)]) for b in [b for b, a in w.open.items() if a[0] == "bash"]]
  began, asked = w.now, []
  while w.clock is not None and not asked: w.tick(); asked = [a for a in w.open.values() if a[0] == "ask"]
  if w.now != began + 170: return f"the cache ends in 200 seconds, and after {w.now - began} the compactions are {asked}"
  if len(asked) != 1: return f"at rest the compactions are {asked}"

def stopped(texts, Walk):
  """A choice that a person stopped comes again once the past grew by a sixth, and one that kept all does not come at once."""
  for ends in "stop", "keep":
    w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
    choices = lambda: [n for n, a in w.open.items() if a[0] == "ask"]
    def grown(size):
      [name] = [n for n, a in w.open.items() if a[0] == "reply"]
      w.give(name, ["await bash('x')", size, {"window": 1_000_000, "keeps": 300}])
      for b in [b for b, a in w.open.items() if a[0] == "bash"]: w.give(b, [0, "x"])
    grown(310_000)
    if len(choices()) != 1: return f"at 310,000 tokens the choices are {choices()}"
    if ends == "stop": w.furb.me.compact.cancel(); w.step("tick")
    else: w.give(choices()[0], {"keep": [t[0] for t in w.furb.history], "know": "all of it"})
    grown(320_000)
    if ends == "keep": grown(330_000)
    if choices(): return f"after {ends} the choice comes again at once"
    grown(390_000)
    if len(choices()) != 1: return f"after {ends} a past that grew much has the choices {choices()}"

def halted(texts, Walk):
  """Who stops a compaction stops what another kit does for it too."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", []); heard = []
  async def works():
    heard.append("began")
    try: await w.furb.loop().create_future()
    except BaseException: heard.append("ended"); raise
  w.furb.hooks["compact"].append(works)
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('x')", 310_000, {"window": 1_000_000, "keeps": 300}])
  w.furb.me.compact.cancel(); w.step("tick")
  if heard != ["began", "ended"]: return f"what it did for the compaction {heard}"

def says(texts, Walk):
  """A person says what must stay: it is in the question, or behind the answer when he says it later, and never in the next one. And he reads what fills the past."""
  small = Walk(texts, ["compact"]); small.step("ask", "ask9", "int", "work", [])
  small.give(next(n for n, a in small.open.items() if a[0] == "reply"), ["print('a' * 22_000)", 1000])
  small.give(next(n for n, a in small.open.items() if a[0] == "reply"), ["x = 1", 1000])
  small.step("command", "@ada", "/filled")
  told = " ".join(text for name, text in small.furb.history + small.furb.inbox if name.startswith("from command"))
  parts = [int(n.replace(",", "")) for n in re.findall(r"(?m)^ *([\d,]+)  \w", told)]
  whole = int(told.partition("holds about ")[2].partition(" ")[0].replace(",", ""))
  if whole > 1200 or abs(sum(parts) - whole) > 10: return f"a model counts 1,000 tokens, and he reads {whole} with the parts {parts}"
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  asked = lambda: [(n, a[2][2]) for n, a in w.open.items() if a[0] == "ask"]
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["print('a' * 22_000)", 100_000])
  w.step("command", "@ada", "/filled")
  told = " ".join(text for name, text in w.furb.history + w.furb.inbox if name.startswith("from command"))
  if not re.search("holds about 11\\d,\\d{3} tokens. At 250,000", told) or not re.search(r"The largest parts: reply\d+ 10,\d\d\d", told): return f"he reads of what fills it: {told[-600:]}"
  w.step("command", "@ada", "/compact the red door")
  if len(asked()) != 1 or "must stay, in keep or in know: the red door" not in asked()[0][1]: return f"the question is {asked()}"
  w.step("command", "@ada", "/compact the blue gate")
  if len(asked()) != 1: return f"while it is asked a second question comes: {asked()}"
  w.give(asked()[0][0], {"keep": [], "know": "in short"})
  past = [text for name, text in w.furb.history + w.furb.inbox if name == "past"]
  if len(past) != 1 or "look whether it stayed: the blue gate" not in past[0]: return f"of the later word it reads {past}"
  w.step("command", "@ada", "/compact")
  if len(asked()) != 1 or "were told" in asked()[0][1]: return f"the next question is {asked()}"

def small(texts, Walk):
  """A model that reads less than the past comes to an answer, and what people said and what is open stays."""
  w = Walk(texts, ["compact"]); w.say(""); w.step("ask", "ask9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  for n in range(12): w.give(reply(), [f"print('{chr(97 + n)}' * 30_000)", 100])
  long = [["from reply1", chr(97 + n) * 30_000] for n in range(6)]; w.furb.history += long; w.read += long  # each of the last turns is long
  for tries in range(3):
    size = sum(len(text) for _, text in w.furb.history)
    if tries and not re.search(r"read\('agent://\w+@\d+', span", str(w.furb.history)): return "the past was cut, and nothing says where the whole of it stands"
    if size < 40_000: return None if any(t[0] == "ask9" for t in w.furb.history) and any(t[0] == "@ada" for t in w.furb.history) else "what is open is gone"
    w.give(reply(), None, "too long: Ask is too long")
  return f"after {tries} tries {size} characters stand there"

def bound(texts, Walk):
  """After each compaction one list says what programs bound, and it is short however much that is."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  lists = lambda: [text for name, text in w.furb.history + w.furb.inbox if name == "names"]
  for code in "import os\nrows = [1, 2, 3]\ndef count(n=1): return n", "forget([], 'a')", "last = 'abc'\nforget(['names'], 'b')": w.give(reply(), [code, 100])
  if len(lists()) != 1 or not lists()[0].endswith("remembered: rows; count; last"): return f"the lists of names are {lists()}"
  for code in "globals().update({f'a_name_that_is_long{n}': n for n in range(900)})", "forget([], 'c')": w.give(reply(), [code, 100])
  if len(lists()[0]) > 800 or "long899" not in lists()[0] or "older" not in lists()[0]: return f"900 names make {len(lists()[0])} characters: {lists()[0][-200:]}"

def kept(texts, Walk):
  """Of all that an agent bound it reads what it keeps after each compaction, with its signature and its use, also what it named in the choice, and in a copy, until it lets it go."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  told = lambda: next((text for name, text in w.furb.history + w.furb.inbox if name == "names"), "")
  w.give(reply(), ["def land(branch, fast=False):\n  'Land a branch.'\n  return branch\nrows, other = [1, 2], 5\nremember(land)\nremember('rows', 'each landed branch')", 100])
  w.give(reply(), ["globals().update({f'n{i}': i for i in range(3000)})", 100]); w.give(reply(), ["forget([], 'a')", 100])
  if not all(one in told() for one in ("land(branch, fast=False): Land a branch.", "rows (list, 2): each landed branch")) or len(told()) > 900: return f"after a compaction the model reads {told()[:900]}"
  w.give(reply(), ["def prove(): pass", 100]); w.give(reply(), ["await bash('x')", 400_000, {"window": 1_000_000, "keeps": 300}])
  [(name, (_, _, words))] = [(n, a) for n, a in w.open.items() if a[0] == "ask"]
  if "prove()" not in words[2] or "n2999" in words[2]: return f"the choice says of what was bound {words[2][:900]}"
  w.give(name, {"keep": ["prove"], "know": "b"})
  if "prove()" not in told().partition("not remembered")[0] or "land(" not in told(): return f"prove was chosen, and the model reads {told()[:900]}"
  w.copy(); w.say(""); w.give(reply(), ["remember('land', on=False); forget([], 'c')", 100])
  if "land(" in told().partition("not remembered")[0] or "prove()" not in told().partition("not remembered")[0]: return f"a copy let land go, and reads {told()[:900]}"

def many(texts, Walk):
  """An agent that kept hundreds of names reads the newest with their use and the older ones by name, within a bound."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", []); reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  w.give(reply(), ["for n in range(300): globals()[f'kept{n}'] = n; remember(f'kept{n}', 'what it is for, in some words')", 100]); w.give(reply(), ["forget([], 'a')", 100])
  told = next((text for name, text in w.furb.history + w.furb.inbox if name == "names"), "")
  if len(told) > 8500 or "kept299 (int): what" not in told or "kept40 (int): what" in told or "Remembered before these: " not in told: return f"300 names make {len(told)} characters: {told[:300]} .. {told[-300:]}"

def owes(texts, Walk):
  """What others asked passes the bound of a start by itself: of the longest both ends stay, with the call that gives the whole, and a short one stays as it is."""
  w = Walk(texts, ["compact"]); reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  w.step("ask", "ask9", "int", "work", [])
  for n in range(20, 32): w.step("ask", f"ask{n}", "int", f"begin{n} " + "a word " * 3000 + "its end", [])
  w.give(reply(), ["compact()", 130_000])
  if len(asked := [n for n, a in w.open.items() if a[0] == "ask"]) != 1: return f"it asks {[str(w.open[n])[:200] for n in asked]}"
  [asked] = asked; w.step("ask", asked, *w.open[asked][2][1:], w.furb.me.name)
  for _ in range(20):
    if any(name == "past" for name, _ in w.furb.history): break
    w.give(reply(), ["answer({'keep': [], 'know': 'in short'}, " + repr(asked) + ")", 130_000])
  turns = {name: text for name, text in w.furb.history + w.furb.inbox}; size = 20_000 + sum(len(text) / 3.1 for text in turns.values())
  cut = [name for name, text in turns.items() if "read it before you work on it" in text]
  if size > 90_000 or not cut or turns.get("ask9", "")[:4] != "work" or any(f"begin{name[3:]}" not in turns.get(name, "") or "its end" not in turns[name] for name in (f"ask{n}" for n in range(20, 32))): return f"{size:,.0f} tokens stand there, cut are {cut}, and the turns are {[(name, len(text)) for name, text in turns.items()]}"

def speaks(texts, Walk):
  """What people said over a long life does not fill the past: the newest stays, and the agent reads where the rest is."""
  w = Walk(texts, ["compact"])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  for n in range(12): w.step("message", "@ada", "", "", f"{n} " + "words " * 1000); w.give(reply(), ["say('yes')", 100])
  w.say(""); w.give(reply(), ["await compact()", 100]); w.give(next(n for n, a in w.open.items() if a[0] == "ask"), {"keep": [], "know": "in short"})
  said = [text for name, text in w.furb.history if name == "@ada"]
  past = next(text for name, text in w.furb.history if name == "past")
  if not 3 <= len(said) <= 5 or not said[-2].startswith("11 ") or not re.search(r"older messages of people are gone from here. await read\('agent://\w+@\d+'", past): return f"of 13 messages {len(said)} stand, and the model reads {past}"

def long(texts, Walk):
  """The newest message of a person is longer than all that stays of them: its two ends stay, over a second compaction too, and the agent reads where it is whole."""
  w = Walk(texts, ["compact"]); w.step("message", "@ada", "", "", "Build the bridge. " + "x" * 40_000 + " Paint it red.")
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  for n in range(2):
    w.give(reply(), ["await compact()", 100]); w.give(next(n for n, a in w.open.items() if a[0] == "ask"), {"keep": [], "know": "in short"})
    said = [text for name, text in w.furb.history if name == "@ada"]
    if len(said) != 1 or "\nBuild the bridge." not in said[0][:200] or "Paint it red." not in said[0] or not 20_000 < len(said[0]) < 8000 * 3.1: return f"after compaction {n + 1} there stand of 40,000 letters {[len(text) for text in said]}"
    if not n and not re.search(r"read\('agent://\w+@\d+'", str([t for t in w.furb.history if t[0] == "past"])): return "nothing says where the whole message stands"

def own_question(texts, Walk):
  """A choice that names its own question keeps nothing of it, or the agent answers it again, as the task that a person waits for. A task that ended says so where it stays."""
  w = Walk(texts, ["compact"]); reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  w.step("ask", "ask9", "int", "work", []); w.step("ask", "ask8", "int", "the older task", [])
  w.give(reply(), ["answer(1, 'ask8')", 100]); w.give(reply(), ["compact()", 130_000])
  [asked] = [n for n, a in w.open.items() if a[0] == "ask"]; w.step("ask", asked, *w.open[asked][2][1:4], w.furb.me.name)
  for _ in range(20):
    if any(name == "past" for name, _ in w.furb.history): break
    w.give(reply(), [f"answer({{'keep': ['ask8', '{asked}'], 'know': 'in short'}}, '{asked}')", 130_000])
  turns = {name: text for name, text in w.furb.history + w.furb.inbox}
  if "past" not in turns or asked in turns: return f"its own question stands in the new past: {[*turns]}"
  if "the older task" not in turns.get("ask8", "") or "nobody waits for an answer" not in turns["ask8"] or "nobody waits" in turns["ask9"]: return f"of the task that ended stands {turns.get('ask8')!r}, and of the open one {turns['ask9']!r}"

def twice(texts, Walk):
  """Two that ask for a compaction at once get one: one question, one cut, and both go on. A later one is another."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  choices = lambda: [n for n, a in w.open.items() if a[0] == "ask"]
  w.give(reply(), ["await asyncio.gather(compact(), compact()); print('both')\nawait compact(); print('later')", 100])
  for told in "both", "later":
    if len(choices()) != 1: return f"before {told} the choices are {choices()}"
    w.give(choices()[0], {"keep": [], "know": "in short"})
    if told not in str(w.furb.history + w.furb.inbox): return f"{told} is not reached"
  if choices(): return f"a third choice is asked: {choices()}"

def large(texts, Walk):
  """What an agent reads at each reply whatever it does passes its bound: it reads so once, with the heaviest, and no person does, who can turn off no skill for it, and not again as a small text joins them."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  told = lambda: sum("its bound is" in t[1] for t in w.furb.history + w.furb.inbox)
  w.give(reply(), ["stand('skill big', 'x' * 310_000)", 20_000, {"window": 1_000_000, "keeps": 300}])
  for code in "print('a')", "stand('skill small', 'y' * 3_000)", "print('b')", "print('c')": w.give(reply(), [code, 120_000, {"window": 1_000_000, "keeps": 300}])
  if told() != 1 or not any("skill big 100,000" in t[1] for t in w.furb.history + w.furb.inbox): return f"it is told {told()} times"

def cuts(texts, Walk):
  """A past gets too long for its model while an agent is asked what stays. The question goes with the past."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  w.give(reply(), ["await bash('x')", 400_000, {"window": 1_000_000, "keeps": 300}])
  [(name, (_, _, words))] = [(n, a) for n, a in w.open.items() if a[0] == "ask"]
  w.step("ask", name, *words[1:], w.furb.me.name)
  for b in [n for n, a in w.open.items() if a[0] == "bash"]: w.give(b, [0, "x"])
  w.give(reply(), None, "too long: 500,000 tokens")
  if name in w.open or name in w.furb.asks: return "the past was cut, and the question of what stays is still open"

def once(texts, Walk):
  """A small model has a small limit, a past is asked once what stays while the question is open, and a copy that is made then asks itself."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  choices = lambda: [n for n, a in w.open.items() if a[0] == "ask"]
  def works(size, window):
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('x')", size, {"window": window, "keeps": 300}])
    for b in [b for b, a in w.open.items() if a[0] == "bash"]: w.give(b, [0, f"after {w.rows}"])
  works(110_000, 200_000)
  if choices(): return "at 110,000 of 200,000 tokens it is asked what stays"
  works(130_000, 200_000)
  if len(choices()) != 1: return f"at 130,000 of 200,000 tokens the choices are {choices()}"
  works(190_000, 200_000)
  if len(choices()) != 1: return f"while it is asked what stays the choices are {choices()}"
  w.copy(); w.say("")
  works(191_000, 200_000)
  if len(choices()) != 1: return f"a copy with a long past has the choices {choices()}"

def large_model(texts, Walk):
  """A model that reads a million tokens is asked what stays between 200,000 and 300,000."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  for size, want in (200_000, 0), (300_000, 1):
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('x')", size, {"window": 1_000_000, "keeps": 300}])
    if (got := sum(a[0] == "ask" for a in w.open.values())) != want: return f"at {size:,} tokens it is asked {got} times what stays"
    for b in [b for b, a in w.open.items() if a[0] == "bash"]: w.give(b, [0, f"after {w.rows}"])

def alone(texts, Walk):
  """While an agent is asked what stays no other work of it goes on and makes the past grow, but a person has his answer."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  asked = lambda: next(((n, a[1]) for n, a in w.open.items() if a[0] == "reply"), (None, None))
  w.give(asked()[0], ["a = bash('long')\nawait bash('x')", 400_000, {"window": 1_000_000, "keeps": 300}])
  [(name, (_, _, words))] = [(n, a) for n, a in w.open.items() if a[0] == "ask"]
  w.step("ask", name, *words[1:], w.furb.me.name)
  for b in [n for n, a in w.open.items() if a[0] == "bash" and a[2][0] == "x"]: w.give(b, [0, "x"])
  w.give(asked()[0], ["b = 1", 100])
  if asked()[1] != name: return f"the choice waits for a command of other work, and there is asked {asked()}"
  for n in range(3):
    if asked()[1] != name: return f"while the past must shrink there is asked {asked()}"
    w.give(asked()[0], [f"await bash({'abc'[n]!r})", 100])
    [b] = [n for n, a in w.open.items() if a[0] == "bash" and a[2][0] != "long"]
    if asked()[0]: return f"it waits for a command, and meanwhile there is asked {asked()}"
    w.give(b, [0, "x"])
  w.give(asked()[0], ["await ask(int, 'to myself')", 100]); [own] = [(n, a[2]) for n, a in w.open.items() if a[0] == "ask" and n != name]
  w.step("ask", own[0], *own[1][1:], w.furb.me.name)
  if asked()[1] != own[0]: return f"it asks itself, and there is asked {asked()}"
  w.give(asked()[0], ["answer(1)", 100])
  w.say("")
  if asked()[1] != "room": return f"a person spoke, and there is asked {asked()}"

def later(texts, Walk):
  """The reply that is asked as the choice ends still reads the past from before. Its count says nothing of the new one, which is asked again what stays once it is long itself."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  asked = lambda: next(((n, a[1]) for n, a in w.open.items() if a[0] == "reply"), (None, None))
  choices = lambda: [(n, a) for n, a in w.open.items() if a[0] == "ask"]
  def works(size):
    w.give(asked()[0], ["await bash('x')", size, {"window": 1_000_000, "keeps": 300}])
    for b in [n for n, a in w.open.items() if a[0] == "bash"]: w.give(b, [0, f"after {w.rows}"])
  works(400_000)
  [(name, (_, _, words))] = choices(); w.step("ask", name, *words[1:], w.furb.me.name)
  if asked()[1] == "ask9": w.give(asked()[0], ["print('on')", 401_000, {"window": 1_000_000, "keeps": 300}])
  w.give(asked()[0], [CHOICE, 401_000, {"window": 1_000_000, "keeps": 300}])
  if name in w.open or not asked()[0]: return f"the choice was made, and open are {w.open}"
  was = w.furb.me.base; works(402_000)
  if (base := w.furb.me.base) != was: return f"a reply from before the compaction says that {base:,.0f} tokens stand before the first turn, and not {was:,.0f}"
  if choices(): return "a reply from before the compaction brings the next one at once"
  works(100_000); works(200_000)
  if choices(): return "at 200,000 tokens it is asked what stays"
  works(260_000)
  if len(choices()) != 1: return "after a compaction the past grew past its limit, and nobody is asked"

def strange(texts, Walk):
  """A key that the work showed is in nothing that the agent keeps of it, neither in its own words nor in a part that stays. What only looks like one stays, and so does what a person said."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", []); w.furb.history.append(["@ada", "take " + "ghp_" + "b2" * 12]); key = "sk-" + "a1" * 12
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  w.give(reply(), [f"print('the key is {key} of sk-learn-pipelines and npm_config_registry')", 20_000]); part = next(name for name, text in w.furb.history if "npm_config" in text)
  w.give(reply(), ["await bash('x')", 400_000, {"window": 1_000_000, "keeps": 300}])
  w.give(next(n for n, a in w.open.items() if a[0] == "ask"), {"keep": [part], "know": f"it answers to {key}\n-----BEGIN RSA " + "PRIVATE KEY-----\nabc\n-----END RSA " + "PRIVATE KEY-----\nand the door is red"})
  told = "\n".join(text for _, text in w.furb.history + w.furb.inbox)
  if key in told or "abc" in told: return f"it keeps the key: {told[-900:]}"
  if not all(one in told for one in ("the door is red", "sk-learn-pipelines and npm_config_registry", "it answers to [a key", "take " + "ghp_")): return f"more than the key went: {told[-900:]}"

def fits(texts, Walk):
  """An agent wants to keep all of a long past. The newest parts stay as far as they fit, it reads which did not, and what is open stays."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  w.give(reply(), ["pass", 20_000])
  for n in range(9): w.give(reply(), [f"print('{chr(97 + n)}' * 20_000)", 30_000])
  w.give(reply(), ["await compact()", 100_000])
  [asked] = [n for n, a in w.open.items() if a[0] == "ask"]; w.step("ask", asked, *w.open[asked][2][1:], w.furb.me.name)
  if "30,0" not in w.furb.history[-2][1] and "9,09" not in w.furb.history[-2][1]: return f"the question tells no sizes: {w.furb.history[-2]}"
  w.give(reply(), ["answer({'keep': [t[0] for t in history], 'know': 'in short'})", 100_000])
  stands = w.furb.history + w.furb.inbox; size = 20_000 + sum(len(text) for _, text in stands) / 2.2
  held = [name for name, text in stands if name.startswith("from ") and len(text) > 9000]
  if size > 50_000 or len(held) != 3: return f"after it {size:.0f} tokens stand there, and of the long parts {held}"
  if not any(name == "past" and "too long to stay" in text for name, text in stands) or not any(name == "ask9" for name, _ in stands): return "what went is told to nobody, or what is open went"

def heavy(texts, Walk):
  """An owner whose skills and files alone pass the bound still keeps the newest of its work word for word."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  w.give(reply(), ["stand('skill big', 'x' * 130_000)", 20_000])
  for n in range(2): w.give(reply(), [f"print('{'ab'[n]}' * 20_000)", 120_000])
  w.give(reply(), ["await compact()", 130_000])
  [asked] = [n for n, a in w.open.items() if a[0] == "ask"]; w.step("ask", asked, *w.open[asked][2][1:], w.furb.me.name)
  w.give(reply(), ["answer({'keep': [t[0] for t in history], 'know': 'in short'})", 130_000])
  held = [name for name, text in w.furb.history if name.startswith("from ") and len(text) > 9000]
  if len(held) != 2: return f"of its last two long parts it keeps {held}"

def behind(texts, Walk):
  """What a start holds beside its letters: each image that people showed, and what kits say behind a cut. Less of the work stays then, and of many images the newest."""
  def held(said="", tells=0):
    w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
    reply = lambda code, size: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, size, {"window": 1_000_000, "keeps": 300}])
    if tells: w.furb.hooks["forget"].append(lambda: w.furb.to_inbox("wants", "w" * tells))
    reply("stand('files', 'x' * 120_000)", 20_000)
    if said: w.step("message", "ask9", "", "", "seen"); w.furb.history.append(w.furb._Part("@ada", said))
    seen = ""
    for turn in range(2):
      for one in "abcd": reply(f"print('{one}' * 20_000)", 100_000)
      reply("await compact()", 110_000)
      [asked] = [n for n, a in w.open.items() if a[0] == "ask"]; w.step("ask", asked, *w.open[asked][2][1:], w.furb.me.name)
      reply("answer({'keep': [t[0] for t in history], 'know': 'in short'})", 130_000)
      seen += "".join(text for name, text in w.furb.history + w.furb.inbox if name == "past")
      reply("pass", 60_000)
    turns = w.furb.history + w.furb.inbox
    return sum(name.startswith("from ") and len(text) > 9000 for name, text in turns), [text for name, text in turns if name == "@ada"], seen
  image = "see ![image-1.png](~/.local/state/furb/images/" + "ab" * 32 + ".jpeg.png)\n"
  plain, told, seen = held(), held(tells=40_000), held(image * 5)
  if not told[0] < plain[0] or not seen[0] < plain[0]: return f"of its work {plain[0]} parts stay, {told[0]} beside what kits say, {seen[0]} beside images"
  _, many, past = held("begin\n" + image * 20)
  if [text.count("furb/images") for text in many] != [6] or many[0].count("[image-1.png: an older image]") != 14 or many[0][:5] != "begin": return f"of 20 images there stays {many}"
  if not re.search(r"Of 14 older images of people .* await read\('agent://\w+@\d+'", past): return f"nobody says where the older images are: {past}"

def begins(texts, Walk):
  """What stays by itself comes near the bound of a start, or passes it: less of the work stays, and then the heaviest skill goes, by its name. The lighter one and the files stay. For a model that reads 200,000 the bound is lower."""
  for code, stays, parts, reads, most in ("stand('files', 'x' * 154_000)", ["files"], 1, 1_000_000, 85_600), ("stand('skill big', 'x' * 170_000); stand('skill small', 'y' * 62_000)", ["skill small"], 2, 1_000_000, 85_600), ("stand('files', 'x' * 110_000)", ["files"], 1, 200_000, 68_700):
    w = Walk(texts, ["compact", "skills"])
    def settle():
      while found := next(((n, a) for n, a in w.open.items() if a[0] not in ("reply", "ask")), None): w.give(found[0], w.good(found[1][0], found[1][2]))
    def reply(code, size): settle(); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, size, {"window": reads, "keeps": 300}]); settle()
    w.step("ask", "ask9", "int", "work", []); reply(code, 20_000)
    for one in "ab": reply(f"print('{one}' * 20_000)", 100_000)
    reply("await compact()", 110_000)
    [asked] = [n for n, a in w.open.items() if a[0] == "ask"]; w.step("ask", asked, *w.open[asked][2][1:], w.furb.me.name)
    more = ", 'skills_off': []" * ("skill" in code); reply(f"answer({{'keep': [t[0] for t in history], 'know': 'in short'{more}}})", 130_000)
    turns = w.furb.history + w.furb.inbox; names = [name for name, _ in turns]
    held, size = [name for name, text in turns if name.startswith("from ") and len(text) > 9000], w.furb.me.base + sum(len(text) / (3.1 if name in stays else 2.2) for name, text in turns)
    if len(held) != parts or not {*stays} <= {*names} or size > most: return f"after {code} it keeps {len(held)} long parts of its work and {[(name, len(text)) for name, text in turns]}, {size:,.0f} tokens in all"
    if "skill" in code and ("skill big" in names or not any("off, since" in text and "tokens: big." in text for _, text in turns)): return f"the heaviest skill stays, or it goes and nobody reads that: {names}"

def late(texts, Walk):
  """A person turns the kit on once the past is too long already."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", []); w.on.remove("compact"); w.step("kit", "compact", None)
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('slow')", 400_000]); w.on.add("compact"); w.step("kit", *w.kits["compact"])
  if not any(a[0] == "ask" for a in w.open.values()): return "at 400,000 tokens nothing shrinks"

def fault(texts, Walk):
  """A kit that fails as it is asked before a compaction is told, and the past shrinks all the same."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  def broken(): raise KeyError("skill")
  w.furb.hooks["compact"].append(broken)
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('x')", 400_000, {"window": 1_000_000, "keeps": 300}])
  asked = [a[2][1] for a in w.open.values() if a[0] == "ask"]
  if asked != ["{'keep': list[str], 'know': str}"]: return f"after a fault of another kit there is asked {asked}"
  if not any("KeyError" in text for _, text in w.furb.history + w.furb.inbox): return "the fault is told to nobody"

def another(texts, Walk):
  """A past of 130,000 tokens fits a model of a million. Another model that reads 200,000 is taken: the past is compacted before that one answers."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('x')", 130_000, {"window": 1_000_000, "keeps": 300}])
  asked = lambda: [n for n, a in w.open.items() if a[0] == "ask"]
  if asked(): return "at 130,000 of a million tokens it is compacted"
  w.step("set", "model", "small/high")
  looks = [n for n, a in w.open.items() if "models" in str(a)]
  if len(looks) != 1: return f"how much the new model reads is asked by {looks} of {w.open}"
  w.give(looks[0], [{"name": "large", "has": {"large-1": 1_000_000}}, {"name": "small", "has": {"small-1": 200_000}}])
  if not asked(): return "the limit is still that of the model before"
  w.step("set", "model", "small/low")

def limits(texts, Walk):
  """He gives some models a limit of their own: the longest name that fits counts, each other model has the limit of all, and the next model has its own at once."""
  w = Walk(texts, ["compact"]); w.kits["compact"][2] = {**w.kits["compact"][2], "limits": [{"name": "large*", "limit": 300_000}, {"name": "large-old", "limit": 180_000}, {"name": "small*"}]}
  w.step("kit", *w.kits["compact"]); w.step("ask", "ask9", "int", "work", [])
  asked = lambda: [n for n, a in w.open.items() if a[0] == "ask"]
  for name, want in ("large/high", 300_000), ("large-old/low", 180_000), ("large-old", 180_000), ("small/high", 250_000), ("large", 300_000):
    w.step("set", "model", name)
    for n in [n for n, a in w.open.items() if "models" in str(a)]: w.give(n, [{"name": "*", "has": {name.split("/")[0]: 1_000_000}}])
    if (got := w.furb.kits["compact"]._most()) != want: return f"{name} is compacted at {got:,.0f} tokens, and not at {want:,}"
  w.limit = 300_000  # what the law holds it to
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('x')", 260_000, {"window": 1_000_000, "keeps": 300}])
  if asked(): return "at 260,000 of its 300,000 tokens it is compacted"
  w.step("set", "model", "small/high")
  for n in [n for n, a in w.open.items() if "models" in str(a)]: w.give(n, [{"name": "small", "has": {"small-1": 1_000_000}}])
  if not asked(): return "another model with the limit of all is taken, and nothing is compacted"

def patterns(texts, Walk):
  """A service names its models by a pattern: how much one reads is said for that one, and another of the same service reads more. A short name stands for its newest version."""
  rows = [{"name": "desk/*", "has": {"desk/maker/one": 200_000, "desk/maker/one-long": 1_000_000}}, {"name": "short", "has": {"short-5": 1_000_000, "short-6": 200_000}}, {"name": "none/*"}]
  for name, reads in ("desk/maker/one", 200_000), ("desk/maker/one/high", 200_000), ("desk/maker/one-long/high", 1_000_000), ("short/low", 200_000), ("none/one", None):
    w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('x')", 9_000, {"window": 500_000, "keeps": 300}])
    w.step("set", "model", name)
    w.give(next(n for n, a in w.open.items() if "models" in str(a)), rows)
    if w.furb.me.window != reads: return f"{name} reads {reads}, and the agent has {w.furb.me.window}"

SCENES = {"a start holds images and what kits say": behind, "a compaction is stopped while a kit works for it": halted, "an agent keeps hundreds of names": many, "a choice names its own question": own_question, "others ask at great length": owes, "another model is taken": another, "a limit for one model": limits, "a model that a pattern names": patterns, "one question at a time": once, "a past of a large model": large_model, "a reply from before a compaction": later, "nothing else while a past shrinks": alone, "an agent keeps a def": kept, "people say much": speaks, "a person says one long thing": long, "two compactions at once": twice, "a start that is too large": large, "a past is cut while it is asked": cuts, "what is kept has a bound": fits, "a key was seen in the work": strange, "an owner with many skills": heavy, "what stays passes the bound of a start": begins, "the kit comes late": late, "another kit fails": fault, "an agent forgets": bound, "an agent rests": rests, "a choice that was stopped": stopped, "a smaller model": small, "a person says what must stay": says}

def shortens(w):
  """A choice of what stays is one row and no talk. A press shows what it still knows, also in the next window, and a word that is sought in it opens it."""
  w.until("to main +script"); w.type("begin\r"); w.until("The harbor is done")
  w.type("/compact\r"); w.until("Compacting the context.*■ stop"); w.until(r"Compacted the context +\S+ tokens before")
  if "is compacted now" in w.text() or "'know'" in w.text(): raise AssertionError("the question of the kit stands there as talk")
  w.type("go on\r"); w.until("The meadow is done"); w.until("Compacted the context +1.0k to 1.0k tokens")
  w.press(*w.find("Compacted the context")); w.until("the meadow is next"); w.until("1 part was kept word for word")
  w.press(*w.find("Compacted the context")); w.until(r"(?s)\A(?!.*the meadow is next)")
  w.type("\x06"); w.type("one pier"); w.until("two ships share one pier"); w.type("\x1b"); w.until(r"(?s)\A(?!.*two ships share one pier)")
  w.type("let go\r"); w.until(r"┃ let go(.|\n)*Compacted the context(.|\n)*It is gone")
WINDOWS = {"shortens": ("""said = [text for name, text in history if name[0] == "@"][-1]
if isinstance(asking.get().answer_type, dict):
  await bash("sleep 2")
  answer({"keep": [history[0][0]], "know": "**Open:** the meadow is next.\\n\\n- What failed: a lock for each ship, since two ships share one " + "pier."})
elif asking.get().id != "room": answer([])
elif said == "let go": forget([], "in short"); say("It is gone.")
elif said == "go on": say("The meadow is done.")
else: say(f"{(await bash('echo The harbor')).strip()} is done.")""", shortens)}
WINDOW_PLANTS = {"shortens": ("  if not mine(a): return below\n", "  return below\n")}
