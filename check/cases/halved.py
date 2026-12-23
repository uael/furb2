def halved(s):
  """Half a character, as an emoji cut in two, ended the daemon at each start."""
  for n, code in enumerate(("print(chr(0xd83d)); answer(1)", "answer(chr(0xd83d))", "await bash('echo ' + chr(0xd83d)); answer(1)", "say(chr(0xd83d)); answer(1)", "await write('f', chr(0xd83d)); answer(1)", "answer({chr(0xd83d): 1})")):
    s.ask(f"a{n}", code); time.sleep(0.5); law(s.daemon.poll() is None, code, "ends the daemon:", s.told())
  s.again(); law(s.answer(s.ask("z", "answer(2)")) == 2, "it answers no more after a start")
