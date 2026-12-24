import shutil, subprocess
from kills import FURB

def broken(s):
  """A project with a kit that lacked its code, or another kit that it needs, opened with no word of it: the kit was on, or off, and did nothing."""
  kits, code = s.work / ".furb/kits", lambda name: f'"""{name}: a kit."""\ndef {name}():\n  """Give its name."""\n  return "{name}"\n'
  about = 'about = "Of the project."\ndefault = true\n'
  s.rest(); s.end(); shutil.rmtree(s.place)  # he opens furb there for the first time
  def put(name, toml, text):
    (kits / name).mkdir(parents=True, exist_ok=True)
    for file, said in ("agent.py", text), ("kit.toml", toml):
      if said: (kits / name / file).write_text(said)
  put("whole", about, code("whole")); put("torn", "about = = 1\n", code("torn")); put("raises", about, "1/0\n")
  put("bare", about, ""); put("needy", about + 'needs = ["nowhere"]\n', code("needy")); put("headless", "", code("headless"))
  s.begin(); s.send({"key": "yes", "to": "main", "command": "/config trust all"})
  asked = lambda key, code: s.answer(s.ask(key, code), most=60)
  have = lambda key: asked(key, f"answer([name for name in {names} if name in globals()])")
  names = ["whole", "torn", "raises", "bare", "needy", "headless"]
  s.until("the whole kit", 60, lambda: have(f"has {time.monotonic()}") == ["whole"])
  listed = lambda: subprocess.run([FURB, "config"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60).stdout
  wrong = lambda: [line for line in listed().splitlines() if "/kits/" in line and line.startswith(("/", "~"))]
  told = wrong()
  for name, why in ("torn", "The kit torn is left out until then"), ("bare", "the kit bare does nothing"), ("needy", "since it needs nowhere, which is not there"), ("headless", "headless is no kit yet"):
    law(sum(f"/kits/{name}/" in line and why in line for line in told) == 1, "one line names the kit", name, "and how it comes back:", told)
  law(len(told) == 4, "and no other line", told)
  s.until("a word on the kit that raises", 60, lambda: any("/kits/raises/agent.py has a fault" in str(said) for said in s.said("say") + s.said("say", calls=False)))
  put("torn", about, ""); put("raises", "", code("raises")); put("bare", "", code("bare")); put("nowhere", about, code("nowhere")); put("headless", about, "")
  s.until("each kit after its repair", 60, lambda: sorted(have(f"back {time.monotonic()}")) == sorted(names))
  law(not wrong(), "a line stays after the repair", wrong())
