"""all.py [NAME..]: `cargo xtask check` for the programs that still call this name. A new check is a new file with a head: see xtask/src/check.rs."""
# /// script
# [tool.furb]  # no check: a person or a program calls it
# ///
import os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if __name__ == "__main__":
  os.chdir(ROOT)
  os.execvp("cargo", ["cargo", "xtask", "check", *(sys.argv[1:] or ["--all"])])
# land.py of a main from before `cargo xtask` asks for the names
LANES = [[(line.split()[0], None) for line in subprocess.run(["cargo", "xtask", "check", "--list"], cwd=ROOT, stdout=subprocess.PIPE, text=True, check=True).stdout.splitlines()]]
