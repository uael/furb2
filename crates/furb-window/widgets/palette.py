"""palette: all that he can do, found by a few letters. ctrl+p opens it over the input, and enter or a press does the thing or goes on."""

lately = state("deeds", used=[])  # what he did from here, the newest first
KEYS = {"help": "f1", "model": "f2", "effort": "f3", "config": "f6"}  # what he does each day. f4, f5 and f9 belong to kits
HAS_KEY = {"quit": "ctrl+d", "stop": "esc esc", **KEYS}
IN_USE = re.compile(r"^(current\b\W*|it \w+ (so )?now(, )?)")
SAME = re.compile(r"((?:ctrl|alt|shift)\+\S+|esc esc|f\d+) does the same")

@widget("deeds")
def deeds():
  """All that he can do now. A kit adds its own by deed(), or says better words of one of its commands."""
  doc = {c["name"]: c["about"] for c in me.commands.get(view.agent, [])} | {n: inspect.getdoc(f) or "" for n, f in sorts("command").items()}
  model, level = leveled(agents.get(view.agent, {}).get("model") or "")
  stands_, mine = {"model": model, "effort": level}, {*sorts("command"), *FIRST}
  made = [deed(f"Answer {a.agent}", lambda a=a: (go(a.agent), setattr(now, "answers", (a.agent, a.name))), about=short(unmarked(a.words[2])), group="Waits for you") for a in questions()]
  if view.agent != home(): made.append(deed(f"Go back to {home()}", lambda: go(home()), key="esc", group="Here"))
  if trail.was and trail.was[-1] != [home(), None]: made.append(deed("Go back", lambda: press("alt+left", over=True), about="To the view before this one", key="alt+left", group="Here"))
  if trail.next: made.append(deed("Go forward", lambda: press("alt+right", over=True), about="To the view that you went back from", key="alt+right", group="Here"))
  if where.at is not None: made.append(deed("Go to the latest message", lambda: press("ctrl+end"), about="The newest message and work", key="ctrl+end", group="Here"))
  every = usage()
  for n, (takes, about, _, label) in every.items():
    if n == "do": continue
    said = SAME.search(doc.get(n, ""))
    made.append(deed(wording(n, every), lambda n=n: palette_().begins(n), f"/{n}", SAME.sub("", about).rstrip(" ."), said[1] if said else HAS_KEY.get(n, ""), "Here" if n in mine else "More", stands_.get(n, ""), takes and (lambda n=n: palette_().goes(n)), not label))
  made.append(deed("Hide the sidebar" if me.beside else "Show the sidebar", lambda: press("ctrl+b"), about="Agents, accounts and context", key="ctrl+b", group="Here"))
  made.append(deed("Write in your own editor", lambda: press("ctrl+g"), about="Opens your message in $EDITOR, and takes it back once you save and close", key="ctrl+g", group="Here"))
  taken = {one.key for one in made}
  made += [deed(what.capitalize(), lambda does=does: press(does), key=does, group="Here") for _, what, does in (one for one in show("offers") or [] if isinstance(one, tuple)) if does and does not in taken | {"esc", "ctrl+p"}]
  those = [c for c in ordered() if c[0] != view.agent]
  for agent, how in those: made.append(deed(f"Go to {agent}", lambda agent=agent: go(agent), f"@{agent}", show("purpose", agent) or "", "shift+tab" if len(those) == 1 else "", "Agents", does_(how), thing=f"agent {agent}"))
  rank = {n: k for k, n in enumerate(FIRST)}
  return sorted(made, key=lambda one: (["Waits for you", "Here", "Agents", "More"].index(one.group) if one.group in ("Waits for you", "Here", "Agents", "More") else 1, 2.5 if one.key == "ctrl+b" else rank.get(one.slash[1:], 50)))

def fits(word, one):
  """How well a word that he typed fits a thing, 0 for best, with the places in its name that fit. None when it does not."""
  low = one.name.lower()
  if m := re.search(rf"\b{re.escape(word)}", low): return m.start() / 100, range(m.start(), m.end())
  if one.slash[1:].lower().startswith(word): return 0.6, ()
  if one.group != "Settings" and any(name.startswith(word) and n == one.slash[1:] for name, n in ({name: f() for name, f in sorts("as").items()} | older_names()).items()): return 0.7, ()
  if (at := low.find(word)) >= 0: return 1, range(at, at + len(word))
  if word in one.slash.lower(): return 1.5, ()
  if re.search(rf"\b{re.escape(word)}", f"{one.about} {one.now}".lower()): return 3, ()
  if len(word) > 1 and (m := re.search(r"\b" + "(?:.*?)".join(f"({re.escape(c)})" for c in word), low)): return 4 + (m.end() - m.start()) / 100, [m.start(k) for k in range(1, len(word) + 1)]

