WORDS = """
if [*asks][1:]:
  answer(True, [*asks][-1])
  print("next")
elif not globals().get("steps"):
  steps = 1
  await write("a.txt", "one\\n")
  print("next")
elif steps == 1:
  steps = 2
  await bash("echo so")
  print("next")
elif steps == 2:
  steps = 3
  await bash("echo much")
  await bash("echo more")
  print("next")
else:
  say("All of it " + "is done.")
"""
PLANT = '@click("gather")\ndef _(key): pass\n'

def gathers(w):
  """What an agent did between two messages is one row, what a kit asked it too, and a press shows each step and folds them again."""
  kit = w.base / "home/kits/books"; kit.mkdir(parents=True); (kit / "kit.toml").write_text('about = "books"\ndefault = true\n')
  (kit / "agent.py").write_text('"""books"""\n@on("message")\ndef _(*_): ask(bool, "Is the harbor open?")\n')
  w.resize(100, 45); w.until("to main +script"); w.type("go\r"); w.until("All of it is done"); w.until("Done"); w.rest(0.5)
  one = r"▸ Changed .*a\.txt.*, ran 3 commands, internal question"
  w.until(one); w.shown("folded"); assert "Ran echo so" not in w.text(), "a step stands beside the row of all:\n" + w.text()
  w.press(*w.find(one)); w.until("Ran echo so"); w.until("Internal question +Is the harbor"); w.until("Ran echo +2 times"); w.shown("open")
  w.press(*w.find(r"Changed .*a\.txt.*, ran 3 commands")); w.until(one); w.rest(0.3); assert "Ran echo so" not in w.text(), "it did not fold again:\n" + w.text()
