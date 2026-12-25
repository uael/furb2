"""What a name in a program holds goes to each window once that program is over, and no secret with it. In the real window a name leads to the line that bound it."""
import json
PROGRAMS = ["total = 6\nrows = await bash('one')"]
PLANTS = [
  ("a long word that can be a key stands in the log", '_LONG.sub("…", v[:400])', "v[:400]"),
  ("a name that says secret gives its value", "  if _SECRET.search(name): return kind\n", ""),
  ("what a class says of itself runs", "else kind.__name__", "else repr(v)"),
  ("a program that waits is told as over", "  if task := running.get(id): await asyncio.wait([task])\n", ""),
]


def told(texts, Walk):
  """What a program bound is told once, when it is over, and again for no later event. A key, a password and an object that has a __repr__ of its own give a type alone."""
  w, sent = Walk(texts, ["bindings"]), []
  step = w.kernel.step
  def heard(*x): got = step(*x); sent.extend(one for one in (got if isinstance(got, dict) else json.loads(got))["calls"] if one[0] == "bound"); return got
  w.kernel.step = heard
  w.step("kit", "bindings", texts["bindings"], {}); w.step("ask", "ask99", "int", "work", [])
  code = "class Own:\n  def __repr__(self): raise SystemError('it ran')\ntotal, own, many = 6, Own(), [Own(), 'a']\npassword = 'open'\nlong = 'x=' + 'a1' * 20\ndef f(): inner = 1\nrows = await bash('one')\n"
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  if sent: return f"a program that waits is told as over: {sent}"
  w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, "a\nb\n"]); w.step("tick"); w.step("done", "bash999", [0, ""], None)
  if len(sent) != 1: return f"a program that is over is told {len(sent)} times: {sent}"
  held = sent[0][-1]
  want = {"total": "int = 6", "own": "Own", "many": "list of 2 = [Own, 'a']", "password": "str", "long": "str = '…'", "rows": "Out = exit 0, 2 lines"}
  if held != want: return f"it holds {held}"
  if fault := next((t[1] for t in w.furb.history + w.furb.inbox if "Error" in t[1] and t[0][:5] != "reply"), ""): return fault


SCENES = {"what a program bound is told": told}


def leads(w):
  """The pointer on a name in a program tells its type, what it holds and the line that bound it, and of a def or a verb of furb how it is called and what it does. A press goes there, also into an older program that has scrolled away, and lights it. alt+left leads back."""
  w.resize(150, 40); w.until("to main +script")
  for words, came in (("one", "The first is over"), ("two", "Filler 59"), ("three", "The third is over")): w.type(words + "\r"); w.until(f"(?m)^ +{came}"); w.until("Done")
  w.press(*w.find("Ran echo tw")); w.until("rows.strip"); assert "Filler 2 " not in w.text() + " ", "the first program still shows, so a press proves nothing"
  w.point(*w.find("rows.strip")); w.until(r"rows: Out = exit 0, 2 lines +rows = await bash.* click to go to line 2 of \d\d:\d\d"); w.shown("leads_tip")
  w.press(*w.find("rows.strip")); w.until("(?m)^ *2  rows = await bash"); w.shown("leads")
  x, y = w.find("rows = await"); assert w.fills(y)[x - 1] != w.fills(y)[x + 20], "the name that was bound is not lit"
  w.type("\x1b[1;3D"); w.until("→ forward"); w.until("rows.strip"); w.point(*w.find(r"tells\(rows")); w.until(r"tells\(text, most=4\) +Tells a text twice\. +click to go to line 1(?! of)"); w.shown("leads_def"); assert "failed" not in w.text(), w.text()
  w.point(*w.find('bash."echo " . rows')); w.until(r"bash\(command, stdin='', timeout=600.* Run a shell command in me\.cwd"); w.shown("leads_verb")
  w.point(*w.find("got = await")); w.until("got: Out = exit 0, 1 line"); w.shown("leads_value")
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
