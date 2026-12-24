WORDS = 'say("heard")'
PLANT = '@on("refused")\ndef _(*_): state("form").edit = None\n'

def corrects(w):
  """A value that the session refuses stays in the field of its setting, a row that is added has a place for each part that it needs, and what is sought stands under the head of its kit."""
  held = lambda: (w.base / "home/furb.toml").read_text()
  w.resize(130, 40); w.until("to main +script"); w.type("/config\r"); w.until("Settings  type to filter")
  w.type("claude.quiet"); w.until("1 setting\\b"); w.until(r"(?s)Claude models.*Warn if Claude is silent for +30")
  w.type("\r"); w.rest(0.2); w.type("\x15soon\r"); w.until("quiet.* (takes|accepts|wants|is) "); w.rest(0.5); w.shown("refused"); w.until("Warn if Claude is silent for +soon")
  w.type("\x1545\r"); w.until("quiet was 30 and is 45"); assert "quiet = 45" in held(), held()
  w.type("\x15tokens before, by"); w.until("1 setting\\b"); w.until("Automatic compaction"); w.type("\r"); w.until(r'\{name = "", limit = \}'); w.shown("adds")
  w.type("opus"); w.type("\x1b[F\x1b[D"); w.type("200000\r"); w.until("(?m)^.{0,4} +opus"); w.rest(0.5); assert "limit = 200000" in held(), held()
  w.shown("added"); w.type("\x1b"); w.until("┃ Message main")
