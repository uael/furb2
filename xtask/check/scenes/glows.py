import time
WORDS = 'await bash("until test -e lit; do sleep 0.1; done; echo so")\nsay("It is done.")'
PLANT = '@wrap("theme")\ndef _(below): return {**below, "lit": below["ember"], "accent": below["ember"]}\n'

def glows(w):
  """What says that work goes on is a word with a light over it, which moves in many soft steps, with one spinner at the line that runs. One word has the whole light and the others are quiet. Once it ends nothing moves."""
  w.until("to main +script"); w.type("go\r"); w.until("until test"); w.until("esc esc stop"); w.rest(0.3)
  inks, began = {}, time.time()
  light = lambda ink: sum(int(ink[at:at + 2], 16) for at in (0, 2, 4)) if len(ink) == 6 else 0
  lit = lambda: {spot: seen for spot, seen in inks.items() if len(seen) > 3}  # a letter that a light goes over, and not one that the page wrote anew
  while time.time() - began < 20 and (time.time() - began < 6 or max(map(len, inks.values())) < 8 or len({y for y, *_ in lit()}) < 2):  # a busy machine only takes longer
    w.read(0.05)
    for y, line in enumerate(w.screen.display):
      for x in range(len(line)): inks.setdefault((y, x, line[x]), set()).add(w.screen.buffer[y][x].fg)
  steps = max(map(len, inks.values())); assert steps >= 8, f"the light has {steps} steps"
  spans = {}
  for (y, *_), seen in lit().items(): spans[y] = max(spans.get(y, 0), max(map(light, seen)) - min(map(light, seen)))
  first, second, *_ = sorted(spans.values(), reverse=True)
  assert 0 < second < 0.65 * first, f"two words move as strongly: {[(span, w.screen.display[y].strip()) for y, span in spans.items()]}"
  turns = [line for line in w.screen.display if any(sign in line for sign in "⣇⡏⠟⠻⢹⣸⣴⣦")]
  assert len(turns) == 1, turns
  (w.room / "lit").write_text(""); w.until("It is done"); w.until("Done"); w.rest(1.2); frames = w.raw.count(b"\x1b[?2026l")
  w.rest(1); assert w.raw.count(b"\x1b[?2026l") - frames <= 1, "something moves while all rest"
