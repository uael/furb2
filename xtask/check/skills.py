"""skills: is each thing that a skill or AGENTS.md names still there? Who follows a name that is gone loses more than who had no skill.

  python3 -B xtask/check/skills.py            each skill of .agents/skills and of a kit, and the AGENTS.md of each folder. The control is planted at each run

- gone: a path of this repository that does not stand. A name in capitals, as kits/NAME, is a place to fill, and a line with `open:` tells what is not there yet.
- option: a word such as `--plant` behind a program of this repository that this program does not know.
- unasked: a name behind `xtask check` that no check has.
- unknown: a name behind `skill` or `the skill`, or in a table as `design-<part>`, that no skill has.
- late: a description that does not say when to load it, as "Use when" or "Use before". An agent reads that line alone before it decides.
- own: a path of one machine, or an address of a person. The repository is public.
- no decision: a folder at the top that the section "Where each part stands" of the skill design-work does not name.
- twice: a sentence of 11 words or more that stands word for word in two of these texts. One of them changes later, and then they differ.
- long: a skill of more than 6,000 tokens by a guess of four signs each, and an AGENTS.md of more than 2,000, since who opens one file there reads all of it.
  A description of more than 60 tokens, since each agent reads all of them at its start.
- heavy: an expert of .furb/furb.toml that would begin with more than 65,000 tokens. That leaves 25,000 of his 90,000 to the files of a person."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.skills]
# when = "commit"
# ///
import os, sys
if sys.version_info < (3, 11): os.execvp("uv", ["uv", "run", "-q", "--no-project", "-p", "3.14", "python", "-B", __file__, *sys.argv[1:]])
import pathlib, re, subprocess, tomllib

ROOT = pathlib.Path(__file__).resolve().parents[2]
TOPS = "check|crates|kits|text(?!/(?:event-stream|plain|html)\\b)|window|interpreter|bench|xtask|\\.agents|\\.github|\\.cargo"
PATH = re.compile(rf"(?<![\w/$~.:>-])(?!\S*…)((?:{TOPS})/[\w./*-]*\w)")  # one that ends in … is an example of a cut text

def names(files): return {path.split("/")[-2] for path in files if path.endswith("/SKILL.md")}

def checks():
  """The names that `cargo xtask check` knows: what cargo proves itself, and what each head says."""
  heads = [*(ROOT / "xtask/check").glob("*.py"), *(ROOT / "kits").glob("*/try*.py")]
  return {"lint", "docs", "tests", *(name for one in heads for name in re.findall(r"(?m)^# \[tool\.furb\.([\w-]+)\]", one.read_text()))}

def wrong(path, text, files, skills):
  """Each fault of one text."""
  found = []
  stands = lambda one: any(re.fullmatch(re.escape(one).replace(r"\*", "[^/]+") + "(/.*)?", file) for file in files)
  prose = "\n".join(line for line in re.sub(r"https?://\S+", "", text).split("\n") if "| open: " not in line)
  for one in dict.fromkeys(PATH.findall(prose)):
    if not re.search(r"\b[A-Z]{3,}\b", one.removesuffix("/SKILL.md")) and not stands(one.rstrip(".")): found.append(f"gone: {one}")
  for one, words in re.findall(r"((?:xtask|\.agents|kits)/[\w./-]+\.py)\b([^`\n;|&]*)", prose):
    for option in re.findall(r"(?<![\w-])--[a-z][a-z-]+", words.split(" -- ")[0]):
      if (ROOT / one).is_file() and option not in (ROOT / one).read_text(): found.append(f"option: {one} knows no {option}")
  for one in dict.fromkeys(re.findall(r"(?:[Tt]he )?[Ss]kills? `([\w-]+)`", prose) + re.findall(r"`(design-[a-z-]+)`", prose) + re.findall(r"""\bskill\(["']([\w-]+)["']\)""", prose)):
    if one not in skills: found.append(f"unknown: the skill {one}")
  for one in re.findall(r"(?:\bxtask |`)check((?: [a-z][\w:,!-]*)+)", prose):
    found += [f"unasked: cargo xtask check knows no {name}" for name in {word.partition(":")[0] for word in one.split()} - checks()]
  if own := re.search(r"/Users/\w+|/home/\w+|~/src/|[\w.]+@[\w-]+\.(?:com|org|net)\b", prose): found.append(f"own: {own[0]}")
  if path.endswith("/SKILL.md"):
    said = re.search(r"(?m)^description: (.*)", text)
    if not said or not re.match(r"[\"']?Use (when|before|for|on)\b", said[1]): found.append("late: its description does not begin with Use when or Use before")
    if said and len(said[1]) > 330: found.append(f"long: its description has {len(said[1])} signs, and 330 at most")
  if len(text) > (8000 if path.endswith("AGENTS.md") else 24000): found.append(f"long: about {len(text) // 4} tokens. Bring it to {(8000 if path.endswith('AGENTS.md') else 24000) // 5:,}, so that the next lines have room")
  return found

BASE, LIST, SIGNS, MOST = 13_500, 10_500, 3.1, 65_000  # tokens of the text of furb and characters of the list of skills, then characters in a token of these texts: kits/compact/AGENTS.md says how they were measured

def begins(expert, sizes):
  """About how many tokens an expert reads before his first step: furb, the AGENTS.md of the top, the list of skills and those of his craft."""
  return round(BASE + (sizes["AGENTS.md"] + LIST + sum(sizes[name] for name in expert.get("skills", []) if name in sizes)) / SIGNS)

def twice(texts):
  """Each sentence that two texts say in the same words, with the texts. What only leads to a skill may stand in each text that needs it."""
  found = {}
  for path, text in texts.items():
    for one in re.split(r"(?<=[.;!?])\s+|\n|\s\|\s", re.sub(r"(?ms)^```.*?^```$", "", text)):
      one = " ".join(one.strip(" -*#|>.").split())
      if len(re.findall(r"\w+", one)) > 10 and "in the skill `" not in one: found.setdefault(one, {})[path] = 1
  return {one: [*paths] for one, paths in found.items() if len(paths) > 1}

def undecided(files):
  """Each folder at the top that no decision names."""
  section = (ROOT / ".agents/skills/design-work/SKILL.md").read_text().partition("## Where each part stands")[2].partition("\n## ")[0]
  return sorted({file.split("/")[0] for file in files if "/" in file and file[0] != "."} - {*re.findall(r"`([\w-]+)/`", section)})

def main():
  files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
  files = [file for file in files if file and (ROOT / file).exists()]
  skills, bad = names(files), 0
  plant = "---\nname: x\ndescription: All about x.\n---\nRun `check/none.py`, then `xtask/check/size.py --nothing` by the skill `nobody` and `check nothing`, in ~/src/x.\n" + "x" * 24000
  if len(wrong(".agents/skills/x/SKILL.md", plant, files, skills)) != 7: sys.exit("NOT SEEN: a planted text with seven faults")
  if seen := wrong(".agents/skills/x/SKILL.md", "---\nname: x\ndescription: Use when x.\n---\nRun `xtask/check/size.py --since main` of kits/NAME by the skill `rust`, then `cargo xtask check walks window:mouse`.\n", files, skills): sys.exit(f"FAULT: a good text is refused: {seen}")
  if undecided([*files, "planted/x"]) != [*undecided(files), "planted"]: sys.exit("NOT SEEN: a planted folder at the top")
  for name in undecided(files): bad += 1; print(f"FAULT {name}/: no decision: say in .agents/skills/design-work/SKILL.md, \"Where each part stands\", why it stands at the top and inside no other folder")
  texts = [file for file in files if file.rsplit("/", 1)[-1] in ("AGENTS.md", "SKILL.md")]
  for path in texts:
    for fault in wrong(path, (ROOT / path).read_text(), files, skills): bad += 1; print(f"FAULT {path}: {fault}")
  said, rule = {path: (ROOT / path).read_text() for path in texts}, "Who plants a sentence in two texts finds out here that one of them has to go."
  if [*twice({"a": f"# A\n- {rule} More.", "b": f"| x | {rule} |", "c": "Who plants nothing."}).values()] != [["a", "b"]]: sys.exit("NOT SEEN: a planted sentence in two texts")
  for one, paths in twice(said).items(): bad += 1; print(f"FAULT {paths[0]}: twice: {', '.join(paths[1:])} says it too: {one[:120]}. Keep it where all who need it read it, and drop the other")
  sizes = {path.split("/")[-2] if path.endswith("/SKILL.md") else path: len((ROOT / path).read_text()) for path in texts}
  starts = {one["name"]: begins(one, sizes) for one in tomllib.loads((ROOT / ".furb/furb.toml").read_text())["kits"]["team"]["experts"]}
  if begins({"skills": [name for name in sizes if "." not in name]}, sizes) <= MOST: sys.exit("NOT SEEN: an expert who begins with each skill")
  for name in [name for name, size in starts.items() if size > MOST]: bad += 1; print(f"FAULT .furb/furb.toml: heavy: {name} begins with {starts[name]:,} tokens, and {MOST:,} at most. Take a skill from him that his work seldom needs, or make one shorter")
  most = max(starts, key=starts.get)
  print(f"{len(texts)} texts, {len(starts)} experts, of whom {most} begins with the most, {starts[most]:,} tokens, {bad} faults")
  return bad

if __name__ == "__main__": sys.exit(bool(main()))
