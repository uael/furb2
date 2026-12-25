"""choose: people pick."""

def choose(question, options: dict | list, best="", many=False, within=0, to="@people", his=False):
  """Let a person choose, never in prose. Weigh first: 70 that leads by 20 is taken unasked, also when his hand must do it, unless his="The branch is gone for good": to spend or delete, with why nobody can undo it. Work on and await an option, their own words, or with many=True a list.
  options maps each answer to [weight of 100, pros and cons, preview]. Markdown, in say() too, draws a fence `diff` and `![](shot.png)`. best, the most correct, holds after within=3600 seconds."""
  return _choose(question, options, best, many, within, to, his)

# What follows is in no text that you read at your start. await read("furb://kits/choose/agent.py", span()) shows it.
COMMANDS = {"later": "Put a question off. It stays open, and you are not asked again until you take it up", "away": "Work and ask me nothing. The best answer is taken for you and kept on a list for your return", "choose": ""}

def _choose(question, options, best, many, within, to, his=False, again=""):
  """The answers stand in the answer_type, so any client can offer them. What each one does and shows goes beside it, in the place that an agent has for its first replies."""
  put = options, best, many, within, to, his
  if not isinstance(options, dict): options = dict.fromkeys(options, "")
  looks, weights = {}, {}
  for name, said in options.items():
    said = [said] if isinstance(said, str) else [*said]
    if said and type(said[0]) in (int, float): weights[name] = said.pop(0)
    looks[name] = [*said, "", ""][:2]
  told = not isinstance(best, str)
  if not best and not told and [*weights.values()].count(top := max(weights.values(), default=0)) == 1: best = next(x for x in weights if weights[x] == top)
  best = [*best] if told else [best] * bool(best)
  if not looks or not all(isinstance(x, str) and x.strip() for x in looks): raise Refused("options needs a text for each answer. For words alone use ask(str, question, '@people')")
  if to[:1] != "@": raise Refused(f"choose() asks people, as @people or @ada. ask() asks an agent such as {to}")
  if wrong := [x for x in best if x not in looks]: raise Refused(f"best is none of the options: {wrong}")
  if len(best) > 1 and not many: raise Refused("best is one option, or several with many=True")
  if weights and (wrong := [x for x in looks if not 0 <= weights.get(x, -1) <= 100]): raise Refused(f"each answer has a weight from 0 to 100, or none has one: {wrong}")
  if weights: looks = dict(sorted(looks.items(), key=lambda one: -weights[one[0]]))  # the heaviest first, in each client
  if not best and (within or not (his or many and told)): raise Refused(f"best is missing: name the most correct answer, however much work it is, of {[*looks]}. When you cannot, weigh again before you ask" + ", or say best=[] when he may take none" * many)
  answer_type = f"typing.Literal[{', '.join(map(repr, looks))}] | str"
  alone = (gone := _gone()) and to in ("@people", gone.of)
  if alone and his: raise Refused(f"nobody is asked: {gone.of} wants to be asked nothing now, and only he may allow this. Go on without it, and name it at the end")
  lead = weights[best[0]] - max((n for x, n in weights.items() if x not in best), default=0) if weights and best else 0
  led = lead if not (alone or his or again or many) and len(looks) > 1 and 0 < settings["lead"] <= lead and weights[best[0]] >= 70 else 0
  if his and within: raise Refused("his is for what nobody can undo, so no silence decides it: leave out within")
  why = his if isinstance(his, str) else ""  # nothing is chosen before he does, and the reason stands at the answers
  if alone or led: within = 0
  a = call("ask", to, f"list[{answer_type}]" if many else answer_type, f"{question}\n\n{why}" if why else question, [{"looks": looks, "best": best, "weights": weights, **({"final": why} if his else {}), "until": within and loop().time() + within, **({"again": again} if again else {}), **({"alone": True} if alone or led else {}), **({"led": round(led)} if led else {})}])
  def made(got):
    """A question of his in place of an answer chooses nothing: the program that waits for a choice ends there, and the agent answers him first."""
    late and late.cancel()
    alone or led or start(_lies, a)
    if asks_ := next((x for x in (got if many else [got]) if isinstance(x, str) and x not in looks and re.search(r"[?？]\W*$", x)), ""):
      a.again = lambda said: _choose("\n\n".join([question, "> " + asks_.strip().replace("\n", "\n> "), said]), *put, a.id)
      raise Refused(f"nothing is chosen yet, he asks back: {asks_}\nAnswer him by `await {a.id}.again('your answer')`: it puts the same choice again, with your words below it")
    return got
  late, a.made = None, made
  if alone or led:  # it stands in the log with its ways and their weights, as each other choice, and nobody is asked
    calls.pop(a.id); send("stop", a.id)
    finish(a, best if many else best[0])
    if alone: gone.took.append([str(question).strip().split("\n")[0][:80], ", ".join(best) or "none", lead])
    return a
  if within:  # its clock ends with it, however it ends, since a program that nothing can wake is found only once no clock runs
    late = loop().call_later(within, lambda: _late(a, best if many else best[0]))
    a.cancel = lambda msg=None: late.cancel() or Call.cancel(a, msg)
  return a

