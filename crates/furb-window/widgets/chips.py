"""chips: what he pastes or names stands as one thing in his draft, at its place, and as the same thing in his message: a picture, a file, a skill or a long text.
The draft holds the words of a chip, `held` knows what is behind them, and what is sent holds that whole. So a message that comes back into the input has its chips again."""

chips = state("chips", held={}, kinds={})  # by the words that stand in the draft: [kind, what is behind them], and what each name in it was last seen to be
was = types.SimpleNamespace(at=0, kinds={})  # where the caret stood before the last key, and the kinds of the last frame
LINES, LETTERS = 6, 800  # a paste from there on is a chip
IMAGE = re.compile(r"\.(png|jpe?g|gif|webp|bmp|tiff?|heic)$", re.I)
BEHIND = re.compile(r'<pasted lines="(\d+)">\n|!\[([^\]\n]+)\]\(((?:[^()\n]|\([^()\n]*\))+)\)')
NAMED = re.compile(r"(?<![\w@$/.~-])(?:@\"[^\"\n]+\"|@[\w.~/-]*[\w/]|\$[a-z][\w:-]{2,})(?![\w/-])")  # also one that was typed

SORT_SIGNS["skill"] = "$", "rose"
@wrap("theme")
def _(looks): return looks | {f"chip-{kind}": f"{seen_on(looks[hue], looks['mark'][3:], 4.5)} {looks['mark']}" for kind, hue in {"picture": "keyword", "paste": "number", **{kind: hue for kind, (_, hue) in SORT_SIGNS.items()}}.items()}

@once
def signs_know(): return {sign: {g[0] for g in call("complete", sorts("complete")[sign], "") or []} for sign, _ in signed()}
def kind_of(word, here=False):
  """What a name in a message is, as its row in the list says, "" when nothing bears it, or None while that is not known yet. In the input a path has to be there, and on the page its form is enough, since it can be gone by now."""
  name = word[1:].strip('"')
  if word[0] != "@": return "skill" * (name in those) if (those := signs_know().get(word[0])) else None
  if name in agents: return "agent"
  if name in ("everyone", me.who, *people()): return "person"
  folder = name[-1:] == "/"
  if not here and re.search(r"[/.]", name): return "folder" if folder else "file"
  got = look(paths=name, to=view.agent) if here or not asked_paths(name) else asked_paths(name)["got"]  # the very question of the list, so none waits for a second one. On the page once is enough
  if not me.whole or "came" not in asked_paths(name): return None
  return "folder" * any(p.startswith(name) for p in got) if folder else "file" * (name in got)
def as_listed(word, kind): return SORT_SIGNS[kind][0] + word[1:]  # as long as it was, so each place in it stays, and a copy of it finds the way back

def titled(what):
  """What a long text is, in a few words."""
  many_, rows_ = what.count("\n") + 1, what.split("\n")
  if many_ == 1: return f"{len(what):,} characters"
  if re.search(r"(?m)^(diff --git |@@ -\d)", what): return f"diff +{sum(r[:1] == '+' and r[:3] != '+++' for r in rows_)} −{sum(r[:1] == '-' and r[:3] != '---' for r in rows_)}"
  sort = "fault " if "Traceback (most recent call last)" in what else "JSON " if what.lstrip()[:1] in ("{", "[") and what.rstrip()[-1:] in ("}", "]") else ""
  return f"{sort}{many_:,} lines"

def label_of(kind, what, there, name=""):
  """The words of a new chip, none of which breaks over two rows. Two that would read the same get a number."""
  if kind == "picture" and not name:
    count = next(n for n in range(1, 1000) if not any(f"image-{n}." in one for one in there))
    name = f"image-{count}.{IMAGE.search(what)[1].lower().replace('jpeg', 'jpg')}"
  said = (("⊡ " + name) if kind == "picture" else "≡ " + titled(what)).replace(" ", "\u00a0")
  return next(one for one in (said, *(f"{said}\u00a0·{n}" for n in range(2, 1000))) if one not in there or there[one][1] == what)

