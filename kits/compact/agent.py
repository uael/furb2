"""compact: you choose what stays of a past that grew too long. me.used says how many tokens it had at your last reply."""
COMMANDS = {"compact": "Make the past of the agent shorter, and say what must stay"}
vars(me).update({"used": 0, "window": 0} | vars(me))
_must = []  # what somebody said must stay, while the agent is asked
_KEY = re.compile(r"\b(?:sk|pk|hf|npm|glpat|gh[pousr]|github_pat|xox[abprs])[-_](?=[\w-]*\d)[\w-]{12,}|\b(?:AKIA|AIza|eyJ)[\w.-]{12,}")

def compact(keep=""):
  """Make your past shorter: you are asked what stays, and keep says what must. It begins by itself near the limit."""
  _must.append(keep)
  if len(_must) == 1: start(_shrink)

def past(words, most=3):
  """Rows of all that you ever read, also before a compact, that hold these words, the newest first."""
  return call("furb", {"do": "find", "text": words, "most": most})

def _parts(names, room):
  """The newest of these parts that fit. Of the words of people the newest stay, some 8,000 tokens."""
  stay, said = [], 24000
  for t in history[::-1]:
    name = t[0].split()[-1]
    if t[0][0] == "@":
      t[1] = shorten(t[1], 8000)
      said -= len(t[1])
      if said < 0: history.remove(t)
    elif name in names:
      room -= len(t[1]) / 2.5
      if room > 0: stay.append(name)
  return stay

async def _shrink():
  try:
    more, sizes = [text for kit in kits.values() if (text := kit.get("BEFORE", str)())], collections.Counter()
    for who, text in history: sizes[who.split()[-1]] += len(text) // 2.5
    large = sorted(((len(repr(v)), k) for k, v in names.items() if k[:2] != "__"), reverse=True)[:8]
    room = settings["start"] - 20000 - sum(sizes[name] for name in ("first", *asks))
    got = await ask({"keep": list[str], "text": str}, f"""Your past has {me.used:,} tokens and is cut now.{" This must stay: " * any(_must)}{"; ".join(filter(None, _must))}
keep: the parts that you need word for word, such as "reply12", {room:,.0f} tokens at most. The largest: {", ".join(f"{name} {size:,.0f}" for name, size in sizes.most_common(12))}
text: what you must know of all else: what is under way and its next step, each rule that somebody gave, exact paths, numbers and errors, what is not proved yet and what failed. Later past("words") finds the rest.
By themselves stay what you owe, the last words of people, and your defs, plain values and Texts. del what you need no more, the largest first: {", ".join(f"{k} {size:,}" for size, k in large)}
""" + "\n".join(more), me.name)
    late = _must[1:]
    forget(_parts(got["keep"], room), _KEY.sub("[a key]", got["text"]) + "".join(f"\nSaid after that: {one}" for one in late))
  finally: _must.clear()

def _limit():
  own = [most for name, most in settings["limits"].items() if me.model.startswith(name)]
  return min(own[0] if own else settings["limit"], 0.6 * (me.window or 1e9))

@on("done")
async def _full(id, value, error, *_):
  if id[:5] != "reply" or me.anew: return
  if str(error)[:8] == "too long": forget(_parts([t[0].split()[-1] for t in history], settings["start"] / 2), "Your past was too long for your model, so its older half is gone: past('words') finds it.")
  elif me.used > _limit(): compact()
  elif me.used > settings["rest"]:  # before the cache ends, which would cost as much
    sent = me.sent
    await asyncio.sleep(3300)
    if me.sent == sent: compact()
