def linked(s):
  """A link in the folder of a session that leads to an agent was opened as one more agent, so two wrote into one log. An agent that takes a new name leaves such a link for its old one."""
  s.answer(s.ask("a", "answer(await start_agent('kid'))"), most=60)
  s.answer(s.ask("b", "answer(1)", to="kid"), "kid", 60); s.rest()
  s.end(); (s.place / "elder").symlink_to("kid"); s.begin_again()
  names = lambda key: [one["name"] for one in s.send({"look": key, "agents": True})[0]["agents"]]
  law(names("k") == ["kid", "main"], "with a link beside kid there live", names("l"))
  law(s.answer(s.ask("c", "answer(2)", to="kid"), "kid", 60) == 2, "kid gives no answer")
