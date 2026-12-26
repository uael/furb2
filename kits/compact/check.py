"""The laws of the kit compact, each with its planted fault"""
from kit import prove

def chosen(w, keep="", text="The number is 42"):
  [id] = w.state["asks"]
  w.go(f"answer({f'keep: {keep}{chr(10)}{text}'!r}, {id!r})")

def used(w, n):
  w.step("set", f"me.used, me.window = {n}, 1000000")
  w.go("print('work', 'done')")

def begins(w):
  """At the limit the agent is asked once, and what it chose stands in the place of its past"""
  w.go("print('all', 'gone')")
  used(w, 100)
  assert not w.state["asks"]
  used(w, 260000)
  assert len(w.state["asks"]) == 1
  used(w, 270000)
  assert len(w.state["asks"]) == 1
  chosen(w)
  past = w.past()
  assert "The number is 42" in past and "all gone" not in past and not w.state["asks"] and w.log.count(None) == 2, past

def once(w):
  """While another program holds the cut back, nobody is asked a second time"""
  w.do_bash = lambda *_: None
  w.go("await bash('sleep 9000')")
  used(w, 260000)
  chosen(w)
  w.go("@Go on")
  w.go("print('more', 'work')")
  assert not w.state["asks"] and w.log.count(None) == 1, w.past()

def goes_on(w):
  """What came beside the question is asked again after the cut"""
  used(w, 260000)
  w.go("print('again', 'more')")
  chosen(w)
  assert w.replies() and "again more" in w.read and "a person a word" in w.read

def closed(w):
  """A first try to answer the question that broke stands in no past, and wakes nobody for it"""
  used(w, 260000)
  [id] = w.state["asks"]
  w.go(f"answer(42, {id!r})")
  assert "is no answer" in w.past()
  chosen(w)
  assert "is no answer" not in w.past() and "work done" in w.past(), w.past()

def anew(w):
  """After /clear nothing of before is in the past, and the agent knows that there was a talk and how to find it"""
  w.go("@Blue it is")
  w.go("/clear()")
  assert "Blue" not in w.past() and "past('words') finds it" in w.past("past"), w.past()

def finds(w):
  """What it seeks from before a cut is not hidden by the question about it, nor by its own search"""
  asked = []
  w.do_furb = lambda id, line: asked.append(line["before"])
  w.go("past('Blue')")
  w.go("/clear()")
  w.go("@Which color?")
  w.go("later = 1")
  row = w.heap.loop.row
  w.go("past('Blue')")
  assert asked[0] is None and 0 < (asked[-1] or 0) <= row, (asked, row)

def heavy(w):
  """Large names are told after a compact"""
  w.go("big = 'x' * 1200000\nforget()")
  assert "largest first: [('big', 1" in w.past("past"), w.past("past")

def keeps(w):
  """A part that it names stays word for word, and what a person said must stay is in the question"""
  w.go("print('all', 'here')")
  w.go("later = 1")
  part = [who for who, text in w.heap.furb.history if "all here" in text][-1]
  w.go("/compact('the color')")
  assert "This must stay: the color" in w.past("ask")
  w.go("/compact('the size')")
  chosen(w, part)
  assert "all here" in w.past() and "Said after that: the size" in w.past(), w.past()

def people(w):
  """Of the words of people the newest stay, and a year of them fills no past"""
  for n in range(40): w.go(f"@Word {n} " + "x" * 2000)
  w.go("/compact()")
  chosen(w)
  assert "Word 39" in w.past() and "Word 1 " not in w.past() and len(w.past("@ada")) < 25000, len(w.past("@ada"))

def long(w):
  """A past that the model refuses as too long is cut without a question"""
  w.go("print('x' * 30000)")
  for n in range(12): w.go(f"print('{chr(97 + n)}' * 30000)")
  w.end(w.last(), None, "too long: 1,200,000 tokens")
  w.settle()
  assert w.log.count(None) == 2 and "a" * 300 not in w.past() and "l" * 300 in w.past(), len(w.past())

def rests(w):
  """One at rest is asked shortly before its past leaves the cache, as its maker says when, and never where he says nothing"""
  w.step("set", "me.used, me.window = 160000, 1000000")
  for lasts, more in ((None, "+4000"), (800, "+15")):
    w.go("@Go on")
    w.step("wrote", w.last(), "say('so')\n")
    w.end(w.last(), {"lasts": lasts})
    w.go("+760")
    assert not w.state["asks"], lasts
    w.go(more)
    assert bool(w.state["asks"]) == bool(lasts), lasts

def key(w):
  """No key goes into what it keeps"""
  w.go("/compact()")
  chosen(w, text="The key is sk-ant-1234567890abcdef")
  assert "[a key]" in w.past("past") and "1234567890abcdef" not in w.past("past")

prove("kits/compact", {
  begins: ("> min(", "> 9 * min("),
  once: ("or me.anew", ""),
  goes_on: ("news.update(", "set("),
  closed: (' and a.id not in source(who.strip("@"))', ""),
  anew: ("history[:] = [t for t in history if t[0] in asks]", "pass"),
  finds: ("me.cut = loop.row", "pass"),
  heavy: ("> 1000000", "> 10000000"),
  keeps: ("stay.append(name)", "pass"),
  people: ("if said < 0: history.remove(t)", "pass"),
  long: ('[:8] == "too long"', '[:8] == "too"'),
  rests: ("lasts - 30", "lasts + 30"),
  key: ("_KEY.sub", '(lambda _, text: text)'),
})
