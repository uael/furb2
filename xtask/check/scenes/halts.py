WORDS = 'say("It saws.")\nawait asyncio.gather(bash("sleep 71"), bash("sleep 72"))'
PLANT = '@on("line")\ndef _(*_): state("stops")[me.first] = [a.name for a in calls.values()]\n'

def halts(w):
  """A second esc stops only when no other key came between, and what begins after a stop does not stand there as if it were stopped too."""
  w.resize(130, 34); w.until("to main +script"); w.type("go\r"); w.until("Working \\d"); w.until("Running 2 commands"); w.until("esc esc stop"); w.rest(0.7)
  x, y = w.find("Running 2 commands"); w.point(x + 2, y); w.until(r"(?s)\A(?!.*esc esc stop)", 5); w.shown("tip")  # a tip stands in the foot, and the words of the first esc come before it
  w.type("\x1b"); w.until("Press esc again to stop main"); w.point(1, 1); w.type("\x02"); w.until(r"(?s)\A(?!.*Press esc again)", 2)
  w.type("\x1b"); w.until("Press esc again to stop main"); w.rest(0.5); assert "Stopped" not in w.text(), w.text()
  w.type("\x1b"); w.until("Stopped 2 commands of main"); w.rest(0.5)
  w.type("on\r"); w.until("Working \\d"); w.rest(1.5); assert "Stopping" not in w.text(), w.text()