_an_end = asyncio.Event()

@on("done", "stop")
def _ends_one(*_): _an_end.set(); _an_end.clear()  # who waits now goes on, and who comes later waits for the next end

async def _lies(a):
  """An answer that a program holds while it still waits for something slow turns nothing, so the agent is asked beside that program. A question that he still has before him comes first."""
  was = {*calls}
  await asyncio.sleep(3)
  while any(x.what[0] == "reply" for x in calls.values()): await _an_end.wait()  # a timer that comes again would never let a session with an open reply rest
  p = hearer(a.by)
  slow = [x for x in calls.values() if x.by is p and x.program in running]
  if a.cancelled() or not p or not slow or any(x.id not in was or x.id in _open() and x.id not in _off() for x in slow): return
  to_inbox(a.id, f"He answered: {a.exception() or a.result()}\n{slow[0].program} still waits for {', '.join(f'{x.id} ({shorten(str(x.what[1][0]), 80)})' for x in slow)}, so nothing acts on his answer yet. Do now what it asks for, while that runs")
  p.unread, p.now, p.idle, p.why = True, True, 0, ""

WORDS = {"later": {"name": "question"}, "away": {"task": ""}}

def _late(a, value):
  if a.id in _off() or calls.pop(a.id, None) is not a: return  # one that he put off stays open, as he read
  send("stop", a.id)
  to_inbox(a.id, "Nobody answered in time, so your best holds.")
  finish(a, value)

def _open(): return {a.id: a for a in calls.values() if a.what[0] == "ask" and a.what[1][0][:1] == "@" and not any("state" in x for x in a.what[1][3] if isinstance(x, dict))}

def later(name="", on=True):
  """Put a question off: it leaves the card and stays open, and nobody is asked again until on=False takes it up. With no name it is the newest."""
  name = name or next(reversed(_open()), "")
  if (name := getattr(name, "id", name)) not in _open(): raise Refused(f"{name or 'nothing'} is no open question to people. Open: {', '.join(_open()) or 'none'}")
  _leaves([x for x in _off() if x != name] + [name] * on)
  if on: to_inbox("later", f"{name} is put off: it stays open, and you hear the answer when it comes. Go on with all that needs none, and do not ask it again")
  title = str(_open()[name].what[1][2]).strip().split("\n")[0][:80]
  return f"Put off, and still open: {title}" if on else f"Asked again: {title}"

def _off():
  a = getattr(me, "later", None)
  return a.of if a in calls.values() else []

def _leaves(those):
  """Which questions are put off is one open call, so a restart keeps it and each window reads it. A copy has no calls of its source, so it begins with none."""
  if those == _off(): return
  if _off(): me.later.cancel()
  if not those: return
  a = me.later = call("ask", "@people", "None", f"put off: {', '.join(those)}", [{"state": "put off", "goes": True, "leaves": those}])
  a.by, a.of = None, those  # it belongs to no ask, so none waits for it

@on("done", "stop")
def _ended(*_): _leaves([x for x in _off() if x in _open()])

