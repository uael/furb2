def alike(s):
  """Of 49,000 tokens that each fresh agent read first, 38,000 were paid anew, since its name, its ask and what came by chance stood before what all of them read."""
  (s.folder / "h/kits/scripted/words").write_text("answer(me.name)")
  (s.work / "AGENTS.md").write_text("Rule one of this folder.\n" * 40); (s.work / "README.md").write_text("# shop\n\nIt sells doors.\n")
  for n in range(9):
    at = s.work / f".agents/skills/craft{n}/SKILL.md"; at.parent.mkdir(parents=True); at.write_text(f"---\nname: craft{n}\ndescription: Use before you make thing {n}.\n---\n")
  s.again()
  names = ["ann", "benjamin", "cy"]
  law(s.answer(s.ask("a", """answer(await asyncio.gather(*[ask(str, "paint door " * n, await start_agent(name)) for n, name in enumerate(["ann", "benjamin", "cy"], 1)]))""")) == names, "they did not answer")
  def begins(who):
    """What its first request holds, with no number of a row, and how many of these parts stand before its ask."""
    parts = [[name.rstrip("0123456789"), text] for name, text in s.said("reply", who)[0][-1]]
    return parts, [name for name, _ in parts].index("ask")
  first, own = begins(names[0])
  law(len(json.dumps(first[:own])) > 1000 and "It sells doors" in json.dumps(first[:own]), "before its ask it reads only", first[:own])
  for who in names[1:]:
    parts, at = begins(who)
    law(parts[:at] == first[:own], who, "begins otherwise than", names[0], [(a, b) for a, b in zip(parts, first) if a != b][:1])
    law(len(json.dumps(parts[at:])) < 2500, who, "reads after its ask", len(json.dumps(parts[at:])), "signs that another one could share:", [(name, len(text)) for name, text in parts[at:]])
