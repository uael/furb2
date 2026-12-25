"""theme in the window: its colors, and below them the page of all settings. /theme lists the sets of colors. The lit one colors the page at once, enter keeps it for each window and esc goes back. The setting `theme` of any kit is one more set."""
own = state("theme", lit="", until=0.0, told=[], last={})  # the set that he tries, until when it stands while the session writes down that he keeps it, and each set of others as it last was right
seen = types.SimpleNamespace(plain={}, dark=True)  # the colors of furb itself
NAMES = "ink", "accent", "you", "good", "bad", "warn", "keyword", "string", "number", "call", "rose", "link"
SETS = {  # its title, what it is like, and the colors by NAMES on dark and on light paper
  "furb": ("Furb", "warm and calm", "", ""),
  "catppuccin": ("Catppuccin", "soft pastels", "cdd6f4 cba6f7 89b4fa a6e3a1 f38ba8 f9e2af cba6f7 a6e3a1 fab387 89b4fa f5c2e7 89dceb", "4c4f69 8839ef 1e66f5 40a02b d20f39 df8e1d 8839ef 40a02b fe640b 1e66f5 ea76cb 04a5e5"),
  "gruvbox": ("Gruvbox", "earth and ember", "ebdbb2 fe8019 83a598 b8bb26 fb4934 fabd2f fb4934 b8bb26 d3869b 8ec07c d3869b 83a598", "3c3836 af3a03 076678 79740e 9d0006 b57614 9d0006 79740e 8f3f71 427b58 8f3f71 076678"),
  "nord": ("Nord", "cold and quiet", "e5e9f0 88c0d0 81a1c1 a3be8c bf616a ebcb8b 81a1c1 a3be8c b48ead 8fbcbb d08770 88c0d0", "2e3440 3b7c93 5e81ac 5f7f43 bf616a a5781c 5e81ac 5f7f43 8f6489 3f8080 b0603f 3b7c93"),
  "rose-pine": ("Rosé Pine", "dusk and rose", "e0def4 ebbcba c4a7e7 9ccfd8 eb6f92 f6c177 3e8fb0 f6c177 ebbcba 9ccfd8 eb6f92 c4a7e7", "575279 d7827e 907aa9 56949f b4637a ea9d34 286983 ea9d34 d7827e 56949f b4637a 907aa9"),
  "tokyo-night": ("Tokyo Night", "neon on blue", "c0caf5 7aa2f7 7dcfff 9ece6a f7768e e0af68 bb9af7 9ece6a ff9e64 7aa2f7 f7768e 73daca", "343b58 2e7de9 007197 587539 f52a65 8c6c3e 9854f1 587539 b15c00 2e7de9 f52a65 118c74"),
  "two-hues": ("Two hues", "no red beside green", "e8e6e3 f0c05a 7cc4f5 5aa9f0 f08a3c f0e07a a9b8e8 7cc4f5 e6b06a 9ad1f5 f0a878 7cc4f5", "1f1d1b 8a6200 0b5fa5 0b5fa5 b04a00 7a6400 45559a 0b5fa5 8a5200 1f6f9a a0522d 0b5fa5"),
  "mono": ("Mono", "one ink, faults in color", "e6e6e6 ffffff cfcfcf c4c4c4 e8757c ddb35f ffffff b8b8b8 d6d6d6 cccccc d0d0d0 dedede", "202020 000000 3a3a3a 444444 bf2f3a 8a5d00 000000 505050 303030 3c3c3c 3a3a3a 2a2a2a"),
}

LIKE = {"accent": ("keyword", "you", "link", "call"), "you": ("link", "call"), "link": ("you", "call"), "call": ("you", "link"), "keyword": ("accent",), "rose": ("bad",)}  # whose color stands in for one that a set leaves out. Without it the one of furb does
GROUNDS = ("dark", 0.0053), ("light", 0.9234)  # how bright each paper is, from 0 to 1, since a theme is judged on both and only one of them is there

