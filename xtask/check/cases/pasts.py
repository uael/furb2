def pasts(s):
  """Nobody could see when an agent had let go of its past and how much it had read, nor read what its model gets before the turns. The text of a kit that changed since was measured in place of the one that was sent."""
  words, kit = s.folder / "h/kits/scripted/words", s.folder / "h/kits/tells"
  look = lambda key, **more: s.send({"look": key, "to": "main", **more})[0]
  def turn(key, text):
    words.write_text(text)
    [got] = s.send({"key": key, "to": "main", "ask": key, "answer_type": "typing.Any"})
    s.answer(f"ask{got['row']}"); s.rest()
  kit.mkdir(); (kit / "kit.toml").write_text('about = "It tells."\ndefault = true\n'); (kit / "agent.py").write_text('"""tells: as it was sent."""\n'); s.again()
  for n in 1, 2:
    turn(f"a{n}", f"answer({n})  # before cut {n}")
    turn(f"b{n}", f"forget([], 'in short')\nanswer({n})")
  cuts = look("c", context=True)["context"]["pasts"]
  rows = s.rows("select row, at from log where kind = 'forget' order by row")
  law([(row, at) for row, at, _ in cuts] == rows and len(rows) == 2, "the pasts are", cuts, "and the log has", rows)
  for n, (row, _, used) in enumerate(cuts, 1):
    text = look(f"p{n}", past=0, upto=row - 1)["past"]
    law(f"# before cut {n}" in text and f"# before cut {3 - n}" not in text, "before the cut", n, "it read", text[-600:])
    [(read,)] = s.rows(f"select json_extract(done.said, '$[2][1]') from log join entry as done on done.key = 'done reply' || log.row where log.kind = 'reply' and done.row < {row} order by done.row desc limit 1")
    law(used == read, "the last reply that had ended had read", read, "and it says", used)
  turn("d", "answer(3)")
  (kit / "agent.py").write_text('"""tells: another text by now, and longer."""\n')
  def taken():
    """A session at rest with nobody there looks at no file, so something small comes to it each time."""
    s.send({"key": f"poke{time.time()}", "to": "main", "stop": "none"}); return "another text by now" in s.held().get("tells", "")
  s.until("the new text in the session", 60, taken)
  turn("e", "answer(4)")  # an agent at rest takes it before the next thing that it hears
  s.until("the new text in the agent", 60, lambda: any("another text by now" in str(said) for said in s.said("kit", calls=False)))
  system = look("g", context=True)["context"]["system"]
  parts = [look(name, context=name)["part"] for name, _ in system]
  law([size for _, size in system] == [len(part.encode()) for part in parts], "the sizes are", system)
  law([[name, part] for (name, _), part in zip(system, parts)] == json.loads(s.rows("select said from system")[0][0]), "the parts are not what was sent:", system)
  law("as it was sent" in dict(zip([name for name, _ in system], parts))["tells"], "of the kit it gives", parts[-1])
  got = look("f", context="nobody")
  law("nothing named nobody" in str(got) and "instructions" in str(got), "for a name that is not there it says", got)
