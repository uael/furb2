#!/usr/bin/env python3
"""What /import finds in the folder of the session: what works there already, what another program holds that furb can take over, and what was taken. It only reads.

stdin {"keys": {KEY: [value, file]}}   what the settings hold now that a proposal can change, and the file that gives each, "" for the default
stdout {"of": [programs], "works": [words], "found": [proposal], "left": [the same], "taken": [{id, title, at}], "asks": [words], "record": its path, "kept": what it holds}
A proposal is {id, title, brief, why, sets: [[key, value, place]], files: {path: [text of now or null, new text]}, diff, not: [words], sha}: exactly what its yes writes. sha stands for all of it.
The record stands in the home of furb and never in the project. It holds what an agent proposed, what the person left, and of what he took the text of before and after.
It runs on the python3 of the machine, 3.9 on macOS."""
import ast, difflib, glob, hashlib, json, os, pathlib, re, shlex, sys

PROGRAMS = (("Claude Code", ".claude CLAUDE.md CLAUDE.local.md"), ("Codex", ".codex"), ("Cursor", ".cursor .cursorrules"), ("Gemini CLI", ".gemini GEMINI.md"),
  ("GitHub Copilot", ".github/copilot-instructions.md .github/instructions"), ("opencode", ".opencode opencode.json opencode.jsonc"), ("Pi", ".pi"), ("Windsurf", ".windsurfrules .windsurf"))
READS = "GEMINI.md", ".cursorrules", ".windsurfrules", ".github/copilot-instructions.md", ".cursor/rules/*.mdc"  # instructions that furb reads once a setting names them
LONG = 6  # so many steps with a command make a skill that code does better


def text(path):
  try: return pathlib.Path(path).read_text(encoding="utf-8")
  except (OSError, UnicodeDecodeError): return ""


def loaded(path):
  """The JSON of a file as a dict, with the comments that some programs allow in it, and {} for none."""
  said = text(path)
  for one in said, re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda m: m[1] or "", said, flags=re.S):
    for form in one, re.sub(r'("(?:\\.|[^"\\])*")|,(?=\s*[}\]])', lambda m: m[1] or "", one):
      try: got = json.loads(form)
      except ValueError: continue
      return got if isinstance(got, dict) else {}
  return {}


def part(those, key):
  got = those.get(key) if isinstance(those, dict) else None
  return got if isinstance(got, dict) else {}


def many(n, word): return "%d %s" % (n, word if n == 1 else word[:-1] + "ies" if word[-1] == "y" else word + "s")


# Rules on what an agent may do.

def ruled():
  """Each rule as (do, tool, what it says, whether it is of this person alone), in the words of Claude Code, whichever program holds it."""
  for path, own in (".claude/settings.json", False), (".claude/settings.local.json", True), (".cursor/cli.json", False):
    for do, name in ("refuse", "deny"), ("ask", "ask"), ("run", "allow"):
      for one in part(loaded(path), "permissions").get(name) or []:
        if m := re.fullmatch(r"(\w+)(?:\((.*)\))?", str(one), re.S): yield do, {"Shell": "Bash"}.get(m[1], m[1]), m[2] or "", own
  for path in "opencode.json", "opencode.jsonc":
    for tool, said in part(loaded(path), "permission").items():
      for what, how in (said.items() if isinstance(said, dict) else [("*", said)]):
        if how in ("deny", "ask", "allow"): yield {"deny": "refuse", "ask": "ask", "allow": "run"}[how], {"bash": "Bash", "read": "Read"}.get(tool, tool), str(what), False
  for path in sorted(glob.glob(".codex/rules/*.rules")):
    try: calls = [one for one in ast.walk(ast.parse(text(path))) if isinstance(one, ast.Call) and getattr(one.func, "id", "") == "prefix_rule"]
    except SyntaxError: continue
    for one in calls:
      try: said = {word.arg: ast.literal_eval(word.value) for word in one.keywords}
      except ValueError: continue
      lines = [""]
      for word in said.get("pattern") or []: lines = [(line + " " + each).strip() for line in lines for each in (word if isinstance(word, list) else [word])]
      do = {"forbidden": "refuse", "prompt": "ask", "allow": "run"}.get(said.get("decision", "allow"))
      if do: yield from ((do, "Bash", line + " *", False) for line in lines if line)


