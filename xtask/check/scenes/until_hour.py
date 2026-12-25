WORDS = 'say("I look again" + " in an hour.")\nawait asyncio.sleep(3600)'
PLANT = '@wrap("top")\ndef _(below): waits.clear(); return below\n'

def until_hour(w):
  """An agent slept for an hour after its words, and the foot said Done. It waits, and says until when."""
  w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +I look again in an hour")
  w.until(r"Waiting for a timer until (\w+ )?\d\d:\d\d")
