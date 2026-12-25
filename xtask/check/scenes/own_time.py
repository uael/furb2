import re
WORDS = """if me.name == "main" and "begun" not in globals():
  begun = True
  await start_agent("judge")
await bash("sleep 600")"""
PLANT = '@wrap("foot")\ndef _(below): return column(text("Working 2s"), below)'

def own_time(w):
  """The time of the work in the foot counts from the last words to this agent, and not from those to another one, which stand on its page too."""
  w.resize(130, 34); w.until("to main +script"); w.type("go\r"); w.until("judge +idle"); w.until("sleep 600 +[6-9]s"); w.rest(1)
  w.press(*w.find("judge +idle")); w.until("to judge +script"); w.type("Look at the door\r"); w.until("(?m)^.*Look at the door +\\d\\d:"); w.press(*w.find("main +sleep")); w.until("to main +script"); w.until("Look at the door"); w.point(9, 22); w.until("Working \\d+s"); w.rest(1.2)
  assert (told := re.findall(r"Working (\d+)s", w.text())) and all(int(one) > 6 for one in told), "the time began anew:\n" + w.text()