@functools.lru_cache(200)
def chips_in(said):
  """A message as its words and chips, in their order: a text, or [the words of the chip, its kind, what is behind it, how it was sent]."""
  made, there, at, seek = [], {}, 0, 0
  while m := BEHIND.search(said, seek):
    seek = m.end()
    if m[1]:
      rest = said[m.end():].split("\n", int(m[1]))
      if len(rest) <= int(m[1]) or not rest[-1].startswith("</pasted>"): continue
      kind, what, end, name = "paste", "\n".join(rest[:-1]), len(said) - len(rest[-1]) + 9, ""
    elif IMAGE.search(m[3]): kind, what, end, name = "picture", m[3], m.end(), m[2]
    else: continue
    label = label_of(kind, what, there, name.rsplit("/", 1)[-1])
    there[label] = [kind, what]
    made += [said[at:m.start()], [label, kind, what, said[m.start():end]]]
    at = seek = end
  return [one for one in [*made, said[at:]] if one]

def spots(said, held=None):
  """Where the chips of the draft stand in it: (from, to, its words)."""
  those = sorted((one for one in (chips.held if held is None else held) if one in said), key=len, reverse=True)
  return [(m.start(), m.end(), m[0]) for m in re.finditer("|".join(re.escape(one) + r"(?![\w/-])" * (one[0] in "@$") for one in those), said)] if those else []

@widget("as sent")
def whole(said, held=None):
  """A draft as it is sent, with what is behind each chip. held is that of another window."""
  made, at = [], 0
  for lo, hi, label in spots(said, held):
    kind, what = (held or chips.held)[label]
    made += [said[at:lo], f'<pasted lines="{what.count(chr(10)) + 1}">\n{what}\n</pasted>' if kind == "paste" else f"![{label[2:]}]({what})".replace("\u00a0", " ", label.count("\u00a0") - 1) if kind == "picture" else label]
    at = hi
  return "".join(made) + said[at:]

def taken(kind, what, label="", beside=""):
  """Keep what is behind a chip, for the words that stand for it. beside comes in with it and stands not there yet: its chips stay too."""
  there = {one: held for one, held in chips.held.items() if one in draft.text or one in beside}
  label = label or label_of(kind, what, there)
  chips.held = {**there, label: [kind, what]}
  return label

def folded_in(said):
  made = ""
  for one in chips_in(said): made += one if isinstance(one, str) else taken(one[1], one[2], beside=made)
  return made

put_in, puts_all, completes = change, fill, tab
def change(lo, hi, new=""):
  for a, b, _ in spots(draft.text) if lo != hi else ():
    if lo < b and hi > a: lo, hi = min(lo, a), max(hi, b)
  put_in(lo, hi, new)
fill = on("fill")(lambda text: puts_all(folded_in(text) if "<pasted lines=" in text or "](" in text else text))  # a kit gives a text so too

@key("tab")
def tab():
  """What was taken from the list of @ or $ is one thing from then on."""
  at, got = word(), found()
  one = got[now.pick % len(got)] if got and at and at[0] in ("@", "$") else None
  completes()
  if not one or at[0] == "@" and one[3:] != ["file"]: return
  label = f'@"{one[0]}"' if at[0] == "@" and " " in one[0] else at[0] + one[0]
  if draft.text[:draft.caret].rstrip(" ").endswith(label): taken("skill" if at[0] == "$" else "file", one[0], label)

# A path with an ending, one below a folder that each machine has, or an image below the folder of the session, as git status names it: so /api/v1/users stays the words that it is.
DROPS = re.compile(r"(~|/).*/?[^/]+\.\w{1,8}$|(~|/(Users|home|root|tmp|private|Volumes|mnt|media|opt|var|etc|srv|usr))/.*[^/]|(?i:[^\s:]+/[^/]+\.(png|jpe?g|gif|webp|bmp|tiff?|heic)$)")

