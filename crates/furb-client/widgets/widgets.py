"""widgets: the page from its top to its foot: its colors, what people and agents said, and the programs that ran or run."""
def mix(one, two, share):
  """A color between two others, so each shade follows the paper of the terminal."""
  a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (one, two))
  return "#" + "".join(f"{round(x + (y - x) * share):02x}" for x, y in zip(a, b))
def luma(color):
  one = [v / 12.92 if (v := int(color[i:i + 2], 16) / 255) <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for i in (1, 3, 5)]
  return 0.2126 * one[0] + 0.7152 * one[1] + 0.0722 * one[2]
@functools.lru_cache(64)
def seen_on(color, paper, least):
  """A color as near to this one as can be read on a paper: its contrast is that high at least."""
  toward = "#ffffff" if luma(paper) < 0.18 else "#000000"
  for step in range(21):
    made = mix(color, toward, step / 20)
    a, b = luma(made), luma(paper)
    if (max(a, b) + 0.05) / (min(a, b) + 0.05) >= least: return made
  return made
@draws("inks")
def inks(below, dark):
  """What each look is mixed from: the color of a text, and the hues. A kit can give others, and all are made to be read on the paper."""
  return dict(ink="#e8e6e3", accent="#e0935a", you="#86a8e0", good="#74b3b0", bad="#e8757c", warn="#ddb35f", keyword="#b7a0cf", string="#8db9b1", number="#cfb088", call="#9fb6d0", rose="#d09aa4", link="#8fb4c6") if dark else \
    dict(ink="#1f1d1b", accent="#b5551d", you="#2c5fb3", good="#1d6d70", bad="#bf2f3a", warn="#8a5d00", keyword="#70508f", string="#27655f", number="#7d5620", call="#3a5878", rose="#96404f", link="#2a5f78")
@functools.lru_cache(4)
def looks_on(paper, inks_):
  """The words that name a look. Each color is made for the paper of this terminal, so a text reads on the paper and on each panel."""
  dark = luma(paper) < 0.18
  hues = dict(inks_)
  ink = hues.pop("ink")
  panel, quiet, tab = (mix(paper, ink, a if dark else b) for a, b in ((0.09, 0.07), (0.045, 0.035), (0.24, 0.18)))
  stands_ = "on:" + mix(paper, hues["accent"], 0.3)  # where he stands in a list, and what a press does: warm, since grey on grey is hard to see
  hues = {k: seen_on(v, panel, 4.5) for k, v in hues.items()}
  tint = lambda k, share: "on:" + mix(paper, hues[k], share)
  return hues | {"dim": seen_on(mix(paper, ink, 0.62), panel, 4.5), "faint": seen_on(mix(paper, ink, 0.45), panel, 3.1), "line": mix(paper, ink, 0.2), "ember": seen_on(mix(paper, hues["accent"], 0.8), panel, 4.5), "lit": "#fff1e2" if dark else "#2b1204",
    "fill": "on:" + panel, "quiet": "on:" + quiet, "tab": "on:" + tab, "mark": stands_, "over": "#ffffff" if dark else "#000000",
    "plus": tint("good", 0.13), "minus": tint("bad", 0.13), "plusword": tint("good", 0.32), "minusword": tint("bad", 0.32), "live": tint("accent", 0.13),
    "float": "on:" + mix(paper, ink, 0.15 if dark else 0.11), "found": f"{paper} on:{hues['warn']}", "code": mix(paper, ink, 0.82) + " on:" + mix(paper, ink, 0.08), "link": hues["link"] + " under"}

@draws("theme")
def theme(below):
  looks_ = looks_on(me.paper, tuple(show("inks", luma(me.paper) < 0.18).items()))
  still_ = {} if setting("motion", True) else dict.fromkeys(("glow", "glow-soft", "turns"), "")  # with no look of its own such a word stands still
  return looks_ | still_ | {f"chip-{kind}": f"{seen_on(looks_[hue], looks_['float'][3:], 4.5)} {looks_['float']}" for kind, hue in dict(picture="keyword", paste="number", file="call", skill="rose").items()}
@draws("screen")
def screen(below):
  """The page. What stands over the input are the views that stand by the facts, such as the card of a question."""
  told_ = [text((said, look_), lead="  ", most=3) for said, look_, _ in notices]
  those = [v for v in views() if v.name != "Input" and v.stands()]
  told_ += [node for v in those if v.floats for node in [guarded(v.kit, v.name, v.draw)] if node is not FAILED]
  whole_ = next((v for v in reversed(those) if v.room), None) or next((under for v in those if v.floats and (under := one(v.was)) and under.room), None)
  middle_ = guarded(whole_.kit, whole_.name, whole_.draw) if whole_ else None
  if whole_ and middle_ is not FAILED: return column(paged(show("top")), paged(show("asks in a row", questions()[0])) if questions() else "", middle_, paged(column(*told_)) if told_ else "", paged(show("foot")))
  over_ = [guarded(v.kit, v.name, v.draw) for v in those if not v.room and not v.floats]
  air = [""] * (me.height >= 24)  # what he reads, what he types and what the keys do stand apart
  return column(paged(show("top")), "", show("room"), *air, paged(column(*told_)) if told_ else "", *[paged(node) for node in over_ if node and node is not FAILED], paged(show("input")), *air, paged(show("foot")))

@draws("top")
def top(below):
  """Where he is, and what is wrong with the way there."""
  folder, _, last = homed(str(view.talk.state.get("cwd") or me.folder)).rstrip("/").rpartition("/")
  why = [("a newer furb is here  ", "dim"), ("take it", "accent", "newer")] if me.newer else []
  if not me.linked or view.id and not view.talk.come: why = [*shine("loading the session" if me.linked else me.why or "starting", "warn"), (f" {seconds(me.now - (me.since or me.began))}", "dim")]
  if not why and not breadth(): why = [(*one_, "view sessions") for one_ in counted([s for s, _ in near() if s["id"] != view.id])]  # with no side beside the talk
  back = [(*icon("back"), "back")] * bool(view.was) + [(*icon("next"), "ahead")] * bool(view.ahead)
  room_ = me.width - 2 * edge() - 14 - measured(back) - len(me.at + view.talk.name) - measured(pieces(why))
  folder, _, last = tailed(f"{folder}/{last}" if folder else last, room_).rpartition("/")
  return text(("furb  ", "bold accent"), *back, (f"{me.at}  " * bool(me.at), "warn"), (view.talk.name + "  " * bool(view.talk.name), "bold", "view sessions"), (folder + "/" * bool(folder), "dim", "folder"), (last or "/", "", "folder"), right=why, cut=True)
press("back", tip="click to go back")(lambda _: goes_back())
press("orders", tip="click to do it")(lambda line: order(line))
press("newer", tip="click to take the newer furb. What runs goes on")(lambda _: reload())
press("folder", tip="click to copy the path")(lambda _: copy(str(view.talk.state.get("cwd") or me.folder)))
press("view", tip="click to open it")(lambda name: show_view(name.capitalize()))
press("ahead", tip="click to go forward again")(lambda _: view.ahead and goes_to(view.ahead[-1]))
def goes_back():
  if view.was: view.ahead.append(view.id); goes_to(view.was.pop(), back=True)

