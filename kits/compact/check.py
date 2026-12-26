"""The laws of the kit compact, each with its planted fault"""
import random
import engine
from kit import prove

def chosen(w, keep="", text="The number is 42"):
  [id] = w.state["asks"]
  w.go(f"say('so')\nanswer({f'keep: {keep}{chr(10)}{text}'!r}, {id!r})")

def used(w, n):
  w.step("set", f"me.used, me.window = {n}, 1000000")
  w.go("print('work', 'done')")

def begins(w):
  """At the limit the agent is asked once, and what it chose stands in the place of its past"""
  w.go("print('all', 'gone')")
  for one in "abc": w.go(f"print('{one}' * 30000)")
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
  """While a program waits for hours its past is cut each time that it grew too long, and what was asked before a cut counts for nothing"""
  w.do_bash = lambda *_: None
  w.go("await bash('sleep 9000')")
  used(w, 260000)
  chosen(w)
  w.go("@Go on")
  assert not w.state["asks"]
  used(w, 260000)
  chosen(w, text="The door is blue")
  assert "The door is blue" in w.past() and "work done" in w.past() and w.log.count(None) == 1, w.past()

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
  assert "all here" in w.past() and "Said after that: the size" in w.past() and "no room" not in w.past(), w.past()

def lost(w):
  """A part that it names and that found no room is named in what stands for the past"""
  w.go("for n in range(9): print('ab' * 19000, n)")
  part = [who for who, text in w.heap.furb.history if "abab" in text][-1]
  w.go("print('cd' * 15000)")
  w.load("compact", engine.KITS["compact"], start=20000)
  w.go("/compact()")
  chosen(w, part)
  assert f"These found no room, and past('words') finds them: {part}" in w.past("past") and "abab" not in w.past(), w.past("past")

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

def newest(w):
  """The newest work stays word for word, whatever is named, a program beside what it printed, and the question about it never"""
  w.go("print('fresh', 'work')")
  w.go("/compact()")
  chosen(w)
  rows = [who for who, text in w.heap.furb.history if "fresh" in text]
  assert "fresh work" in w.past() and rows and not any(who.startswith("program") for who in rows) and "is cut now" not in w.past(), rows

def small(w):
  """For a model that reads little a past begins with half of what it may have, and the longest name in the limits counts"""
  w.load("compact", engine.KITS["compact"], limits={"scripted": 300000, "scripted/echo": 40000})
  used(w, 41000)
  assert "newest 4,444 tokens" in w.past("ask"), w.past("ask")

def reads_less(w):
  """A model that reads less than the limit is asked at 0.6 of what it reads"""
  w.step("set", "me.used, me.window = 40000, 60000")
  w.go("print('work', 'done')")
  assert len(w.state["asks"]) == 1

def loads(w):
  """A past that is too long is asked for also when this kit loads, and one at rest when it loads meanwhile"""
  w.go("@Go on")
  w.step("wrote", w.last(), "say('so')\n")
  w.step("set", "me.used, me.window = 160000, 1000000")
  w.end(w.last(), {"lasts": 800})
  w.load("compact", engine.KITS["compact"])
  w.go("+700")
  assert not w.state["asks"]
  w.go("+100")
  [id] = w.state["asks"]
  w.step("run", f"stop({id!r})")
  w.step("set", "me.used = 260000")
  assert not w.state["asks"]
  w.load("compact", engine.KITS["compact"])
  assert w.state["asks"]

def again(w):
  """One that somebody stopped comes again only once the past grew by a sixth"""
  used(w, 260000)
  [id] = w.state["asks"]
  w.step("run", f"stop({id!r})")
  used(w, 270000)
  assert not w.state["asks"]
  used(w, 310000)
  assert w.state["asks"]

def fails(w):
  """A kit that fails in what it asks before is told, and stops no compact"""
  w.step("set", "load('bad', 'def BEFORE(): return 1/0')")
  w.go("/compact()")
  assert w.state["asks"] and "ZeroDivisionError" in w.past("kit bad"), w.past()

def images(w):
  """The newest six images stay, and of an older one its name"""
  for n in range(8): w.go(f"@[image a{n}.png]")
  w.go("/compact()")
  chosen(w)
  assert w.past("@ada").count("[image ") == 6 and "(image a0.png)" in w.past("@ada"), w.past("@ada")

def bound(w):
  """The names that cross are told, the newest first"""
  w.go("price = 4\ncolor = 'red'")
  w.go("forget()")
  assert "Bound still: color, price" in w.past("past"), w.past("past")

def key(w):
  """No key goes into what it keeps"""
  w.go("print('sk-" "ant-1234567890abcdef')")
  w.go("/compact()")
  chosen(w, text="The key is sk-" "ant-1234567890abcdef")
  assert "[a key]" in w.past("past") and "1234567890abcdef" not in w.past()

