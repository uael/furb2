"""choose: people pick among your answers."""

def choose(question, options: dict | list, best="", many=False, within=0, to="@people"):
  """Put a choice to people, never in prose alone. Weigh first and take a clear leader yourself. Go on with other work and await an option, their own words, or a list with many=True.
  options maps each answer to [weight of 100, pros and cons, preview]. Markdown, in say() too, draws a fence `diff` and a row `![](shot.png)`. best is the most correct one. It holds after within=3600 seconds unanswered."""
  return _choose(question, options, best, many, within, to)

# What follows is in no text that you read at your start. await read("furb://kits/choose/agent.py", span()) shows it.

def _choose(question, options, best, many, within, to):
  """The answers stand in the answer_type, so any client can offer them. What each one does and shows goes beside it, in the place that an agent has for its first replies."""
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
  a = call("ask", to, f"list[{answer_type}]" if many else answer_type, question, [{"looks": looks, "best": best, "weights": weights, "until": within and loop().time() + within}])
  if within:  # its clock ends with it, however it ends, since a program that nothing can wake is found only once no clock runs
    late = loop().call_later(within, lambda: _late(a, best if many else best[0]))
    a.made = lambda got: late.cancel() or got
    a.cancel = lambda msg=None: late.cancel() or Call.cancel(a, msg)
  return a

def _late(a, value):
  if calls.pop(a.id, None) is not a: return
  send("stop", a.id)
  to_inbox(a.id, "Nobody answered in time, so your best holds.")
  finish(a, value)