def kept(path):
  """A pattern of files as the guard has it: a name in every folder, or one place."""
  path = re.sub(r"^\./|^/(?!/)|^(\*\*/)+", "", path)
  path = path[1:] if path[:2] == "//" else path
  return re.sub(r"(/\*\*?)+$", "", path).replace("**/", "*/")


def rules(value):
  """The rules on commands, for the guard. One that lets run matters only where the guard would ask."""
  asks, runs, keeps, no, own, every = [], [], [], [], False, None
  for do, tool, what, mine in ruled():
    words = re.sub(r"(:\*|\s+\*)$", "", what).strip()
    if tool == "Bash" and words in ("", "*"): every = do if do != "run" and every != "refuse" else every
    elif tool == "Bash": (runs if do == "run" else asks).append({"words": what.replace(":*", " *").strip() if do == "run" else words, "do": do})
    elif tool == "Read" and do == "refuse" and what[:1] != "!" and kept(what) not in ("", "*"): keeps.append(kept(what))
    elif do != "run": no.append("%s%s" % (tool, "(%s)" % what if what else ""))
    else: continue
    own = own or mine and do != "run"
  if not asks and not keeps and not every: return None
  asks.sort(key=lambda one: one["do"] != "refuse")
  now, held = value("kits.guard.rules", []), value("kits.guard.keeps", [])
  touched = lambda one: any(one["words"].startswith(rule["words"].split(" *")[0]) for rule in now if rule.get("do") != "run")
  new = [one for one in asks + [one for one in runs if every or touched(one)] if one not in now]
  new = [one for n, one in enumerate(new) if one not in new[:n]]
  more = [one for n, one in enumerate(keeps) if one not in held and one not in keeps[:n]]
  sets = ([["kits.guard.rules", new + now]] if new else []) + ([["kits.guard.keeps", held + more]] if more else [])
  if every and value("kits.guard.others", "run") != every: sets.append(["kits.guard.others", every])
  if value("kits.guard.on", False) is not True: sets.append(["kits.guard.on", True])
  why = "furb runs each command without asking. These hold some of them, as %s did here" % who("permissions")
  held_ = new + (now if value("kits.guard.on", False) is not True else [])  # what the change shows: the rules of the guard hold only from now on
  counts = [(sum(one["do"] == "refuse" for one in held_), "refuses", "command"), (sum(one["do"] == "ask" for one in held_), "asks before", "command"), (len(more), "keeps", "file")]
  return sets and dict(id="rules", title="Rules on commands", brief=", ".join("%s %s" % (verb, many(n, word)) for n, verb, word in counts if n) + " closed" * bool(more), why=why, sets=sets, own=own, no=["%s, which furb has no rule for" % one for one in dict.fromkeys(no)])


def who(what):
  """The program whose files say it."""
  if what == "permissions":
    if part(loaded(".claude/settings.json"), what) or part(loaded(".claude/settings.local.json"), what): return "Claude Code"
    return "Cursor" if part(loaded(".cursor/cli.json"), what) else "opencode" if part(loaded("opencode.json"), "permission") or part(loaded("opencode.jsonc"), "permission") else "Codex"
  return ""


# Servers of the Model Context Protocol.

def known():
  """How many servers stand where the kit mcp reads them itself."""
  return len(part(loaded(".mcp.json"), "mcpServers")) + len(set(re.findall(r"(?m)^\s*\[mcp_servers\.([^.\]]+)", text(".codex/config.toml"))))


def foreign():
  """The servers of the other files, as (name, what the setting holds of it or None, why not)."""
  for path, key in (".cursor/mcp.json", "mcpServers"), (".gemini/settings.json", "mcpServers"), (".vscode/mcp.json", "servers"), ("opencode.json", "mcp"), ("opencode.jsonc", "mcp"):
    for name, one in part(loaded(path), key).items():
      if not isinstance(one, dict) or one.get("enabled") is False or one.get("disabled"): continue
      command, url = one.get("command"), one.get("url") or one.get("httpUrl")
      words = [*(command if isinstance(command, list) else [command] if command else []), *(one.get("args") or [])]
      got = {"name": name, **({"url": url} if url else {"command": shlex.join(map(str, words)).replace("'${workspaceFolder}'", ".").replace("${workspaceFolder}", ".")})}
      given = {**(one.get("env") or one.get("environment") or {}), **(one.get("headers") or {})}
      for field, said in given.items():
        named = re.fullmatch(r"(?:Bearer )?(?:\$\{(?:env:)?(\w+)\}|\{env:(\w+)\}|\$(\w+))", str(said))
        if not named or len(given) > 1 or url and field.lower() != "authorization": yield name, None, "it takes more than furb can name, or a key stands in %s" % path; break
        got.update({"token": {"env": next(filter(None, named.groups()))}}, **({} if url else {"variable": field}))
      else: yield (name, got, "") if (url or words) and "${" not in str(got) else (name, None, "%s says it in words that only its program knows" % path)


