WORDS = 'await bash("printf \'load 10\\\\rload 60\\\\rload 100\'; until test -e go; do sleep 0.1; done; printf \'\\\\nall in\\\\n\'")\nsay("It is " + "done.")'
PLANT = '@wrap("top")\ndef raw(below): return column(below, text("load 60load 100"))\n'

def rewrites(w):
  """Of a line that a command wrote over and over, as a progress bar, only its newest state stands there, while it runs and after its end."""
  w.resize(100, 40); w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +(└ )?load 100")
  assert "0load" not in w.text(), w.text()
  (w.room / "go").write_text(""); w.until("(?m)^ +It is done"); w.until("Done")
  assert "0load" not in w.text(), w.text()
