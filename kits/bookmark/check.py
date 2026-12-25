"""The check of the kit bookmark, in the real window."""

def returns(w):
  """He looks elsewhere and comes back: a row says where the new things begin and since when. It is gone once he wrote something, and a short look elsewhere draws none."""
  kit = w.base / "home/kits/short"; kit.mkdir(parents=True)
  (kit / "agent.py").write_text('"""short"""\n'); (kit / "kit.toml").write_text('about = "short"\ndefault = true\n')
  (kit / "window.py").write_text('if state("since").least == 60: state("since").least = 2\n')
  w.until("to main +script"); w.type("go\r"); w.type("\x1b[O"); w.until("(?m)^ +Now the wall is dry"); w.type("\x1b[I"); w.rest(0.5)
  assert "New since" not in w.text(), w.text()
  w.type("\x1b[O"); w.rest(2.5); w.type("\x1b[I"); w.rest(0.5); assert "New since" not in w.text(), "nothing is new"
  other = type(w)(w.base); other.until("Now the wall is dry"); w.type("\x1b[O"); other.type("and the door?\r"); other.until("(?m)^ +The door too"); w.rest(2.5); w.type("\x1b[I")
  w.until(r"(?s)Now the wall is dry.*New since \d\d:\d\d +─+.*and the door\?.*The door too")
  w.type("thanks\r"); w.until(r"(?s)\A(?!.*New since)")

WINDOWS = {"returns": ('say("Now the wall is dry.") if len([one for one in history if one[0][:1] == "@"]) == 1 else say("The door too.")', returns)}
WINDOW_PLANTS = {"returns": ("if not new: return drawn", "return drawn")}
