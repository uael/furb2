def sleeps(s):
  """A step that touched the work of many was done by hand: it waited for hours, and nobody who was held for it was sure to be woken. An agent with an open edit ends it, sleeps through the step and goes on after it, also when the step failed."""
  import subprocess
  git = lambda *words: subprocess.run(["git", *words], cwd=s.work, check=True, capture_output=True, text=True).stdout
  git("init", "-q"); git("config", "user.email", "a@b"); git("config", "user.name", "a")
  (s.work / "a.txt").write_text("old\n"); git("add", "a.txt"); git("commit", "-qm", "begin")
  (s.folder / "h/kits/scripted/words").write_text("""if me.name != "kid": pass
elif asking.get().id == "room": await bash("echo woken >> ../woken")
else:
  await bash("git commit -qam kid")
  answer({"ready": True, "why": ""})""")
  s.gives("/config kits.team.on yes")
  law(s.answer(s.ask("a", """answer(await start_agent('kid', first_programs=["await read('a.txt'); await write('a.txt', 'new')"]))""")) == "kid", "no agent was made")
  s.until("the open edit", 30, lambda: git("diff", "--name-only").split() == ["a.txt"])
  for n, step, gives in (1, "git diff --quiet && git mv a.txt b.txt && echo moved", "moved"), (2, "echo half; exit 3", "exit 3"):
    if n == 2: (s.work / "b.txt").write_text("more\n"); s.answer(s.ask("c", "answer(await ask(int, 'x', 'kid', ['await read(\\'b.txt\\'); await write(\\'b.txt\\', \\'newer\\'); answer(1)']))"))
    got = s.answer(s.ask(f"b{n}", f"""try: answer(str(await alone({step!r}, ['a.txt', 'b.txt'], 'a new name')))
except Refused as why: answer(str(why))"""), most=60)
    law(gives in got and ("exit" in got) == (n == 2), "the step gave", got)
    s.until("its next work", 30, lambda: (s.file("../woken") or "").count("woken") == n)
    rows = [(row, kind, json.loads(said)) for row, kind, said in s.rows("select row, kind, said from entry order by row", "kid")]
    slept = [row for row, kind, said in rows if kind == "ask" and "paused" in str(said)]
    law(len(slept) == n, "it slept", len(slept), "times")
    after = [kind for row, kind, _ in rows if row > slept[-1]]
    law("reply" in after and "message" in after[:after.index("reply")], "a model was asked before it heard how the step ended", after)
    told = [said for row, kind, said in rows if kind == "message" and row > slept[-1]]
    law(len(told) == 1 and ("It failed" if n == 2 else "It is done") in str(told), "it reads", told)
