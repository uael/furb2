"""What the kit names shows in the real window: a name in a program leads to the line that bound it."""


def leads(w):
  """The pointer on a name in a program tells the line that bound it, and of a def or a verb of furb how it is called and what it does. A press goes there, also into an older program that has scrolled away, and lights it. alt+left leads back."""
  w.resize(150, 40); w.until("to main +script")
  for words, came in (("one", "The first is over"), ("two", "Filler 59"), ("three", "The third is over")): w.type(words + "\r"); w.until(f"(?m)^ +{came}"); w.until("Done")
  w.press(*w.find("Ran echo tw")); w.until("rows.strip"); assert "Filler 2 " not in w.text() + " ", "the first program still shows, so a press proves nothing"
  w.point(*w.find("rows.strip")); w.until(r"rows = await bash.* click to go to line 2 of \d\d:\d\d"); w.shown("leads_tip")
  w.press(*w.find("rows.strip")); w.until("(?m)^ *2  rows = await bash"); w.shown("leads")
  x, y = w.find("rows = await"); assert w.fills(y)[x - 1] != w.fills(y)[x + 20], "the name that was bound is not lit"
  w.type("\x1b[1;3D"); w.until("→ forward"); w.until("rows.strip"); w.point(*w.find(r"tells\(rows")); w.until(r"tells\(text, most=4\) +Tells a text twice\. +click to go to line 1(?! of)"); w.shown("leads_def"); assert "failed" not in w.text(), w.text()
  w.point(*w.find('bash."echo " . rows')); w.until(r"bash\(command, stdin='', timeout=600.* Run a shell command in me\.cwd"); w.shown("leads_verb")
  w.press(*w.find(r"tells\(rows")); w.rest(1); x, y = w.find("tells.text"); assert w.fills(y)[x - 1] != w.fills(y)[x + 20], "the def is not lit"


WINDOWS = {"leads": ("""total = 6
rows = await bash("echo one; echo two")
say("The first is over.")
---
say("\\n\\n".join(f"Filler {n}" for n in range(60)))
---
async def tells(text, most=4):
  "Tells a text twice. Nothing more."
  return text
got = await bash("echo " + rows.strip()[-3:])
made = await tells(rows)
say("The third is over.")""", leads)}
WINDOW_PLANTS = {"leads": ("if not (found := bound(which)): return pressed(", "if not (found := None): return pressed(")}
