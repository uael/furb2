FITS = 'v = "' + "it fits ".ljust(41, ".") + 'whole!"'  # as wide as a line can be at 66 columns
WORDS = """x = await read("a.txt")
FITS
u = "OVER"
y = "a brief that is written in one long string, so its end stands far behind the edge of a window that is as narrow as a phone"
z = await bash("echo one; echo begin $(seq 100 130); until [ -e go ]; do sleep 0.2; done")
both = await asyncio.gather(*[bash(f"echo first{n}; echo {n} $(seq 200 230); until [ -e go2 ]; do sleep 0.2; done") for n in ("left", "right")])
say("It is done")""".replace("FITS", FITS).replace("OVER", "one over ".ljust(44, ".") + "cut!")
PLANT = '@wrap("program")\ndef _(below, i): return text("a program")\n'

def heads(w):
  """The head of a program that runs says first what goes on now. A line that made no call offers a press only when some of it is hidden, and a press at what a command writes opens the whole of it."""
  (w.room / "a.txt").write_text("one\n"); w.resize(66, 45); w.until("Describe a task, or ask anything"); w.type("go\r")
  w.until(r"(?m)^ +Running 1 command, read a\.txt"); w.until("begin 100"); w.rest(0.5)
  assert 'whole!"' in w.text() and "cut!" not in w.text(), w.text()
  w.point(*w.find("it fits")); w.rest(1); assert "click to show" not in w.text() and "called nothing" not in w.text(), w.text()
  w.point(*w.find("a brief that")); w.until("click to show all of the line"); assert "failed" not in w.text(), w.text()
  w.press(*w.find("one over")); w.until("cut!")
  w.press(*w.find("begin 100")); w.until(r"\b12[5-9]\b")
  (w.room / "go").write_text(""); w.until("firstright"); w.rest(0.5)
  w.press(*w.find("firstright")); w.until(r"(?m)firstright *$")  # one of several calls of a line opens by its own row
  (w.room / "go2").write_text(""); w.until("(?m)^ +It is done")
