"""Past the limit exactly one compaction is asked, also in a copy, and at rest one comes before the cache ends."""
PROGRAMS = ["answer([[], 'in short'])", "answer([[t[0] for t in history[:4]], 'in short'])", "await compact()"]
PLANTS = [
  ("a copy never compacts", "def _begun(*_): me.compact, me.floor = None, 0", "def _begun(*_): pass"),
  ("a choice that a person stopped comes again at each reply", 'max(size, getattr(me, "floor", None) or 0)', "size"),
  ("a past is asked twice what stays", ' and (not (one := getattr(me, "compact", None)) or one.done())', ""),
  ("a small window has the limit of a large one", '(getattr(me, "window", None) or 1e9)', "1e9"),
  ("the cache ends while an agent rests", "if getattr(me, \"asked\", asked) == asked and", "if False and"),
  ("an agent that works is told to rest", "if getattr(me, \"asked\", asked) == asked and", "if"),
  ("a past that is still too long keeps as much", "6 // me.over ** 2", "6"),
  ("a second compaction leaves two lists of names", 'if t[0] != "names"]', "if True]"),
  ("a kit that comes late looks at nothing", '  await _grown("")', "  pass"),
  ("all that is chosen stays, however long", "if _size(name) <= left:", "if True:"),
  ("what did not fit is told to nobody", "* bool(gone)", "* False"),
  ("a fault of another kit keeps the past from shrinking", "except Exception as e: to_inbox", "except ZeroDivisionError as e: to_inbox"),
  ("a list of names has no end", "+ 2 * len(kept) > 4000", "< 0"),
]

def laws(walk):
  me, last = walk.furb.me, walk.told[-1]
  asked = [n for n, (kind, by, words) in walk.open.items() if kind == "ask" and by is None and (words[1].startswith("tuple") or "your past teach" in words[2])]
  chosen = any(kind == "ask" and (words[1].startswith("tuple") or "your past teach" in words[2]) for kind, _, words in walk.open.values())
  limit = max(min(300_000, 0.6 * (getattr(me, "window", None) or 1e9)), getattr(me, "floor", None) or 0)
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
    else: w.give(choices()[0], [[t[0] for t in w.furb.history], "all of it"])
    grown(320_000)
    if ends == "keep": grown(330_000)
    if choices(): return f"after {ends} the choice comes again at once"
    grown(390_000)
    if len(choices()) != 1: return f"after {ends} a past that grew much has the choices {choices()}"

def small(texts, Walk):
  """A model that reads less than the past comes to an answer, and what people said and what is open stays."""
  w = Walk(texts, ["compact"]); w.say(""); w.step("ask", "ask9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  for n in range(12): w.give(reply(), [f"print('{chr(97 + n)}' * 30_000)", 100])
  long = [["from reply1", chr(97 + n) * 30_000] for n in range(6)]; w.furb.history += long; w.read += long  # each of the last turns is long
  for tries in range(3):
    size = sum(len(text) for _, text in w.furb.history)
    if size < 40_000: return None if any(t[0] == "ask9" for t in w.furb.history) and any(t[0] == "@ada" for t in w.furb.history) else "what is open is gone"
    w.give(reply(), None, "too long: Ask is too long")
  return f"after {tries} tries {size} characters stand there"

def bound(texts, Walk):
  """After each compaction one list says what programs bound, and it is short however much that is."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  lists = lambda: [text for name, text in w.furb.history + w.furb.inbox if name == "names"]
  for code in "import os\nrows = [1, 2, 3]\ndef count(n=1): return n", "forget([], 'a')", "last = 'abc'\nforget(['names'], 'b')": w.give(reply(), [code, 100])
  if len(lists()) != 1 or not lists()[0].endswith("whole: rows (list, 3); count(n=1); last (str, 3)"): return f"the lists of names are {lists()}"
  for code in "globals().update({f'a_name_that_is_long{n}': n for n in range(900)})", "forget([], 'c')": w.give(reply(), [code, 100])
  if len(lists()[0]) > 4200 or "long899 (int)" not in lists()[0] or "older" not in lists()[0]: return f"900 names make {len(lists()[0])} characters: {lists()[0][-200:]}"

def fits(texts, Walk):
  """An agent wants to keep all of a long past. The newest parts stay as far as they fit, it reads which did not, and what is open stays."""
  w = Walk(texts, ["compact"]); w.step("ask", "ask9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  w.give(reply(), ["pass", 20_000])
  for n in range(9): w.give(reply(), [f"print('{chr(97 + n)}' * 30_000)", 30_000])
  w.give(reply(), ["await compact()", 100_000])
  [asked] = [n for n, a in w.open.items() if a[0] == "ask"]; w.step("ask", asked, *w.open[asked][2][1:])
  if "30,0" not in w.furb.history[-2][1] and "9,09" not in w.furb.history[-2][1]: return f"the question tells no sizes: {w.furb.history[-2]}"
  w.give(reply(), ["answer([[t[0] for t in history], 'in short'])", 100_000])
  stands = w.furb.history + w.furb.inbox; size = 20_000 + sum(len(text) for _, text in stands) / 3.3
  held = [name for name, text in stands if name.startswith("from ") and len(text) > 9000]
  if size > 50_000 or len(held) != 3: return f"after it {size:.0f} tokens stand there, and of the long parts {held}"
  if not any(name == "past" and "too long to stay" in text for name, text in stands) or not any(name == "ask9" for name, _ in stands): return "what went is told to nobody, or what is open went"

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
  if asked != ["tuple[list[str], str]"]: return f"after a fault of another kit there is asked {asked}"
  if not any("KeyError" in text for _, text in w.furb.history + w.furb.inbox): return "the fault is told to nobody"

SCENES = {"what is kept has a bound": fits, "the kit comes late": late, "another kit fails": fault, "an agent forgets": bound, "an agent rests": rests, "a choice that was stopped": stopped, "a smaller model": small}
