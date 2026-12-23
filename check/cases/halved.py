def halved(s):
  """Half a character, as an emoji cut in two, ended the daemon at each start."""
  for n, code in enumerate(("print(chr(0xd83d)); answer(1)", "answer(chr(0xd83d))", "await bash('echo ' + chr(0xd83d)); answer(1)", "say(chr(0xd83d)); answer(1)", "await write('f', chr(0xd83d)); answer(1)", "answer({chr(0xd83d): 1})")):
    s.ask(f"a{n}", code); law(s.answer(s.ask(f"b{n}", "answer(3)")) == 3, "after", code, "it answers no more:", s.told())  # it takes its words in order, so it took the half one before
  s.again(); law(s.answer(s.ask("z", "answer(2)")) == 2, "it answers no more after a start")
