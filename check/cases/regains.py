import time

def regains(s):
  """A person was told that he took each right of somebody away. A kill came right after, and what that one had begun ran on, his ask and his command."""
  s.allow("bob", "command")
  s.send({"key": "asks", "to": "main", "ask": "work", "first_programs": ["await bash('echo $$ > asked; sleep 600')\nanswer('done')"]}, who="bob")
  s.send({"key": "run", "to": "main", "command": "/bash echo $$ > begun; sleep 600"}, who="bob")
  for name in "asked", "begun": s.until(name, 20, lambda: s.file(name))
  s.again()  # now no sandbox is open, so the stops cannot be kept before the kill
  s.allow("bob", "nothing"); s.end()
  law(not s.rows("select 1 from entry where kind = 'stop'"), "a stop was kept before the kill, so this proves nothing")
  s.begin_again()
  for name in "asked", "begun": s.dies(name)
