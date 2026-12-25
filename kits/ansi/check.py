"""The check of the kit ansi, in the real window."""


def colored(w):
  """An opened output keeps the parts that its program colored, each hue with an ink of its own that is told from plain words, and shows no sign that steers a terminal, in a narrow window too."""
  w.resize(100, 40); w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +It is over"); w.until("Done")
  w.press(*w.find("Ran")); w.until("sky by its parts"); w.press(*w.find("sky by its")); w.until("ERROR after it")
  shown = w.text().partition("└ plain words")[2]; assert shown and "[3" not in shown and "[0m" not in shown, "a sign of the terminal shows:\n" + w.text()
  seen = {}
  for name, at in dict(plain="└ plain", red="ERROR after", yellow="WARN a", green="PASS 12", blue="INFO it", orange="orange by", sky="sky by").items(): x, y = w.find(at); seen[name] = w.inks(y)[x + 1]
  w.shown("colored")
  assert len({seen[k] for k in ("plain", "red", "yellow", "green", "blue")}) == 5, f"two hues of the program have one ink: {seen}"
  assert seen["orange"] in (seen["red"], seen["yellow"]) and seen["sky"] == seen["blue"], f"a color by its number is not the nearest ink: {seen}"
  x, y = w.find("ERROR after it"); assert w.inks(y)[x + 6] == seen["plain"], "a color goes on behind its end"
  w.resize(60, 40); w.rest(1); w.until("(?m)^ +ERROR after it$"); x, y = w.find("ERROR after it"); assert w.inks(y)[x + 1] == seen["red"], "a narrow window has another ink"; w.shown("colored_narrow")


OUT = r"plain words first\n\033[31mERROR\033[0m after it\n\033[1;33mWARN\033[0m a limit is near\n\033[32mPASS\033[0m 12 tests\n\033[34mINFO\033[0m it listens\n\033[38;5;208morange\033[0m by a number\n\033[38;2;90;170;250msky\033[0m by its parts\nnear the end\n"
WINDOWS = {"colored": (f"await bash({f"printf '{OUT}'"!r})\nsay('It is over.')", colored)}
WINDOW_PLANTS = {"colored": ('if "\\x1b[" not in raw: return made', "return made")}
