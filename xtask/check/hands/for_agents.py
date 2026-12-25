from hands import Hand, W

def for_agents(change):
  """What a kit has for agents alone comes behind a slash by its own name, and never because it holds the letters or because its kit begins so."""
  h = Hand(change); h.line(commands={"main": [{"name": n, "kit": kit, "label": says, "about": "It does that.", "words": []} for n, kit, says in (("import", "take", "Bring a project"), ("undo_import", "take", ""), ("mode", "furb", "Take another"))]})
  got = {so: [one[0] for one in h.own["commands"](so)] for so in ("impor", "take", "undo", "take:")}
  assert "import" in got["impor"] and "import" in got["take"] and "undo_import" not in got["impor"] + got["take"], got
  assert "undo_import" in got["undo"] and "take:undo_import" in got["take:"], got

LAWS = [(for_agents, None, {W: [("fit < 1 or label and n not in same", "fit < 1 or n not in same")]})]
