def snapshot(s):
  """Each new session made its own first snapshot, 1.1 s of processor, since the texts that name it held the folder of the session."""
  import shutil
  def snapshots(at): return sorted(one.name for one in at.glob("*") if ".window." not in one.name)
  def kits(agent="main"): return [said[1] for said in s.said("kit", agent, calls=False)]
  FOLDER = "answer([kits['skills'].settings['folder'], (await bash('ls ' + shlex.quote(kits['skills'].settings['folder']))).split()])"
  s.answer(s.ask("first", "answer(1)")); s.rest()
  had = snapshots(s.folder / "h/snapshots")
  law(len(had) == 1, "a session makes", had)
  [made] = s.send({"key": "copy", "to": "copy", "begin": {"model": "", "given": {}, "source": "main"}}); copy = made["agent"]
  s.send({"key": "new", "to": "new", "begin": {"model": "", "given": {}}})
  s.again()
  for agent in ("main", copy, "new"):
    folder, there = s.answer(s.ask(f"where {agent}", FOLDER, to=agent), agent)
    law(folder == str(s.place / ".build/kits/skills") and "agent.py" in there, agent, "has its kit at", folder, there)
    law(not kits(agent), agent, "gets its kits again after its birth", kits(agent))
  other = type(s)("snapshot2")  # a socket below a longer path opens in no copy of this tree
  try:
    folder, there = other.answer(other.ask("where", FOLDER))
    law(folder == str(other.place / ".build/kits/skills") and "agent.py" in there, "a second session has its kit at", folder, there)
    law(snapshots(other.folder / "h/snapshots") == had, "a second session in another folder with another home of furb needs", snapshots(other.folder / "h/snapshots"), "beside", had)
    other.rest()  # what a supervisor still writes there keeps its folder from going
  finally: other.end(); shutil.rmtree(other.folder)
