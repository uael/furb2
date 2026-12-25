WORDS = """if me.name == "main":
  await start_agent("kid"); print(await ask(str, "dig", "kid"))
else:
  await bash("until test -e go; do sleep 0.1; done"); await write("hole.txt", "deep"); await bash("sleep 600")"""
PLANT = "no_result.after = 1e9\n"

def dries(w):
  """The row of an agent that works for long with no change and no answer says so with the time, and it goes once a change came."""
  kit = w.base / "home/kits/short"; kit.mkdir(parents=True)
  (kit / "agent.py").write_text('"""short"""\n'); (kit / "kit.toml").write_text('about = "short"\ndefault = true\n')
  (kit / "window.py").write_text("if no_result.after == 1200: no_result.after, no_result.every = 15, 10\n")
  w.resize(140, 44); w.until("to main +script"); w.type("go\r"); w.until("(?m)kid .*no news")
  w.point(*w.find("kid(?= .*no news)")); w.until("it works, with no change, answer or landing since"); w.point(9, 9)
  (w.room / "go").write_text(""); w.until(r"(?s)\A(?!.*no news)"); w.until("(?m)kid .*no news")