@draws("status")
def status(below):
  """What the tab of the terminal says, with the question that calls him when he looks elsewhere."""
  if those := questions(): return ["asks", short(unmarked(those[0].text), 80), those[0].key]
  return ["works" if any(shown(a) or a.kind == "reply" for a in running()) else "rests", view.talk.name or me.folder.rpartition("/")[2] or "furb"]

# The place where he reads.
place = state("place", key="", skip=0)  # the last row that he sees and how many of its own are below, or no key at the end
sight = types.SimpleNamespace(hold="", drawn={}, last="", ends=True, seek=None, hit=None, to=False, none="", left=0.0)  # hold: the row that he pressed
OWN = ((r"history\.clear\(\); forget\(\)", "clear"), (r"me\.model = ('[^']*')(?:; resume\(\))?", "model"), (r"me\.cwd = ('[^']*')", "cd"))  # what a command of the window runs
def typed_as(code_):
  """A program of a person as he wrote it: /name with its words where it is one command."""
  code_ = re.sub(r"\A\s*__builtins__\['(\w+)'\]\(", r"\1(", code_)
  if own := next((" ".join([f"/{name}", *map(ast.literal_eval, m.groups())]) for shape, name in OWN if (m := re.fullmatch(shape, code_.strip()))), ""): return own
  try: node = ast.parse(code_.strip(), mode="eval").body
  except SyntaxError: return code_
  if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name) or node.func.id not in [c["name"] for c in commands()]: return code_
  as_word = lambda x: {True: "yes", False: "no"}.get(value, str(value)) if isinstance(value := ast.literal_eval(x), bool) else str(value)
  try: words_ = [as_word(x) for x in node.args] + [f"{k.arg}={as_word(k.value)}" for k in node.keywords]
  except ValueError: return code_
  return " ".join([f"/{node.func.id}", *words_])
def unsent():
  """What he sent and no row holds yet, as it will stand there."""
  return [Said(view.talk, key_, s.at, me.who, s.line.get("text") or typed_as(s.line.get("code", "")), plain=s.line["do"] == "run", got=s.got) for key_, s in sent.items() if s.line["do"] in ("say", "ask", "run") and s.line.get("in") == view.id and s.row not in view.talk.here]

def drawn_row(one):
  """A row as the last frame had it, while no word came and it asks for no frame of its own, as all does that time changes."""
  key_ = key_of(one)
  if (had := sight.drawn.get(key_)) and had[0] == (me.seq, me.width, me.height): return had[1]
  due, me.due = me.due, None
  node = show("programs", one) if isinstance(one, list) else show("program" if one.kind == "reply" else "command", one) if isinstance(one, Act) else show(one.sort, one)
  if me.due is None: sight.drawn[key_] = (me.seq, me.width, me.height), node
  me.due = min((t for t in (due, me.due) if t), default=None)
  return node

@draws("room")
def room(below):
  """The rows from where he reads upwards, one and a half screens of them. The painter keeps the row that he reads in its place."""
  rows, keys, t = [*page()], [*page_keys()], view.talk
  last = next((n for n in range(len(rows), 0, -1) if isinstance(rows[n - 1], list) or rows[n - 1].place < 1 << 60), 0)
  rows[last:last] = new = unsent()  # above what runs, as it will stand once the log has it
  keys[last:last] = map(key_of, new)
  if not rows and me.barred and not view.id: return middle(text((me.barred, "warn")))
  if not rows: return middle(show("welcome") if t.come else text(*shine("Loading the session", "dim")) if me.now - me.began >= 1 else again(1) or "")
  at = keys.index(place.key) if place.key in keys else -1
  if at < 0: at, place.skip = len(rows) - 1, 0
  skip, hold = place.skip, sight.hold
  if sight.to and sight.hit: at = keys.index(sight.hit[0]) if sight.hit[0] in keys else at
  if hold or sight.to:  # what he opens or seeks can need the rows below it too, and only the painter knows how many
    while at < len(rows) - 1 and skip < 2 * me.height: at += 1; skip += me.laid.get(keys[at], 1)
  sight.last, sight.ends = keys[at], at == len(rows) - 1
  tall = [*map(me.laid.get, keys, itertools.repeat(4))]
  below_, all_ = sum(tall[at + 1:]) + skip, sum(tall)
  made, left = [], me.height * 3 // 2 + skip
  while at >= 0 and left > 0:
    if node := drawn_row(rows[at]): made.append([keys[at], node]); left -= me.laid.get(keys[at], 1)
    at -= 1
  if at < 0 and t.first and not t.whole: older(); made.append(["older", text(*shine("loading more", "dim"), lead="  ")])
  if len(sight.drawn) > 400: sight.drawn.clear()
  return feed(made[::-1], skip, seek=sight.seek or "", hit=sight.hit, to=sight.to, hold="" if sight.to else hold, stay=not sight.ends or skip > 0, calm=not any(a.kind == "reply" for a in running()), **({"bar": [max(0, all_ - me.room - below_), me.room, all_]} if all_ > me.room else {}), left=edge(), inset=edge())

@on("laid")
def _(*_):
  """The painter says where the page stands: at its end it follows what comes, and else it stays at the row that he reads."""
  sight.hold, sight.to = "", False
  place.key, place.skip = ("", 0) if sight.ends and not me.skip else (sight.last, me.skip)

def scroll(rows):
  """Move by so many rows, up when it is above zero."""
  keys = page_keys()
  if not keys: return
  at, skip = keys.index(place.key) if place.key in keys else len(keys) - 1, place.skip + rows
  tall = lambda n: me.laid.get(keys[n], 4)
  while at and skip >= tall(at): skip -= tall(at); at -= 1
  above_ = 0
  for n in range(at, -1, -1):
    if (above_ := above_ + tall(n)) - skip >= me.room: break
  else: skip = above_ - me.room  # the first row that is here is the end of the way up
  while skip < 0 and at < len(keys) - 1: at += 1; skip += tall(at)
  place.key, place.skip = ("", 0) if at == len(keys) - 1 and skip <= 0 else (keys[at], max(skip, 0))
key("wheelup")(lambda: scroll(3))
key("wheeldown")(lambda: scroll(-3))
key("pageup")(lambda: scroll(me.room - 2))
key("pagedown")(lambda: scroll(2 - me.room))
key("ctrl+home")(lambda: scroll(1 << 20))
@key("ctrl+end")
def to_end(): place.key, place.skip = "", 0

def holds(key_, name):
  """Open or close a thing of the page. Its first row stays under his pointer."""
  folds[name] = not folds.get(name)
  sight.hold, me.dirty = key_, True
@draws("welcome")
def welcome(below):
  """What a new session shows before its first word."""
  s = view.talk.state
  ways = [("/", "all commands"), ("@", "files and sessions"), ("$", "skills"), ("ctrl+y", "write Python"), ("ctrl+p", "find anything")]
  return column(text(("furb", "bold accent")), "", text(("Say what you want done here.", "")), text((homed(str(s.get("cwd") or me.folder)), "dim", "folder")), "",
    text(("model  ", "faint"), (s.get("model") or "none yet", "" if s.get("model") else "warn", "view model")), "",
    *[text((f"{keyed(name):<8}", ""), (what, "dim"), on=f"key {name}" if len(name) > 1 else f"writes {name}") for name, what in ways], w=min(60, me.width - 4))

