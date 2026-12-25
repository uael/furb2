"""The sets of colors of the window: each one is tried on the page itself, and all of them can be read."""
import json, sys, time

def skinned(w):
  """/theme lists the sets. Each step colors the page at once and leaves each word legible, esc brings the colors of before back, and enter keeps a set over a new window."""
  light, papers = sys.modules["__main__"].light, ("#101014", "#fdf6e3")
  def ink(): x, y = w.find("furb  room"); return w.screen.buffer[y - 1][x - 1].fg
  def worst():
    low = {}
    for y, line in enumerate(w.screen.display):
      for x in range(w.size[0]):
        c = w.screen.buffer[y][x]
        if not c.data.isalnum() or c.fg == "default": continue
        a, b = sorted((light(c.bg if c.reverse and c.bg != "default" else w.paper[1:] if c.bg == "default" else c.bg), light(c.fg)))
        low[c.fg, c.bg] = (b + 0.05) / (a + 0.05), line.strip()[:50]
    return min(low.values())
  for paper in papers:
    w.kill(); w.paper = paper; w.open(); w.until("to main +script")
    if "All is said" not in w.rest(0.5): w.type("go\r")
    w.until("(?m)^ +All is said"); w.until("Done")
    w.type("/theme\r"); w.until("Tokyo Night"); w.rest(0.3); was, inks = ink(), set()
    for _ in range(8): inks.add(ink()); low = worst(); assert low[0] >= 2.95, f"{low} on {paper}"; w.type("\x1b[B"); w.rest(0.3)
    assert len(inks) >= 6, f"the page took {len(inks)} colors on {paper}"
    assert ink() == was, "eight steps did not lead round"
    w.type("\x1b[B"); w.rest(0.3); assert ink() != was; w.shown(f"skinned_{len(papers) - papers.index(paper)}")
    w.type("\x1b"); w.until(r"(?s)\A(?!.*Tokyo Night)"); w.rest(0.3); assert ink() == was, "esc kept the colors that he only tried"
  w.type("/theme\r"); w.until("Tokyo Night"); w.press(*w.find("Gruvbox")); w.until(r"(?s)\A(?!.*Tokyo Night)"); w.rest(6); new = ink(); assert new != was, "a press kept nothing"
  w.kill(); w.open(); w.until("(?m)^ +All is said"); w.rest(1.5); assert ink() == new, "a new window lost the colors"

def inked(w):
  """Colors of his own in furb.toml lie over each set as he saves, one for dark and one for light paper. What is no color is named and left out."""
  def ink(): x, y = w.find("furb  room"); return w.screen.buffer[y - 1][x - 1].fg
  w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +All is said"); w.until("Done")
  held = w.base / "home/furb.toml"; had = held.read_text()
  def saves(*own): held.write_text(had + f"\n[kits.skins]\ncolors = 'mono'\nown = {json.dumps(own)}\n")
  def turns(to):
    late = time.monotonic() + 60
    while ink() != to: assert time.monotonic() < late, f"the name of furb is drawn in {ink()} and not in {to}:\n{w.text()}"; w.rest(0.3)
  saves("accent=#12c4ab/#0b6a5c", "acent=#ff0000", "you=blue"); turns("12c4ab"); w.until("acent=#ff0000, you=blue: no color of yours")
  w.type("/theme\r"); w.until("Your own, over each set +accent"); w.shown("inked_1"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Tokyo Night)")
  w.kill(); w.paper = "#fdf6e3"; w.open(); w.until("(?m)^ +All is said"); turns("0b6a5c"); w.shown("inked_2")
  saves(); turns("000000")

SAYS = "await bash('echo one; false', ok=None)\nsay('All is said, with `code` in it.')"
WINDOWS = {"inked": (SAYS, inked), "skinned": (SAYS, skinned)}
WINDOW_PLANTS = {"inked": ("if m and m[1] in NAMES:", "if False:"), "skinned": ("panel in dialogs or me.now < own.until", "me.now < own.until")}