def dropped(said):
  """The paths of files that were dropped on the window or pasted, as a terminal writes them, else none."""
  if "\n" in said.strip() or len(said) > 4000: return []
  those = [re.sub(r"\\(.)", r"\1", one.strip("'\"").removeprefix("file://")) for one in re.findall(r"'[^']+'|\"[^\"]+\"|(?:\\.|\S)+", said)]
  return [one.rstrip("/") for one in those] if those and all(DROPS.match(one) for one in those) else []

def names_file(path):
  """How a file stands in a message. One whose name has a blank stands between quotes, so that its end can be seen."""
  return f"@{path}" if NAMED.fullmatch(f"@{path}") else f'@"{path}"'

@key("paste")
def pastes(said):
  paths = dropped(said)
  if paths:
    new = ""
    for one in paths: new += " " * bool(new) + (taken("picture", one, beside=new) if IMAGE.search(one) else taken("file", one, names_file(one), new))
  elif said.count("\n") + 1 >= LINES or len(said) >= LETTERS: new = taken("paste", said.strip("\n"))
  else: return False
  lo, hi = picked() or (draft.caret, draft.caret)
  before, after = draft.text[:lo], draft.text[hi:]
  draft.start, draft.back = None, 0
  change(lo, hi, " " * bool(before and not before[-1].isspace()) + new + " " * (not after[:1].isspace()))

@on("key", "type", "paste", "click", "caret", "refused", "line")
def settles(*_):
  """The caret stands before a chip or after it, and a message that came back whole gets its chips."""
  if "<pasted lines=" in draft.text: fill(draft.text)
  for lo, hi, _ in spots(draft.text):
    if lo < draft.caret < hi: draft.caret = hi if draft.caret > was.at else lo
  was.at = draft.caret

def under(at): return next((one for one in spots(draft.text) if one[0] <= int(at) < one[1]), None)
def back_as_text(lo, hi, label): put_in(lo, hi, chips.held[label][1])
def does(one):
  """What a press on a chip of the draft does."""
  kind, what = chips.held[one[2]]
  if kind == "paste": back_as_text(*one)
  elif kind == "skill": chips.held = {k: v for k, v in chips.held.items() if k != one[2]}; put_in(*one[:2], "$")  # its list opens
  else: pressed(f"file {what}")

@on("caret")
def _(at, how):
  one = under(at)
  if how not in ("drag", "word", "line") and one and draft.start is None: does(one)
@tip("caret")
def _(at):
  if not (one := under(at)): return None
  kind, what = chips.held[one[2]]
  return [(short(what.strip().split("\n")[0], 90) if kind == "paste" else what, ""), ("   click to " + {"paste": "turn it back into text", "skill": "choose another"}.get(kind, "open"), "faint")]
@menu("caret")
def _(at):
  if not (one := under(at)): return []
  kind, what = chips.held[one[2]]
  first = ["put the text back", lambda: back_as_text(*one)] if kind == "paste" else ["choose another", lambda: does(one)] if kind == "skill" else ["open it", lambda: pressed(f"file {what}")]
  return [["Pasted text" if kind == "paste" else what, None], first, ["copy it" if kind == "paste" else "copy its name" if kind == "skill" else "copy its path", lambda: copy(what)], ["take it out", lambda: change(*one[:2])]]

@wrap("input")
def chipped(box_):
  """Each chip of the draft on its own ground."""
  those = [[lo, hi, chips.held[label][0]] for lo, hi, label in spots(draft.text)]
  if not draft.python: those += [[m.start(), m.end(), kind] for m in [*NAMED.finditer(draft.text[:20000])][:40] if not any(lo <= m.start() < hi for lo, hi, _ in those) and (kind := chips.kinds.get(m[0]) if (k := kind_of(m[0], True)) is None else k)]
  said, was.kinds = draft.text, {draft.text[lo:hi]: kind for lo, hi, kind in those}
  for lo, hi, kind in those:
    if said[lo] == "@": said = said[:lo] + as_listed(said[lo:hi], kind) + said[hi:]
  sought_ = [[*m.span(), "bold accent"] for m in re.finditer(re.escape(so), draft.text, re.I)] if draft.back and (so := draft.held.strip()) else []
  def put(x):
    if not isinstance(x, list): return x
    if len(x) == 4 and x[0] == "e" and x[2] == draft.text: return ["e", {**x[1], "inks": [[lo, hi, f"chip-{kind}"] for lo, hi, kind in those] + sought_}, said, *x[3:]]
    return [put(y) for y in x]
  return put(box_)

