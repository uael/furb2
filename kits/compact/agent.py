"""compact: you choose what stays of a past that grew too long. me.used says how many tokens it had at your last reply."""
COMMANDS = {"compact": "Make the past of the agent shorter, and say what must stay", "clear": "Begin anew: the agent forgets what stands here, and you can still read it"}
vars(me).update({"used": 0, "window": 0, "cut": None} | vars(me))  # cut: the row at which this past began anew
_must, _why = [], set()  # what must stay, and what woke the agent, while it is asked
_KEY = re.compile(r"\b(?:sk|pk|hf|npm|glpat|gh[pousr]|github_pat|xox[abprs])[-_](?=[\w-]*\d)[\w-]{12,}|\b(?:AKIA|AIza|eyJ)[\w.-]{12,}")

def compact(keep=""):
  """Make your past shorter: you are asked what stays, and keep says what must. It begins by itself near the limit."""
  _must.append(keep)
  if len(_must) == 1: start(_shrink)

def clear():
  history[:] = [t for t in history if t[0] in asks]
  forget((), "A person began anew here by /clear. What was said before stands no more in your past, and await past('words') finds it: look there before you say that something is not here.")

def past(words, most=5):
  """The newest rows with these words from before your past was cut."""
  return call("furb", {"do": "find", "text": words, "most": most, "before": me.cut})

def _parts(names, room):
  """The newest of these parts that fit. Of the words of people some 8,000 tokens stay."""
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
    room = settings["start"] - 20000 - sum(sizes[name] for name in ("first", *asks))
    a = ask(str, f"""Your past has {me.used:,} tokens and is cut now.{" This must stay: " * any(_must)}{"; ".join(filter(None, _must))}
Answer with one text. Its first line names the parts that you need word for word, as "keep: reply12 bash7", {room:,.0f} tokens at most. The largest: {", ".join(f"{name} {size:,.0f}" for name, size in sizes.most_common(12))}
Below it stands what you must know of all else: what is under way and its next step, each rule that somebody gave, exact paths, numbers and errors, what is not proved yet and what failed. Later past("words") finds the rest.
By themselves stay what you owe, the last words of people, and your defs, plain values and Texts.
""" + "\n".join(more), me.name)
    got, late = await a, _must[1:]
    news.update(who for who in _why | me.why if who[:3] != "ask" and a.id not in source(who.strip("@")))  # a try to answer this wakes nobody
    keep = re.findall(r"[\w-]+", " ".join(re.findall(r"(?m)^\W*keep:(.*)", got)))
    forget(_parts(keep, room), _KEY.sub("[a key]", re.sub(r"(?m)^\W*keep:.*\n?", "", got)) + "".join(f"\nSaid after that: {one}" for one in late))
  finally: _must.clear(), _why.clear()

@on("done")
async def _full(id, value, error, *_):
  if id[:5] != "reply" or me.anew: return
  if _must: _why.update(me.why)
  most = next((most for name, most in settings["limits"].items() if me.model.startswith(name)), settings["limit"])
  if str(error)[:8] == "too long": forget(_parts([t[0].split()[-1] for t in history], settings["start"] / 2), "Your past was too long for your model, so its older half is gone: past('words') finds it.")
  elif me.used > min(most, 0.6 * (me.window or 1e9)): compact()
  elif me.used > settings["rest"] and (lasts := (value or {}).get("lasts")):  # as its maker says how long the past stays in the cache
    sent = me.sent
    await asyncio.sleep(max(0, lasts - 30))
    if me.sent == sent: compact()

@on("begin")
def _large(state="", rows={}, *_):
  if state: me.cut = loop.row
  sizes = collections.Counter({k: len(data) for k, (_, data) in rows.items() if k[:3] != "me."})
  if sizes.total() > 1000000: tell("past", f"Each compact carries your names. del what is over, largest first: {sizes.most_common(20)}")
