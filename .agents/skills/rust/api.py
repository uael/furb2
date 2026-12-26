#!/usr/bin/env python3
"""api.py CRATE [WORD]: each public item of a crate as its source declares it, in the version that Cargo.lock of this workspace names.

It reads the registry of cargo on this disk, so it needs no network and shows what the compiler sees. WORD is a regular expression."""
import os, pathlib, re, sys

if len(sys.argv) < 2: sys.exit(__doc__)
crate, word = sys.argv[1], re.compile(sys.argv[2] if len(sys.argv) > 2 else "")
root = pathlib.Path(__file__).resolve().parents[3]
versions = re.findall(rf'name = "{re.escape(crate)}"\nversion = "([^"]+)"', (root / "Cargo.lock").read_text())
home = pathlib.Path(os.environ.get("CARGO_HOME") or pathlib.Path.home() / ".cargo")
folders = [one for one in home.glob(f"registry/src/*/{crate}-[0-9]*") if not versions or one.name in {f"{crate}-{version}" for version in versions}]
if not folders: sys.exit(f"no source of {crate} {' or '.join(versions)} in the registry: run cargo fetch")
item = re.compile(r"^[ \t]*(?:pub (?:(?:const|async|unsafe|extern \"C\") )*(?:fn|struct|enum|trait|type|const|mod|use)\b|impl\b)[^{;]*", re.M)
for folder in sorted(folders):
  print(f"== {folder}")
  for path in sorted(folder.glob("src/**/*.rs")):
    text = path.read_text(errors="replace")
    for one in item.finditer(text):
      said = " ".join(one[0].split())
      if word.search(said): print(f"{path.relative_to(folder)}:{text.count(chr(10), 0, one.start()) + 1}: {said[:220]}")