def servers(value):
  those, now = list(foreign()), value("kits.mcp.servers", [])
  new, mcp = [], loaded(".mcp.json")
  for name, one, _ in those:
    if one and name not in [each.get("name") for each in now + new] and name not in part(mcp, "mcpServers"): new.append(one)
  sets = [["kits.mcp.servers", now + new]] if new else []
  if (known() or new) and value("kits.mcp.on", False) is not True: sets.append(["kits.mcp.on", True])
  why = "An agent then has each of their tools as a function." + " furb reads %s itself, and none of them starts before you say yes to it" % many(known(), "server") * bool(known())
  return sets and dict(id="servers", title="MCP servers", brief=", ".join([one["name"] for one in new] + [many(known(), "server") + " that furb reads itself"] * bool(known())), why=why, sets=sets, no=["%s: %s" % (name, no) for name, one, no in those if not one])


def instructions(value):
  """The files of instructions that only another program reads. One for some files alone is for an agent to judge."""
  if value("kits.memory.also", None) is None: return None
  now, those = value("kits.memory.also", []), [path for one in READS for path in sorted(glob.glob(one)) if path[-4:] != ".mdc" or re.search(r"(?m)^alwaysApply:\s*true", text(path)[:2000])]
  new = [path for path in those if path not in now and text(path).strip()]
  return new and dict(id="instructions", title="Project instructions", brief=", ".join(new), why="Each agent then reads %s beside AGENTS.md and CLAUDE.md" % " and ".join(new), sets=[["kits.memory.also", now + new]])


# What is the same for each proposal.

def shown(one):
  """What a value holds, as a line for each of its parts."""
  if isinstance(one, list): return [" ".join(filter(None, [each.get("do"), each.get("words"), each.get("why")])) if isinstance(each, dict) and "do" in each else ", ".join("%s %s" % (name, "from $" + said["env"] if isinstance(said, dict) and "env" in said else said) for name, said in each.items()) if isinstance(each, dict) else str(each) for each in one]
  return [{True: "on", False: "off"}.get(one, str(one)) if isinstance(one, bool) else json.dumps(one, ensure_ascii=False) if not isinstance(one, str) else one]


def whole(one, keys, folder):
  """A proposal with its places, its difference and its digest. What comes from a file of this person alone, or changes a list that his own file gives, goes into his own file for this folder: in the shared one all could read it."""
  mine = lambda key: keys.get(key, [None, ""])[1] not in ("", None) and os.path.realpath(os.path.expanduser(keys[key][1])) != os.path.join(folder, ".furb/furb.toml")
  here = one.pop("own", False) or any(isinstance(each[1], list) and mine(each[0]) for each in one["sets"])
  one["sets"] = [[*each[:2], each[2] if len(each) > 2 else "here" if here else "project"] for each in one["sets"]]
  one["files"] = {path: [text(path) if os.path.exists(path) else None, new] for path, new in one.get("files", {}).items()}
  turned = {key.rsplit(".", 1)[0] for key, value, _ in one["sets"] if key[-3:] == ".on" and value is True}
  lines = []
  for key, value, place in one["sets"]:
    was = keys.get(key, [None])[0]
    was, at = [] if was is None else shown(was), "%s in %s" % (key, ".furb/furb.toml" if place == "project" else "your own settings, for this folder")
    if key[-3:] == ".on": lines += ["= " + at, "%s > %s" % (*(was or ["off"]), *shown(value))]; continue
    rows = [row for row in difflib.ndiff(was, shown(value)) if row[0] != "?"]
    own = [row for row in rows if row[:2] == "  "] if key.rsplit(".", 1)[0] in turned and isinstance(value, list) else []  # what a kit holds from the start holds only from now on
    lines += ["@ " + at] + [row for row in rows if row not in own] + (["@ Rules of furb itself, which then hold too"] + ["+ " + row[2:] for row in own] if own else [])
  for path, (was, new) in one["files"].items():
    lines += ["@ %s%s" % (path, "" if was is not None else ", a new file")] + [row.rstrip("\n") for row in list(difflib.unified_diff((was or "").splitlines(), new.splitlines(), lineterm=""))[2:] if was is not None or row[:2] != "@@"]
  one["not"] = one.pop("no", one.get("not", []))
  one.setdefault("brief", one["why"])
  one["diff"] = "\n".join(lines)
  one["sha"] = hashlib.sha256(json.dumps([one["sets"], one["files"]], sort_keys=True).encode()).hexdigest()[:12]
  return one


