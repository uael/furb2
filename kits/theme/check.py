"""The sets of colors of the window: each one is tried on the page itself, and all of them can be read."""
import json, pathlib, re, shutil, sys, time

def themed(w):
  """/theme lists the sets. Each step colors the page at once and leaves each word legible, esc brings the colors of before back, and enter keeps a set over a new window."""
  light, papers = sys.modules["__main__"].light, ("#101014", "#fdf6e3")
  def ink(): x, y = w.find("furb  "); return w.screen.buffer[y - 1][x - 1].fg
  def worst():
    low = {}
    for y, line in enumerate(w.screen.display):
      for x in range(w.size[0]):
        c = w.screen.buffer[y][x]
        if not c.data.isalnum() or c.fg == "default": continue
        a, b = sorted((light(c.bg if c.reverse and c.bg != "default" else w.paper[1:] if c.bg == "default" else c.bg), light(c.fg)))
        low[c.fg, c.bg] = (b + 0.05) / (a + 0.05), line.strip()[:50]
    return min(low.values())
  def lit():
    """The row of the list that is lit, by its bold title."""
    for row in "Furb +warm", "Catppuccin +soft", "Gruvbox +earth", "Nord +cold", "Rosé Pine +dusk", "Tokyo Night +neon", "Two hues +no red", "Mono +one ink":
      if not re.search(row, w.text()): return None  # half of a picture is there
      x, y = w.find(row)
      if w.screen.buffer[y - 1][x - 1].bold: return row
  def down():
    late = time.monotonic() + 20
    while not (was := lit()): assert time.monotonic() < late, "no row is lit"; w.rest(0.1)
    w.type("\x1b[B")
    while lit() in (was, None): assert time.monotonic() < late, f"the lit row stays at {was}"; w.rest(0.1)
    w.rest(0.3)
  for paper in papers:
    w.kill(); w.paper = paper; w.open(); w.until("to main +script")
    if "All is said" not in w.rest(0.5): w.type("go\r")
    w.until("(?m)^ +All is said"); w.until("Done")
    w.type("/theme\r"); w.until("Tokyo Night"); w.rest(0.3); was, inks = ink(), set()
    for _ in range(8): inks.add(ink()); low = worst(); assert low[0] >= 2.95, f"{low} on {paper}"; down()
    assert len(inks) >= 6, f"the page took {len(inks)} colors on {paper}"
    assert ink() == was, "eight steps did not lead round"
    down(); assert ink() != was; w.shown(f"themed_{len(papers) - papers.index(paper)}")
    w.type("\x1b"); w.until(r"(?s)\A(?!.*Tokyo Night)"); w.rest(0.3); assert ink() == was, "esc kept the colors that he only tried"
  w.type("/theme\r"); w.until("Tokyo Night"); w.press(*w.find("Gruvbox")); w.until(r"(?s)\A(?!.*Tokyo Night)"); w.rest(6); new = ink(); assert new != was, "a press kept nothing"
  w.kill(); w.open(); w.until("(?m)^ +All is said"); w.rest(1.5); assert ink() == new, "a new window lost the colors"

def inked(w):
  """Colors of his own in furb.toml lie over each set as he saves, one for dark and one for light paper. What is no color is named and left out."""
  def ink(): x, y = w.find("furb  "); return w.screen.buffer[y - 1][x - 1].fg
  w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +All is said"); w.until("Done")
  held = w.base / "home/furb.toml"; had = held.read_text()
  def saves(*own): held.write_text(had + f"\n[kits.theme]\ncolors = 'mono'\nown = {json.dumps(own)}\n")
  def turns(to):
    late = time.monotonic() + 60
    while ink() != to: assert time.monotonic() < late, f"the name of furb is drawn in {ink()} and not in {to}:\n{w.text()}"; w.rest(0.3)
  saves("accent=#12c4ab/#0b6a5c", "acent=#ff0000", "you=blue"); turns("12c4ab"); w.until("acent=#ff0000, you=blue: no color of yours")
  w.type("/theme\r"); w.until("Your own, over each set +accent"); w.shown("inked_1"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Tokyo Night)")
  w.kill(); w.paper = "#fdf6e3"; w.open(); w.until("(?m)^ +All is said"); turns("0b6a5c"); w.shown("inked_2")
  saves(); turns("000000")