def off(w):
  """A skill that it names as off is gone after the cut, and one that is on stands there once"""
  for name in "tone", "red": w.go(f"print(await skill({name!r}))")
  w.go("/compact()")
  w.go("later = 1")
  [id] = w.state["asks"]
  w.go(f"say('so')\nanswer('keep: none\\noff: tone\\nGo on', {id!r})")
  assert "Speak low" not in w.past() and w.past().count("Red is warm") == 1800, w.past().count("Red is warm")

def stays(w):
  """While a program holds the new start back, the rules and the skills that come with it stay as they stand"""
  w.do_bash = lambda *_: None
  w.go("await bash('sleep 9000')")
  w.go("print(await skill('red'))")
  used(w, 260000)
  chosen(w)
  assert w.past().count("Red is warm") == 1800 and w.past().count("Root rule") == 200 and w.log.count(None) == 1, w.past().count("Red is warm")

def walks(w):
  """However compacts, /clear and work follow each other, a start is under its bound, holds no long text twice, and loses no word of a person and no debt"""
  dice, starts, word, seen = random.Random(5), w.log.count(None), "", 0
  w.go("print(await skill('red'))")
  w.say("Tell me the color", "judge.ask7", "str")
  for n in range(60):
    match did := "compact" if n == 0 else dice.choice(["work", "work", "say", "compact", "clear", "forget", "rules"]):
      case "work": w.go(f"print('{chr(97 + n % 26)}' * {dice.randrange(60000)})")
      case "say": word = f"Word {n} of his"; w.go("@" + word)
      case "compact":
        w.go("/compact()")
        w.go("later = 1")
        if id := next((id for id in w.state["asks"] if id[:3] == "ask"), None): w.go(f"say('so')\nanswer('keep: first turn{chr(92)}nIt goes on', {id!r})")
      case "clear": w.go("/clear()"); word = ""
      case "forget": w.go("forget()")
      case "rules": w.go("await read('AGENTS.md', span())\nprint(await skill('red'))")
    if w.heap.furb.me.anew: w.go("later = 2")  # a cut comes once what runs is over
    now, starts = starts, w.log.count(None)
    if starts > now and did in ("compact", "clear", "forget"):  # what it read between a cut and the start behind it can stand there twice
      seen, rows = seen + 1, w.heap.furb.history
      long = [text for who, text in rows if len(text) > 1000 and who[-5:] != "first"]
      past = w.past()
      holds = {"bound": sum(map(len, past)) / 2.5 < 99000, "twice": len(long) == len({*long}), "skill": past.count("Red is warm") == 1800, "rule": past.count("Root rule") == 200, "word": word in past, "owed": "judge.ask7" in w.state["asks"] and "Tell me the color" in past}
      assert all(holds.values()), (n, word, holds, past.count("Red is warm"), past.count("Root rule"), [who for who, _ in rows])
  assert seen > 7, seen

prove("kits/compact", {
  begins: ("me.used > _most()", "me.used > 9 * _most()"),
  once: ("int(id[5:]) < me.anew", "me.anew"),
  goes_on: ("news.update(", "set("),
  closed: (' and a.id not in source(who))', ")"),
  anew: ("history[:] = [t for t in history if t[0] in asks]", "pass"),
  finds: ("if state: me.cut", "if 0: me.cut"),
  heavy: ("> 1000000", "> 10000000"),
  keeps: ("stay.append(name)", "pass"),
  people: ("if said < 0: history.remove(t)", "pass"),
  long: ('[:8] == "too long"', '[:8] == "too"'),
  rests: ("lasts - 30", "lasts + 30"),
  key: ('_KEY.sub("[a key]", re.sub', '(lambda _, text: text)("", re.sub'),
  newest: ("work > 0 and", "0 and"),
  small: ("key=len, ", "key=lambda one: -len(one), "),
  lost: ("if name in sizes and", "if 0 and"),
  reads_less: ("0.6 * (me.window or 1e9)", "1e9"),
  loads: ("\nstart(_due)\n", "\n"),
  again: ("me.tried * 7 / 6", "0"),
  fails: ("except Exception as x: tell(f", "except KeyError as x: tell(f"),
  images: ("next(six) < 6", "1"),
  bound: ("if bound :=", "if 0 and"),
})
skill = lambda name, text: f"---\nname: {name}\ndescription: How\n---\n{text}\n"
prove("kits/compact kits/skills kits/memory", {
  off: ("()): await skill(name, False)", "()): pass"),
  stays: ('t[0] = "first"  #', 't[0] = "past"  #'),
  walks: ('t[1][:10] == "The skill " or', ""),
}, files={".git/HEAD": "", "AGENTS.md": "Root rule\n" * 200, ".agents/skills/tone/SKILL.md": skill("tone", "Speak low"), ".agents/skills/red/SKILL.md": skill("red", "Red is warm\n" * 1800)})
