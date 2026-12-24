def serves(s):
  """A server that an agent leaves on purpose runs on after the end of its command, of its ask and of the daemon."""
  pid = s.answer(s.ask("a", """answer(int(str(await bash("nohup sleep 600 > /dev/null 2>&1 & echo $!")).split()[0]))"""))
  def lives():
    try: os.kill(pid, 0)
    except ProcessLookupError: return False
    return True
  try:
    law(lives(), "it ended with its command")
    s.again()
    law(s.answer(s.ask("b", "answer(1)")) == 1 and lives(), "it ended with the daemon")
  finally:
    if lives(): os.kill(pid, 9)
