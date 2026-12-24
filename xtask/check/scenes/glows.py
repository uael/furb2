WORDS = 'await bash("sleep 5; echo so")\nsay("It is done.")'
PLANT = '@wrap("theme")\ndef _(below): return {**below, "lit": below["ember"]}\n'

def glows(w):
  """What says that work goes on is a word with a light over it, which goes there and back in many soft steps, with one spinner at the line that runs. Once it ends nothing moves."""
  w.until("to main +script"); w.type("go\r"); w.until("sleep 5"); w.until("esc esc stop"); w.rest(0.3)
  row = max(y for y, line in enumerate(w.screen.display) if "esc esc stop" in line)  # the foot
  x, seen = w.screen.display[row].index(w.screen.display[row].split()[0]), []
  for _ in range(60):
    w.read(0.05)
    if (ink := tuple(w.screen.buffer[row][x + at].fg for at in range(3))) not in seen: seen.append(ink)
  assert len(seen) >= 8, f"the light has {len(seen)} steps: {seen}"
  turns = [line for line in w.screen.display if any(sign in line for sign in "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏")]
  assert len(turns) == 1, turns
  w.until("It is done"); w.until("Done"); w.rest(1.2); frames = w.raw.count(b"\x1b[?2026l")
  w.rest(1); assert w.raw.count(b"\x1b[?2026l") - frames <= 1, "something moves while all rest"
