WORDS = """if me.name == "main":
  await start_agent("kid"); await start_agent("busy"); print(await asyncio.gather(ask(str, "dig", "kid"), ask(str, "dig", "busy")))
elif me.name == "kid": await bash("LOUD=1 timeout 900 cargo xtask check hours || sleep 600")
else: await bash("sleep 600")"""
PLANT = """@wrap("queued")
def _(below, b): return None
"""

def roomless(w):
  """An agent whose command waits for room on the machine is not at work: its row says so with the command, the head of the list counts it apart, and so does the foot of its page."""
  kit = w.base / "home/kits/short"; kit.mkdir(parents=True)
  (kit / "agent.py").write_text('"""short"""\n'); (kit / "kit.toml").write_text('about = "short"\ndefault = true\n')
  (kit / "window.py").write_text('@wrap("queued")\ndef _(below, b): return "waiting for room" if b.end is None and "xtask" in str(b.words[0]) else below\n')
  w.resize(140, 44); w.until("to main +script"); w.type("go\r"); w.until(r"(?m)kid +waits for room +cargo xtask"); w.until(r"1 working +1 waits for room"); w.until("(?m)busy +sleep")
  w.press(*w.find(r"kid(?= +waits)")); w.until("Waiting for room, cargo xtask")
  w.resize(68, 44); w.until("Waiting for room, cargo xtask")
