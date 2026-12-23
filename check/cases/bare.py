def bare(s):
  """An agent that was asked to judge one text read first what only one who works in the folder needs: its rules, the list of skills and what each kit tells at a start."""
  (s.folder / "h/kits/scripted/words").write_text("It is right.")
  (s.work / "AGENTS.md").write_text("Rule one of this folder.\n"); (s.work / "a.txt").write_text("a\n")
  at = s.work / ".agents/skills/ironing/SKILL.md"; at.parent.mkdir(parents=True); at.write_text("---\nname: ironing\ndescription: Use before you iron a shirt.\n---\n")
  s.again()
  reads = lambda who, n: json.dumps(s.said("reply", who)[n][-1])
  def lacks(who): return [word for word in ("Rule one", "iron a shirt") if word not in reads(who, 0)]
  s.answer(s.ask("a", "answer(await ask(str, 'Is it right?', await start_agent('works')))"))
  law(not lacks("works"), "one who works here begins without", lacks("works"))
  s.answer(s.ask("b", "answer(await ask(str, 'Is it right?', await start_agent('judges', bare=True)))"))
  was = s.agents()
  s.answer(s.ask("c", "answer(await consult(str, 'Is it right?'))"))
  [once] = {*s.agents()} - {*was}
  for who in "judges", once: law(len(lacks(who)) == 2 and len(reads(who, 0)) < 600, who, "is asked one question and reads", len(reads(who, 0)), "signs:", reads(who, 0)[:600])
  (s.folder / "h/kits/scripted/words").write_text("answer('It is right.')")  # words alone answer no ask for which a program ran
  s.answer(s.ask("d", "await read('a.txt')", to="judges", answer_type="str"), "judges")
  law("Rule one" in reads("judges", -1), "after its first step in the folder it reads", reads("judges", -1)[-600:])
