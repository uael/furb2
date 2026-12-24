import shutil, sqlite3, subprocess
from breaks import FURB

def nomain(s):
  """The first agent could have no other name, and a word that named nobody went to it alone, whomever its person had chosen."""
  # What furb itself tells, as a right that somebody got, is longer than a word.
  heard = lambda agent: [said[4] for said in s.said("message", agent, calls=False) if " " not in said[4]]
  say = lambda key, words, **more: {"key": key, "say": words, **more}
  choose = lambda key, to: {"key": key, "to": to, "choose": True}
  def went(line, agent, **more):
    [got] = s.send(line, **more)
    law(got.get("agent") == agent and "kept" in got, line, "goes to", got)
    return got
  law(s.answer(s.ask("begin", "answer(await start_agent('kid'))"), most=40) == "kid", "no second agent began")

  # `main` is a name like any other, and it still leads to the first agent.
  law("kept" in (got := s.send({"key": "name", "to": "main", "rename": "product"})[0]), "the first agent gets another name:", got)
  s.until("the new name", 20, lambda: s.send(say("named", "zero"))[0].get("agent") == "product")
  went(say("none", "one"), "product")
  went(say("older", "two", to="main"), "product")
  law("why" in (got := s.send({"key": "taken", "to": "kid", "rename": "main"})[0]), "another agent takes the name main:", got)

  # What names nobody goes to the one that he chose, also after a kill, and for each person to his own.
  went(choose("kid", "kid"), "kid")
  first = went(say("word", "three"), "kid")
  s.allow("bob", "speak")
  went(say("guest", "four"), "product", who="bob")
  s.again()
  went(say("later", "five"), "kid")
  got = subprocess.run([FURB, "say", "/run 40 + 2"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
  law((got.returncode, got.stdout.strip(), got.stderr.strip()) == (0, "42", "furb: it went to kid"), "furb say gives", got)

  # A line that comes twice stands in one log, whatever he chose between: after a kill, and before any log holds it.
  went(choose("first", "main"), "product")
  s.again()
  law(went(say("word", "three"), "kid") == first, "the same word after another choice and a kill gives another receipt")
  went(say("back", "six"), "product")
  got = s.send(choose("kid again", "kid"), say("quick", "seven"), choose("first again", "product"), say("quick", "seven"))
  twice = [one for one in got if one.get("kept") == "quick"]
  law(len(twice) == 2 and twice[0] == twice[1] and twice[0]["agent"] == "kid", "a word that comes again at once gets", got)

  # A choice that comes again late, also after a kill, takes back no later one.
  s.again()
  law("kept" in (got := s.send(choose("kid again", "kid"))[0]), "a choice that comes again gets", got)
  went(say("late", "late"), "product")
  law(heard("kid") == ["three", "five", "seven"], "kid heard", heard("kid"))
  law(heard("main") == ["zero", "one", "two", "four", "six", "late"], "the first agent heard", heard("main"))

  # One that ended hears nothing by chance.
  went(choose("kid last", "kid"), "kid")
  law("kept" in s.send({"key": "end", "to": "kid", "end": "keep"})[0], "kid did not end")
  went(say("ended", "eight"), "product")
  law("why" in s.send(choose("gone", "kid"))[0], "he chooses an agent that ended")

  # Who waits for the first agent hears that it stands still, whatever its name is.
  s.ask("open", "await bash('touch up; sleep 60')"); s.until("its command", 40, lambda: s.file("up") is not None); s.end()
  log = sqlite3.connect(s.place / "main/log")
  with log: law(log.execute("update log set said = replace(said, 'sleep 60', 'sleep 61') where kind = 'bash' and said like '%touch up; sleep 60%'").rowcount == 1, "its past was not changed, so this proves nothing")
  log.close(); shutil.rmtree(s.place / "main/pages", ignore_errors=True)
  (s.place / "main/pages").unlink(missing_ok=True)
  s.begin_again()
  got = subprocess.run([FURB, "ask", "are you there?"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=60)
  law(got.returncode == 1 and "product of " in got.stderr and "cannot go on" in got.stderr, "furb ask gives", got)