# What people and agents said.
BEHIND = re.compile(r'<pasted lines="(\d+)">\n|!\[([^\]\n]+)\]\(((?:[^()\n]|\([^()\n]*\))+)\)')
IMAGE = re.compile(r"\.(png|jpe?g|gif|webp|bmp|tiff?|heic)$", re.I)
NAMED = re.compile(r"(?<![\w@$/.~-])(?:@\"[^\"\n]+\"|@[\w.~/-]*[\w/]|\$[a-z][\w:-]{2,})(?![\w/-])")
SIGN = 0xE000  # the first of the signs that stand for one thing each in a text: a paste, a picture or a file

STANDS = re.compile(f"[{chr(SIGN)}-{chr(SIGN + 999)}]|{NAMED.pattern}")

def titled(what):
  """What a pasted text is, in a few words."""
  rows = what.split("\n")
  if not rows[1:]: return f"{len(what):,} characters"
  if re.search(r"(?m)^(diff --git |@@ -\d)", what): return f"diff +{sum(r[:1] == '+' and r[:3] != '+++' for r in rows)} −{sum(r[:1] == '-' and r[:3] != '---' for r in rows)}"
  sort = "fault " if "Traceback (most recent call last)" in what else "JSON " if what.lstrip()[:1] in ("{", "[") and what.rstrip()[-1:] in ("}", "]") else ""
  return f"{sort}{len(rows):,} lines"
def label(kind, what, name=""):
  """The words of a chip, which none of its rows breaks."""
  return {"picture": f"⊡ {name or what.rpartition('/')[2]}", "paste": f"≡ {titled(what)}"}.get(kind, f"≡{what}").replace(" ", "\u00a0")

@functools.lru_cache(200)
def parted_in(said):
  """A message as a text with one sign for each paste and picture in it, and what each stands for: [kind, what is behind it, its name]."""
  text_, things, at, seek = "", [], 0, 0
  while m := BEHIND.search(said, seek):
    seek, end = m.end(), m.end()
    if m[1]:
      rows = said[end:].split("\n", int(m[1]))
      if len(rows) <= int(m[1]) or not rows[-1].startswith("</pasted>"): continue
      end, thing = len(said) - len(rows[-1]) + 9, ["paste", "\n".join(rows[:-1]), ""]
    elif IMAGE.search(m[3]): thing = ["picture", m[3], m[2]]
    else: continue
    text_ += said[at:m.start()] + chr(SIGN + len(things)); things.append(thing)
    at = seek = end
  return text_ + said[at:], things

def dressed(node, things, key_):
  """A text of the page with each thing in it by its words, and what he opened of them below it."""
  kind, how, inside, *more = node
  if kind in "cr":
    made_ = []
    for one_ in inside:
      made_.append(dressed(one_, things, key_))
      for piece in one_[2] if things and one_[0] == "t" else ():
        for n in [ord(sign) - SIGN for sign in piece[0] if SIGN <= ord(sign) < SIGN + len(things)]:
          if folds.get(f"pasted {n} {key_}"): made_.append(aired(text(things[n][1], role="code"), "quiet", edge="none", pad=2))
    return [kind, how, made_, *more]
  if kind == "b": return [kind, how, dressed(inside, things, key_), *more]
  if kind != "t" or how.get("role") == "code": return node
  made_ = []
  for said, look_, *on_ in inside:
    at = 0
    for m in STANDS.finditer(said) if not on_ else ():
      n = ord(m[0][0]) - SIGN
      if 0 <= n < len(things): word_ = [label(*things[n]), f"chip-{things[n][0]}", f"pasted {n} {key_}" if things[n][0] == "paste" else f"file {things[n][1]}"]
      elif "/" in m[0] or "." in m[0] or m[0][0] == "$": word_ = [m[0], "chip-file" if m[0][0] == "@" else "chip-skill", f"file {m[0][1:].strip(chr(34))}"]
      else: continue
      made_ += [[said[at:m.start()], look_], word_]; at = m.end()
    made_.append([said[at:], look_, *on_])
  return [kind, how, [p for p in made_ if p[0]], *more]

press("pasted", tip="click to open or fold it")(lambda rest: holds(rest.partition(" ")[2], f"pasted {rest}"))

def queued(s):
  """Whether no reply has read a message yet that came more than a second ago."""
  if not isinstance(s.row, int) or s.row <= s.talk.state.get("read", 0) or s.own or s.to: return False
  if (left := s.at + 1 - me.now) > 0: again(left)
  return left <= 0
def marks(s):
  """What stands at the right of a message: its hour, or how far it came."""
  if not hasattr(s, "got"): return [("queued  ", "dim")] * queued(s) + [(clock(s.at), "faint")]
  if (left := s.at + 0.3 - me.now) > 0: again(left); return []  # what is there at once says nothing of its way
  return [icon("done"), ("received", "dim")] if s.got else shine("sending", "dim" if me.now - s.at < 5 else "warn")

def beyond(said, key_, most=12):
  """A long text cut to its first lines, and the row that opens it."""
  rest, open_ = said.count("\n") + 1 - most, folds.get(f"more {key_}")
  if rest < 18: return said, None
  return said if open_ else "\n".join(said.split("\n")[:most]), text(("show less" if open_ else f"… {rest:,} more lines", "dim"), on=f"more {key_}", cut=True)
press("more", tip="click to open or fold it")(lambda key_: holds(key_, f"more {key_}"))
def whole_of(row, left, said, pick):
  """A text of a row, whole. A row holds 8 kB of it, and the rest is asked for once he sees it."""
  if not left: return said
  got = given("whole", 1e9, row=row)
  return pick(got) if got else said

def hour_beside(said, right):
  """A message in Markdown with its hour in its first row, which is one of its own only where a list, a fence or the like begins it."""
  first, _, more_ = said.partition("\n")
  if "[" in first or not re.match(r"(?!\d+[.)] )[^\W_]", first) or more_[:1] not in ("", "\n"): return column(text("", right=right), markdown(said))
  return column(text(*inline(first), right=right), *["", markdown(more_.strip("\n"))] * bool(more_.strip()))
def cut_of(s):
  """The cut of the past that this question of the agent to itself, or its answer, became. Its row tells of both."""
  if s.to != "itself": return None
  rest = sorted((x for x in s.talk.log if isinstance(x, Said) and x.row >= s.row and (x.sort == "cut" or x.own and x.to == "itself")), key=lambda x: x.row)
  gave_, cut_ = (next((x for x in rest if (x.sort == "cut") == one_), None) for one_ in (False, True))
  return cut_ if gave_ and cut_ and gave_.row < cut_.row and (gave_.left or short(cut_.more, 60)[:-1] in short(gave_.text, 9000)) else None
