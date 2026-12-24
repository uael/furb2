"""skills in the window: $ and /skill complete each one that the agent has, those of this project first, with what it is for."""

# Where they stand is said in agent.py too, which this file cannot read. The scene "the window offers what the agent has" of check.py holds both to the same list.
UP = [*("../" * n for n in range(12, 0, -1)), ""]
HOMES = "~/.agents/", "~/.claude/", "~/.codex/"
OWN = ".codex", ".claude", ".agents"
PLACES = [*("~/.codex/prompts/*.md", "~/.claude/commands/*.md"), *(f"{up}.claude/commands/*.md" for up in UP),
  *(f"{top}/skills/*/SKILL.md" for top in ("furb://kits/*", "$FURB_HOME/kits/*", *(f"~/{one}" for one in OWN), *(f"*/{one}" for one in OWN), *(up + one for up in UP[:-1] for one in OWN), ".furb/kits/*", *OWN)),
  *(f"{up}.git{head}" for up in UP for head in ("", "/HEAD"))]
had = types.SimpleNamespace(of=None, rows=[])

def head(text):
  """The values at the top of a skill, each over all of its lines."""
  got = {}
  for _, key, value in re.findall(r"(?m)^( *)([\w-]+):[ \t]*(?:[>|]\S*|(?=\S))(.*(?:\n\1[ \t]+.*|\n(?=\n))*)", text.split("\n---")[0] if text[:3] == "---" else ""): got[key] = re.sub(r"""^(["'])(.*)\1$""", r"\2", " ".join(value.split()))
  return got

def brief(about):
  """What it is for, without the words with which nearly all begin, so that a narrow row shows what differs."""
  about = re.sub(r"^Use (?:this skill )?(?:when(?:ever)?|before|for|to|on|if) (?:you |asked to |the user (?:asks|wants) to )?", "", about)
  return about[:1].upper() + about[1:]

def listed(files, machine, off, without):
  tops = {top: name for name, top in (machine.get("plugins") or {}).items()}
  roots = [path.partition(".git")[0] for path, _ in files if re.search(r"(^|/)\.git(/HEAD)?$", path)]
  root, last, rows = "-" if "" in roots else max(roots, key=len, default="-"), {}, []
  for path, text in files:
    at = re.search(r"^(.*)/(?:skills/([^/]+)/SKILL|(?:commands|prompts)/([^/]+))\.md$", path)
    if not at or at[1] not in tops and path[0] in "~/" and not path.startswith((root, *HOMES)): continue  # above the repository stands other work
    last[(tops[at[1]] + ":" if at[1] in tops else "") + (at[2] or at[3])] = path, at[1].rpartition("/")[2], text  # the nearest one of a name wins
  for name, (path, kit, text) in last.items():
    if f"kits.{kit}.on" in off or any(fnmatch.fnmatchcase(name, one) for one in without): continue
    front = head(text)
    about = front.get("description") or next((row.strip() for row in re.sub(r"(?s)^---.*?\n---", "", text).split("\n") if row.strip() and row[0] != "#"), "")
    own = any(f"{machine.get('here', '')}/".startswith(one.rstrip("/") + "/") for one in front.get("github", "").split())
    rows.append((0 if own else 4 if ":" in name else 3 if "/kits/" in path and path[:7] != "furb://" else 2 if path.startswith(HOMES) else 1, [name, brief(about)]))
  return [row for _, row in sorted(rows, key=lambda one: one[0])]

@complete("skill")
@complete("$")
def skills(_):
  machine = look(kit="skills", said={}) or {}
  files = look(files=[*(f"{top}/{one}.md" for one in ("commands/*", "skills/*/SKILL") for top in (machine.get("plugins") or {}).values()), *PLACES], most=1500)
  off, without = [one["key"] for one in me.config["keys"] if one["value"] is False], next((one["value"] for one in me.config["keys"] if one["key"] == "kits.skills.without"), None) or ()
  if (of := (files, machine, off, without)) != had.of: had.of, had.rows = of, listed(*of)
  return had.rows

@wrap("turn kinds")
def _(below): return {**below, **{word: ("Skills", "call", "how a kind of work is done, as its files say", "The skill {}") for word in ("skill", "skills")}}
