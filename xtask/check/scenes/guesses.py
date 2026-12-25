WORDS = 'say("It is done.")'
PLANT = """@complete("/")
def _(so): return [["changes", "Review and comment on the changes", "git"]]
"""

def guesses(w):
  """Behind a slash each command tells its key. Letters that lie apart in a name find it as a guess, which the first enter only puts in: it runs nothing that he did not name."""
  w.until("to main +script"); w.type("go\r"); w.until("It is done"); w.until("Done")
  w.type("/"); w.until(r"(?m)^ +/model +.*\bf2$")
  w.type("chng"); w.until(r"(?m)^ +/changes +.*\bsimilar$"); w.until("enter select")
  w.type("\r"); w.until(r"(?m)┃ /changes$"); w.until("enter run|enter send"); w.type("\r"); w.until("esc close|Nothing changed|no repository")