def still(w):
  """Work moves on the screen, one setting stops it, and the seconds of the work go on."""
  def frames(): was = w.raw.count(b"\x1b[?2026l"); w.rest(3); return w.raw.count(b"\x1b[?2026l") - was
  w.until("to main +script"); w.type("go\r"); w.until("until test"); w.until("esc esc stop"); w.rest(0.5)
  assert (many := frames()) > 12, f"{many} pictures in 3 s while it works"
  w.type("/config kits.theme.motion still\r"); w.until("still"); w.rest(4)
  assert (many := frames()) <= 9, f"{many} pictures in 3 s, and the setting says still"
  (w.room / "lit").write_text(""); w.until("(?m)^ +It is done")

def example():
  """The kit.toml of a theme, as kits/README.md gives it to a person."""
  from kills import ROOT
  return re.search(r"(?s)## A theme\n.*?```toml\n(.*?)```", (pathlib.Path(ROOT) / "kits/README.md").read_text())[1]

def added(w):
  """A kit of anybody adds a theme with a name and its colors alone, as kits/README.md shows it, and it goes away with its kit. A table in furb.toml adds one too. One that is wrong is named and changes nothing on the page."""
  def ink(): x, y = w.find("furb  "); return w.screen.buffer[y - 1][x - 1].fg
  def turns(to, why):
    late = time.monotonic() + 60
    while ink() != to: assert time.monotonic() < late, f"{why}: the name of furb is drawn in {ink()} and not in {to}:\n{w.text()}"; w.rest(0.3)
  def there(name, yes=True): w.type("/theme\r"); w.until("Tokyo Night"); w.until(name if yes else rf"(?s)\A(?!.*{name})"); w.rest(0.3)
  def away(): w.type("\x1b"); w.until(r"(?s)\A(?!.*Tokyo Night)"); w.rest(0.3)
  w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +All is said"); w.until("Done"); plain = ink()
  kit, held, text = w.base / "home/kits/sunset", w.base / "home/furb.toml", example()
  accent = re.search(r"accent=#(\w+)", text)[1]
  kit.mkdir(); (kit / "kit.toml").write_text(text); w.rest(2)
  there("Sunset"); assert "does nothing" not in w.text(); w.type("\x1b[A"); turns(accent, "the page does not try it"); w.shown("added_1"); w.type("\r"); w.until(r"(?s)\A(?!.*Tokyo Night)")
  w.rest(6); w.kill(); w.open(); w.until("(?m)^ +All is said"); turns(accent, "a new window lost it")
  (kit / "kit.toml").write_text(text.replace("accent=#", "acent=#")); w.until("The theme Sunset stays as it was: acent=#"); w.rest(0.5); assert ink() == accent, "a wrong theme changed the page"
  (kit / "kit.toml").write_text(text.replace('"accent=', '"good=#15151a/#4a6b1f", "accent=')); w.until("The theme Sunset is hard to read: good on dark paper"); turns(accent, "a dim color took the others along")
  held.write_text(held.read_text() + '\n[[kits.theme.themes]]\nname = "Dawn"\ncolors = ["accent=#12c4ab/#0b6a5c"]\n'); w.rest(2)
  there("Dawn +yours"); w.press(*w.find("Dawn")); turns("12c4ab", "a theme of his own is not taken"); w.rest(6)
  there("Sunset"); w.press(*w.find("Sunset")); turns(accent, "back to the kit"); w.rest(6)
  shutil.rmtree(kit); w.until("No theme is called sunset"); turns(plain, "the colors of furb do not stand"); there("Sunset", False); away()

SAYS = "await bash('echo one; false', ok=None)\nsay('All is said, with `code` in it.')"
WINDOWS = {"inked": (SAYS, inked), "still": ('await bash("until test -e lit; do sleep 0.1; done; echo so")\nsay("It is done.")', still), "themed": (SAYS, themed), "added": (SAYS, added)}
WINDOW_PLANTS = {"inked": ("if m and m[1] in NAMES:", "if False:"), "still": ('"glow": "", "glow-soft": ""', '"glowing": ""'), "added": ("if not word or bad or not good:", "if not word:"), "themed": ("Themes.shown() or me.now < own.until", "me.now < own.until")}
