def unbuilt(s):
  """The folder of the build went away under a session for two minutes, and each kit was turned off: every agent lost its verbs, and no model answered."""
  import shutil
  root, away = s.folder / "root", s.folder / "away"
  s.end(); (root / "furb").touch(); shutil.move(s.folder / "h/kits/scripted", root / "kits/scripted"); s.begin()  # so the program that asks the model goes too
  words = root / "kits/scripted/words"; words.write_text("answer(7)")
  model = lambda key: "ask" + str(s.send({"key": key, "to": "main", "ask": key, "answer_type": "int"})[0]["row"])
  law(s.answer(model("before")) == 7, "no model answers, so this proves nothing"); s.rest()
  off = lambda: [said for said, in s.rows("select said from entry where kind = 'kit'") if json.loads(said)[2] is None]
  root.rename(away)
  said = lambda: "no kit in it can be found, so those of before stay" in s.gives("/config")
  s.until("look at the build that is gone", 60, lambda: said() or off())
  law(not off() and said(), "while the build was gone these kits went off", [json.loads(one)[1] for one in off()])
  held = s.ask("held", "answer(['agents' in kits, 'memory' in kits])")
  law(s.answer(held) == [True, True], "an agent has these of two kits", s.said("answer"))
  away.rename(root)
  s.until("the end of that word", 60, lambda: not said())
  law(s.answer(model("after")) == 7, "once the build was back the model gave", s.said("answer"))
  law(not off(), "once the build was back these kits went off", [json.loads(one)[1] for one in off()])
