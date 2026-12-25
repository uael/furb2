WORDS = """await start_agent("kid"); say("Hello " + "there")
---
left = asyncio.create_task(asyncio.wait_for(bash("sleep 7" + "77"), 900)); await asyncio.sleep(1); answer("kept")
---
say("Heard " + "you")"""
PLANT = """@wrap("program")
def _(below, i): return below if not i.call.by else None
"""

def outlasts(w):
  """A command that a question of a kit left running stands as the last row of the page once that question ended, so the page, the list and the foot tell of one thing and he can stop it."""
  kit = w.base / "home/kits/short"; kit.mkdir(parents=True)
  (kit / "agent.py").write_text('"""short"""\n@on("message")\ndef _(who, to, about, text):\n  if text == "go": ask(str, "Look back at it.")\n'); (kit / "kit.toml").write_text('about = "short"\ndefault = true\n')
  w.resize(140, 44); w.until("to main +script"); w.type("go\r"); w.until("Hello there"); w.until(r"(?m)main +sleep")
  w.until(r"(?s)Look back at it.*Running 1 command.*sleep 7.*\n[^\n]*Message main"); w.until(r"Working \d+s"); w.press(*w.find("■ stop")); w.until("(?m)main +idle")
