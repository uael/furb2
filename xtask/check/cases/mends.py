def mends(s):
  """A text that furb refused woke nobody who could repair it: a person read its traceback, and the feature that he waited for stood still. The expert of its path is woken with the whole fault, and nobody else, and a person reads one line that names him."""
  kit, sets = s.folder / "h/kits/tells", s.folder / "h/furb.toml"
  kit.mkdir(); (kit / "kit.toml").write_text('about = "It tells."\ndefault = true\n'); (kit / "agent.py").write_text("N = 1\n")
  sets.write_text(sets.read_text() + '[kits.team]\non = true\n[[kits.team.experts]]\nname = "other"\nowns = ["src"]\n[[kits.team.experts]]\nname = "mender"\nowns = ["' + str(kit) + '"]\n')
  (s.folder / "h/kits/scripted/words").write_text("pass"); s.again()
  s.answer(s.ask("a", "answer(1)")); s.rest()
  (kit / "agent.py").write_text("N = \n")
  def look(): s.send({"key": f"look {time.time()}", "to": "main", "stop": "none"}); return s.said("untaken", calls=False)
  s.until("the refused text", 60, look)
  words = lambda name: [json.loads(said) for said, in s.rows("select said from entry where kind = 'message' order by row", name)] if (s.place / name).exists() else []
  s.until("the fault at its expert", 60, lambda: "SyntaxError" in str(words("mender")))
  law(str(words("mender")).count("is not taken") == 1, "the expert reads", words("mender"))
  s.until("his reply", 60, lambda: s.rows("select row from entry where kind = 'reply'", "mender"))
  s.rest()
  law(not (s.place / "other").exists(), "somebody else was begun")
  told = [said for said in s.said("say") if "has a fault" in str(said)]
  law(len(told) == 1 and "mender repairs it" in str(told) and "SyntaxError" not in str(told), "people read", told)
