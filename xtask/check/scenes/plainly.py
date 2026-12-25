WORDS = 'say("# Big " + "one\\n\\n## Mid" + "dle one\\n\\n### Sma" + "ll one\\n\\nIt is **so**.")\nawait bash("sleep 66")'
PLANT = '@wrap("top")\ndef other(below): me.who = "nobody"; return below\n'

def plainly(w):
  """Three levels of headings are told apart, his message says for good that he stopped its work, and each effort says what it does and which one is current."""
  w.resize(140, 40); w.until("to main +script"); w.type("go\r"); w.until("Big one ─{40}"); w.until("It is so"); w.until("sleep 66")
  middle, small = ((lambda x, y: w.inks(y)[x - 1])(*w.find(words)) for words in ("Middle one", "Small one"))
  assert middle != small, f"the second and the third level have one ink, {middle}"
  assert "Middle one ─" not in w.text(), w.text()
  w.type("/stop\r"); w.until(r"go +stopped +\d\d:\d\d")
  w.type("/effort "); w.until("low +Thinks little"); w.until("high +Thinks hard"); w.until("default +Chosen by script +current")
