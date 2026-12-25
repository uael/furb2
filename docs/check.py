"""docs/check: each link, path, command and setting that a page names stands in the furb of now, and the README says how safe it is.

python3 -B docs/check.py    what is wrong, a line each. It first finds one planted fault of each kind, so silence means something."""
import pathlib, re, subprocess, sys

root = pathlib.Path(__file__).resolve().parents[1]
held = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=root, capture_output=True, text=True, check=True).stdout.split("\n")
code = "\n".join((root / path).read_text(errors="ignore") for path in held if re.match(r"(crates|kits)/.*\.(py|rs|toml)$", path) and (root / path).is_file())
KINDS = {  # what a page names, and whether it is there
  "link": (r"\]\((?!https?:|#)([^)#\s]+)|(?:src|srcset)=\"([^\"]+)", lambda page, word: (page.parent / word).exists()),
  "path": (r"`((?:crates|kits|check|docs|\.agents|\.github)/[\w./-]+)`", lambda page, word: (root / word).exists()),
  "command": (r"`/([a-z]+)`", lambda page, word: re.search(rf"[\"'/]{word}\b", code)),
  "program": (r"(?:`|\w \| )furb ([a-z]+)\b", lambda page, word: re.search(rf'"{word}"', code)),
  "setting": (r"`kits\.(\w+\.\w+)`", lambda page, word: f"[settings.{word.split('.')[1]}]" in ((root / "kits" / word.split(".")[0] / "kit.toml").read_text() if (root / "kits" / word.split(".")[0] / "kit.toml").exists() else "")),
}

def faults(page, text):
  for kind, (names, there) in KINDS.items():
    for found in re.finditer(names, text):
      word = next(filter(None, found.groups()))
      if not there(page, word): yield f"{page.relative_to(root)}:{text.count(chr(10), 0, found.start()) + 1}: no such {kind}: {word}"

if __name__ == "__main__":
  planted = "[x](none.md) `docs/none.md` `/nosuchword`\n`furb nosuchword` `kits.none.word`"
  if len(seen := [*faults(root / "README.md", planted)]) != len(KINDS): sys.exit(f"the check is blind: of {len(KINDS)} planted faults it sees {seen}")
  pages = [root / path for path in held if re.search(r"^(README|docs/.*|.*AGENTS|kits/[A-Z]+|\.agents/.*)\.md$", path)]
  bad = [one for page in pages for one in faults(page, page.read_text())]
  readme = (root / "README.md").read_text()
  bad += [f"README.md: it says no more: {word}" for word in ("asks for no approval", "container") if word not in readme]
  print(f"{len(pages)} pages, {len(bad)} faults", *bad, sep="\n")
  sys.exit(bool(bad))