@on("drawn")
def _(*_):
  if was.kinds != chips.kinds: chips.kinds = was.kinds

# The same chips in his message on the page.

def with_chips(said):
  """A message with the words of its chips. A picture that stands alone in its row is drawn, where the terminal can."""
  made, those = "", chips_in(said)
  for n, one in enumerate(those):
    if isinstance(one, str): made += one; continue
    alone = one[1] == "picture" and me.cell and "(" not in one[2] and (not made or made[-1] == "\n") and (n + 1 == len(those) or str(those[n + 1])[:1] == "\n")
    made += one[3] if alone else one[0]
  return made

@widget("chipped")
def cells(piece, those={}, key=""):
  """A piece of a text as pieces, with each name and chip in it by the sign and the ink that its row in the list has."""
  said, look_, *on = piece
  if on or look_ not in ("", "bold", "italic", "dim"): return [piece]
  made, at = [], 0
  for m in re.finditer("|".join([*map(re.escape, sorted(those, key=len, reverse=True)), NAMED.pattern]), said):
    if m[0] in those: n, kind, what = those[m[0]]; shown, press_ = m[0], f"pasted {n} {key}" if kind == "paste" else f"file {what}"
    elif kind := kind_of(m[0]): shown, press_ = as_listed(m[0], kind), f"{kind} " + m[0][1:].strip('"')
    else: continue
    made += [[said[at:m.start()], look_], [shown, f"chip-{kind}", *[press_.replace("folder ", "file ", 1)] * (kind != "person")]]
    at = m.end()
  return [p for p in [*made, [said[at:], look_]] if p[0]] if at else [piece]

def dressed(node, i):
  those = {one[0]: (n, *one[1:3]) for n, one in enumerate(chips_in(i.text)) if not isinstance(one, str)}
  if not those and not NAMED.search(i.text): return node
  def walk(x):
    if x[0] == "c":
      made = []
      for y in x[2]:
        made.append(walk(y))
        for piece in made[-1][2] if y[0] == "t" else ():
          if len(piece) > 2 and piece[2].startswith("pasted ") and folds.get(piece[2]):
            what = chips_in(i.text)[int(piece[2].split(" ")[1])][2]
            made.append(aired(text(*(changed(what) if piece[0][2:6] == "diff" else [[what, ""]]), role="code"), "quiet", edge="none", pad=2))
      return [x[0], x[1], made]
    if x[0] in ("b", "r"): return [x[0], x[1], *([[walk(y) for y in x[2]]] if x[0] == "r" else map(walk, x[2:]))]
    if x[0] == "t" and x[1].get("role") != "code": return [x[0], x[1], [p for piece in x[2] for p in cells(piece, those, i.key)], *x[3:]]
    return x
  return walk(node)

def of_paste(which):
  n, _, key_ = which.partition(" ")
  item = next((i for i in items if i.key == key_), None)
  return key_, chips_in(item.text)[int(n)][2] if item else ""
@click("pasted")
def _(which): folds[f"pasted {which}"] = not folds.get(f"pasted {which}"); hold(of_paste(which)[0])
@tip("pasted")
def _(which): return [(short(of_paste(which)[1].strip().split("\n")[0], 90), ""), ("   click to " + ("fold" if folds.get(f"pasted {which}") else "open"), "faint")]
@menu("pasted")
def _(which): return [["Pasted text", None], ["copy it", lambda: copy(of_paste(which)[1])], ["put it into my message", lambda: quote(taken("paste", of_paste(which)[1]) + " ")]]
@click("skill")
def _(name): quote(taken("skill", name, f"${name}") + " ")
@tip("skill")
def _(name): return [(f"the skill {name}", ""), ("   click to put it into your message", "faint")]