@draws("talk")
def talk(below, s):
  """A message: of a person on a plate, of the agent as it is, and between agents as one row."""
  if cut_of(s): return None
  mine, own, right = s.who == me.who, s.own, marks(s)
  if own and s.to and s.to[:1] != "@" and s.to != "itself": right = [("not read yet  " if s.row in s.talk.state.get("unread", ()) else "read  ", "dim"), *right]
  said_ = whole_of(s.row, s.left, s.text, lambda r: r["text"] if r["did"] == "said" else told(r["words"][2 if r["kind"] == "say" else 1]))
  to = [(" to everyone" if s.to == "@people" else f" to {s.to}", "dim")] if s.to not in ("", me.who) else []
  about = [(f" about {short(s.about, 40)}", "dim")] if s.about else []
  if s.who[:1] == "@":
    said, things = parted_in(said_)
    said, more_ = beyond(said, s.key)
    head = [("you" if mine else s.who, "bold you" if mine else "bold"), *to, *about] if to or about or not mine else None
    if s.plain and said[:1] != "/": body = column(*[text(*(row_ or [""]), role="code", right=right if not n and not head else None) for n, row_ in enumerate(by_line(python(said)))])
    else: body = text((said, "bold" if s.plain else ""), right=None if head else right) if s.plain else text(*inline(said), right=None if head else right) if "\n" not in said and "[" not in said else markdown(said) if head else hour_beside(said, right)
    return column("", plate(column(text(*head, right=right, cut=True) if head else None, dressed(body, things, s.key), more_), "fill", edge="bar", style="you" if mine else "dim"))
  if not own or s.to and s.to[:1] != "@":  # what agents say to each other is one row, and a press opens it
    open_ = folds.get(f"more {s.key}")
    names = [(s.who, "", f"goes {s.who}"), (" asks " if s.ask else " to ", "faint"), (s.to or s.talk.name, ""), *about]
    if not open_: return column("", text(*names, (f"  {short(unmarked(said_), 200)}", "dim"), lead=icon("folded"), right=[("  ", ""), *right], cut=True, left=2, inset=2, on=f"more {s.key}"))
    return column("", box(column(text(*names, right=[*right, icon(" open")], cut=True, on=f"more {s.key}"), markdown(said_)), edge="none", left=2, inset=2))
  return column("", box(column(text((s.who, "bold"), *to, *about, right=right, cut=True) if to or about else None, dressed(markdown(said_), [], s.key)), edge="none", left=2, inset=2))

cuts = state("cuts", sizes={})  # by the row of each cut, from how many tokens the past came to how many
@draws("cut")
def shrunk(below, s):
  """From how much to how much a past came, on the row that opens to what the agent kept."""
  if fresh_cut() is s and (all_ := filling()[1])["furb and its kits"] and (new := [s.talk.state.get("used", 0), round(sum(all_.values()))]) != cuts.sizes.get(s.key): cuts.sizes = {**cuts.sizes, s.key: new}
  was, now_ = cuts.sizes.get(s.key) or (0, 0)
  s.text = f"The past went from {size(was)} to {size(now_)} tokens" if was > now_ else s.text
  return noted(below, s)
@draws("note")
def noted(below, s):
  """One line of what furb did, and what stands behind it."""
  if not s.more: return column("", text((s.text, "dim"), lead=icon(s.sign), left=2, inset=2, on=s.on))
  open_ = folds.get(f"more {s.key}")
  return column("", text((s.text, "dim"), lead=icon(s.sign), right=icon(" open" if open_ else " folded"), cut=True, left=2, inset=2, on=f"more {s.key}"), box(markdown(whole_of(s.row, s.left, s.more, lambda r: r["text"])), edge="none", left=4, inset=2) if open_ else None)

@draws("stop", "pause", "resume")
def controlled(below, s):
  """What a stop, a pause or a resume did, who said so, and what follows from it."""
  if s.by == s.text: return None  # its end, told by itself: one that begins again, or whose stop stands above
  by, of = s.talk.acts.get(s.by), s.talk.acts.get(s.text)
  if of and not of.by and of.kind not in ("reply", "run"): return None  # what furb asked for itself
  who = "You" if by and by.who == me.who else by and by.who or s.talk.name or "furb"
  ended = [b for b in map(s.talk.acts.get, s.names) if s.sort == "stop" and b and b.by and stopped(b)]
  of_ = ended if s.sort == "stop" else [b for b in map(s.talk.acts.get, s.names) if b and b.by]
  what = ", ".join("the question" if b.kind == "ask" else worded(b, 60).partition(" ")[2] for b in of_[:3]) + f" and {len(of_) - 3} more" * (len(of_) > 3) or ("the program" if s.text in s.talk.acts else s.text or "all that ran" if s.sort == "stop" else "the agent")
  then = "" if s.text or s.sort == "resume" or s.sort == "pause" and of_ or who != "You" else "  It waits for you" if s.sort == "stop" else "  What runs may end, and nothing new begins"
  return column("", text((f"{who} {dict(stop='stopped', pause='paused', resume='resumed')[s.sort]} ", "dim"), (short(what, max(24, me.width - 30 - len(who + then))), "dim"), (then, "faint"), lead=icon({"stop": "stopped", "pause": "paused", "resume": "next"}[s.sort]), right=[(clock(s.at), "faint")], left=2, inset=2))

# The programs of an agent.

ROLLS, TAIL = 7, 40  # the lines of a program that show while it runs, and of what a command wrote that he opened
WHOLE = 400  # rows of an output that he opened
VERBS = {"begin": ("Began", "agent"), "end": ("Ended", "agent"), "bash": ("Ran", "command"), "read": ("Read", "file"), "write": ("Changed", "file"), "ask": ("Asked", "question"), "kit": ("Loaded", "kit"), "look": ("Used", "tool")}
SAYS = r"(?:await )?(?:say|answer)\(\s*[rf]{0,2}(\"\"\"|'''|\"|')"
SPOKEN = re.compile(rf"(?m)^{SAYS}")

def fault_in(a):
  """The fault that ended a program, as its line and its reason, or None. What was stopped is no fault."""
  if a.fault and HALTED(a.fault["why"]): return None
  if not a.fault: return None
  why = re.sub(r"\A(furb\.)?Refused: |[.:] It wrote:$", "", a.fault["why"])
  return a.fault.get("line") or next((b.line for b in reversed(a.acts) if b.error or b.exit), 0), next((because_of(b) for b in reversed(a.acts) if wrong(b) and plain(b.error).rstrip().endswith(why)), why)
def because_of(b):
  """Why a call failed, in one row: of a command its exit code, and the last line that it wrote."""
  first, *more_ = plain(b.error).strip().split("\n")
  return f"exit {b.exit}" + (f": {more_[-1]}" if more_ else "") if b.exit else (more_ or [first])[-1]
def passed(a): return any(b.kind == "reply" and b.row > a.row for b in reversed(a.talk.acts.values()))  # its agent went on, so its fault is past
HALTED = re.compile(r"(Refused: )?(it was )?stopped").match
def stopped(b): return bool(HALTED(b.error)) and not (b.kind == "ask" and show("gave ask", b))  # one that a kit took for him is over
def wrong(b): return bool(b.error) and not HALTED(b.error)
def found_none(b): return b.exit == 1 and not b.lines and bool(re.match(r"\s*(git grep|e?grep|rg|diff|cmp|test|\[)\b", str(b.words[0])))
def excused(b):
  """Whether the exit code of a command is one that its program expects: ok= names it, or a search found nothing."""
  ok = b.words[4] if b.words[4:] else [0]
  return ok is None or b.exit in (ok if isinstance(ok, list) else [ok]) or found_none(b)
def failing(b): return bool(b.exit) and not found_none(b) and (b.words[4:5] == [None] or not excused(b))  # also one that its program reads and goes on from

