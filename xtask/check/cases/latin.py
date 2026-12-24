import subprocess
from kills import FURB

def latin(s):
  """One agent.py that is no UTF-8, of a kit that was off, ended each session of its person at its start, and kept the others from any newer text."""
  kits, code = s.folder / "h/kits", lambda name: f'"""{name}: a kit."""\ndef {name}():\n  """Give its name."""\n  return "{name}"\n'
  breaks = lambda: (kits / "latin/agent.py").write_bytes(b'"""caf\xe9: a kit."""\n')
  s.rest(); s.end()
  for name in "latin", "inside", "whole": (kits / name).mkdir(parents=True); (kits / name / "kit.toml").write_text(f'about = "Of the person."\ndefault = {str(name == "whole").lower()}\n')
  breaks(); (kits / "inside/agent.py").mkdir(); (kits / "whole/agent.py").write_text(code("whole"))
  s.begin()
  have = lambda *names: s.answer(s.ask(f"has {time.monotonic()}", f"answer([name for name in {names} if name in globals()])"), most=60)
  s.until("the other kit, in a session that began beside code that cannot be read", 60, lambda: time.sleep(.5) or have("whole", "latin", "inside") == ["whole"])
  told = subprocess.run([FURB, "config"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60).stdout
  for name in "latin", "inside": law(sum(f"/kits/{name}/agent.py" in line and f"the kit {name} is left out until this file can be read" in line for line in told.splitlines()) == 1, "one line names it", name, told[-900:])
  (kits / "latin/agent.py").write_text(code("latin"))
  s.until("the end of its line", 60, lambda: "/kits/latin/agent.py" not in s.answer(s.ask(f"says {time.monotonic()}", "await asyncio.sleep(.5)\nanswer(await config())"), most=60))
  s.send({"key": "on", "to": "main", "command": "/config kits.latin.on yes"})
  s.until("the kit after its repair", 60, lambda: time.sleep(.5) or have("latin") == ["latin"])
  breaks(); (kits / "whole/agent.py").write_text(code("whole") + code("newer"))
  s.until("a newer text beside one that broke meanwhile", 60, lambda: time.sleep(.5) or have("newer", "latin") == ["newer"])
