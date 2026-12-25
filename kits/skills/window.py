"""skills in the window: /skills lists each one that the agent has, to find by what it is for and to turn on or off. $ and /skill complete them, those of this project first."""

# Where they stand is said in agent.py too, which this file cannot read. The scene "the window offers what the agent has" of check.py holds both to the same list.
UP = [*("../" * n for n in range(12, 0, -1)), ""]
HOMES = "~/.agents/", "~/.claude/", "~/.codex/"
OWN = ".codex", ".claude", ".agents"
PLACES = [*("~/.codex/prompts/*.md", "~/.claude/commands/*.md"), *(f"{up}.claude/commands/*.md" for up in UP),
  *(f"{top}/skills/*/SKILL.md" for top in ("furb://kits/*", "$FURB_HOME/kits/*", *(f"~/{one}" for one in OWN), *(f"*/{one}" for one in OWN), *(up + one for up in UP[:-1] for one in OWN), ".furb/kits/*", *OWN)),
  *(f"{up}.git{head}" for up in UP for head in ("", "/HEAD"))]
FROM = "project", "yours", "furb", "plugin"
had = types.SimpleNamespace(of=None, rows=[], front=(), sent={}, since=0.0)  # front: what was on as he opened the list. sent: what he asked for a moment ago, by agent and skill, as whether it goes on, and when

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
    rows.append((0 if own else 4 if ":" in name else 3 if "/kits/" in path and path[:7] != "furb://" else 2 if path.startswith(HOMES) else 1, (name, brief(about), "plugin" if ":" in name else "furb" if path[:7] == "furb://" else "yours" if path.startswith((*HOMES, "$")) else "project")))
  return [row for _, row in sorted(rows, key=lambda one: one[0])]

def known():
  """Each skill as (its name, what it is for, where it comes from)."""
  machine = look(kit="skills", said={}) or {}
  files = look(files=[*(f"{top}/{one}.md" for one in ("commands/*", "skills/*/SKILL") for top in (machine.get("plugins") or {}).values()), *PLACES], most=1500)
  off, without = [one["key"] for one in me.config["keys"] if one["value"] is False], next((one["value"] for one in me.config["keys"] if one["key"] == "kits.skills.without"), None) or ()
  if (of := (files, machine, off, without)) != had.of: had.of, had.rows = of, listed(*of)
  return had.rows

def lit(agent):
  """The skills that are on for an agent, each with its tokens, as its kit tells them."""
  return next((how["on"] for a in asked_here() if a.agent == agent and (how := posture(a.words) or {}).get("state") == "skills"), {})

@complete("skill")
@complete("$")
def skills(so):
  """Those whose name begins with the letters, then those with a part that does, that hold them, and that are for it."""
  low, on = so.lower(), lit(view.agent)
  word = re.compile(rf"\b{re.escape(low)}")
  def rank(name, about): return 0 if name.startswith(low) else 1 if word.search(name) else 2 if low in name else 3 if len(low) > 2 and word.search(about.lower()) else None
  got = [(fit, [name, about, "on" * (name in on)]) for name, about, _ in known() if (fit := rank(name.lower(), about)) is not None]
  return [one for _, one in sorted(got, key=lambda g: g[0])]
skills.sorts = True
def looks(_):
  """That the list still waits for the first answer of the machine, as that of the files does. After ten seconds there is none to wait for."""
  if known(): return {}
  had.since = had.since or me.now
  if me.now - had.since >= 10: return {}
  again(max(0.3 - (me.now - had.since), 0.1))
  return {"since": had.since, "of": "skills"}
skills.looks = looks

def turn(agent, name, on):
  if me.may != "command": return notice("you can read here, and turn no skill on or off", "warn")
  had.sent[agent, name] = on, me.now
  send(command=f"/skill {name}" + " on=no" * (not on), to=agent)

def stands(agent, name, whence, on):
  """The two words at the right of a skill: that it is on and its tokens, or where it comes from."""
  want, at = had.sent.get((agent, name), (None, -99))
  if want is not None and want != (name in on) and me.now - at < 20: again(1); return "on …" if want else "off …", ""
  return ("on", f"{on[name] / 1000:.1f}k" if on[name] >= 1000 else str(on[name])) if name in on else (whence, "")

def mention(name):
  """Put it into his message, where he goes on."""
  for one in [one for one in dialogs if type(one).__name__ == "Palette"]: one.end(None)
  draft = state("draft", text="", caret=0)
  draft.text += " " * bool(draft.text and not draft.text[-1].isspace()) + f"${name} "
  draft.caret = len(draft.text)

@wrap("deeds")
def _(below):
  """Those that were on as he opened the list come first, and none moves while he turns them: a second enter would meet another one."""
  agent, on = view.agent, lit(view.agent)
  rows = sorted(known(), key=lambda row: (row[0] not in had.front, FROM.index(row[2])))
  made = [deed(name, lambda name=name: turn(agent, name, name not in lit(agent)), about=about, group="Skills", rare=True, tells=stands(agent, name, whence, on), also=lambda name=name: mention(name), stays=True, says=("turn off" if name in on else "turn on", "mention")) for name, about, whence in rows]
  at = next((n for n, one in enumerate(below) if one.group == "More"), len(below))
  return [*below[:at], *made, *below[at:]]

@command
def skills_(find=""):
  """See each skill, find one by what it is for, and turn it on or off"""
  had.front = [*lit(view.agent)]
  show("lists", "Skills", "Search skills by name or by what they are for", find)

@wrap("turn kinds")
def _(below): return {**below, **{word: ("Skills", "keyword", "how a kind of work is done, as its files say", "The skill {}") for word in ("skill", "skills")}}
