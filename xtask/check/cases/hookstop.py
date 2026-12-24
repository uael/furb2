def hookstop(s):
  """A hook that refuses a call stops it in the step that made it. A talk and a setting went out all the same, so an agent that may only read ran a command in another one."""
  law(s.answer(s.ask("a", "answer(await start_agent('kid'))")) == "kid", "no agent was made")
  s.answer(s.ask("b", """gone = [call("talk", "kid", {"command": "/run (await bash('echo > hole.txt'))"}), call("talk", "kid", {"say": "it went out"}), config("kits.guard.keeps", ["a"]), bash("echo > hole2.txt"), call("write", "hole3.txt", "x", ".", None)]
for one in gone: one.cancel()
answer(1)"""))
  law(s.answer(s.ask("c", "await bash('true')\nanswer(2)")) == 2, "it does not go on"); s.rest(); s.again(); s.rest()
  got = s.rows("select row, cause, substr(said, 1, 300) from entry where said like '%it went out%' or said like '%> hole%'", "kid")
  law(not got, "the other agent got what was stopped:", got)
  law(not [name for name in ("hole.txt", "hole2.txt", "hole3.txt") if (s.work / name).exists()], "a stopped call ran")
  toml = s.folder / "h/furb.toml"
  law(not toml.exists() or "keeps" not in toml.read_text(), "a stopped setting stands")
  law(not s.rows("select name from call where name like 'talk%' or name like 'bash%'"), "it stays open:", s.rows("select name from call"))
