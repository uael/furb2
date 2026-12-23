def thinks(s):
  """A person asked while the model thought about other work, and read the answer only after that thought had ended."""
  import sys
  (s.folder / "h/kits/scripted/script.py").write_text(f"#!{sys.executable}\n" + """import json, pathlib, time
if "how far" not in str(json.loads(pathlib.Path("ask.json").read_text())["history"]): time.sleep(3600)
print(json.dumps({"text": "say('half way') if asking.get().id == 'room' else answer(1)"}), flush=True)
print(json.dumps({"done": {}}))
""")
  [asked] = s.send({"key": "a", "to": "main", "ask": "work", "answer_type": "int"})
  s.until("a thought", 20, lambda: s.said("reply"))
  s.send({"key": "b", "to": "main", "say": "how far are you?"})
  s.until("the answer to the person", 20, lambda: [said for said in s.said("say") if said[-1] == "half way"])
  law(s.answer(f"ask{asked['row']}") == 1, "the work goes on")
  law([said[1] for said in s.said("reply")] == [f"ask{asked['row']}", "room", f"ask{asked['row']}"], "the model is asked for", [said[1] for said in s.said("reply")])
