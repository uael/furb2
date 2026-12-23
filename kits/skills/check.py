"""The list of skills stands in what a model reads as it is now, and who reads a skill that brings code has that code and its commands at once."""
import json

PROGRAMS = ["await skill('x')", "await skill('c')", "await skill('none')", "await skill('y'); print(more())", "await asyncio.gather(skill('y'), skill('x'))"]
SAYS = ["use $y here", "$HOME and $none"]
PLANTS = [
  ("a skill that a message names does not come", '@on("say", "prompt")\nasync def named', "async def named"),
  ("a compaction loses the list", '"set", "forget")\nasync def listed', '"set")\nasync def listed'),
  ("the code of a skill does not run", "  for one in code: ", "  for one in (): "),
  ("a kit of furb brings no skill", '"furb:kits/*", ', ""),
  ("a kit in the home of furb brings no skill", 'await home + "/kits/*", ', ""),
  ("a kit that is off brings its skill", 'if f"kits.{kit}.on = false" not in await on:', "if True:"),
  ("the code of a skill stays when its kit goes", " or _off(k)", " or None"),
  ("the verbs of a skill are no commands yet", "  _offer()\n  holds", "  holds"),
  ("a look that began first tells its old list last", "if found is me.skills:", "if True:"),
  ("a reload keeps the old code of a skill", 'if kind == "reload":', "if False:"),
]
# compact can be turned off, none is off, and plain is on and has no code for a mind.
KITS = {"/home of furb/kits/skills": "h", "furb:kits/compact": "c", "furb:kits/none": "n", "furb:kits/plain": "p", "furb:kits/skills": "z"}

def files(walk):
  text = lambda name: f"---\nname: {name}\ndescription: Use when {name}.\n---\n"
  return {
    ".agents/skills/x/SKILL.md": text("x") + "what x knows\nfurb: none.py",
    ".agents/skills/y/SKILL.md": "---\nname: y\ndescription: Use when y.\nmetadata:\n  furb: code.py\n---\nwhat y knows",
    ".agents/skills/y/code.py": f"def more():\n  'Give a number.'\n  return {getattr(walk, 'edited', 2)}\n\n@on('tick')\ndef _hear(*_): pass",
    "~/.agents/skills/x/SKILL.md": "---\ndescription: hidden\n---\n",
    **{f"{kit}/skills/{name}/SKILL.md": text(name) for kit, name in KITS.items()},
    "furb:kits/compact/skills/c/SKILL.md": "---\ndescription: Use when c.\nmetadata:\n  furb: code.py\n---\n",
    "furb:kits/compact/skills/c/code.py": "def less():\n  'Give one.'\n  return 1",
  }

def world(walk):
  """Answer as furb does where its home stands and which kits are on, and keep the commands that a mind offers."""
  give, step, walk.can = walk.give, walk.kernel.step, []
  def answer(name, value=None, error=None):
    kind, _, words = walk.open[name]
    on = {**{kit: kit in walk.on for kit in ("compact", *walk.kits)}, "none": False, "plain": True}
    if kind == "bash" and "FURB_HOME" in words[0]: value, error = [0, "/home of furb"], None
    if kind == "config" and words[0] == "kits": value, error = "".join(f"kits.{kit}.on = {str(is_on).lower()}  (default)\n" for kit, is_on in on.items()), None
    give(name, value, error)
  def stepped(data):
    got = step(data)
    for kind, _, *words in json.loads(got)["acts"]:
      if kind == "commands": walk.can = [one["name"] for one in words[0]]
    return got
  walk.give, walk.kernel.step = answer, stepped

def asked(walk):
  furb = walk.furb
  heard = [t[1] for t in furb.turns if t[0][0] == "@" and "$y" in t[1] and "to @people" not in t[0]]
  if any(text not in getattr(walk, "unheard", ()) for text in heard): walk.law("more" in walk.kernel.names, "skills", "a message names y, and its code does not run when the model is asked")
  lists, names = [t[1] for t in furb.turns if t[0] == "skills"], "c" * ("compact" in walk.on) + "hpxyz"
  walk.law([sorted(text.split("\n")) for text in lists[-1:]] == [[f"{n}{' (runs code)' * (n in 'cy')}: Use when {n}." for n in names]], "found", "the kits that are on bring", names, "and the last list is", lists[-1:])
  walk.law(all(a != b for a, b in zip(lists, lists[1:])), "found", "the same list stands twice")

def laws(walk):
  if not hasattr(walk, "can"): world(walk)
  if walk.told[-1][:2] == ("kit", "skills"): walk.unheard = [t[1] for t in walk.furb.turns + walk.furb.news]  # what came before the kit did, or while it was off, brings no skill
  runs = "more" in walk.kernel.names
  if any(t[0] == "skill y" for t in walk.furb.turns + walk.furb.news): walk.law(runs, "skills", "y is read and its code does not run")
  walk.law(runs == ("more" in walk.can), "offered", "y brings the command /more, and a person can call", walk.can)
  walk.law(not any("none.py" in k or k == "x of the skill" for k in walk.furb.kits), "skills", "a line under the frontmatter ran as code")

def finish(walk):
  """The list outlives a compaction. The file of y changes, and a reload brings its new code. A kit that goes takes the code of its skill along."""
  walk.command("/forget keep=[] in short"); walk.rest(); walk.say(""); walk.rest()
  walk.command("/skill y"); walk.rest()
  walk.edited = 3
  walk.command("/reload"); walk.rest()
  walk.law(walk.kernel.names["more"]() == 3, "anew", "the code of y changed, and a reload keeps the old one")
  if "compact" in walk.on:
    walk.command("/skill c"); walk.rest(); walk.law("less" in walk.kernel.names, "gone", "the code of c does not run")
    good = lambda name: walk.give(name, walk.good(walk.open[name][0], walk.open[name][2]))
    walk.command("/forget keep=[] in short")
    for kind in "files", "config":  # this look knows the kits that are on, and still waits for the home
      for name in [name for name, one in walk.open.items() if one[0] == kind]: good(name)
    old = [*walk.open]
    walk.on.remove("compact"); walk.step("kit", "compact", None)
    while late := [name for name, (kind, *_) in walk.open.items() if name not in old and kind in ("bash", "config", "files")]: good(late[0])
    walk.rest(); walk.say(""); walk.rest()  # what began before the change ends last, and asked() reads the list
    walk.law("less" not in walk.kernel.names, "gone", "compact is off, and the code of its skill still runs")
