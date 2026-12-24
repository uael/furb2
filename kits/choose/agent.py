"""choose: people pick among your answers."""

def choose(question, options: dict | list, best="", many=False, within=0, to="@people"):
  """Put a choice to people, never in prose alone. Weigh first and take a clear leader yourself. Go on with other work and await an option, their own words, or a list with many=True.
  options maps each answer to [weight of 100, pros and cons, preview]. Markdown, in say() too, draws a fence `diff` and a row `![](shot.png)`. best is the most correct one. It holds after within=3600 seconds unanswered."""
  return _choose(question, options, best, many, within, to)

# What follows is in no text that you read at your start. await read("furb://kits/choose/agent.py", span()) shows it.
COMMANDS = {"later": "Put a question off", "choose": ""}

def _choose(question, options, best, many, within, to, again=""):
  """The answers stand in the answer_type, so any client can offer them. What each one does and shows goes beside it, in the place that an agent has for its first replies."""
  put = options, best, many, within, to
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
  if not best and (within or not (many and told)): raise Refused(f"best is missing: name the most correct answer, however much work it is, of {[*looks]}. When you cannot, weigh again before you ask" + ", or say best=[] when he may take none" * many)
  answer_type = f"typing.Literal[{', '.join(map(repr, looks))}] | str"
  a = call("ask", to, f"list[{answer_type}]" if many else answer_type, question, [{"looks": looks, "best": best, "weights": weights, "until": within and loop().time() + within, **({"again": again} if again else {})}])
  def made(got):
    """A question of his in place of an answer chooses nothing: the program that waits for a choice ends there, and the agent answers him first."""
    late and late.cancel()
    if asks_ := next((x for x in (got if many else [got]) if isinstance(x, str) and x not in looks and re.search(r"[?？]\W*$", x)), ""):
      a.again = lambda said: _choose("\n\n".join([question, "> " + asks_.strip().replace("\n", "\n> "), said]), *put, a.id)
      raise Refused(f"nothing is chosen yet, he asks back: {asks_}\nAnswer him by `await {a.id}.again('your answer')`: it puts the same choice again, with your words below it")
    return got
  late, a.made = None, made
  if within:  # its clock ends with it, however it ends, since a program that nothing can wake is found only once no clock runs
    late = loop().call_later(within, lambda: _late(a, best if many else best[0]))
    a.cancel = lambda msg=None: late.cancel() or Call.cancel(a, msg)
  return a

WORDS = {"later": {"name": "question"}}

def _late(a, value):
  if a.id in _off() or calls.pop(a.id, None) is not a: return  # one that he put off stays open, as he read
  send("stop", a.id)
  to_inbox(a.id, "Nobody answered in time, so your best holds.")
  finish(a, value)

def _open(): return {a.id: a for a in calls.values() if a.what[0] == "ask" and a.what[1][0][:1] == "@" and not any("state" in x for x in a.what[1][3] if isinstance(x, dict))}

def later(name="", on=True):
  """Put a question to people off: it leaves the card and stays open, and nobody is asked again until on=False takes it up. With no name it is the newest."""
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
