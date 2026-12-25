"""What nobody reads in a file of settings becomes a comment, and all else of the file stays as it is."""
FILE = "~/.config/furb/furb.toml"
TOML = """model = "sonnet"  # mine
[kits.skins]
on = true
rows = [
  "a # [b",
  "c",
]

[kits.team]
on = true
"skins" = "kits.skins"
[project."~/src/a.b".kits.skins]
on = false
[limits]
in = { x = 1 }
"""
PROGRAMS = [f"await mend_setting('kits.skins', {FILE!r})"]
WORDS = {("mend_setting", "key"): ("kits.skins", "kits.skins"), ("mend_setting", "file"): (FILE, FILE)}
COMMANDS = [f"/mend_setting key=kits.skins {FILE}"]
LINES = {f"/mend_setting key=kits.skins {FILE}": {"key": "kits.skins", "file": FILE}}
PLANTS = [
  ("only the first line of a long value goes", "yield [*table, *_path(name[0] + \" 0\")], n, last", "yield [*table, *_path(name[0] + \" 0\")], n, n"),
  ("the part of a folder keeps what is gone", 'path[2:] if path[:1] == ["project"] else path', "path"),
  ("another setting goes along", "_without(tomllib.loads(new), []) != _without(was, want)", "False"),
  ("a file that nobody can read is written", "raise Refused(f\"{file} cannot be read at all: {no}. Mend that line first\") from None", "was, those = {}, [(0, 0)]"),
  ("it stands in the file and is read no more until a new start", "  await reload()\n", ""),
]

def files(walk): return {FILE: TOML}

def _asked(texts, Walk, text, key="kits.skins"):
  """The one write of the verb, as (what it wrote or None, all that its agent reads)."""
  w = Walk(texts, ["doctor"]); w.say(""); of = lambda kind: [name for name, call in w.open.items() if call[0] == kind]
  w.give(of("reply")[0], [f"await mend_setting({key!r}, {FILE!r})", 100]); w.give(of("read")[0], text)
  wrote = w.open[of("write")[0]][2][1] if of("write") else None
  if wrote is not None: w.give(of("write")[0], True)
  if wrote is not None and not of("reload"): return None, "the settings are not read again"
  if wrote is not None: w.give(of("reload")[0], True)
  return wrote, str(w.furb.history + w.furb.inbox)

def commented(texts, Walk):
  """A kit that is gone takes its table, its long values and the part of one folder along. A word of the same name elsewhere stays."""
  want = TOML
  for part in '[kits.skins]\non = true\nrows = [\n  "a # [b",\n  "c",\n]', '[project."~/src/a.b".kits.skins]\non = false': want = want.replace(part, "\n".join("# " + row for row in part.split("\n")))
  got, reads = _asked(texts, Walk, TOML)
  if got != want: return f"it wrote {got}, and its agent reads {reads}"
  if (got := _asked(texts, Walk, TOML, "limits.in")[0]) != TOML.replace("in = {", "# in = {"): return f"one value: {got}"

def refused(texts, Walk):
  for text, key, why in (("a = [", "a", "cannot be read at all"), (TOML, "kits.gone", "stands nowhere"), ('kits = { skins = { on = true }, team = { on = true } }\n', "kits.skins", "stands nowhere"), (TOML, "limits.in.x", "stands nowhere"), ("[[a.b]]\nx = 1\n[[a.b]]\nx = 2\n", "a.b.x", "together with other")):
    got, reads = _asked(texts, Walk, text, key)
    if got is not None or why not in reads or "Refused" not in reads: return f"{key} in {text!r}: it wrote {got}, and its agent reads {reads}"

SCENES = {"a kit that is gone": commented, "what cannot be taken out alone": refused}

def repairs(w):
  """What does not work stands in /doctor with why. One press repairs each, the list stays, and at the end one row says that all works."""
  file = w.base / "home/furb.toml"; had = file.read_text(); w.kill()
  for name, text in ("dead", "raise ValueError('no such thing')"), ("gauges", "@wrap('checks')\ndef _(below): return [*(below or []), {'name': 'the pump', 'why': own.no, 'says': 'start it', 'does': lambda: setattr(own, 'no', '')}]\nown = state('gauges', no='it stands')"):
    (kit := w.base / "home/kits" / name).mkdir(parents=True); (kit / "kit.toml").write_text('about = "one more"\ndefault = true\n'); (kit / "window.py").write_text(text)
  file.write_text(had + 'kits.agents.long_wait = "many"\n[kits.skins]\nlook = "red"\n[limits]\nx = 1\n'); w.open()
  w.until("to main +script"); w.type("/doctor\r")
  w.until(r"(?s)To repair.*kits\.dead.*no such thing.*kits\.agents\.long_wait.*kits\.skins.*limits.*the pump.*It stands"); w.shown("doctor")
  w.type("\r"); w.until(r"(?s)^(?!.*kits\.dead  )"); assert "kits.dead.on = false" in file.read_text() or "dead" in file.read_text()
  w.type("\r"); w.until(r"(?s)^(?!.*kits\.agents\.long_wait  )"); assert "many" not in file.read_text(), file.read_text()
  w.type("skins\r"); w.until(r"(?s)^(?!.*kits\.skins  )")
  assert '# [kits.skins]\n# look = "red"\n' in file.read_text() and "\n[limits]\nx = 1" in file.read_text(), file.read_text()
  w.type("\x15"); w.until("the pump"); w.type("\r"); w.until(r"(?s)^(?!.* limits  )"); w.type("\r"); w.until("All works"); w.type("\x1b"); w.until("(?s)^(?!.*All works)")

WINDOWS = {"doctor_repairs": ('say("heard")', repairs)}
WINDOW_PLANTS = {"doctor_repairs": ("stays=not one", "stays=one")}