def apart_(*two):
  """How far two colors stand apart, where a number is how bright one is: 1 is no difference, and 4.5 is easy to read."""
  low, high = sorted(one if isinstance(one, float) else sum(share * (v / 12.92 if (v := int(one[i:i + 2], 16) / 255) <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for i, share in ((1, 0.2126), (3, 0.7152), (5, 0.0722))) for one in two)
  return (high + 0.05) / (low + 0.05)

def read_(rows):
  """The colors that these texts give by their names, each for dark and for light paper, and the texts that give none."""
  good, wrong = {}, []
  for one in rows:
    m = re.fullmatch(r"\s*(\w+)\s*=\s*(#[0-9a-fA-F]{6})(?:\s*/\s*(#[0-9a-fA-F]{6}))?\s*", one)
    if m and m[1] in NAMES: good[m[1]] = [m[2], m[3] or m[2]]
    else: wrong.append(one)
  return good, wrong

def word_(name): return "-".join(re.findall(r"\w+", name.lower()))
def set_(key, default=None): return next((k["value"] for k in me.config["keys"] if k["key"] == key), None) or default

@once
def sets():
  """Each set of colors by its word, as its title, what it is like and its colors, and what is wrong with one. The kits that are on bring some, and his own furb.toml."""
  every = {word: (title, like, {name: ("#" + a, "#" + b) for name, a, b in zip(NAMES, dark.split(), light.split())}) for word, (title, like, dark, light) in SETS.items()}
  given = [(k["title"] or m[1], k["about"], k["value"], m[1]) for k in me.config["keys"] if (m := re.fullmatch(r"kits\.([^.]+)\.theme", k["key"])) and set_(f"kits.{m[1]}.on")]
  wrong = []
  for title, like, rows, kit in given + [(one.get("name") or "", "yours", one.get("colors") or [], "") for one in set_("kits.theme.themes", [])]:
    good, bad = read_(rows)
    word = word_(title)
    if kit and word in every: word, title = f"{kit}-{word}", f"{title} of {kit}"
    if not word or bad or not good:
      wrong.append(f"The theme {title or 'with no name'} stays as it was: " + (f"{', '.join(bad)} is no color. Write a name such as {NAMES[1]}, then = and # with six hex digits" if bad else "it gives no color" if word else "it needs one"))
      if word in own.last: every[word] = own.last[word]
      continue
    dim = [f"{name} on {paper} paper" for name, two in good.items() for n, (paper, ground) in enumerate(GROUNDS) if two[0] != two[1] and apart_(two[n], ground) < (4.5 if name == "ink" else 2)]
    if dim: wrong.append(f"The theme {title} is hard to read: {', '.join(dim)}. Each is drawn in a color that can be read")
    every[word] = [title, like, good]
    if own.last.get(word) != every[word]: own.last = {**own.last, word: every[word]}
  return every, wrong

def kept(): return name if (name := set_("kits.theme.colors")) in sets()[0] else "furb"
def now_(): return own.lit if own.lit in sets()[0] and (Themes.shown() or me.now < own.until) else kept()

def colors_(word, dark):
  """The colors of a set on this paper, each of them there. An ink that this paper swallows is that of furb."""
  have = {name: two[not dark] for name, two in sets()[0][word][2].items()}
  made = {name: next((have[one] for one in (name, *LIKE.get(name, ())) if one in have), seen.plain[name]) for name in NAMES}
  return {**made, "ink": made["ink"] if apart_(made["ink"], me.paper) >= 4.5 else seen.plain["ink"]}

@once
def his():
  """The colors of his own that lie over each set, and what he wrote that is none."""
  return read_(set_("kits.theme.own", []))

@wrap("inks")
def _(below, dark):
  seen.plain, seen.dark = below, dark
  return {**colors_(now_(), dark), **{name: two[not dark] for name, two in his()[0].items()}}

@wrap("theme")
def _(below):
  """What moves by itself is a word of a look, so a look without these words stands still."""
  return below | {"glow": "", "glow-soft": "", "turns": ""} if set_("kits.theme.motion") == "still" else below

@on("drawn")
def _(*_):
  told = [*sets()[1]]
  if wrong := his()[1]: told.append(f"{', '.join(wrong)}: no color of yours. Write a name such as {NAMES[1]}, then = and # with six hex digits")
  if (name := set_("kits.theme.colors", "furb")) not in sets()[0]: told.append(f"No theme is called {name}, so the colors of furb stand. /theme shows those that there are")
  if told == own.told: return
  for one in told:
    if one not in own.told: notice(one, "warn", 12)
  own.told = told

def keeps_(name):
  """Take a set for each window of his. It stands on until the session has written it down."""
  if name != kept(): send(command=f"/config kits.theme.colors {name}", to=me.first); own.until = me.now + 5
  own.lit = name
  if it := Themes.shown(): it.end()

class Themes(View):
  """The sets of colors. The page takes those of the lit row at each step, so it stays as bright as it is."""
  dims, back = False, "go back"
  def sheet(self):
    if not seen.plain: show("inks", seen.dark)
    every, names_ = sets()[0], [*sets()[0]]
    most = max(3, min(len(names_), me.height - 16))  # the lit one stays in sight where not all of them fit
    first = min(max(0, names_.index(now_()) - most // 2), len(names_) - most)
    wide = min(24, max(14, *(len(title) + 2 for title, *_ in every.values())))
    def one_(name):
      (title_, like_, _), on_, those = every[name], name == now_(), colors_(name, seen.dark)
      return text((title_[:wide - 1].ljust(wide), "bold" if on_ else ""), (like_, "" if on_ else "dim"), *[("   now", "accent")] * (name == kept()), lead="  ", right=["  ", *[("██", those[NAMES[k]]) for k in (1, 2, 3, 5, 4, 6)], "  "], cut=True, fill="mark" if on_ else "", on=f"theme {name}")
    code_ = text(*python('for name in names: print(f"{name}", 42)'), ("  +12", "good"), (" −3", "bad"), ("  waits", "warn"), lead="  ", cut=True)
    mine_ = [text(("Your own, over each set", "dim"), *[(f"   {name} ██", name) for name in his()[0]], lead="  ", cut=True)] * bool(his()[0])
    return sheet("Colors", *map(one_, names_[first:first + most]), *mine_, "", code_, count=len(names_))
  def move(self, by): names_ = [*sets()[0]]; own.lit = names_[(names_.index(now_()) + by) % len(names_)]
  def keys(self): return [("up down", "try", ""), ("enter", "keep", lambda: keeps_(now_()))]

@command
def theme(name=""):
  """Choose the colors of the window. Each set shows on the page as you move to it, enter keeps it and esc goes back."""
  name = word_(name)
  if name in sets()[0]: return keeps_(name)
  if name: notice(f"no theme is called {name}", "warn", 5)
  own.lit = kept()
  Themes.open()
known_as("theme", "themes", "colors", "colorscheme")
@complete("/theme")
def _(so): return [[word, like] for word, (_, like, _) in sets()[0].items() if word.startswith(so.lower())]

@click("theme")
def _(name): keeps_(name)
@tip("theme")
def _(name): return [(sets()[0][name][0], ""), ("   click to keep it", "faint")]

# The settings: each with its value and where it comes from, and a change of it in its place
form = state("form", so="", edit=None, caret=0, pick=0, lit=0, was={}, of=None, kept={}, parts={}, part="")  # so: what he seeks. lit: which of the models that fit what he writes. edit: what he writes in the field, whose setting is of. kept: what he left there unsaved, by its setting. parts: what stands in each row of a table, and part the row that he writes in

def toml(v): return re.sub(r'"([\w-]+)": ', r"\1 = ", json.dumps(v, ensure_ascii=False))  # as the file holds it

def retabled(k, *said):
  """A list with one of its values changed, added or taken away."""
  every, at = [*map(toml, k.get("every", k["value"]) or [])], k.get("at", 10**6)
  return f"[{', '.join([*every[:at], *said, *every[at + 1:]])}]"

def put_setting(key, value):
  """Ask the session to change a setting. A secret itself is never sent, since the log would hold it."""
  one = next((k for k in me.config["keys"] if k["key"] == key), None)
  if one and one["type"] == "secret" and value != "default" and value[:1] != "{":
    return notice('say its place, never the secret itself: { env = "NAME" }, { file = "~/a.key" } or { keychain = "service" }', "warn", 15)
  send(command=f"/config {key} {value}", to=me.first)
  return True

@command
def config(change=""):
  """Show every setting and change it in its place, or change one: /config key value."""
  key, _, value = change.partition(" ")
  if value: return put_setting(key, value.strip())
  leaves_it(); aims(key)
  Settings.open()

def sought_(k): return all(w in f"{k['key']} {k.get('title')} {k['about']}".lower() for w in form.so.lower().split())
def named_(k): return form.so.strip().lower() in (k.get("title") or k["key"]).lower()
def aims(so):
  """What he types filters the settings, and the first whose name holds it is chosen, never the switch of its kit in its place."""
  form.update(so=so, edit=None, caret=0)
  form.pick = min(enumerate(formed()), key=lambda one: (not named_(one[1]), not sought_(one[1])), default=[0])[0] if so.strip() else 0

def formed():
  """The settings that hold what is sought. Each value of a list has a row of its own below it."""
  group = lambda k: k["key"].rpartition(".")[0]
  own = lambda k, one: {f["key"]: one[f["key"]] for f in k["fields"] if f["key"] in one}  # in the order that its kit gives them
  rows = lambda k: [{**k, "type": k["type"][8:-1], "value": own(k, one) if k["fields"] else one, "every": k["value"], "at": n} for n, one in enumerate(k["value"] or [])]
  those = me.config["keys"]
  if form.so.strip():  # each under the head of its kit, and first the group with a name that holds just these words
    of = {group(k): 0 for k in those if sought_(k)} | {group(k): 1 for k in those if sought_(k) and named_(k)}
    those = sorted((k for k in those if sought_(k) or group(k) in of and k["key"] == f"{group(k)}.on"), key=lambda k: -of[group(k)])
  return [one for k in those for one in (k, *(rows(k) if listed(k) else []))]
def listed(k): return k["type"][:8] == "list of "

def edited():
  """The settings that show, and the one that he edits stays chosen when another window takes a row away: no value goes into another row."""
  f, those = form, formed()
  if f.edit is None or not those or not (of := f.of) or named_by(those[f.pick % len(those)]) == of: return those
  at = next((i for i, k in enumerate(those) if named_by(k) == of), None)
  if at is not None: f.pick = at
  else: notice(f"another window took that row away, so this was not saved: {', '.join(v for v in {**f.parts, f.part: f.edit}.values() if v) if f.part else f.edit}", "warn", 15); f.edit = None
  return those
def named_by(k): return [k["key"], toml(k["value"]) if "at" in k else ""]
def kept_of(k): return left if isinstance(left := form.kept.get(" ".join(named_by(k))), dict) == bool(k["fields"]) else None

def begins(k):
  """What the field of a setting holds first: that of a list takes one more value, and of a table it is each part that it has."""
  if k["fields"]: return {o["key"]: part_(k["value"][o["key"]]) for o in k["fields"] if "at" in k and o["key"] in k["value"]}
  return "" if listed(k) else k["value"] if isinstance(k["value"], str) else toml(k["value"])

def part_(v):
  """A part of a table as he writes it in its row: a text as it is, several with a comma between them, and of a secret its place."""
  if isinstance(v, dict) and len(v) == 1 and {*v} <= {"env", "file"}: return [*v.values()][0]
  if isinstance(v, list) and not any("," in str(one) for one in v): return ", ".join(map(str, v))
  return v if isinstance(v, str) else toml(v)

def table_(k):
  """The table of all that he filled in, as the session takes it, or None when he wrote a secret itself: the log would hold it."""
  said = []
  for o in k["fields"]:
    if not (one := form.parts.get(o["key"], "").strip()): continue
    if o["type"] == "secret" and one[0] != "{":
      place = "env" if re.fullmatch(r"[A-Z]+(_[A-Z0-9]+)*", one) else "file" if one[0] in "~/" else ""
      if not place: goes_to(k, o["key"]); return notice("say where it stands, never the secret itself: a file such as ~/a.key, or the name of a variable", "warn", 15)
      one = toml({place: one})
    elif o["type"][:5] == "list ": one = one if one[0] == "[" else toml([w.strip() for w in one.split(",") if w.strip()])
    elif o["type"] not in ("number", "seconds", "percent", "yes or no", "secret"): one = json.dumps(one, ensure_ascii=False)
    said.append(f"{o['key']} = {one}")
  return f"{{{', '.join(said)}}}"

def goes_to(k, part="", by=0):
  """Into another row of a table, or into its first one."""
  names = [o["key"] for o in k["fields"]]
  if form.edit is not None: form.parts = {**form.parts, form.part: form.edit}
  form.part = part or names[(names.index(form.part) + by) % len(names)]
  form.edit = form.parts.get(form.part, ""); form.caret = len(form.edit)

def leaves_it():
  """What he wrote in a field and did not save stays in its row, also through a restart, but for what can hold a secret."""
  f, k = form, next((k for k in formed() if named_by(k) == form.of), None)
  if f.edit is not None and k:
    f.kept = {name: said for name, said in f.kept.items() if name != " ".join(f.of)}
    secret = {o["key"] for o in k["fields"] if o["type"] == "secret"}
    left = {name: said for name, said in {**f.parts, f.part: f.edit}.items() if said.strip() and name not in secret} if k["fields"] else f.edit
    if left and k["type"] != "secret" and (left if k["fields"] else left.strip()) not in ("", {name: said for name, said in begins(k).items() if name not in secret} if k["fields"] else begins(k)): f.kept = {**f.kept, " ".join(f.of): left}
    elif k["type"] == "secret" and f.edit.strip() not in ("", begins(k)): notice("what you wrote was not kept, since a secret can stand in it", "", 8)
  f.edit = None

def given(k, new):
  """What the session gets for what he wrote: a list has it as one of its values, or is all of it when it begins with a bracket."""
  if not listed(k) and "at" not in k or listed(k) and new[0] == "[": return new
  return retabled(k, json.dumps(new, ensure_ascii=False) if k["type"].endswith(("text", "texts", "model", "models")) and new[0] != '"' else new)

def offered(k):
  """The models that fit what he writes in the field of a setting that takes one, as /model finds them: a few, each as [name, what is said of it]. Those that answer now come first, and a list of models names no other list."""
  if form.edit is None or not k or not k["type"].endswith(("model", "models")) or form.edit[:1] == "[": return []
  there = [*k["value"], *(one["key"] for one in me.config["keys"] if one["type"] == k["type"])] if listed(k) else []
  return sorted((g for g in call("complete", sorts("complete")["/model"], form.edit.strip()) or [] if g[0][:1] != "/" and g[0] not in there), key=lambda g: g[1][:9] == "not ready")[:6]

def lit_(k):
  """The model that enter takes: the one that he spelled out, else the first, and none beside an empty field, where enter adds nothing."""
  names, said = [g[0] for g in offered(k)], form.edit.strip()
  return names.index(said) if said in names else 0 if said else -1

def takes_model(those):
  """The lit model comes into the field, whole and ready to be saved, or as the beginning of a longer name."""
  form.edit = those[max(form.lit, 0) % len(those)][0]; form.caret, form.lit = len(form.edit), 0
  return form.edit[-1:] != "/"

class Settings(View):
  """Each setting with its value. Letters seek, enter changes the lit one."""
  def foot(self):
    k = dict(enumerate(formed())).get(form.pick, {})
    if form.edit is not None:
      o = next((o for o in k.get("fields") or () if o["key"] == form.part), None)
      return hints(("enter", "save", "enter"), *[("tab", "next", "tab")] * bool(o), *[("left right", "choose", "")] * bool(o and choices(o)), ("esc", "leave", "esc"))
    return hints(("enter", "add one" if k and listed(k) else "change", "enter"), ("delete", "forget what you wrote" if k and kept_of(k) else "take away" if "at" in k else "reset", "delete"), ("esc", "close", "esc"))
  def sheet(self): return settings()
  def __call__(self, name, *x): return settle(name, *x)

def settle(name, *x):
  """The keys while the settings are open."""
  f, those = form, edited()
  k = those[f.pick % len(those)] if those else None
  if name in ("esc", "ctrl+c") and f.edit is None: return Settings.shown().end()
  if f.edit is not None:
    models_ = offered(k)
    match name:
      case "up" | "down" if models_: f.lit = (f.lit + 1 if name == "down" else max(f.lit, 0) - 1) % len(models_); return
      case "tab" if models_: takes_model(models_); return
      case "click" if models_ and x[0].startswith("offer "): f.lit = int(x[0][6:])
      case "up" | "down" | "tab" | "shift+tab" if k["fields"]: return goes_to(k, by=1 if name in ("down", "tab") else -1)
      case "click" if k["fields"] and x[0].startswith("part "): return goes_to(k, x[0][5:])
      case "left" | "right" if (those := choices(next((o for o in k["fields"] if o["key"] == f.part), k))): f.edit = those[(those.index(f.edit) + (1 if name == "right" else -1) if f.edit in those else 0) % len(those)]; f.caret = len(f.edit); return
      case "click": return
    if name in ("enter", "click") and models_ and f.lit >= 0 and not takes_model(models_): return
    match name:
      case "esc" | "ctrl+c": leaves_it()
      case "enter" | "click":
        if k["fields"]: f.parts = {**f.parts, f.part: f.edit}
        f.was = {"pick": f.pick, "edit": f.edit, "caret": f.caret, "of": named_by(k), "parts": f.parts, "part": f.part}
        if (new := table_(k) if k["fields"] else f.edit.strip()) == "{}": f.edit = None
        elif new and put_setting(k["key"], given(k, new)): f.edit, f.kept = None, {name: said for name, said in f.kept.items() if name != " ".join(named_by(k))}
      case _: f.edit, f.caret = edit_by(f.edit, f.caret, name, *x); f.lit = lit_(k)
    return
  match name:
    case "up" | "wheelup": f.pick -= 1
    case "down" | "wheeldown": f.pick += 1
    case "pageup" | "pagedown": f.pick = min(max(f.pick + (10 if name == "pagedown" else -10), 0), max(len(those) - 1, 0))
    case "click" if x[0].startswith("set "): f.pick = int(x[0][4:]); return settle("enter")
    case "delete" | "ctrl+d" if k and kept_of(k): f.kept = {name: said for name, said in f.kept.items() if name != " ".join(named_by(k))}
    case "delete" | "ctrl+d" if k: put_setting(k["key"], retabled(k) if "at" in k else "default")
    case "enter" | "left" | "right" if k:
      those, value = choices(k), k["value"]
      if those:
        at = those.index(said) if (said := json.dumps(value) if isinstance(value, bool) else value) in those else -1
        put_setting(k["key"], those[(at + (-1 if name == "left" else 1)) % len(those)])
      elif name == "enter":
        f.of = named_by(k)
        if k["fields"]: f.parts = begins(k) | (kept_of(k) or {}); return goes_to(k, k["fields"][0]["key"])
        f.part, f.edit = "", kept_of(k) or begins(k); f.lit, f.caret = lit_(k), len(f.edit)
    case _ if (so := edit_by(f.so, len(f.so), name, *x)[0]) != f.so: aims(so)

def told(k):
  """The value of a setting in its row, or what he wrote there and did not save. A list says how many it has, since each stands below it."""
  if kept := kept_of(k): return [("not saved  ", "warn"), (", ".join(kept.values()) if k["fields"] else kept, "")]
  return [(valued({**k, "type": "list of tables"} if listed(k) else k), "accent" if k["file"] is not None else ""), *[("   add one", "faint")] * listed(k)]

def says_(o):
  """What a part of a table is for. The file wants a place of a secret as a table, and here its name is enough."""
  return re.sub(r'\{ (?:env|file) = "([^"]+)" \}', r"\1", o["about"]) + (". Several stand with a comma between them" if o["type"] == "list of texts" else f". One of {o['type'].replace(' or ', ', ')}" if choices(o) else "")

def settings():
  f, those = form, edited()
  models_ = offered(those[f.pick % len(those)]) if those else []
  parts_ = those[f.pick % len(those)]["fields"] if those and f.edit is not None else []  # each part of a table has a row of its own, with what it is for while it is empty
  if not me.config["keys"]: return sheet("Settings", text(("this session has no settings", "dim")))
  if those: f.pick %= len(those)
  space, high = [1 + k["key"].endswith(".on") for k in those], max(3, me.height - 20 - len(me.config["wrong"]) - len(models_) - len(parts_))
  lo, hi = f.pick, min(f.pick + 1, len(those))
  while lo > 0 or hi < len(those):
    up = lo > 0 and (hi == len(those) or f.pick - lo <= hi - f.pick)
    if sum(space[lo - up:hi + (not up)]) > high: break
    lo, hi = lo - up, hi + (not up)
  heads = {k["key"][:-2] for k in those if re.fullmatch(r"kits\.[^.]+\.on", k["key"])}
  names = [f"    {next(iter(k['value'].values()), 'empty') if k['fields'] else k['at'] + 1}" if "at" in k else (k.get("title") or k["key"][5:-3]) if k["key"][:-2] in heads and k["key"].endswith(".on") else "  " + (k.get("title") or k["key"].rsplit(".", 1)[1]) if k["key"].rpartition(".")[0] + "." in heads else k.get("title") or k["key"] for k in those]
  told_ = me.width >= 150  # below that a row has its name and its value alone, since what is left for the words would cut each of them
  wide = min(max(map(len, names), default=0) + 3, me.width // 3 if told_ else me.width * 5 // 8)
  worth = min(max([14, *(len("".join(said for said, _ in told(k))) for k in those)]) + 3, me.width // 4) if told_ else me.width - wide - 12
  rows, full = [], []
  for i, k in enumerate(those[lo:hi], lo):
    on, own = i == f.pick, k["file"] is not None
    from_ = f"{k['file'].rsplit('/', 1)[-1]}:{k['line']}" if own else ""
    head = names[i][:1] != " "
    if head and rows and k["key"].endswith(".on"): rows.append("")
    value = edit(f.edit, f.caret, grow=True) if on and f.edit is not None and not parts_ else text(*told(k), w=worth - 2, cut=True)
    says = None if on and f.edit is not None or not told_ else text(("" if "at" in k else k["about"].split("\n")[0], "dim"), right=(from_, "dim", f"file {k['file']}") if own else None, grow=True, cut=True)
    rows.append(row(text(" ", w=2), text((names[i] if len(names[i]) < wide - 1 else names[i][:wide - 3] + "…", "bold" if head else ""), w=wide), value, *[text(" ", w=2), says] * bool(says), text(" ", w=2), fill="mark" if on and not models_ and not parts_ else "", on=f"set {i}"))
    if on: rows += [row(text(" ", w=2), text(f"      {o['key'].replace('_', ' ')}", w=wide), edit(f.edit, f.caret, grow=True) if o["key"] == f.part else text((said_, "") if (said_ := f.parts.get(o["key"], "")) else (says_(o), "faint"), cut=True, grow=True), text(" ", w=2), fill="mark" if o["key"] == f.part else "", on=f"part {o['key']}") for o in parts_]
    if on: rows += [row(text(" ", w=2), text("", w=wide), text((name_, "bold" if n == f.lit else ""), w=min(max(len(g[0]) for g in models_) + 3, worth)), text((about_, "dim"), cut=True, grow=True), fill="mark" if n == f.lit else "", on=f"offer {n}") for n, (name_, about_, *_) in enumerate(models_)]
    if on:
      kind = "a list, each with " + ", ".join(one["key"] for one in k["fields"]) if "table" in k["type"] else k["type"]
      held = not told_ or "\n" in k["about"].strip() or len(k["about"]) > min(me.width, 116) - 8 - wide - worth - len(from_)
      at = next((says_(o) for o in parts_ if o["key"] == f.part), "")
      full = ["", text((at or k["about"], ""), most=4, measure=READS) if held or at else None, None if at else text((f"Accepts {kind}. Default: {valued({**k, 'value': k['default']})}.", "dim"), cut=True), text((k["key"], "faint"), *[("   ", ""), (from_, "dim", f"file {k['file']}")] * bool(from_ and not told_), cut=True)]
  wrong = [text((f"{w['file']}{':%d' % w['line'] if w['line'] else ''} {w['key'] + ': ' if w['key'] else ''}{w['why']}", "dim" if w.get("unknown") else "bad"), most=3) for w in me.config["wrong"]]
  field = edit(f.so, len(f.so), hint="Search settings", lead=pieces(("› ", "accent"))) if f.edit is None else text(("› ", "faint"), f.so or ("Search settings", "faint"))
  return sheet("Settings", *wrong, *[""] * bool(wrong), *(rows or [text(("No setting has these letters", "dim"))]), *([box(column(*full), edge="none", left=2)] if full else []), count=sum("at" not in k and sought_(k) for k in those), field=field)

@on("caret")
def _(at, how):
  if Settings.shown(): form.caret = min(at, len(form.edit or ""))
@on("told")
def _(line, said):
  if Settings.shown(): notice(changed_to(said), "", 6)
@on("ran")
def _(line, bad):
  """What a setting cannot be stands in its field again, above the words that say why."""
  if bad and Settings.shown() and line.startswith("/config ") and form.edit is None: form.update(form.was)

def changed_to(said):
  """What a change did, by the title of the setting: the session names the key and the file, for who works in a terminal."""
  got = re.fullmatch(r"(?s)(\S+) was (.*) and is (.*) \([^()]*\)", said)
  k = next((k for k in me.config["keys"] if got and k["key"] == got[1]), None)
  if not k: return said
  title = k.get("title") or k["key"]
  try: was, new = map(json.loads, got.groups()[1:])
  except ValueError: return f"{title}: changed"
  if not listed(k) or not isinstance(was, list) or not isinstance(new, list): return f"{title}: {valued({**k, 'value': new})}"
  more, less = [one for one in new if one not in was], [one for one in was if one not in new]
  named = lambda one: next(iter(one.values()), "one") if isinstance(one, dict) else one
  if len(more) + len(less) == 1: return f"Added {named(more[0])} to {title}" if more else f"Took {named(less[0])} away from {title}"
  return f"{title}: {valued({**k, 'value': new})}"
@on("refused")
def _(one, why):
  """What the session refused stands in its field again, but for one in which he writes by now."""
  if Settings.shown() and (one or {}).get("line", {}).get("command", "").startswith("/config ") and form.edit is None: form.update(form.was)

ACTS = {"look": ("/config trust", "Shows each of them, with its file. Nothing starts."), "use": ("/config trust yes", "Takes them as they are now. A later change asks again.")}

@wrap("requests")
def _(below):
  """A row at the input while this folder brings what he has not said yes to. It says that nothing of it is in use yet, and goes once nothing waits. The names give way to the two presses, and no key takes one, since a stranger wrote what would start."""
  names = sorted(me.config.get("waits") or {})  # .furb, its settings and kits, stands first
  if not names: return below
  folder = homed(me.folder) if me.width >= 90 else ""
  if not folder or len(folder) > 30: folder = short(me.folder.rstrip("/").rpartition("/")[2] or "/", 24)
  acts = [("look", "accent", "waits look"), ("   ", ""), ("use them", "accent", "waits use"), ("  ", "")] if me.may == "command" else []
  still = "   not in use yet" if me.width >= 90 else ""
  room_, n = me.width - 6 - len(f"{folder} brings {still}") - sum(len(p[0]) for p in acts), len(names)
  while n > 1 and len(", ".join(names[:n])) + 5 * (n < len(names)) > room_: n -= 1
  said = short(", ".join(names[:n]), max(room_ - 5 * (n < len(names)), 12)) + (f", …+{len(names) - n}" if n < len(names) else "")
  return column(below, "", text((f"{folder} brings ", "warn"), said, (still, "dim"), lead=("  ? ", "warn"), right=["  ", *acts], cut=True))

@click("waits")
def _(what): send(command=ACTS[what][0], to=view.agent)
@tip("waits")
def _(what): return [(ACTS[what][1], "")]
