"""The list of skills stands exactly once in what a model reads, and who reads a skill that brings code has that code."""
PROGRAMS = ["await skill('x')", "await skill('none')", "await skill('y'); print(more())", "await asyncio.gather(skill('y'), skill('x'))"]
SAYS = ["use $y here", "$HOME and $none"]
PLANTS = [
  ("a skill that a message names does not come", '@on("message", "ask")\nasync def named', "async def named"),
  ("a compaction loses the list", '@on("created", "kit", "forget")\nasync def listed', '@on("created", "kit")\nasync def listed'),
  ("the code of a skill does not run", 'if code := _front(text, "furb"):', "if code := '':"),
]
LIST = "x: Use when x.\ny (runs code): Use when y."

def files(walk):
  return {
    ".agents/skills/x/SKILL.md": "---\nname: x\ndescription: Use when x.\n---\nwhat x knows\nfurb: none.py",
    ".agents/skills/y/SKILL.md": "---\nname: y\ndescription: Use when y.\nmetadata:\n  furb: code.py\n---\nwhat y knows",
    ".agents/skills/y/code.py": "def more():\n  'Give two.'\n  return 2\n\n@on('tick')\ndef _hear(*_): pass",
    "~/.agents/skills/x/SKILL.md": "---\ndescription: hidden\n---\n",
  }

def asked(walk):
  heard = [t[1] for t in walk.furb.history if t[0][0] == "@" and "$y" in t[1] and "to @people" not in t[0]]
  if any(text not in getattr(walk, "unheard", ()) for text in heard): walk.law("y of the skill" in walk.furb.kits, "skills", "a message names y, and its code does not run when the model is asked")
  walk.law(sum(t == ["skills", LIST] for t in walk.furb.history) == 1, "skills", "the list does not stand once in", [t[0] for t in walk.furb.history])

def laws(walk):
  if walk.told[-1][:2] == ("kit", "skills"): walk.unheard = [t[1] for t in walk.furb.history + walk.furb.inbox]  # what came before the kit did, or while it was off, brings no skill
  read = walk.furb.history + walk.furb.inbox
  if any(t[0] == "skill y" for t in read): walk.law("y of the skill" in walk.furb.kits and walk.kernel.names["more"]() == 2, "skills", "y is read and its code does not run")
  walk.law("x of the skill" not in walk.furb.kits, "skills", "a line under the frontmatter ran as code")
