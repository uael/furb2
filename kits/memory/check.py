"""Each AGENTS.md stands whole exactly once in what a model reads, at its newest text or with what changed of it."""
PROGRAMS = ["read('src/a.rs')", "await write((await read('src/deep/b.rs')).append('x'))", "write('c.rs', 'c')"]
PLANTS = [
  ("a compaction loses the rules", '"say", "forget")', '"say")'),
  ("a copy trusts what it never read", "  for path in held.keys() - whole: del held[path]\n", ""),
  ("the rules are told twice", "    if old == text: continue\n", "    old = None\n"),
]

def files(walk): return {f"{folder}/AGENTS.md": f"rule {walk.rule} of {folder}\nand one that stays" for folder in (".", "src", "src/deep")}
def whole(walk, path): return sum(t[0] == path and t[1].startswith("rule") for t in walk.furb.turns)
def asked(walk): walk.law(whole(walk, "./AGENTS.md") == 1, "rules", "a reply is asked, and AGENTS.md does not stand whole once in", [t[0] for t in walk.furb.turns])

def finish(walk):
  held = walk.furb.me.held
  walk.law(held["./AGENTS.md"].startswith(f"rule {walk.rule} "), "rules", "it holds", held, "at", walk.rule)
  for path in held: walk.law(whole(walk, path) == 1, "rules", path, "stands whole", whole(walk, path), "times")