def gave(b, wide):
  """What came of a call, for the right end of its row: (text, look), or some of them."""
  if made_ := show(f"gave {b.kind}", b): return made_
  if b.end is None: return short(next((r for r in reversed(plain(b.out[-2000:]).split("\n")) if r.strip()), ""), wide), "dim"
  if b.error: return ("stopped", "dim") if stopped(b) else (short(because_of(b), wide), "dim" if passed(b) else "bad")
  match b.kind:
    case "bash":
      last = next((r for r in reversed(plain(str(b.value or "")[-2000:]).split("\n")) if re.search(r"\w", r)), "")
      says = short(": ".join([*[f"exit {b.exit}"] * bool(b.exit), *[last] * bool(last)]), wide)
      end_ = len(f"exit {b.exit}") if failing(b) else 0
      return [(says[:end_], "warn"), (says[end_:], "faint" if b.exit and not end_ else "dim")]
    case "read": return many(b.lines, "line"), "dim"
    case "write": return [(f"+{b.lines}", "good"), (f" −{b.gone}" * bool(b.gone), "bad")]
    case "ask": return short(told(b.value), wide), "dim"
  return "", "dim"

@functools.lru_cache(100)
def differs(old, new):
  """Two versions of a file as the rows of a diff, with two lines around each change."""
  a, b, made_ = old.split("\n"), new.split("\n"), []
  for group in aligned(a, b).get_grouped_opcodes(2):
    made_ += [f"@@ line {group[0][3] + 1}"] * bool(made_ or group[0][3])
    for op, i, j, k, l in group: made_ += [" " + r for r in a[i:j]] if op == "equal" else ["-" + r for r in a[i:j]] + ["+" + r for r in b[k:l]]
  return made_
def diff_of(b):
  """What a write changed: its row holds the text before and after."""
  words_ = whole_of(b.row, b.cut, b.words, lambda r: r["words"])
  now_, was = (str(w) if isinstance(w, str) else "" for w in ([*words_, "", "", ""][1], [*words_, "", "", "", ""][3]))
  return differs(was, now_) if len(now_) + len(was) < 400_000 else []

