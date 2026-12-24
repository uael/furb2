def pauses(s):
  """An agent could not hold another one: only a person did, by stopping what it waited for."""
  import getpass
  law(s.answer(s.ask("a", "answer(await start_agent('kid'))")) == "kid", "no agent was made")
  law(s.answer(s.ask("b", "answer(await pause('kid', 'the tests are red'))")) == "kid", "the pause is refused", s.said("answer"))
  s.until("pause", 20, lambda: s.said("ask", "kid"))
  law(s.said("ask", "kid")[0][-1] == [{"state": "paused", "who": "main", "why": "the tests are red", "until": 0, "wake": "/resume"}], "a window reads of the pause", s.said("ask", "kid"))
  [(asked,)] = s.rows("select row from entry where kind = 'ask'", "kid")
  s.send({"key": "q", "to": "kid", "ask": "say 1", "answer_type": "int"})
  s.again()
  s.until("the end of the looks of its kits", 20, lambda: [name for name, in s.rows("select name from call", "kid")] == [f"ask{asked}"])  # until then its ask waits for one of them
  got = s.answer(s.ask("c", """[kid] = [one for one in await agents() if one["name"] == "kid"]
try: await talk("kid", command="/pauze"); why = "taken"
except Refused as x: why = str(x)
answer([[one["waits"][0] for one in kid["asks"].values()], why])"""))
  law(got[0] == ["ask" + str(asked)] and got[1].startswith("no command has the name /pauze. Did you mean pause"), "while it is paused the others see", got, s.said("ask", "kid"))
  law(not s.said("reply", "kid"), "a model was asked for an agent that is paused")
  law(s.answer(s.ask("d", "answer(await resume('kid'))")) == "kid", "nobody can wake it")
  s.until("its next reply", 20, lambda: s.said("reply", "kid"))
  s.send({"key": "typed", "to": "main", "command": "/pause the tests are red"})
  s.until("a pause by its reason alone", 20, lambda: s.said("ask") and s.said("ask")[-1][-1] == [{"state": "paused", "who": "@" + getpass.getuser(), "why": "the tests are red", "until": 0, "wake": "/resume"}])
  was = len(s.said("reply"))
  s.send({"key": "step", "to": "main", "command": "/step"}); s.send({"key": "word", "to": "main", "say": "go on"})
  s.until("the pause after one step", 20, lambda: len(s.said("reply")) == was + 1 and len(paused := [one for one in s.said("ask") if one[2] == "@people"]) == 2 and paused[-1][-1] == paused[0][-1])
  by = getpass.getuser()
  s.until("the pause of what it began", 20, lambda: s.said("ask", "kid")[-1][-1] == [{"state": "paused", "who": "main", "why": f"for {by}: the tests are red", "until": 0, "wake": "/resume"}])
  s.send({"key": "all", "to": "main", "command": "/resume"})
  left = s.answer(s.ask("e", """for _ in range(100):
  [kid] = [one for one in await agents() if one["name"] == "kid"]
  left = [name for one in kid["asks"].values() for name in one["waits"] if name.startswith("ask")]
  if not left: break
  await asyncio.sleep(0.1)
answer(left)"""))
  law(left == [], "what it began stays paused after its end", left)
  law(not [t for r in s.said("reply") for t in r[-1] if t[1] == "done"], "who gave the pause is woken by a done", s.said("reply"))
