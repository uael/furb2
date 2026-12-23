"""choose: people pick among the answers that you propose, or write their own."""

def choose(question, options: dict | list, best="", many=False, within=0, to="@people"):
  """Put a choice to people. Go on with other work, and await it where you need the answer: the text of an option, or their own words, or a list of them with many=True.
  options maps each answer to what it does, or to [what it does, a preview in Markdown]. best is the one that you recommend. Several that you make at once are asked together.
  With within=3600, best holds when nobody answers in so many seconds."""
  return _choose(question, options, best, many, within, to)

# What follows is in no text that you read at your start. await read("furb:kits/choose/agent.py", span()) shows it.

def _choose(question, options, best, many, within, to):
  """The answers stand in the answer_type, so any client can offer them. What each one does and shows goes beside it, in the place that an agent has for its first replies."""
  if not isinstance(options, dict): options = dict.fromkeys(options, "")
  looks = {name: [said, ""] if isinstance(said, str) else [*said, "", ""][:2] for name, said in options.items()}
  best = [best] * bool(best) if isinstance(best, str) else [*best]
  if not looks or not all(isinstance(x, str) and x.strip() for x in looks): raise Refused("options needs a text for each answer. For words alone use ask(str, question, '@people')")
  if to[:1] != "@": raise Refused(f"choose() asks people, as @people or @ada. ask() asks an agent such as {to}")
  if wrong := [x for x in best if x not in looks]: raise Refused(f"best is none of the options: {wrong}")
  if len(best) > 1 and not many: raise Refused("best is one option, or several with many=True")
  if within and not best: raise Refused("within needs best: it holds when nobody answers in time")
  answer_type = f"typing.Literal[{', '.join(map(repr, looks))}] | str"
  late = loop().call_later(within, lambda: _late(a, best if many else best[0])) if within else None
  def made(got):
    if late: late.cancel()
    return got
  a = call("ask", to, f"list[{answer_type}]" if many else answer_type, question, [{"looks": looks, "best": best, "until": within and loop().time() + within}], made=made)
  if late:  # a stop gives no answer to made, and a callback on the call would count as a program that awaits it
    ends = a.cancel
    a.cancel = lambda msg=None: late.cancel() or ends(msg)
  return a

def _late(a, value):
  if calls.pop(a.id, None) is not a: return
  send("stop", a.id)
  to_inbox(a.id, "Nobody answered in time, so your best holds.")
  finish(a, value)
