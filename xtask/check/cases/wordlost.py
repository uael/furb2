def wordlost(s):
  """A word that reached nobody was told to nobody. And a stop of all left what an agent that cannot go on had begun, so its command ran on."""
  import sqlite3
  id = s.ask("a", "say('hello', 'nobody')\nawait asyncio.sleep(600)")
  told = lambda: [said for said in s.said("message", calls=False) if said[1] == "furb" and "nobody did not get what you said" in said[4]]
  s.until("word that it did not arrive", 20, told)
  law([said[2] for said in told()] == [id], "it came to", told(), "and not once to", id)
  s.answer(s.ask("b", "await start_agent('gone')\ngot = retire('gone')\nif inspect.isawaitable(got): await got\nanswer(1)"), most=40)
  s.ask("c", "kid = await start_agent('kid')\nawait ask(str, 'work', kid, first_programs=[\"await bash('touch up; sleep 60')\"])")
  s.until("work of the agent", 40, lambda: s.file("up") is not None)
  s.end()
  db = sqlite3.connect(s.place / "kid/log")
  with db: law(db.execute("update log set said = replace(said, 'sleep 60', 'sleep 61') where kind = 'bash' and said like '%sleep 60%'").rowcount == 1, "its past was not changed, so this proves nothing")
  db.close(); (s.place / "kid/pages").unlink(missing_ok=True)  # a saved memory that holds the row plays nothing of it
  s.begin_again(); s.send({"key": "x", "to": "kid", "ask": "hi", "answer_type": "str"})
  s.until("agent that cannot go on", 40, lambda: [one for one in s.send({"look": "h", "agents": True})[0]["agents"] if one["name"] == "kid" and one["halted"]])
  law([name for agent, name in s.calls() if agent == "kid" and name.startswith("bash")], "its command is over before the stop, so this proves nothing")
  got = s.send({"key": "all", "to": "main", "stop": ""})
  law("why" not in got[0], "a stop of all is refused:", got)
  s.until("end of its command", 20, lambda: not [name for agent, name in s.calls() if agent == "kid" and name.startswith("bash")])
  law(s.answer(s.ask("d", "answer(4)")) == 4, "after the stop main says nothing")
  law(len(told()) == 1, "it was told again:", told())
