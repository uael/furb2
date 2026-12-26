"""The laws of the kit agents, each with its planted fault"""
from kit import Kit, prove

class Furb:
  """The daemon, as far as this kit knows it."""
  def __init__(self): self.lines = []
  def __call__(self, line):
    self.lines.append(line)
    row = {"name": "red", "does": "works", "since": 0, "last": 5, "by": "main", "model": "opus/high", "cost": 1.5, "first": "Paint the door", "said": None}
    if line["do"] == "begin": return row | {"name": line["name"] or "new"}
    if line["do"] == "models": return [{"name": "gone", "why": "no account"}, *({"name": f"router/maker/long-name-{n}", "by": "router"} for n in range(400)), {"name": "opus", "by": "own"}]
    if line["do"] == "sessions": return [row, row | {"name": "blue", "does": "asks", "question": "Which blue?", "last": 9000, "first": "Paint the wall"}]
  def did(self, do): return [line for line in self.lines if line["do"] == do]

def play(law):
  def with_furb(w):
    w.furb = Furb()
    law(w)
  with_furb.__doc__ = law.__doc__
  return with_furb

@play
def consults(w):
  """One that is consulted begins, answers and ends, and a copy knows its source"""
  w.go("print(await consult(bool, 'Is it red?', fork()))")
  [begun] = w.furb.did("begin")
  assert begun["copy"] == ["main", None] and w.asked[0][2] == "Is it red?" and not w.furb.did("end")
  assert "True" in w.go("=true") and w.furb.did("end")[0]["in"] == begun["name"] and not w.heap.furb.me.began

@play
def bounds(w):
  """No agent begins more than twelve, also when it asks for all at once"""
  got = w.go("await asyncio.gather(*[start_agent(f'a{n}') for n in range(20)], return_exceptions=True)")
  assert len(w.furb.did("begin")) == 12 and "No more agents" in got, len(w.furb.did("begin"))

@play
def pauses(w):
  """A pause of an agent holds those that it began, and its end lets them go on"""
  w.go("await start_agent('judge')")
  w.go("/pause()")
  w.go("/resume()")
  assert [line["code"] for line in w.furb.did("run")][1:] == ["pause()\n", "resume()\n"], w.furb.lines

@play
def steps(w):
  """A paused agent makes one reply by step()"""
  w.go("print('one', 'two')")
  w.go("/pause()")
  w.go("@Go")
  before = len(w.sent)
  w.go("/step()")
  w.go("+2")
  assert len(w.sent) > before and "" in w.state["held"]

@play
def seeks(w):
  """Words of a work find who has it, and a recap says first his last wish and who waits for him, and what is open here"""
  got = w.go("/agents('wall')")
  assert "blue" in got and "red" not in got, got
  w.put("a.txt", "x")
  w.go("await bash('git init -q . && git add a.txt')")
  w.go("@Paint the moon")
  got = w.go("/recap('1d')")
  assert got.index("wish: Paint the moon") < got.index("Which blue?") < got.index("Paint the door") and "A  a.txt" in got, got

@play
def aside(w):
  """A question aside goes to a copy, and its answer to the people alone"""
  w.go("/btw('What is red?')")
  got = w.go('="A color"')
  assert w.said == ["A color"] and "A color" not in w.past() and "What is red?" not in w.past(), w.past()

@play
def gives(w):
  """Functions and values reach another agent as code"""
  w.go("def twice(x): return x * 2\n\ncases = [1, 2]\ngive('judge', twice=twice, cases=cases)")
  assert w.furb.did("run")[0]["code"] == "def twice(x): return x * 2\n\ncases = [1, 2]\n", w.furb.lines

@play
def late(w):
  """A command that runs long is told once, with the place of what it wrote"""
  w.do_bash = lambda *_: None
  w.go("a = bash('sleep 9999')")
  assert "jobs/bash" in w.go("+1900")
  w.go("print('I wait', 'for it')")
  assert "jobs/bash" not in w.go("+4000")

@play
def rests(w):
  """One that an agent began ends after an hour with nothing to do, and one of a person stays"""
  w.do_bash = lambda *_: None
  w.go("a = bash('sleep 9000')\npause()")
  w.go("+9000")
  w.end(w.last("bash"), ["$ sleep 9000", "", 0])
  w.go("+9000")
  assert not w.furb.did("end")
  w.go("/resume()")
  w.go("me.by = 'main'")
  w.go("@Go on")
  w.go("+3000")
  assert not w.furb.did("end")
  w.go("+9000")
  assert len(w.furb.did("end")) == 1

@play
def knows(w):
  """It knows from its start who it is, by which model, and the first ones of each account that it can ask, in 150 tokens"""
  w.go("forget()")
  past = w.past("first")
  assert "You are main, by scripted/echo. Models: opus, router/maker/long-name-399, router" in past and "gone" not in past and "uname" in past, past
  assert "name-39" not in past.replace("name-39", "", 3) and "name-377" in w.go("await models('377')"), past

@play
def told(w):
  """Who asks a paused agent reads so, and no reply is paid for it"""
  w.go("/pause()")
  w.step("say", "main.ask7", "Which color?", "str")
  w.settle()
  [line] = w.furb.did("run")
  assert line["in"] == "main" and "paused" in line["code"], line

prove("kits/agents", {
  knows: ("itertools.islice(those, 3)", "those"),
  told: ('and "" in held', 'and "" not in held'),
  consults: ("finally: retire(who)", "finally: pass"),
  bounds: ("me.began.append(name)", "pass"),
  pauses: ("and not name:", "and name:"),
  steps: ("loop.call_later(1, pause)", "pass"),
  seeks: ('not in ("asks", "halted")', 'in ("asks", "halted")'),
  aside: ("say(await consult(str, question, fork()), \"@people\")", "return await consult(str, question, fork())"),
  gives: ("inspect.getsource(v) if inspect.isfunction(v) else ", ""),
  late: ("told += new", "pass"),
  rests: ("over := me.by and quiet", "over := quiet"),
})
