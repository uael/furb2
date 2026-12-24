def offtwin(s):
  """Two providers that are on answer for one model. The one that was turned off in the middle of its reply wrote on, since the other one still had the model."""
  import shutil, sys
  kits = s.folder / "h/kits"
  shutil.copytree(kits / "scripted", kits / "twin")
  for name in "scripted", "twin":
    program = f"await write('receipt-{name}', 'ran'); answer('{name}')"
    (kits / name / "script.py").write_text(f"""#!{sys.executable}
import json, pathlib, time
work = pathlib.Path({str(s.work)!r})
(work / "began-{name}").touch()
while not (work / "go").exists(): time.sleep(.02)
print(json.dumps({{"text": {program!r}}}), flush=True)
print(json.dumps({{"done": {{"used": 1000}}}}), flush=True)
""")
  s.again()
  s.gives("/config kits.twin.on true")
  one = s.ask("one", answer_type="str")
  first = s.until("a provider that was asked", 40, lambda: next((name for name in ("scripted", "twin") if (s.work / f"began-{name}").exists()), None))
  other = {"scripted": "twin", "twin": "scripted"}[first]
  law(not (s.work / f"began-{other}").exists(), "both were asked at once, so this proves nothing")
  s.gives(f"/config kits.{first}.on false")
  (s.work / "go").touch()
  law((got := s.answer(one)) == other, f"{first} was turned off while it answered, and the answer is that of", got)
  law(not (s.work / f"receipt-{first}").exists() and (s.work / f"receipt-{other}").exists(), f"{first} was turned off and wrote its file all the same")
