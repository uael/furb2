"""lines.py: how many lines of Rust and of Python ship outside of the kits, for the walls that only the owner moves. size.py tells them for a tree, and land.py refuses what adds to them above both the wall and what main holds."""
# /// script
# requires-python = ">=3.9"
# [tool.furb]  # no check: size.py plants the texts that judge this count
# ///
import io, pathlib, re, subprocess, tarfile

WIDE = 140
MAC, PHONE = "Rust of furb-macos", "Rust of furb-ios"
ALLOWED = {"Rust": 15_600, MAC: 1_400, PHONE: 800, "Python": 8_000}  # the owner alone moves these, and from here they only fall. Each has its own, so what goes from one language into the other, or into the window of macOS or of the iPhone, is no cut
TEXTS = {"text/engine.py": 16_000, "interpreter/kernel.py": 8_000, "agent.py": 4_000, "AGENTS.md": 8_000, "SKILL.md": 24_000, "kits/README.md": 14_200}  # the most signs of each file, whole, four to a token: skills.py tells one that has more, and land.py refuses what adds to it. size.py counts the tokens of the first three. That of the kits has 2,500 words by its criterion
WHOLE, BYTES, NO_TEXT = 500_000, 3.37, (".png", ".webp", ".m4a")  # the most tokens of all text files together, and the bytes that land.py takes for one
DOC = re.compile(r"//(!|/(?!/))")  # rustc takes four slashes for a plain comment

def split(name, text):
  """The lines of a Rust file as (those that ship, those of tests, those of documentation that ship). An item under #[cfg(test)] ends at its own indent, as rustfmt writes it."""
  counts, until = [0, 0, 0], None
  whole = {"tests", "benches", "examples"} & set(pathlib.Path(name).parts) or "#![cfg(test)]" in text.splitlines()
  for line in text.splitlines():
    bare = line.strip()
    indent = len(line) - len(line.lstrip())
    if until is None and bare == "#[cfg(test)]": until = indent
    counts[1 if whole or until is not None else 2 if DOC.match(bare) else 0] += 1 + (len(line) > WIDE)
    if bare and indent == until and bare[0] != "#" and bare[-1] in ";,}": until = None
  return counts

def ships(name, text):
  """The lines of a file that ship, by their language: all in crates/ but tests. A kit is no part of the core, and checks and tools stand in xtask."""
  if not name.startswith("crates/"): return {}
  if name.endswith(".rs"): return {MAC if name.startswith("crates/furb-macos/") else PHONE if name.startswith("crates/furb-ios/") else "Rust": split(name, text)[0]}
  if name.endswith(".py") and "/tests/" not in name: return {"Python": sum(1 + (len(line) > WIDE) for line in text.splitlines())}
  return {}

def total(files):
  """What all these files hold of each language."""
  found = [ships(name, text) for name, text in files.items()]
  return {kind: sum(one.get(kind, 0) for one in found) for kind in ALLOWED}

def held(commit, root):
  """What a commit holds of each language, read by one call of git: one for each file took 30 s on a busy machine. Nobody writes this count down: two cuts at once met in the one line that held it, and a count of an older base refused each landing."""
  whole = subprocess.run(["git", "archive", "--format=tar", commit, "crates"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
  if whole.returncode: return total({})
  with tarfile.open(fileobj=io.BytesIO(whole.stdout)) as tar: return total({one.name: tar.extractfile(one).read().decode() for one in tar if one.isfile() and one.name.endswith((".rs", ".py"))})

if __name__ == "__main__":  # what a change costs, and the lines that a word less makes one
  root = pathlib.Path(__file__).resolve().parents[2]
  names = subprocess.run(["git", "ls-files", "crates"], cwd=root, capture_output=True, text=True, check=True).stdout.split("\n")
  files = {name: (root / name).read_text() for name in names if name.endswith((".rs", ".py")) and (root / name).is_file()}
  print("here", total(files), "main", held("origin/main", root), "at most", ALLOWED)
  for name, text in files.items():
    if ships(name, text).get("Python"): print(*[f"{name}:{n} has {len(line)} signs: {line.strip()[:90]}" for n, line in enumerate(text.splitlines(), 1) if WIDE < len(line) <= WIDE + 8], sep="\n", end="\n" * any(WIDE < len(line) <= WIDE + 8 for line in text.splitlines()))