def same(one): return one.thing or one.slash + one.name

def named_file(path, said):
  """A file or a folder that he can name in his message, with the letters marked that found it."""
  one = deed(clip_front(path, min(30, me.width - 20)), lambda: quote(taken("file", path, names_file(path)) + " "), about=f"Names {path} in your message", group="Files", says=("put it in", ""))
  one.lit = {n - len(path) + len(one.name) for n in places_of(said, path)} - ({0} if one.name != path else set())
  return one

def maker(name, about):
  """Over which head a model stands in its list: his own lists, who makes or serves it, or that it needs something first."""
  if name[:1] == "/" or about[:9] == "not ready": return "More models"
  kit_ = ready(name).get("kit", "")
  return "Yours" if kit_ == "furb" else (name.split("/")[0] if "/" in name else kit_ or "Others").capitalize()

class Palette(Dialog):
  """The list while open: an act stands as a block, and what he compares in one row. of is the command whose words he chooses, stem what he chose of them. only is the one group that it shows."""
  of = stem = had = only = within = hides = ""
  first, saw, gives, kept, broad, cut, counts = 0, None, None, None, 0, False, None  # hides: what the lit row cuts. within: the maker whose models alone stand there. broad: the longest name that he saw. saw: the place of the lit row and what it is. gives: the list of a kit. kept: the things in the order in which he first saw them
  def sets(self, value): self.value, self.caret, self.pick, self.first, self.saw, self.kept = value, len(value), 0, 0, None, None
  def goes(self, n): self.of, self.stem, self.had, self.broad, self.back = n, "", self.value, 0, "back"; self.sets("")
  def tall(self, one): return not (self.of or self.only) and one.group in ("Waits for you", "Lately", "Here", "Commands", "Similar", "More")
  def begins(self, n): return self.goes(n) if any(w["must"] for w in usage()[n][0]) else self.runs(f"/{n}")
  def runs(self, line):
    self.end(None)
    past.said = [p for p in past.said if p != line][-499:] + [line]
    order(line)
  def takes(self, value):
    line_ = self.stem + value
    more_ = [g for g in call("complete", sorts("complete")[f"/{self.of}"], line_ + " ") or [] if g[0].startswith(line_ + " ")]
    if (way := self.of == "model" and mending(line_)) or not more_: return self.runs(way or f"/{self.of} {with_level(line_) if self.of == 'model' else line_}")
    self.stem = line_ + " "
    self.sets("")
  def choices(self):
    """What the command can be told, by what completes it, and his own words where those fit none."""
    f, typed_ = sorts("complete").get(f"/{self.of}"), self.value.strip()
    got = [g for g in f and call("complete", f, self.stem + self.value) or [] if g[0].startswith(self.stem) and typed_.lower() in g[0][len(self.stem):].lower() and (not self.within or maker(*g[:2]).lower() == self.within)]
    made = [deed(g[0][len(self.stem):], lambda g=g: self.takes(g[0][len(self.stem):]), about=IN_USE.sub("", g[1]), now_="current" if "current" in g[2:] or IN_USE.match(g[1]) else "") for g in got]
    if self.of == "model" and not typed_ and not self.stem and not self.within:
      for one in made: one.under = maker(one.name, one.about)
      heads = [*dict.fromkeys(one.under for one in made)]
      made.sort(key=lambda one: ("More models" == one.under, heads.index(one.under), one.name[:1] != "/"))  # the one in use stands first
    if typed_ and all(typed_ != one.name for one in made): made.append(deed(f"Use “{short(typed_, 40)}” as typed", lambda: self.runs(f"/{self.of} {self.stem}{typed_}"), f"/{self.of}"))
    return made
  def found(self):
    if self.of or self.gives: return self.gives(self.value) if self.gives else self.choices()
    every, words_ = show("deeds") or [], self.value.lower().split()
    if self.only: every = [one for one in every if one.group == self.only]
    if self.only and not words_: return every
    if not words_:
      every = [one for one in every if not self.kept.setdefault((same(one),), one.rare)]  # nothing gets rare while he looks
      last = [one for id in lately.used for one in every if (one.slash or one.name) == id][:4]
      for one in last: one.group = "Lately"
      return sorted(every, key=lambda one: (one.group != "Waits for you", one not in last, last.index(one) if one in last else one.group != "Sessions"))
    if not self.only: every += [deed(k.get("title") or k["key"], lambda k=k: (self.end(None), order(f"/config {k['key']}")), "", f"{k['key']}  {k['about'].split(chr(10))[0]}" if k.get("title") else k["about"].split("\n")[0], group="Settings", now_=short(valued(k), 24)) for k in me.config["keys"]]
    got = []
    for one in every:
      each = [fits(w, one) for w in words_]
      if None in each or one.slash == "/find" and not "find".startswith(words_[0]): continue  # the row at the end finds these very words
      one.lit, one.group = {n for _, places_ in each for n in places_}, "Commands" if one.group in ("Here", "More") else one.group
      id = one.slash or one.name
      score = sum(score for score, _ in each) + 2 * (one.group == "Settings") - 0.3 * (one.slash[1:] in FIRST) + one.rare * (0.1 if each[0][0] == 0 else 1) - 0.5 * (id in lately.used)
      got.append((score, max(score for score, _ in each), one))
    named, other, loose = [sorted((g for g in got if (g[1] >= 2) + (g[1] >= 4) == n), key=lambda g: g[0]) for n in range(3)]
    for _, _, one in loose: one.group = one.group if self.only else "Similar"
    other += loose * bool(self.only)
    got = [one for _, _, one in sorted([*named, *(other if self.only else other[:max(0, 5 - len(named))])], key=lambda g: g[0])]  # a word that only what a thing is for has brings a crowd, so it fills what few names leave
    if self.only: return got
    got.sort(key=lambda one, kinds=[one.group for one in got]: kinds.index(one.group))  # each kind under its heading, the best first
    said = self.value.strip()
    got += [deed(f"Find “{short(said, 30)}” in this session", lambda: find_(said), "/find", "Search from the end", "ctrl+f")]
    if not draft.text: got.append(deed(f"Write “{short(said, 30)}” to {view.agent}", lambda: fill(said), "", "It goes into the input and is not sent yet"))
    got += [one for *_, one in loose[:max(0, 5 - len(named) - len(other))]]  # letters that lie apart are a guess, so they come last
    return got + [named_file(g[0], said) for g in call("complete", sorts("complete")["@"], said) or [] if g[3:] in (["file"], ["folder"])][:3] * (len(said) > 1)  # the session finds them a moment later, so they move no other row
  def rows(self):
    """What fits, made anew at each frame: the lit row is held by its name, and a word that he types lights the first until he moves. With no word each row keeps its place, and what is new stands last in its group."""
    if self.kept is None or show("sessions late"): self.kept = {}
    place = lambda what: self.kept.setdefault(what, len(self.kept))
    those = self.found() if self.value or self.of else sorted(self.found(), key=lambda d: (place(str(d.under or d.group)), place(same(d))))
    names_ = [*map(same, those)]
    if (self.pick or not self.value and not self.of) and self.saw and self.saw[0] == self.pick and self.saw[1] in names_: self.pick = names_.index(self.saw[1])
    if those: self.pick %= len(those); self.saw = self.pick, names_[self.pick]
    return those
  def does(self, one):
    if not self.of:
      id = one.slash or one.name
      if one.group not in "Settings Sessions Messages" and one.name[:1] != "“": lately.used = [id, *[u for u in lately.used if u != id]][:9]
      if not (one.stays and self.only) and (one.slash[:1] != "/" or one.group in ("", "Settings")): self.end(None)
    one.does()
  def foot(self):
    those = fitting()
    one = those[self.pick % len(those)] if those else None
    if self.of == "model" and one: return model_foot(one.name, self.back)
    return hints(("up down", "move", ""), ("enter", "select" if self.of else "open" if one and (one.slash[:1] == "@" or one.group == "Sessions") else one.says[0] if one else "run", "enter"), *[("tab", one.says[1] if one else "", "tab")] * bool(one and one.also and not self.of), *[("esc", self.back, "esc")] * bool(self.of or me.width >= 90))
  def sheet(self):
    those = fitting()
    one, rows = those[self.pick % len(those)] if those else None, rows_of(self, those)
    hint = self.hint if not self.of else "Type to filter" if sorts("complete").get(f"/{self.of}") else " ".join(w["name"] for w in usage()[self.of][0])
    said = one and self.hides or (usage()[self.of][1].split(", such as")[0] if self.of else "")
    field, said = edit(self.value, self.caret, hint=hint, lead=pieces(("› ", "accent"))), text((said, "dim"), lead="  ", right=("  draft saved" * bool(self.on and draft.text and me.width > 89), "faint"), cut=True)
    return sheet(wording(self.of, usage()) if self.of else self.only or "Go to", *rows, count=self.counts(those) if self.counts else f"{self.pick + 1} of {len(those)}" if those and (self.cut or self.pick) else len(those), told=self.of and (self.within or self.stem.strip()), field=field, said=said)
  def __call__(self, name, *x):
    if name == "ctrl+p" or name == "esc" and self.back == "close": return self.end(None)
    those = self.rows()
    match name:
      case "esc" | "backspace" if self.of and (name == "esc" or not self.value): self.of = self.within = ""; self.back = "close"; self.sets(self.had)
      case "enter" if not self.of and self.value and show("sessions late"): notice("Your sessions come into this list in a moment. Press enter once you see them")
      case "enter" if those: self.does(those[self.pick % len(those)])
      case "click" if x[0].startswith("choose ") and int(x[0][7:]) < len(those): self.does(those[int(x[0][7:])])
      case "up" | "down" | "ctrl+r" if those: self.pick = (self.pick + (-1 if name == "up" else 1)) % len(those)
      case "left" | "right" if self.of == "model" and leveler(1 if name == "right" else -1): pass
      case "tab" if those and not self.of and (also := those[self.pick % len(those)].also): also()
      case "wheelup" | "wheeldown" | "pageup" | "pagedown" if those: self.pick = max(0, min(len(those) - 1, self.pick + (3 if name[:5] == "wheel" else 8) // (1 if self.of or self.only else 3) * (1 if name.endswith("down") else -1)))
      case "enter" | "click" | "up" | "down" | "tab" | "shift+tab": pass
      case _:
        was_ = self.value; super().__call__(name, *x)
        if self.value != was_: self.pick, self.first, self.saw = 0, 0, None

@widget("lists")
def lists(group, hint, find="", gives=None):
  """Open the list with one group alone: what a kit adds by deed(), or what its gives() makes of the words that he types."""
  one = Palette("", [], hint=hint)
  one.only, one.gives = group, gives
  if find: one.sets(find)

def palette_(): return next((d for d in reversed(dialogs) if type(d).__name__ == "Palette"), None)
@once
def fitting(): return palette_().rows()

@key("ctrl+p")
def do_():
  """Find anything that you can do here, by a few letters. ctrl+p does the same."""
  Palette("", [], hint="Search commands, agents and settings")
command(do_)
def opens_list(name):
  """The choices of a command over the page. What he writes stays in the input."""
  if command_of(name): do_(); (p := palette_()).begins(name); p.back = "close"
def by_key(name, one):
  """The key of a command does what its row in the list does."""
  @key(one)
  def _():
    if turned() or not command_of(name): return False
    opens_list(name)
for name_, one_ in KEYS.items(): by_key(name_, one_)

@on("pressed")
def _(name):
  if (p := palette_()) and name and name.split(" ")[0] not in ("choose", "level", "key", "tell", "do"): p.end(None)

def rows_of(p, those):
  if not those: return [text(((f"No {p.only.lower()} fit" if p.value else f"No other {p.only.lower()} yet") if p.only else "Type a value, then press enter" if not sorts("complete").get(f"/{p.of}") else "No suggestions yet", "dim"), lead="  ")]
  lines, group, p.pick = [], None if p.value else "", p.pick % len(those)
  for n, one in enumerate(those):
    if (one.under if p.of else not (p.value and p.only)) and (one.under or one.group) != group: group = one.under or one.group; lines += [("", None)] * bool(lines) + [(group or "With these words", None)] * (group != (p.only or None))
    elif p.tall(one): lines.append(("", None))
    lines += (one, n), *[(s, n) for s in (one.slash, one.about.removeprefix(one.name).lstrip(" ,:").split(", such")[0]) * p.tall(one) if s]
  high, here = max(3, min(28 if p.of or p.only else 16, me.height - 15)), [k for k, (_, n) in enumerate(lines) if n == p.pick]
  if here[0] <= p.first: p.first = here[0] - (here[0] > 0 and lines[here[0] - 1][1] is None and lines[here[0] - 1][0] != "")
  if here[-1] >= p.first + high: p.first = here[-1] - high + 1
  p.first, p.cut = max(0, min(p.first, len(lines) - high)), len(lines) > high
  room, beside = me.width - 2 * edge() - 4, lambda one: getattr(one, "beside", "")
  long = [len(one.name) + len(beside(one)) + 2 * bool(beside(one)) for one in those if not p.tall(one)]
  p.broad = max(p.broad, max([n for n in long if n <= (24 if room < 86 else 44)] or [22]) + 2)  # a longer one moves its own row alone
  keys_ = max(len(one.tells[1]) if one.tells else len(keyed(one.key)) for one in those) + 2
  slashes = 0 if p.of else (k := min(20 if room >= 86 else 15, max([len(d.tells[0] if d.tells else d.slash or "") for d in those if not p.tall(d)], default=0) + 2)) * (k > 2)
  def drawn_(one, n):
    if n is None: return text((one, "warn" if one == "Waits for you" else "dim"), cut=True)
    on_, o = n == p.pick, {"fill": "mark" if n == p.pick else "", "on": f"choose {n}"}
    if type(one) is str: return text((one, "faint" if one == those[n].slash else "" if on_ else "dim"), lead="  ", cut=True, **o)
    look_ = "bold" if on_ or one.sign and one.sign[1] in ("warn", "bad", "accent") else ""
    bar, wide_, says_ = level_bar(n, one.name * (p.of == "model"), on_, min(p.broad, room * (12 if p.of else 9) // 20), 7 + keys_ + slashes, all_ := (f"{one.now}   " * (p.of == "model" and one.now > "") + re.sub(rf"^{re.escape(one.name)}(?![\w-])[ ,:]*", "", one.about)).strip())
    hid, lost, says_ = says_ != all_, bar and not says_ and one.now and len(one.name) + 9 <= wide_, says_.removeprefix(one.now).strip() if p.of == "model" else says_
    from_ = one.name.rfind("/") + 1 if bar and wide_ <= len(one.name) else len(one.under) + 1 if p.of == "model" and one.name.lower().startswith(f"{one.under or 0}/".lower()) and one.name[-1:] != "/" else 0  # beside its levels a long name keeps its last part
    wide_ = len(one.name) - from_ + 2 if lost else wide_ if bar else max(wide_, min(len(one.name) - from_ + 2, room * 60 // 100))  # a longer one moves its own row alone
    called_ = [*([(c, "bold accent" if k in one.lit else look_) for k, c in enumerate(one.name) if k >= from_] if one.lit else [(one.name[from_:], look_)]), *[("  " + beside(one), "faint")] * bool(beside(one))]
    slash_, key_, *ink_ = one.tells or (one.slash, keyed(one.key))
    about_ = text((one.now + "  " * bool(one.now and says_), "accent" if one.now == "current" else ""), (says_, ink_[0] if ink_ and ink_[0] else "" if on_ else "dim"), grow=True, cut=True)
    if on_: p.hides = one.about * (len(one.about) + 2 > room if p.tall(one) else hid or len(one.now + says_) + 2 > (room - wide_ - slashes - keys_ - 3) * (not slashes or room >= 86))
    sign_, key_ = text(*[one.sign or ("  ", "")], w=2), text((f"{key_:>{keys_}}", "" if on_ else "faint"), w=keys_)
    if p.tall(one): return row(sign_, text(*called_, ("  " + one.now, "dim"), grow=True, cut=True), key_, text(" ", w=1), **o)
    slash_ = [text(("  " * (room < 86) + short(slash_ or "", slashes - 2), "faint"), w=slashes)] * bool(slashes)
    if slashes and room < 86: return row(sign_, text(*called_, grow=True, cut=True), *slash_, key_, text(" ", w=1), **o)
    return row(sign_, text(*called_, w=wide_ - 2, cut=True), text(" ", w=2), *slash_, about_, *bar, *[key_] * bool(not one.tells or one.tells[1]), text(" ", w=1), **o)
  seen = lines[p.first:p.first + high]
  return [drawn_(*one) for one in (seen[:-1] + [("", None)] if seen[-1][1] is None else seen)]  # no head at the end with nothing below it

@tip("choose")
def _(n):
  if palette_() and int(n) < len(those := fitting()): return [(those[int(n)].about or those[int(n)].name, "")]

@wrap("offers")
def _(those): return [("ctrl+p", "sessions" if show("session name", "", True) else "palette", "ctrl+p"), *(those or [])]
