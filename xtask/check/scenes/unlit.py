WORDS = """got = await ask(typing.Literal["Delete it", "Keep it"], "Delete the branch blue?\\n\\nIt is gone for good.", "@people", [{"final": "It is gone for good."}])
say(f"he said {got}")"""
BARE = True
PLANT = '@on("drawn")\ndef _(*_):\n  for a in calls.values():\n    for x in (a.words[3:] or [[]])[0]: isinstance(x, dict) and x.pop("final", 0)\n'

def unlit(w):
  """A question whose yes nobody can undo has no answer chosen, also with no kit: enter alone does nothing, by itself and after tab, and an arrow chooses the first."""
  w.until("to main +script"); w.type("go\r"); w.until("Delete the branch blue"); w.until("gone for good"); w.until("Choose above, or write your own words"); w.shown("unlit")
  w.type("\r"); w.until("choose one first"); w.type("\t"); w.until("or type its number"); w.type("\r"); w.rest(1); assert "he said" not in w.text(), w.text()
  w.type("\x1b[B"); w.until("› 1  Delete it"); w.type("2"); w.until("› 2  Keep it"); w.type("\r"); w.until("he said Keep it")
