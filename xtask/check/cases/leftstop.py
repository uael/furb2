def leftstop(s):
  """A stop of the command of a person said that it had stopped, and the build that this command had left at work went on for ten minutes."""
  s.send({"key": "run", "to": "main", "command": "/run work = bash('echo $$ > begun; sleep 600')"})
  s.until("begun", 30, lambda: s.file("begun"))
  name = "command" + str(s.rows("select row from entry where kind = 'command'")[0][0])
  told = s.send({"key": "end", "to": "main", "stop": ""}); s.rest()
  law(name in str(told), "a stop of all names", told, "and not", name)
  s.dies("begun")
