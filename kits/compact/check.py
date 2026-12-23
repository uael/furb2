"""Past the limit exactly one compaction is asked, also in a copy, and at rest one comes before the cache ends."""
PROGRAMS = ["close([[], 'in short'])", "close([[t[0] for t in turns[:4]], 'in short'])", "await shrink()"]
PLANTS = [
  ("a copy never compacts", 'getattr(me, "shrink", "") not in acts', 'not getattr(me, "shrink", "")'),
  ("a small window has the limit of a large one", '(getattr(me, "window", None) or 1e9)', "1e9"),
  ("the cache ends while a chain rests", "if me.asked == asked and", "if False and"),
  ("a chain that works is told to rest", "if me.asked == asked and", "if"),
  ("a past that is still too long keeps as much", "6 // me.over ** 2", "6"),
  ("a second compaction leaves two lists of names", 'if t[0] != "names"]', "if True]"),
  ("a kit that comes late looks at nothing", '  await _grown("")', "  pass"),
  ("all that is chosen stays, however long", "if _size(name) <= left:", "if True:"),
  ("what did not fit is told to nobody", "* bool(gone)", "* False"),
  ("a list of names has no end", "+ 2 * len(kept) > 4000", "< 0"),
]

def laws(walk):
  me, last = walk.furb.me, walk.told[-1]
  asked = [n for n, (kind, by, words) in walk.open.items() if kind == "prompt" and by is None and words[1].startswith("tuple")]
  chosen = any(kind == "prompt" and words[1].startswith("tuple") for kind, _, words in walk.open.values())
  limit = min(300_000, 0.6 * (getattr(me, "window", None) or 1e9))
  walk.law(len(asked) == 1 or me.used <= limit or chosen, "shrink", "at", me.used, "tokens of", limit, "the compactions are", asked)
  replies = any(kind in ("reply", "craft") for kind, *_ in walk.open.values())
  if last[0] == "done" and last[1].startswith("reply") and last[2] and last[2][2:]:
    ends = me.asked + (last[2][2]["keeps"] or 0) - 30
    walk.ends = ends if ends >= walk.now else None
  if replies or last[0] in ("born", "kit"): walk.ends = None
  if last[0] == "tick" and not replies and not chosen and me.used > 150_000 and (len(walk.furb.prompts) > 1 or any(t[0][0] == "@" for t in walk.furb.turns)):
    walk.law(getattr(walk, "ends", None) is None or walk.now < walk.ends, "rest", "the cache ends at", me.used, "tokens and nothing shrinks")

def rests(texts, Walk):
  """A chain that goes on asking is never told to rest, and one that rests is asked once, 30 seconds before its cache ends."""
  w = Walk(texts, ["compact"]); w.step("prompt", "prompt9", "int", "work", [])
  spent = {"window": 1_000_000, "keeps": 300}
  for n in range(6):
    [name] = [n for n, a in w.open.items() if a[0] == "reply"]
    w.now += 100; w.give(name, [f"await bash('{n}')", 200_000, spent])
    if any(a[0] == "prompt" for a in w.open.values()): return "a chain that works shrinks"
    if n < 5: [w.give(b, [0, str(n)]) for b in [b for b, a in w.open.items() if a[0] == "bash"]]
  began, asked = w.now, []
  while w.clock is not None and not asked: w.tick(); asked = [a for a in w.open.values() if a[0] == "prompt"]
  if w.now != began + 170: return f"the cache ends in 200 seconds, and after {w.now - began} the compactions are {asked}"
  if len(asked) != 1: return f"at rest the compactions are {asked}"

def small(texts, Walk):
  """A model that reads less than the past comes to an answer, and what people said and what is open stays."""
  w = Walk(texts, ["compact"]); w.say(""); w.step("prompt", "prompt9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  for n in range(12): w.give(reply(), [f"print('{chr(97 + n)}' * 30_000)", 100])
  long = [["from reply1", chr(97 + n) * 30_000] for n in range(6)]; w.furb.turns += long; w.read += long  # each of the last turns is long
  for tries in range(3):
    size = sum(len(text) for _, text in w.furb.turns)
    if size < 40_000: return None if any(t[0] == "prompt9" for t in w.furb.turns) and any(t[0] == "@ada" for t in w.furb.turns) else "what is open is gone"
    w.give(reply(), None, "too long: Prompt is too long")
  return f"after {tries} tries {size} characters stand there"

def bound(texts, Walk):
  """After each compaction one list says what programs bound, and it is short however much that is."""
  w = Walk(texts, ["compact"]); w.step("prompt", "prompt9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  lists = lambda: [text for name, text in w.furb.turns + w.furb.news if name == "names"]
  for code in "import os\nrows = [1, 2, 3]\ndef count(n=1): return n", "forget([], 'a')", "last = 'abc'\nforget(['names'], 'b')": w.give(reply(), [code, 100])
  if len(lists()) != 1 or not lists()[0].endswith("stand: rows (list, 3); count(n=1); last (str, 3)"): return f"the lists of names are {lists()}"
  for code in "globals().update({f'a_name_that_is_long{n}': n for n in range(900)})", "forget([], 'c')": w.give(reply(), [code, 100])
  if len(lists()[0]) > 4200 or "long899 (int)" not in lists()[0] or "older" not in lists()[0]: return f"900 names make {len(lists()[0])} characters: {lists()[0][-200:]}"

def fits(texts, Walk):
  """A mind wants to keep all of a long past. The newest parts stay as far as they fit, it reads which did not, and what is open stays."""
  w = Walk(texts, ["compact"]); w.step("prompt", "prompt9", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  w.give(reply(), ["pass", 20_000])
  for n in range(9): w.give(reply(), [f"print('{chr(97 + n)}' * 30_000)", 30_000])
  w.give(reply(), ["await shrink()", 100_000])
  [asked] = [n for n, a in w.open.items() if a[0] == "prompt"]; w.step("prompt", asked, *w.open[asked][2][1:])
  if "30,0" not in w.furb.turns[-2][1] and "9,09" not in w.furb.turns[-2][1]: return f"the question tells no sizes: {w.furb.turns[-2]}"
  w.give(reply(), ["close([[t[0] for t in turns], 'in short'])", 100_000])
  stands = w.furb.turns + w.furb.news; size = 20_000 + sum(len(text) for _, text in stands) / 3.3
  held = [name for name, text in stands if name.startswith("from ") and len(text) > 9000]
  if size > 50_000 or len(held) != 3: return f"after it {size:.0f} tokens stand there, and of the long parts {held}"
  if not any(name == "past" and "too long to stay" in text for name, text in stands) or not any(name == "prompt9" for name, _ in stands): return "what went is told to nobody, or what is open went"

def late(texts, Walk):
  """A person turns the kit on once the past is too long already."""
  w = Walk(texts, ["compact"]); w.step("prompt", "prompt9", "int", "work", []); w.on.remove("compact"); w.step("kit", "compact", None)
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('slow')", 400_000]); w.on.add("compact"); w.step("kit", *w.kits["compact"])
  if not any(a[0] == "prompt" for a in w.open.values()): return "at 400,000 tokens nothing shrinks"

SCENES = {"what is kept has a bound": fits, "the kit comes late": late, "a chain forgets": bound, "a chain rests": rests, "a smaller model": small}
