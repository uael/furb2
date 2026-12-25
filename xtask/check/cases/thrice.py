def thrice(s):
  """Three messages, one after another while a program runs: each is answered, in their order, and none waits for the end of that program."""
  import sys
  (s.folder / "h/kits/scripted/script.py").write_text(f"#!{sys.executable}\n" + """import json, pathlib, time
past = json.loads(pathlib.Path("ask.json").read_text())["history"]
since = max([n for n, (who, _) in enumerate(past) if who.startswith("reply")], default=-1)
words = [text for who, text in past[since + 1:] if who[:1] == "@"]
if "stop('reply" in past[-1][1]: words = words[1:]  # the first of them has a reply that goes on
if words == ["work"]: text = "await bash('touch up; while ! test -f go; do sleep 0.01; done')\\nsay('worked')\\n"
else: time.sleep(1.5); text = "".join(f"say('heard {word}')\\n" for word in words)
print(json.dumps({"text": text}), flush=True); print(json.dumps({"done": {}}))
""")
  heard = lambda: [said[-1] for said in s.said("say")]
  s.send({"key": "w", "to": "main", "say": "work"})
  s.until("the program runs", 20, (s.work / "up").exists)
  for word in "one", "two", "three": s.send({"key": word, "to": "main", "say": word}); time.sleep(0.4)
  s.until("three answers", 20, lambda: len(heard()) >= 3)
  law(heard() == ["heard one", "heard two", "heard three"], "he reads", heard())
  (s.work / "go").touch(); s.until("the end of the program", 20, lambda: "worked" in heard()); s.rest()
  law(heard() == ["heard one", "heard two", "heard three", "worked"], "after the program he reads", heard())
