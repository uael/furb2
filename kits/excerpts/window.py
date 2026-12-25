"""excerpts in the window: /quote lists the points of the last answer, and those that he ticks stand in his message as quotes, with room below each."""
import re
own = state("excerpts", of="", ticks=[], on=0, first=0)  # the answer that shows, the points that he ticked in any answer as [answer, number], the lit one and the first that shows
draft, view = state("draft", text="", caret=0), state("view")

@functools.lru_cache(20)
def points(said):
  """The points of an answer: each entry of a list and each paragraph, as it was written. Code, tables and headings are none."""
  made, code, open_ = [], False, False
  for row_ in said.split("\n"):
    if row_.lstrip()[:3] == "```": code, open_ = not code, False; continue
    if code or not row_.strip() or re.match(r"\s*(#{1,6} |\||---)", row_): open_ = False; continue
    entry = re.match(r"\s*(?:[-*+]|\d+[.)])\s+(?:\[[ x]\] )?(.+)", row_)
    if entry or not open_: made.append(entry[1] if entry else row_.strip().removeprefix("> ")); open_ = True
    else: made[-1] += " " + row_.strip()
  return made

def answers(): return [i for i in items if i.sort == "talk" and i.who in agents and i.to in ("", "@people", "@" + me.who) and points(i.text)]
def answer_(): return next((i for i in items if str(i.key) == own.of), None)
def plainly(said): return re.sub(r"\*\*|__|`", "", re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", said))

class Quote(View):
  """The points of one answer. Space or a press ticks one, and enter takes those that are ticked."""
  def room(self):
    i = answer_()
    if not i: return middle(text(("The answer is gone. esc closes", "dim")))
    those, high = points(i.text), max(3, me.height - 14)
    own.on = min(own.on, len(those) - 1)
    own.first = max(0, min(max(own.first, own.on - high + 1), own.on, len(those) - high))
    head = text(("Quote  ", "bold"), (f"points of {i.who}, {clock(i.at)}", "dim"), right=(f"{len(own.ticks)} chosen" if own.ticks else f"{own.on + 1} of {len(those)}", "faint"), cut=True)
    def one(n): return text((plainly(those[n]), "bold" if n == own.on else ""), lead=("[✓] ", "accent") if [own.of, n] in own.ticks else ("[ ] ", "dim"), fill="pick" if n == own.on else "", on=f"point {n}", **({"most": 5} if n == own.on else {"cut": True}))
    return column(paged(column(head, "", *map(one, range(own.first, min(len(those), own.first + high))))), middle(""))
  def move(self, by): own.on = max(0, min(own.on + by, many_() - 1))
  def keys(self):
    if not many_(): return []
    return [("space", "tick", lambda: ticks(own.on)), ("enter", "quote", puts), *[("← →", "answers", lambda: turns(-1))] * (len(answers()) > 1), ("↑ ↓", "move", ""), ("a", "all", all_)]
  def __call__(self, name, *x):
    if name in ("left", "right"): return turns(-1 if name == "left" else 1)
    super().__call__("space" if name == "type" and x[0][:1] == " " else name, *x)

def many_(): return len(points(i.text)) if (i := answer_()) else 0
def all_():
  here = [[own.of, n] for n in range(many_())]
  own.ticks = [x for x in own.ticks if x not in here] + here * (not all(x in own.ticks for x in here))
def ticks(n): own.on, own.ticks = n, [x for x in own.ticks if x != [own.of, n]] + [[own.of, n]] * ([own.of, n] not in own.ticks)
def turns(by):
  """The answer before this one, or the next. What he ticked in it stays."""
  those = [str(i.key) for i in answers()]
  n = those.index(own.of) + by if own.of in those else -1
  if 0 <= n < len(those): own.of, own.on, own.first = those[n], 0, 0
def puts():
  """The chosen points, or the lit one, go into his message, and the caret stands below the first."""
  i = answer_()
  if shown := Quote.shown(): shown.end()
  if not i: return
  before = draft.text.rstrip() + "\n\n" if draft.text.strip() else ""
  chosen_ = own.ticks or [[own.of, own.on]]
  quoted_ = [f"> {point}\n" for a in answers() for n, point in enumerate(points(a.text)) if [str(a.key), n] in chosen_]
  if not quoted_: return
  emit("fill", before + "\n\n".join(quoted_))
  draft.caret, own.ticks = len(before) + len(quoted_[0]), []

@click("point")
def _(n): ticks(int(n))
@wheel("point")
def _(rows): Quote().move(rows)

@command
def quote():
  """Take points of the last answer into your message, with room for your words below each."""
  if Quote.shown(): return
  if not (those := answers()): return notice("no answer has a point to quote yet", "warn", 4)
  one = next((i for i in reversed(those) if i.who == view.agent), those[-1])
  own.of, own.ticks, own.on, own.first = str(one.key), [], 0, 0
  Quote.open()