def away(task="", on=True):
  """For a person who goes away, or gives a task that asks nobody, as /away build the report: from then on choose() gives your best at once and keeps it on his list. on=False when he is back."""
  if str(task).strip().lower() in ("no", "off"): task, on = "", False
  p, a = asking.get(), _gone()
  if not on:
    if not a: return f"{me.name} asks people as always"
    if p and p.who: return _back(a)
    return say(_back(a))
  who = p and p.who or next((t[0].split(" ")[0] for t in reversed(history + inbox) if t[0][:1] == "@"), "@people")
  if a: a.task |= bool(task)
  else: a = _leaves_us(who, task, [])
  _says_away()
  if task and p and p.who:
    room = asks["room"]
    to_inbox(who, task)
    room.unread, room.idle, room.why = True, 0, ""
  return f"{me.name} asks nobody: each choice takes what it recommends and stands on /decisions. " + ("It ends with this task, or by /away no" if a.task else "/away no ends it")

def _leaves_us(who, task, took):
  a = me.away = call("ask", "@people", "None", f"{me.name} asks nobody: each choice takes what it recommends. /away no ends it", [{"state": "away", "goes": True, "who": who, "wake": "/away no"}])
  a.by, a.of, a.task, a.took, a.looks = None, who, bool(task), took, False  # it belongs to no ask, so none waits for it
  return a

@on("leaves")
def _stays(was=None):
  """Who is away stays so when the agent goes back, with what was taken for him. One that a task began goes with the task."""
  a = _gone()
  if was is None: return [a.of, a.took] if a and not a.task else None
  a or _leaves_us(was[0], "", was[1])
  _says_away()

def _gone():
  a = getattr(me, "away", None)
  return a if a in calls.values() else None

def _says_away():
  a = _gone()
  stand("away", f"{a.of} wants to be asked nothing now. Take each way that he may want to undo by choose() with the weight of each answer, also when one leads clearly: it gives your best at once, and he finds it on his list with the others. What only he can give, such as a password, leave out, and name it at the end." if a else "")

def _back(a):
  """The end of it, with what was taken meanwhile: no model is paid for a list."""
  a.cancel()
  _says_away()
  n, most = len(a.took), 8
  close = {id(x) for x in sorted(a.took, key=lambda x: x[2] if len(x) > 2 else 0)[:most]}  # of many he reads those that could have gone the other way
  return f"I asked nobody and took {n} decision{'s' * (n != 1)}{f'. These {most} were the closest' * (n > most)}:\n" + "\n".join(f"- {x[0]}: **{x[1]}**" for x in a.took if id(x) in close) + "\n\n/decisions shows the other ways of each, and takes one back." if n else "I asked nobody, and there was nothing to decide."

@on("call")
def _nobody(kind, to="", *words):
  gone = _gone()
  if not gone or kind != "ask" or to not in ("@people", gone.of): return
  for a in [*calls.values()]:
    if a.what != (kind, (to, *words)) or a.kit in kits or not a.by or a.by.who: continue  # a kit asks for what only a person can allow
    del calls[a.id]
    send("stop", a.id)
    finish(a, None, f"nobody is asked: {gone.of} wants to be asked nothing now. Weigh it yourself by choose(question, {{answer: [weight, why]}}), which gives your best at once and keeps it for him. What only he can give, leave out and name at the end")

def _at_rest():
  """What only stands in the inbox wakes nobody, as the word of a kit on a message that is on no list."""
  room = asks.get("room")
  return room and not (room.unread or len(asks) > 1 or any(x.by and not x.by.who for x in [*running.values(), *calls.values()]) or any(a.before_reply for a in calls.values()))

@on("done", "stop")
async def _over(*_):
  """A task that asks nobody is over once its agent rests for 5 s, since an open wish or a goal wakes it a moment later. A program ends with no event, so it is looked at again while one runs."""
  a = _gone()
  if not a or not a.task: return
  mine = a.looks = object()
  while not any(x.what[0] != "ask" for x in calls.values()):  # the end of any other call brings its own look
    await asyncio.sleep(5)
    if a is not _gone() or not a.task or a.looks is not mine: return
    if _at_rest(): return send("say", "", "", _back(a))
    if not running: return

@on("created")
def _still(*_):
  if "away" in stays: _says_away()  # a copy has none of the calls of its source