def named(pattern): return sorted(glob.glob(pattern))


def skills(): return {pathlib.Path(path).parent.name: path for top in (".codex", ".claude", ".agents") for path in named(top + "/skills/*/SKILL.md")}


def judged():
  """What only an agent can take over, in a few words each."""
  hooks = [one for path in (".claude/settings.json", ".claude/settings.local.json") for those in part(loaded(path), "hooks").values() if isinstance(those, list) for one in those] + [one for those in part(loaded(".cursor/hooks.json"), "hooks").values() if isinstance(those, list) for one in those]
  long = [name for name, path in skills().items() if len(re.findall(r"(?m)^```(?:sh|bash|shell|console|zsh)", text(path))) >= LONG]
  some = [path for path in named(".cursor/rules/*.mdc") if not re.search(r"(?m)^alwaysApply:\s*true", text(path)[:2000])] + named(".github/instructions/*.instructions.md")
  whom = named(".claude/agents/*.md") + named(".opencode/agent*/*.md") + named(".cursor/agents/*.md")
  yield from (many(len(those), word) for those, word in ((hooks, "hook"), (long, "skill with many steps"), (some, "rule for some files"), (whom, "agent with a role")) if those and word != "skill with many steps")
  if long: yield "%s with many commands" % many(len(long), "skill")


def works(value):
  """What furb reads here with no change."""
  files = [path for path in ("AGENTS.md", "AGENTS.local.md", "CLAUDE.md", "CLAUDE.local.md") if os.path.exists(path)]
  if files: yield " and ".join(files) if len(files) < 3 else many(len(files), "file") + " of instructions"
  if skills(): yield many(len(skills()), "skill")
  if commands := named(".claude/commands/*.md"): yield many(len(commands), "command")
  if known() and value("kits.mcp.on", False) is True: yield many(known(), "server")


def main(asks):
  if "sessions" in asks:
    import session  # beside this file. What it lists is asked for by the window alone
    return session.main({"most": asks["sessions"]})
  keys, folder = asks.get("keys", {}), os.path.realpath(".")
  value = lambda key, none: none if keys.get(key, [None])[0] is None else keys[key][0]
  home = pathlib.Path(os.environ["FURB_SESSION"]).parents[1] if os.environ.get("FURB_SESSION") else pathlib.Path(os.environ["TMPDIR"]).parents[3]
  record = home / "imports" / (hashlib.sha256(folder.encode()).hexdigest()[:16] + ".json")
  kept_ = {"folder": folder, "proposed": {}, "left": [], "taken": {}, **loaded(record)}
  proposed = [dict(one, id=id, files=one["files"], sets=[list(each) for each in one["sets"]]) for id, one in kept_["proposed"].items()]
  every = [whole(one, keys, folder) for one in [rules(value), servers(value), instructions(value), *proposed] if one]
  every = [one for one in every if one["diff"] and (one["sets"] or any(was != new for was, new in one["files"].values()))]
  return {"of": [name for name, places in PROGRAMS if any(map(os.path.exists, places.split()))], "works": list(works(value)), "found": [one for one in every if one["id"] not in kept_["left"]],
    "left": [one for one in every if one["id"] in kept_["left"]], "taken": [{"id": id, "title": one["title"], "at": one["at"]} for id, one in kept_["taken"].items()],
    "asks": list(judged()), "record": str(record), "kept": kept_, "base": hashlib.sha256(text(record).encode()).hexdigest() if record.exists() else None}


if __name__ == "__main__":
  try: got = main(json.load(sys.stdin))
  except (OSError, ValueError, KeyError) as no: got = {"why": "%s: %s" % (type(no).__name__, no)}
  print(json.dumps(got))
