"""theme in the window: /theme lists the sets of colors. The lit one colors the page at once, enter keeps it for each window and esc goes back. The setting `theme` of any kit is one more set."""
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
  "mono": ("Mono", "one ink, color for faults alone", "e6e6e6 ffffff cfcfcf c4c4c4 e8757c ddb35f ffffff b8b8b8 d6d6d6 cccccc d0d0d0 dedede", "202020 000000 3a3a3a 444444 bf2f3a 8a5d00 000000 505050 303030 3c3c3c 3a3a3a 2a2a2a"),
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
def now_(): return own.lit if own.lit in sets()[0] and (panel in dialogs or me.now < own.until) else kept()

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
  if panel in dialogs: dialogs.remove(panel)

def panel(key, *x):
  """The keys while the list is open. The page takes the colors of the lit row at each step."""
  names_ = [*sets()[0]]
  if key in ("up", "wheelup", "shift+tab", "down", "wheeldown", "tab"): own.lit = names_[(names_.index(now_()) + (-1 if key in ("up", "wheelup", "shift+tab") else 1)) % len(names_)]
  elif key == "enter": keeps_(now_())
  elif key in ("esc", "ctrl+c"): dialogs.remove(panel)

@command
def theme(name=""):
  """Choose the colors of the window. Each set shows on the page as you move to it, enter keeps it and esc goes back."""
  name = word_(name)
  if name in sets()[0]: return keeps_(name)
  if name: notice(f"no theme is called {name}", "warn", 5)
  own.lit = kept()
  if panel not in dialogs: dialogs.append(panel)
known_as("theme", "themes", "colors", "colorscheme")
@complete("/theme")
def _(so): return [[word, like] for word, (_, like, _) in sets()[0].items() if word.startswith(so.lower())]

@click("theme")
def _(name): keeps_(name)
@tip("theme")
def _(name): return [(sets()[0][name][0], ""), ("   click to keep it", "faint")]

@wrap("list")
def _(below):
  if panel not in dialogs: return below
  if not seen.plain: show("inks", seen.dark)
  every, names_ = sets()[0], [*sets()[0]]
  most = max(3, min(len(names_), me.height - 14))  # the lit one stays in sight where not all of them fit
  first = min(max(0, names_.index(now_()) - most // 2), len(names_) - most)
  wide = min(24, max(14, *(len(title) + 2 for title, *_ in every.values())))
  def one_(name):
    (title_, like_, _), on_, those = every[name], name == now_(), colors_(name, seen.dark)
    return text((title_[:wide - 1].ljust(wide), "bold" if on_ else ""), (like_, "" if on_ else "dim"), *[("   now", "accent")] * (name == kept()), lead="    ", right=["  ", *[("██", those[NAMES[k]]) for k in (1, 2, 3, 5, 4, 6)], "  "], cut=True, fill="pick" if on_ else "", on=f"theme {name}")
  code_ = text(*python('for name in names: print(f"{name}: ", 42)'), ("   +12", "good"), (" −3", "bad"), ("   waits", "warn"), lead="    ", cut=True)
  mine_ = [text(("Your own, over each set", "dim"), *[(f"   {name} ██", name) for name in his()[0]], lead="    ", cut=True)] * bool(his()[0])
  return plate(column(*map(one_, names_[first:first + most]), *[text((f"{len(names_)} themes", "faint"), lead="    ")] * (most < len(names_)), *mine_, "", code_), "float", edge="level", pad=0)

@wrap("foot")
def _(below):
  if panel not in dialogs or me.tip or not getattr(panel, "on", True): return below
  return row(text("  "), *[text((k, "dim"), (f" {what}   ", "faint"), on=f"key {press_}" if press_ else "") for k, what, press_ in (("↑ ↓", "try", ""), ("enter", "keep", "enter"), ("esc", "go back", "esc"))], text(""))
