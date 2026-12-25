WORDS = 'await bash("ls /tmp/tmpq1w2/seen.txt; echo two; echo lines", ok=None)\nsay("Its call was `ba" + "sh12`.")\nawait bash("sleep 66")\n' + "\n".join(f"step{n} = {n}" for n in range(1, 13))
PLANT = '@wrap("room")\ndef other(below): now.marked = ""; return below\n'

def handled(w):
  """What stands on the page can be used: the spinner opens all steps and the row below says the next one, a name that opens nothing is copied, a long notice folds, and what was copied last is copied again."""
  w.resize(140, 40); w.until("to main +script"); w.type("go\r"); w.until("Its call was bash12"); w.until(r"… \d+ lines +then +step\d = "); assert "step12" not in w.text(), w.text()
  w.press(*w.find("bash12\\.")); w.until("copied 6 characters")
  w.press(*w.find(r"\S +await bash\(.sleep 66")); w.until("step12 = 12")
  w.type("/resume " + "long " * 40 + "end\r"); w.until("no agent is named"); w.until("(?m)^.*long end"); w.press(*w.find("no agent is named")); w.until(r"(?s)\A(?!.*long end)"); w.press(*w.find("no agent is named")); w.until("long end")
  w.until(r"(?s)\A(?!.*copied)"); w.type("/copy again\r"); w.until("copied [1-9]")
