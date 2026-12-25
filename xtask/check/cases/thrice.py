def thrice(s):
  """Three messages, one after another while a program runs: each is answered, in their order, and none waits for the end of that program."""
  import sys
  (s.folder / "h/kits/scripted/script.py").write_text(f"#!{sys.executable}\n" + """import json, pathlib, re, time
past = json.loads(pathlib.Path("ask.json").read_text())["history"]
words = re.findall(r"'(\\w+)'", re.sub(r"(?s).*say\\(\\) answers |\\. .*", "", past[-1][1] + ". ")) if "say() answers" in past[-1][1] else []
if len(words) > 1: words = [word for word in words if word != "work"]  # its program runs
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
