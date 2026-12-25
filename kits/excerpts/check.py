"""The scenes of the kit excerpts."""
def takes_points(w):
  """/quote lists the points of the last answer. Those that he ticks by a key or a press come into his message as quotes, with the caret below the first, and the agent gets each reply with its point."""
  w.resize(80, 40); w.until("to main +script"); w.type("go\r"); w.until("The last word"); w.until("Done")
  w.type("a draft"); w.rest(0.3); w.type("\x15/quote\r"); w.until(r"\[ \] Paint the door red"); w.until(r"\[ \] Oil the hinge"); assert "x = 1" not in w.text().partition("Quote  ")[2] and "[ ] Work" not in w.text(), w.text()
  w.type("\x1b[B "); w.until(r"\[✓\] Paint the door red"); w.press(*w.find(r"\[ \] Sand the wall")); w.until("2 chosen"); w.shown("points")
  w.type("\r"); w.until("┃ > Paint the door \\*\\*red"); w.until("┃ > Sand the wall"); w.type("in blue"); w.until(r"(?s)┃ > Paint the door[^\n]*\n\W*in blue\W*> Sand the wall"); w.shown("quoted")
  w.type("\x1b[1;5F\x05"); w.type("\r"); w.until("It got both"); w.until("Done")
  w.type("/quote\r"); w.until(r"\[ \] It got both"); w.type("\x1b[D"); w.until(r"\[ \] Oil the hinge"); w.type("\x1b[C"); w.until(r"\[ \] It got both")  # the answers before it too, by the arrows

WINDOWS = {"takes_points": ('''say("""Here is what is left.

## Work
- Paint the door **red**
  and let it dry.
- Oil the hinge
1. Sand the wall

```python
x = 1
```

The last """ + "word.")
---
said = [t for w, t in history if w[0] == "@"][-1]
say("It got both" if "> Paint the door **red** and let it dry.\\nin blue" in said and "> Sand the wall" in said else f"It got {said!r}")''', takes_points)}
WINDOW_PLANTS = {"takes_points": ('own.on, own.ticks = n, [x', 'own.on, own.first = n, [x')}
