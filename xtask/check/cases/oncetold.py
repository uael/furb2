def oncetold(s):
  """Each window asks for all agents every few seconds, and each time the loop read the log of every one, for up to half a second from a cold disk, also where nothing had changed."""
  import sqlite3
  agents = lambda key: {one["name"]: one for one in s.send({"look": key, "agents": True})[0]["agents"]}
  s.rest()
  before = agents("before")
  # A change of which no row tells shows whether the log was asked.
  with sqlite3.connect(s.place / "main/log", timeout=10) as db: db.execute("update life set source = 'elsewhere'")
  db.close()
  again = agents("again")
  law(before["main"]["at"] == again["main"]["at"], "the agent did something meanwhile, so this proves nothing")
  law(again == before, "at rest the log of an agent is asked again:", again["main"], "after", before["main"])
  s.answer(s.ask("more", "answer(1)")); s.rest()
  law(agents("later")["main"]["source"] == "elsewhere", "what is told of an agent stays old after it worked")
