def joined(s):
  """A program that changed a Text which an earlier one had read was refused as soon as the file had changed at any line. It took a whole reply each time, and small models met it in five of 179."""
  id = s.ask("a", "await bash('seq 9 > f')\nt = await read('f')\nawait write(t.replace('3', 'three'))", "await bash('echo ten >> f')\nawait write(t.replace('5', 'five'))\nanswer(await bash('cat f'))")
  law(s.answer(id, most=30) == "1\n2\nthree\n4\nfive\n6\n7\n8\n9\nten\n", "a change of an older text is lost, or takes another one away", s.file("f"))
  id = s.ask("b", "t = await read('f')\nawait bash('echo 1 > f')\ntry: await write(t.replace('five', 'mine'))\nexcept Refused as why: answer(str(why))")
  law("@1\n1" in s.answer(id, most=30), "what both changed is not told", s.file("f"))
