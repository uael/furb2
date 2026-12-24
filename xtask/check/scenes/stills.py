WORDS = 'await start_agent("anton")\nsay("Anton is here.")'
PLANT = '@widget("side")\ndef side(): return column(text("Agents"), w=30)\n'

def stills(w):
  """An agent that a person paused stands so in the list of agents, with the press that lets it go on, and nothing of the list fails."""
  w.resize(140, 40); w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("(?m)^ +Anton is here")
  w.type("/pause anton\r"); w.until("anton +paused"); assert "failed" not in w.text(), w.text()
  w.press(*w.find("go on")); w.until("(?s)^(?!.*paused)"); w.rest(0.3); assert "paused" not in w.text(), w.text()
