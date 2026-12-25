WORDS = 'if me.name == "anton": await bash("sleep 90")\nelse:\n  name = await start_agent("anton")\n  say("Anton is here.")\n  await ask(str, "Count the rows", name)'
PLANT = '@widget("side")\ndef side(): return column(text("Agents"), w=30)\n'

def stills(w):
  """An agent that a person paused stands so in the list of agents, and who waits for it says so at the foot and at the line."""
  w.resize(140, 40); w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("(?m)^ +Anton is here")
  w.until("Waiting for anton")
  w.type("/pause anton\r"); w.until("anton +paused"); w.until("Waiting for paused anton"); w.shown("paused"); w.press(*w.find("Asking anton")); w.until("ask\\(str.* paused +\\d"); assert "failed" not in w.text(), w.text()
  w.type("/resume anton\r"); w.until("Waiting for anton")
