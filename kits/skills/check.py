"""The list of skills stands exactly once in what a model reads."""
PROGRAMS = ["await skill('x')", "await skill('none')"]
PLANTS = [("a compaction loses the list", '@on("born", "forget")\nasync def listed', '@on("born")\nasync def listed')]

def files(walk): return {".agents/skills/x/SKILL.md": "---\nname: x\ndescription: Use when x.\n---\nwhat x knows", "~/.agents/skills/x/SKILL.md": "---\ndescription: hidden\n---\n"}
def asked(walk): walk.law(sum(t == ["skills", "x: Use when x."] for t in walk.furb.turns) == 1, "skills", "the list does not stand once in", [t[0] for t in walk.furb.turns])
