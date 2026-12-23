"""skills: is each thing that a skill or AGENTS.md names still there? Who follows a name that is gone loses more than who had no skill.

  python3 -B check/skills.py            each skill of .agents/skills and of a kit, and the AGENTS.md of each folder. The control is planted at each run

- gone: a path of this repository that does not stand. A name in capitals, as kits/NAME, is a place to fill, and a line with `open:` tells what is not there yet.
- option: a word such as `--plant` behind a program of this repository that this program does not know.
- unasked: a name behind `xtask check` that no check has.
- unknown: a name behind `skill` or `the skill`, or in a table as `design-<part>`, that no skill has.
- late: a description that does not say when to load it, as "Use when" or "Use before". An agent reads that line alone before it decides.
- own: a path of one machine, or an address of a person. The repository is public.
- long: a skill of more than 6,000 tokens by a guess of four signs each, and an AGENTS.md below the top of more than 2,000, since who opens one file there reads all of it.
  A description of more than 60 tokens, since each agent reads all of them at its start."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.skills]
# when = "commit"
# ///
import pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOPS = "check|crates|kits|text|window|interpreter|bench|xtask|\\.agents|\\.github|\\.cargo"
PATH = re.compile(rf"(?<![\w/$~.:>-])(?!\S*…)((?:{TOPS})/[\w./*-]*\w)")  # one that ends in … is an example of a cut text

def names(files): return {path.split("/")[-2] for path in files if path.endswith("/SKILL.md")}

def checks():
  """The names that `cargo xtask check` knows: what cargo proves itself, and what each head says."""
  heads = [*(ROOT / "check").glob("*.py"), *(ROOT / "kits").glob("*/try*.py")]
  return {"lint", "docs", "tests", *(name for one in heads for name in re.findall(r"(?m)^# \[tool\.furb\.([\w-]+)\]", one.read_text()))}

def wrong(path, text, files, skills):
  """Each fault of one text."""
  found, folder = [], path.rsplit("/", 1)[0] if "/" in path else ""
  stands = lambda one: any(re.fullmatch(re.escape(one).replace(r"\*", "[^/]+") + "(/.*)?", file) for file in files)
  prose = "\n".join(line for line in re.sub(r"https?://\S+", "", text).split("\n") if "| open: " not in line)
  for one in dict.fromkeys(PATH.findall(prose)):
    if not re.search(r"\b[A-Z]{3,}\b", one.removesuffix("/SKILL.md")) and not stands(one.rstrip(".")): found.append(f"gone: {one}")
  for one, words in re.findall(r"((?:check|bench|\.agents|kits)/[\w./-]+\.py)\b([^`\n;|&]*)", prose):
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
  if len(text) > (8000 if folder and path.endswith("AGENTS.md") else 24000): found.append(f"long: about {len(text) // 4} tokens")
  return found

def main():
  files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
  files = [file for file in files if file and (ROOT / file).exists()]
  skills, bad = names(files), 0
  plant = "---\nname: x\ndescription: All about x.\n---\nRun `check/none.py`, then `check/size.py --nothing` by the skill `nobody` and `check nothing`, in ~/src/x.\n" + "x" * 24000
  if len(wrong(".agents/skills/x/SKILL.md", plant, files, skills)) != 7: sys.exit("NOT SEEN: a planted text with seven faults")
  if seen := wrong(".agents/skills/x/SKILL.md", "---\nname: x\ndescription: Use when x.\n---\nRun `check/size.py --since main` of kits/NAME by the skill `rust`, then `cargo xtask check walks window:mouse`.\n", files, skills): sys.exit(f"FAULT: a good text is refused: {seen}")
  texts = [file for file in files if file.rsplit("/", 1)[-1] in ("AGENTS.md", "SKILL.md")]
  for path in texts:
    for fault in wrong(path, (ROOT / path).read_text(), files, skills): bad += 1; print(f"FAULT {path}: {fault}")
  print(f"{len(texts)} texts, {bad} faults")
  return bad

if __name__ == "__main__": sys.exit(bool(main()))
