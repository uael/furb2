import subprocess
from breaks import FURB

def called(s):
  """`furb say "@lint words"` went to main, the agent lint never read it, and nobody told who said it."""
  def begin(name): law([got] == [name] if (got := s.answer(s.ask(f"begin {name}", f"answer(await start_agent('{name}'))"), most=40)) else False, "began", got)
  def heard(agent): return [said[2:] for said in s.said("message", agent, calls=False) if said[1] != "@furb"]
  def kept(key, say, to="", **more):
    [got] = s.send({"key": key, "to": to, "say": say, **more})
    return got
  def cli(*words):
    got = subprocess.run([FURB, *words], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return got.returncode, got.stdout.strip(), got.stderr.strip()
  for name in ("lint", "docs"): begin(name)
  s.allow("bob", "speak")
  s.allow("docs", "speak")

  # The good cases, from where the person stands: main, and another agent.
  for n, (say, to) in enumerate([("@lint one", ""), ("@lint, two", "main"), ("@lint: three", "docs"), ("@lint\nfour", "")]):
    law((got := kept(f"to{n}", say, to)).get("agent") == "lint", say, "goes to", got)
  law([said[2] for said in heard("lint")] == ["one", "two", "three", "four"], "lint heard", heard("lint"))
  law((got := kept("named", "@docs has a person of its name")).get("agent") == "docs" and "for" not in got, "an agent and a person have one name:", got)
  law((got := kept("bob", "@bob lunch?", "lint")).get("for") == "@bob" and got["agent"] == "main" and heard("main")[-1] == ["@bob", "", "lunch?"], "a word to a person:", got, heard("main"))
  law(kept("every", "@everyone every")["for"] == "@people" and heard("main")[-1] == ["@people", "", "every"], "a word to everyone:", heard("main"))
  law(kept("all", "@people all")["for"] == "@people" and heard("main")[-1] == ["@people", "", "all"], "a word to everybody:", heard("main"))

  # What only looks like a name stays whole where the line says.
  for n, say in enumerate(["@lint/a.rs is wrong", "@media in the css", "ask @lint for it", "@lint", "@lintel is a part"]):
    law((got := kept(f"whole{n}", say, "docs")).get("agent") == "docs" and heard("docs")[-1][2] == say, say, "came as", got, heard("docs")[-1])
  law(kept("for", "@lint is slow", **{"for": "@people"})["agent"] == "main" and heard("main")[-1] == ["@people", "", "@lint is slow"], "a word of a line for people:", heard("main"))
  s.answer(s.ask("speaks", "say('@lint is slow', 'docs'); answer(1)"))
  s.until("words of an agent", 20, lambda: heard("docs")[-1][2] == "@lint is slow")
  law(heard("docs")[-1][2] == "@lint is slow", "an agent said to docs:", heard("docs"))
  before = heard("lint")
  for say in ("@lint @docs both", "@bob @lint both"): law("two readers" in (got := kept(say, say)).get("why", ""), say, "gives", got)
  law(heard("lint") == before, "a refused line was heard:", heard("lint"))

  # The same line again finds who has it, also when an agent began or ended between, and after a kill.
  first = kept("early", "@later hello")
  law(first.get("agent") == "main" and heard("main")[-1][2] == "@later hello", "a name that nobody has:", first)
  begin("later")
  law(kept("early", "@later hello") == first and not heard("later"), "it came twice:", heard("later"))
  law("another event" in kept("early", "@later goodbye").get("why", ""), "one key for two messages")
  law((late := kept("late", "@later now")).get("agent") == "later", late)
  begin("gone")
  for one in "later", "gone": law("kept" in s.send({"key": f"end {one}", "to": one, "end": "keep"})[0], one, "did not end")
  s.again()
  law(kept("late", "@later now") == late and kept("early", "@later hello") == first, "after its end and a kill:", kept("late", "@later now"), kept("early", "@later hello"))
  law(kept("gone", "@later more").get("agent") == "later" and "more" not in str(heard("main")), "a word to an agent that ended:", heard("main"))

  # The door of the command line says where the words went.
  law((got := cli("say", "@lint from outside")) == (0, "", "furb: it went to lint") and heard("lint")[-1][2] == "from outside", "furb say gives", got, heard("lint")[-1])
  law((got := cli("say", "@lnt from outside"))[0] == 0 and "whole to main" in got[2], "a name that nobody has:", got)
  law((got := cli("ask", "@gone from outside"))[0] == 1 and "has ended" in got[2], "a question to an agent that ended:", got)
  law((got := cli("say", "plain words")) == (0, "", ""), "plain words give", got)
  (s.folder / "h/kits/scripted/words").write_text("answer(f'{me.name} ' + [said for name, said in history if name in asks and name != 'room'][-1].split(chr(10))[0])")
  law((got := cli("ask", "@lint who are you?")) == (0, "lint who are you?", "furb: it went to lint"), "furb ask gives", got)
