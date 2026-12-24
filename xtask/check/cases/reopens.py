def reopens(s):
  """An agent that was put away was lost to a person: a word to it was refused, and what it knew could only be read."""
  end = lambda key, how="keep": s.send({"key": key, "to": "kid", "end": how})[0]
  word = lambda key, say="are you there": s.send({"key": key, "to": "kid", "say": say})[0]
  heard = lambda: [said[4] for said in s.said("message", "kid", calls=False) if said[1] != "@furb"]
  s.answer(s.ask("a", "answer(await start_agent('kid'))"), most=40)
  s.ask("work", "animal = 'walrus'\nbash('echo $$ > begun; sleep 600')\nasyncio.get_running_loop().create_task(ask(str, 'Q', '@people'))\nawait asyncio.Event().wait()", to="kid")
  s.until("work of kid", 40, lambda: (s.work / "begun").exists() and s.file("begun"))
  law("kept" in end("end 1"), "kid did not end")
  s.dies("begun")
  # A word of an agent opens nothing, and that of a person does, with what it knew and nothing of what ran.
  s.answer(s.ask("b", "say('hello', 'kid'); answer(1)")); s.rest()
  law("kid" not in s.answer(s.ask("list", "answer([m['name'] for m in await agents()])")), "an agent opened it")
  law("kept" in (got := word("one")), "a word of a person to an agent that ended gives", got)
  state = "answer([animal, me.name, sorted(name for name in asks if not name.startswith('ask')), [t for t in running if t != program.get()], len(asks)])"
  law((got := s.answer(s.ask("c", state, to="kid"), "kid", most=40)) == ["walrus", "kid", ["room"], [], 2], "it came back as", got)
  law(heard() == ["are you there"], "it heard", heard())
  law("kid" in s.answer(s.ask("d", "answer([m['name'] for m in await agents()])")), "it is in no list")
  # It lives over a kill, and what is said twice counts once.
  s.rest(); s.again()
  law((got := s.answer(s.ask("e", state, to="kid"), "kid", most=40))[0] == "walrus", "after a start it is", got)
  law("kept" in word("one") and heard() == ["are you there"], "a word that came twice:", heard())
  # As the kill leaves it before its log holds that it begins again.
  law("kept" in end("end 2"), "kid did not end twice")
  law("kept" in word("one") and "refused" in s.send({"key": "x", "to": "kid", "ask": "hi", "answer_type": "str"})[0], "a word from before its end opened it")
  s.again()
  law("kept" in word("two") and heard() == ["are you there"] * 2, "after a start it heard", heard())
  # Its name went to another one, so a word goes there.
  law("kept" in end("end 3"), "kid did not end three times")
  s.answer(s.ask("f", "answer(await start_agent('other'))"), most=40)
  law("kept" in (got := s.send({"key": "name", "to": "other", "rename": "kid"})[0]), "the free name gives", got)
  law(word("three").get("agent") == "kid" and heard() == ["are you there"] * 2, "two agents have one name:", heard())
