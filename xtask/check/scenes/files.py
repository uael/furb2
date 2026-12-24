WORDS = '''await asyncio.gather(*[start_agent(f"kid{n}") for n in range(5)])
await write("src/a-very-long-folder-name/with-another-one-inside/of-it/log.py", "a = 1\\n")
say("They are here.")'''
PLANT = """@complete("@")
def _(so): return [[f"kid{n}", "an agent"] for n in range(9)]
"""

def files(w):
  """`@` alone shows files at once, also beside many agents, a file by the end of its path, and enter puts it into the message."""
  w.resize(66, 40)
  w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("They are here")
  w.type("@"); w.until(r"≡ …\S*/log\.py"); assert "◇ kid0" in w.text(), w.text()
  w.type("\r"); w.until("inside/of-it/log.py")
