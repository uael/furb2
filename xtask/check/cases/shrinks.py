def shrinks(s):
  """A kill between the two questions of a compaction lost what was to go or asked it twice, and a skill that was on was gone after it or stood twice."""
  import json
  (s.folder / "h/kits/scripted/words").write_text("await asyncio.sleep(3600)")
  at = s.work / ".agents/skills/x/SKILL.md"; at.parent.mkdir(parents=True); at.write_text("---\nname: x\ndescription: Use when x.\n---\nBODY of x")
  s.gives("/reload"); s.gives("/skill x")
  s.send({"key": "shrink", "to": "main", "command": "/compact"})
  asked = lambda word: s.until(f"question {word}", 30, lambda: [f"ask{row}" for row, said in s.rows("select row, said from entry where kind = 'ask' and cause > 0") if word in json.loads(said)[3]])
  [learns] = asked("list[str]")[:1]; s.again()
  at.write_text(at.read_text().replace("BODY", "BODY of now,"))
  s.gives(f"/answer [] id={learns}")
  [chooses] = asked("'keep'"); s.again()
  s.gives("/answer {'keep': [], 'know': 'in short', 'skills_off': []} id=" + chooses)
  s.until("compaction", 30, lambda: s.said("forget")); s.again()
  # who answers before the file was read again leaves the skill as it stood, and then what changed of it
  got = s.answer(s.ask("after", "await asyncio.sleep(0.3)", "answer([t for n, t in history + inbox if n.removeprefix('from ') == 'skill x'])"))
  law(sum("name: x" in t for t in got) == 1 and "BODY of now," in got[-1], "after the compaction the skill stands as", got)
  law(len(s.said("forget")) == 1 and len(asked("'keep'")) == 1, "the past was cut", len(s.said("forget")), "times after", asked("'keep'"))
