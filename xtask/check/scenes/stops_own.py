WORDS = """said = [t for w, t in history if w[0] == "@"]
if said and "make" in said[-1]:
  await talk("ann", begin={"model": me.model, "given": {"by": me.name}, "source": "", "row": 0})
  say("She is here")
elif said and "one" in said[-1]: await asyncio.gather(bash("sleep 71"))
else: await asyncio.gather(bash("sleep 72"), bash("sleep 73"), bash("sleep 74"))"""
PLANT = '@wrap("notices")\ndef _(below): return None\n'

def stops_own(w):
  """esc twice ends the work of the agent that he looks at, and the foot names it before. Another agent goes on. One quiet row says how much ended, a press on it shows what, and the next stop takes its place."""
  w.resize(140, 44); w.until("to main +script"); w.type("make\r"); w.until("(?m)^ +She is here"); w.rest(0.5)
  w.type("@ann one\r"); w.until("Agents.* 1 working"); w.until("ann +sleep 71"); w.type("work\r"); w.until("Agents.* 2 working"); w.until("sleep 74"); w.until("esc esc stop"); w.rest(1.2)
  w.type("/stop everything\r"); w.until("Stop 2 agents, with 4 commands"); w.type("Let\r"); w.until("esc esc stop"); w.rest(0.5)
  w.type("\x1b"); w.until("Press esc again to stop main"); w.type("\x1b")
  w.until("Stopped 3 commands of main +/resume goes on with them"); w.until("Agents.* 1 working"); w.rest(1); assert "sleep 72 " not in w.text().split("Stopped 3")[1], w.text()
  w.press(*w.find("Stopped 3 commands")); w.until("(?s)Stopped 3 commands.*sleep 72.*sleep 73.*sleep 74"); w.press(*w.find("Stopped 3 commands"))
  w.type("\x1b"); w.rest(0.3); w.type("\x1b"); w.rest(1); w.until("Agents.* 1 working")
  w.type("/stop everything\r"); w.type("/stop agent=ann\r"); w.until("Stopped sleep 71 after"); assert "Stopped 3 commands" not in w.text(), w.text()