def detail(b):
  """What stands below the row of a call that he opened, or that runs beside others: all that it gave."""
  if made_ := show(f"call {b.kind}", b): return made_
  if wrong(b): return text((plain(b.error), "bad"), most=TAIL)
  if b.kind == "write": return column(*[text(r[:1] == "@" and (r, "faint") or r[1:], lead=(f"{r[:1]} ", "aside"), fill={"+": "plus", "-": "minus"}.get(r[:1], ""), role="code") for r in diff_of(b)[:400]])
  if b.kind == "ask": return column(markdown(str(b.words[2])), *[text((told(b.value), "bold"), lead=icon("gave"))] * (b.end is not None and not b.error))
  said = told((b.end and whole_of(b.last, b.left, b.value, lambda r: r["value"])) or "") or b.out  # one that was stopped has no other
  rows = plain(said).rstrip().split("\n")
  if rows == [""]: return text(("it wrote nothing" if b.end and not stopped(b) else "nothing came of it yet" if b.end is None else "it was stopped", "faint"))
  if sight.seek and (hit := next((n for n, r in enumerate(rows) if sight.seek.lower() in r.lower()), None)) is not None: rows = rows[:max(hit + TAIL // 2, TAIL)]  # around what he seeks
  most = WHOLE if folds.get(f"{b.by}|{b.name}") or folds.get(f"{b.by}|{b.line}") else TAIL
  return column(*[text((f"… {len(rows) - most} lines above", "faint"))] * (len(rows) > most), *[text(r, role="code") for r in rows[-most:]])
def sort_of(b): return VERBS.get(b.words[0]["do"] if b.kind == "furb" else b.kind, (b.kind, "call"))
VALUE = r"""(?:\$\((?:[^()]|\((?:[^()]|\([^()]*+\))*+\))*+(?:\)|\Z)|"(?:[^"\\]|\\.)*+"|'[^']*+'|[^\s;&|()"'])*+"""
LEADS = re.compile(rf"\s*(?:#[^\n]*(?:\n|\Z)|(?:cd|export|set) {VALUE}(?: *(?:&&|;|\n)|\s*\Z)|(?P<name>\w+)=(?P<value>{VALUE})(?:\s*(?:&&|;|\n)|\s+|\Z)|(?P<loop>while|until|for)\b[^\n;]*[;\n]\s*do\b)\s*")  # one that somebody cut short can end in the middle of a value
def bared(command):
  """What a command does, without how it got there: the folder, the names that it sets, and the loop around it."""
  at, looped = 0, False
  while m := LEADS.match(command, at):
    at, looped = m.end(), looped or bool(m["loop"])
    if looped and (does := re.match(r"\$\((?!\()(.+?)(\))?\Z", m["value"] or "", re.S)): return bared(does[1]) if does[2] or " " in does[1] else "a loop"  # which keeps what its work gave
  return command[at:] or command
JOINS = re.compile(r"\s*(?:&&|\|\||;|\n)\s*")
def programs_of(command):
  """The programs that a command of several parts runs, each once, as mkdir, printf, git init."""
  made_ = []
  for part_ in JOINS.split(re.sub(r"\"(?:[^\"\\]|\\.)*\"|'[^']*'", "_", command[:4000])):
    name, *rest_ = [w for w in part_.split() if "=" not in w] or [""]
    name = name.rpartition("/")[2]
    if name in ("git", "cargo", "npm", "pnpm", "uv", "go", "docker", "gh"): name = " ".join([name, *[w for w in rest_ if re.fullmatch(r"[a-z][a-z-]*", w)][:1]])
    if re.fullmatch(r"\w[\w. -]*", name) and name not in ("cd", "do", "done", "then", "else", "fi", "exit", "true"): made_.append(name)
  return [*dict.fromkeys(made_)]
def worded(b, most=90):
  """A call in the words of a row."""
  verb, thing = sort_of(b)
  if b.kind == "furb": return f"{verb} the {thing} {short(b.words[0].get('name') or b.words[0].get('in') or 'itself', most)}"
  first = str(b.words[0]) if b.words else ""
  if b.kind == "bash":  # what a command does, and not how it got there
    first = bared(plain(first))
    first = re.sub(r"^\S*python3?(?: -\w+)* ['\"]?\S*/kits/([\w-]+)/\w+\.py['\"]?", r"\1", first)
    if script := re.match(r"(?s)((?:\S+/)?(?:python3?|node|bash|sh)\b[^\n]*?)(<<|-c\b)", first): first = f"{script[1].strip()} script"
    elif len(first) > most and (names_ := programs_of(first))[1:]: first = ", ".join(names_)
  if b.kind == "look": return f"{verb} {b.words[0]}: {short(untemp(next((w for w in (b.words[2:3] or [[]])[0] or [] if isinstance(w, str) and w), str(b.words[1]))), most)}"
  if b.kind == "ask": return f"{verb} {short(unmarked(str(b.words[2])), most)}" if first[:1] == "@" else f"{verb} {first}  {short(unmarked(str(b.words[2])), most)}"
  return f"{verb} {short(untemp(first), most) if b.kind == 'bash' else tailed(inside(untemp(first)), most)}"
def lit_words(b, most=90):
  """The same with its file in the ink of files, and one that it changed bold, as pieces."""
  if b.kind not in ("read", "write"): return [(worded(b, most), "dim")]
  path = tailed(inside(untemp(str(b.words[0]))), most)
  return [(f"{sort_of(b)[0]} ", "dim"), *named(path, "folder" if path[-1:] == "/" else "file", lit=b.kind == "write", sign=False)]
def lines_changed(those):
  """How many lines came and went by these writes."""
  more, less = sum(b.lines or 0 for b in those), sum(b.gone or 0 for b in those)
  return [(f" +{more}" * bool(more), "good"), (f" −{less}" * bool(less), "bad")]
def summed(those, most=90):
  """What some calls did, in one line, as pieces: each sort with its number, the files that changed by their names, and one alone by its words."""
  if len(those) == 1: return lit_words(those[0], most)
  sorts, made_ = {}, []
  for b in those: sorts.setdefault(sort_of(b), []).append(b)
  for (verb, thing), some in sorts.items():
    of_ = {str(b.words[0]): b for b in some} if thing == "file" else dict(enumerate(some))
    if some[0].kind == "write" and len(of_) < 4: words_ = [(f"{verb} ", "dim"), *[piece for n, path in enumerate(of_) for piece in [(", ", "dim")] * bool(n) + named(path.rpartition("/")[2], lit=True, sign=False) + lines_changed([b for b in some if str(b.words[0]) == path])]]
    else: words_ = lit_words(some[0], 40) if len(of_) == 1 else [(f"{verb} {many(len(of_), thing)}", "dim")]
    made_ += [(", " + words_[0][0][:1].lower() + words_[0][0][1:], *words_[0][1:]), *words_[1:]] if made_ else words_
  return made_
def wasted(a):
  """The lines that did not run, since one above them raised or was stopped."""
  bad = (fault_in(a) or [0])[0] or a.halted and next((b.line for b in reversed(a.acts) if stopped(b)), 0)
  if not bad: return set()
  try: top_ = next((node for node in ast.parse(a.code).body if node.lineno <= bad <= node.end_lineno), None)
  except SyntaxError: return set()
  return range(top_.end_lineno + 1, a.code.count("\n") + 2) if top_ else set()

@functools.lru_cache(200)
def said_lines(code):
  """The lines of a program that say words, and those that only wait: the page shows what comes of them, so no row needs them."""
  try: body = ast.parse(code).body
  except SyntaxError: return frozenset(), False
  calls_ = lambda node: {getattr(c.func, "id", getattr(c.func, "attr", "")) for c in ast.walk(node) if isinstance(c, ast.Call)}
  says = [node for node in body if isinstance(node, ast.Expr) and calls_(node) & {"say", "answer"} and isinstance(call := getattr(node.value, "value", node.value), ast.Call) and getattr(call.func, "id", "") in ("say", "answer")]
  quiet = all(node in says or isinstance(node, (ast.Pass, ast.Expr, ast.Assign)) and (any(isinstance(x, ast.Await) for x in ast.walk(node)) and calls_(node) <= {"sleep", "wait", "wait_for", "gather"} or calls_(node) and calls_(node) <= {"print", "done", "answer", "len", "str"} or isinstance(node, ast.Pass)) for node in body)
  return frozenset(n for node in says for n in range(node.lineno, node.end_lineno + 1)), quiet
@draws("empty")
def empty(below, a):
  """Whether what ended did nothing that a person can see: a program that only said words, or only waited, or a control of his whose own row tells it."""
  if a.kind == "run": return bool(re.fullmatch(r"(if '' in held: )?(stop|pause|resume)\(.*\)", a.code.strip())) and not a.fault
  return not any(map(shown, a.acts)) and not a.fault and (not a.code or said_lines(a.code)[1] or stopped(a)) and not wrong(a)

@draws("programs")
def ran(below, those):
  """Programs that ended with no words between them: one row, and a press opens it."""
  if len(those) == 1 or unwritten(those[-1]): return show("program", those[-1], len(those))
  key_ = f"run {those[0].key}"
  calls_ = [b for a in those for b in a.acts if shown(b)]
  open_ = folds.get(key_)
  bad = fault_in(those[-1]) or next((b for b in calls_ if b.exit and not excused(b)), None)
  took = max(a.end or a.at for a in those) - those[0].at
  sign = "  " if open_ else icon("failed", "dim") if bad else icon("folded")
  head = text(*(summed(calls_) or [(f"Computed {len(those)} times", "dim")]), lead=sign, right=[("  stopped" * any(stopped(b) for b in calls_), "dim"), (f"  {seconds(took)}" if took >= 1 else "", "faint"), *[icon(" open")] * bool(open_)], cut=True, on=f"open {key_}")
  return column("", box(head, edge="none", pad=2), *[show("program", a) for a in those] if open_ else [])

@press("open", tip="click to open or fold it")
def opens_it(name):
  """Open or close a run of programs, a program, one of its lines or a call, and keep its row under the pointer."""
  own, _, in_ = name.removeprefix("run ").partition("|")
  if in_.isdigit(): folds.setdefault(name, alone(view.talk.acts[own])); folds[f"{own}|"] = True  # a program opened itself while it ran, and with a line of it opened it stays so
  holds(next((key_of(row_) for row_ in page() if any(s.key == own for s in (row_ if isinstance(row_, list) else [row_]))), own), name)
def alone(a):
  """Whether a program did one thing and ended, so that its line stands open with no press."""
  those = [b for b in a.acts if shown(b)]
  return len(those) == 1 and those[0].end is not None
def asked_of(those):
  """Whom some questions ask, and what holds each of them up."""
  def one_(who):
    s = next((s for s in stands.values() if s["name"] == who), {"does": ""})
    holds_ = {"asks": "asks", "waits": "waits for", "halted": "is stuck:", "paused": "is"}.get(s["does"])
    return who.replace("@people", "you") + (f", which {holds_} {doing(s)}" if holds_ and doing(s) else "")
  return ", ".join(dict.fromkeys(one_(str(b.words[0])) for b in those))
def because(a):
  """What made the model be asked for this program, and what was still open then."""
  acts_ = [b for b in a.talk.acts.values() if b.row < a.row]
  since_ = max((b.row for b in acts_ if b.kind == "reply"), default=0)
  came = [f"“{short(unmarked(s.text), 40)}” from {'you' if s.who == me.who else s.who}" for s in a.talk.log if isinstance(s, Said) and s.sort == "talk" and not s.own and since_ < s.row < a.row]
  ends_ = [b for b in acts_ if shown(b) and since_ < b.last]
  if ends_: came.append(f"the end of {many(len(ends_), 'call') if ends_[1:] else worded(ends_[0], 40)}")
  came += ["what the last one printed"] * any(b.printed and b.kind in ("reply", "run") and since_ <= b.row for b in acts_)
  still_ = [worded(b, 40) for b in acts_ if shown(b) and (b.end is None or b.last > a.row)]
  some = lambda those_: ", ".join(those_[:3]) + f" and {len(those_) - 3} more" * (len(those_) > 3)
  return text(*[("asked for ", "faint"), (some(came), "dim")] if came else (), ("   still open: " if came else "still open: ", "faint") if still_ else "", (some(still_), "dim"), lead="  ") if came or still_ else None
@draws("program")
def program(below, a, times=1):
  """A program: its acts in one line each once it ended, and while it runs its lines with what came of each. A model that failed so many times before it wrote a word is one row."""
  if a.error and not a.code: return column("", text((f"{(a.words or ['the model'])[0]} did not answer{f' {times} times' * (times > 1)}: {plain(a.error)}" if not stopped(a) else "stopped before it wrote", "dim" if stopped(a) else "bad"), *[("  another model", "accent", "view model")] * (not stopped(a)), lead=icon("stopped" if stopped(a) else "failed"), most=6, left=2))
  if a.end is None and a.wrote is None: return show("writes", a)
  if not a.code: return None
  those, bad = [b for b in a.acts if shown(b)], fault_in(a)
  runs_ = [b for b in those if b.end is None]
  if not those and not bad and said_lines(a.code)[1]: return None
  open_ = folds.get(f"{a.key}|", bool(runs_))
  took = max([a.end or me.now, *[b.end or me.now for b in those]]) - min([a.wrote or a.at, *[b.at for b in those]]) - max([b.stood for b in those], default=0)
  odd = [b for b in those if b.exit and not excused(b)]
  failed = bad or odd and not runs_
  if runs_:
    again(1 - me.now % 1)
    asks_ = [b for b in runs_ if b.kind == "ask"]
    commands_, done = [b for b in runs_ if b.kind != "ask"], len(those) - len(runs_)
    what = [*([("Paused", "warn")] if is_held(a.name) else shine("Running" if commands_ else "Waiting")), (f" {many(len(commands_), 'command')}" if commands_ else f" for {asked_of(asks_)}", ""), (f", {done} done" * bool(done), "dim"), (f", asking {asked_of(asks_)}" if asks_ and commands_ else "", "")]
  else: what = [*summed(those, me.width - 40), *([(f"{', failed' if those else 'Failed'} at line {bad[0]}", "dim")] if bad else [])] or [("Printed " + short(a.printed.strip().split("\n")[-1], 90) if a.printed.strip() else "Computed", "dim")]
  each = [] if open_ or not 1 < len(those) < 6 else [act_row(a, b) for b in those]
  culprit = next((b for b in those if bad and wrong(b) and because_of(b) == bad[1]), None)
  if culprit and (each or len(those) == 1): bad = None  # the row of the call says it
  result = ("", "dim") if open_ or each else ("stopped", "dim") if those and stopped(those[-1]) else gave(those[0], me.width // 3) if len(those) == 1 and not bad else ("", "")
  right = [("  ", ""), result, (f"  {seconds(took)}" if took >= 1 and not runs_ else "", "dim"), *(controls(a.name, runs_) if runs_ else []), *[icon(" open")] * bool(open_)]
  sign = icon("paused") if runs_ and is_held(a.name) else icon("failed", "dim" if not bad or passed(a) else None) if failed else icon("stopped") if those and stopped(those[-1]) else "  " if open_ else icon("folded")
  head = text(*what, lead=sign, right=right, cut=True, on=f"open {a.key}|")
  if not open_: return column("", box(column(head, *each, text((f"{worded(culprit, me.width // 2)}: {bad[1]}" if culprit else bad[1], "dim" if passed(a) else "bad"), lead="  ", cut=True) if bad else None), edge="none", pad=2))
  return column("", plate(column(head, because(a) if folds.get(f"{a.key}|") else None, *lines_of(a, those, runs_, bad, folds.get(f"{a.key}|") or not runs_))))
def act_row(a, b):
  """One act of a program that ended, with what came of it. A press opens all of it."""
  name = f"{a.key}|{b.name}"
  head = text(*lit_words(b, me.width - 40), lead=[("  ", ""), icon("failed", "dim") if wrong(b) or failing(b) else icon("file") if b.kind in ("read", "write") else ("· ", "faint")], right=[("  ", ""), gave(b, me.width // 3), (f"  {seconds(b.lasted)}" if b.lasted >= 1 else "", "faint")], cut=True, on=f"open {name}")
  return column(head, box(detail(b), edge="none", left=4)) if folds.get(name) else head
def is_held(name): return name in view.talk.state.get("held", [])
def controls(name, runs_=()):
  """The two presses at the row of what runs. A pause holds the program, and each command of it that runs stands still."""
  if me.may != "command": return []
  way = "resume" if is_held(name) else "pause"
  return [("  ", ""), (way, "faint", " ".join([way, name, *[b.name for b in runs_ if b.kind == "bash"]])), *stopping(f"stop {name}")]
press("stop", tip="click to stop it")(lambda name: run("stop({name})", name=name))
press("pause", tip="click to hold it until you resume it")(lambda names: run("; ".join(f"pause({name!r})" for name in names.split())))
press("resume", tip="click to let it go on")(lambda names: run("; ".join(f"resume({name!r})" for name in names.split() if is_held(name))))

def lines_of(a, those, runs_, bad, whole):
  """The lines of a program, each with what came of its call at its right, and below it what he opened or what runs."""
  code_ = whole_code(a)
  rows, made_, skips = by_line(python(code_)), [], wasted(a)
  at = collections.defaultdict(list)
  for b in those: at[min(b.line or len(rows), len(rows))].append(b)
  said, _ = said_lines(code_)
  quiet_ = {n for n in said if n not in at and n - 1 in said}
  shows_ = [n for n in range(1, len(rows) + 1) if rows[n - 1] and (whole or n not in quiet_)]
  if not whole and len(shows_) > ROLLS:  # those around the last one that runs
    here_ = max(k for k, n in enumerate(shows_) if n <= max(b.line or len(rows) for b in runs_))
    lo = max(0, min(here_ - ROLLS + 2, len(shows_) - ROLLS))
    shows_ = shows_[lo:lo + ROLLS]
  wide, before = me.width - 2 * edge() - 12, 0
  gap = lambda n, m: text((f"… {many(m - n - 1, 'line')}", "faint"), lead=("     ", "aside"), on=f"open {a.key}|")
  for n in shows_:
    if n > before + 1 and not whole and any(rows[before:n - 1]): made_.append(gap(before, n))
    before, some = n, at[n]
    busy, one_ = [b for b in some if b.end is None], some[-1] if some else None
    name = f"{a.key}|{n}"
    opened = folds.get(name, alone(a))
    sign = ("?", "warn") if busy and all(b.kind == "ask" for b in busy) else ("‖", "warn") if busy and all(is_held(b.name) for b in busy) else (spin(), "accent turns") if busy else ("✗", "bad") if bad and bad[0] == n or any(map(wrong, some)) else (f"{n:>3}"[-3:], "faint")
    gives = (f"{len(busy)} running", "dim") if len(busy) > 1 else (f"{len(some)} done", "dim") if some[1:] and not busy else ("", "") if busy and not opened and lately(busy[0]) else gave(busy[0] if busy else one_, wide // 3) if some else ("", "")
    time_ = max(b.lasted for b in some) if some else 0
    expects = usual(busy[0]) if len(busy) == 1 else ""
    own, *under = show("line", a, n, rows[n - 1]) or [rows[n - 1]]
    made_.append(text(*[[s, "faint"] for s, *_ in own] if n in skips else own, lead=[(f"{sign[0]:>3}  ", f"{sign[1]} aside")], role="code", cut=not (whole and opened),
      right=[("  ", ""), gives, (f"  {expects}" * bool(expects), "faint"), (f"  {seconds(int(time_) if busy else time_)}" if time_ >= 1 else "", "dim")] if some else None, fill="live" if busy else "", on=f"open {name}" if some else ""))
    if bad and bad[0] == n and not any(b.error for b in some): made_.append(text((bad[1], "bad"), lead=("  └  ", "faint aside"), most=6))
    if len(some) > 1 and (busy or opened): made_ += [row_of(a, b, wide) for b in some if whole or b.end is None]
    elif some and opened: made_.append(came_of(one_))
    elif busy: made_ += lately(one_)
    made_ += under
  if before < len(rows) and not whole and any(rows[before:]): made_.append(gap(before, len(rows) + 1))
  return made_
def lately(b):
  """The last three rows that a command wrote which still runs."""
  rows = [r for r in plain(b.out[-3000:]).split("\n") if r.strip()][-3:] if b.kind == "bash" and b.end is None else []
  return [text((r, "dim"), lead=("     " if k else "  └  ", "faint aside"), role="code", cut=True) for k, r in enumerate(rows)]
def came_of(b): return row(text(("  └  ", "faint aside"), w=5), box(detail(b), edge="none", grow=True))
def row_of(a, b, wide):
  """One of several calls that one line made."""
  name = f"{a.key}|{b.name}"
  head = text(*python(f"{b.kind}({short(str(b.words[0] if b.kind != 'ask' else b.words[2]), 200)!r})"), lead=[("  └ ", "faint aside"), ((spin() if b.kind != "ask" else "?") + " ", "warn aside" if b.kind == "ask" else "accent turns aside") if b.end is None else ("  ", "")], right=[("  ", ""), gave(b, wide // 3), (f"  {seconds(int(b.lasted))}" if b.lasted >= 1 else "", "dim")], role="code", cut=True, on=f"open {name}")
  return column(head, row(text("", w=7), box(detail(b), edge="none", grow=True))) if folds.get(name) else head
def usual(b):
  """How long the same command took before, once it takes longer, and how long it may take."""
  took = b.runs.get("usual")
  if not took or b.lasted < 5 or b.lasted < 2 * took: return ""
  return f"usually {seconds(took)}" + (f", may take {seconds(b.runs['limit'])}".replace(" 00s", "") if b.runs.get("limit") else "")

@functools.lru_cache(20)
def spoken(code_):
  """A program as it comes: the code before the words that it says now, these words, and whether they are whole."""
  code_ = SAID.sub("", code_)
  if not (m := NOW.search(code_)): return code_, "", False
  rest = code_[m.end():]
  end = re.search(r"(?<!\\)" + re.escape(m[1]), rest)
  said = re.sub(r"\\(.)", lambda e: {"n": "\n", "t": "  "}.get(e[1], e[1]), rest[:end.start()] if end else rest.removesuffix("\\"))
  return code_[:m.start()], said if end else re.sub(r"\S+$", "", said), bool(end)
NOW = re.compile(r"(?m)^[ \t]*say\((?:text=)?[rf]{0,2}(\"{3}|'{3}|\"|')")
SAID = re.compile(r"\A\s*(?:#[^\n]*\n\s*)*\Z")  # nothing but remarks is no code yet
@draws("writes")
def writes(below, a):
  """A program while its agent writes it: that the agent thinks, then its lines as they come, and the words themselves where it says some."""
  again(1 - me.now % 1)
  code_, stuck = a.code, (a.runs or {}).get("stuck")
  for s in [s for s in a.talk.log if isinstance(s, Said) and s.by == a.name]:  # the page has them
    if m := re.compile(rf"(?s)(?:\A|\n){SAYS}.*?(?<!\\)\1[^\n]*(?:\n|\Z)").search(code_): code_ = code_[:m.start()] + "\n" * code_[m.start():m.end()].count("\n") + code_[m.end():]
  before, said, whole = spoken(code_)
  head = lambda word_: text(*[("Paused", "warn")] if is_held(a.name) else shine(word_), lead="  ", right=[(f"  {seconds(int(a.lasted))}", "dim"), *controls(a.name)] if a.lasted >= 1 else None, cut=True)
  if not before.strip() and not said.strip():
    if a.acts and not code_.strip() and a.lasted < 1: return None
    waits_ = stuck and [text((short(stuck["why"]), "warn"), (f"  tries again {'in ' + seconds(stuck['until'] - me.now)}" if stuck.get("until") else "", "dim"), lead="  ", right=[(f"  {seconds(int(a.lasted))}", "dim"), *stopping(f"stop {a.name}")], cut=True)]
    return column("", box(column(*waits_ or [head("Thinking")]), edge="none", left=2, inset=2))
  rows = [(n, r) for n, r in enumerate(by_line(python.__wrapped__(before)) if len(before) < 20000 else [], 1) if r and "".join(p[0] for p in r).strip()]
  at = {b.line: b for b in a.acts if shown(b)}
  shown_ = []
  for n, r in rows[-ROLLS:]:
    b, name = at.get(n), f"{a.key}|{n}"
    shown_.append(text(*r, lead=(f"{n:>3}  ", "faint aside"), cut=True, role="code", right=[("  ", ""), gave(b, me.width // 4)] if b and not lately(b) else None, fill="live" if b and b.end is None else "", on=f"open {name}" if b else ""))
    if b: shown_ += [came_of(b)] if folds.get(name) else lately(b)
  return column("", plate(column(head("Writing code"), *([text((f"… {many(rows[-ROLLS][0] - 1, 'line')}", "faint"), lead=("     ", "aside"))] if len(rows) > ROLLS else []), *shown_)) if rows else None, box(markdown(said), edge="none", left=2, inset=2) if said.strip() else None)

@draws("command")
def commanded(below, a):
  """What a person ran in the session: his line as he wrote it, and what came of it."""
  if a.who == "furb": return column("", text((short(a.printed, 400), "dim"), lead=icon("came"), left=2, inset=2)) if a.printed.strip() else None  # where a copy begins
  line, mine, bad = typed_as(a.code), a.who in ("", me.who), fault_in(a)
  body = [text((line, "bold"))] if line[:1] == "/" else [text(*(row_ or [""]), role="code") for row_ in by_line(python(line))]
  busy = [b for b in a.acts if shown(b) and (b.end is None or b.kind == "ask")]  # his answer to it stays there
  right = [(clock(a.at), "faint")] if a.end is not None else [*shine("Running", soft=True), (f" {seconds(int(a.lasted))}" if a.lasted >= 1 else "", "faint"), *controls(a.name, busy)] if a.lasted >= 0.3 else again(0.3) or None
  head = text(("you" if mine else a.who, "bold you" if mine else "bold"), right=right, cut=True) if not mine else None
  if body and not head: body[0][1]["right"] = pieces(right or [])
  said, more_ = beyond(plain(a.printed).strip(), a.key)
  if bad: out_ = text((bad[1], "bad"), lead=icon("failed"), left=2, inset=2)
  else: out_ = box(column(markdown(said) if a.end is not None else text(said, role="code"), more_), edge="none", left=2, inset=2) if said else None
  return column("", plate(column(head, *body), "fill", edge="bar", style="you" if mine else "dim"), *[row_of(a, b, me.width - 2 * edge() - 12) for b in busy], *[""] * bool(out_), out_)
