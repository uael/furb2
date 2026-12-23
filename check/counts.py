"""counts.py: what each path of furb takes from the global allocator, and the lines of furb that take it.

  cargo xtask check counts             each path against its bound
  uv run check/counts.py key call      these paths alone, each with the lines that take the most

The bounds stand in the tests that it runs. It exits 1 when one does not hold."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.counts]
# when = "change"
# reads = ["crates", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml", ".cargo", "text", "interpreter", "kits", "window"]
# ///
import fcntl, os, re, subprocess, sys
from kills import ROOT, TMP

PATHS = {"message": "a_message", "call": "a_step_with_an_call", "key": "a_key", "open": "an_open"}

def main(names):
  if wrong := [name for name in names if name not in PATHS]: sys.exit(f"no path is named {', '.join(wrong)}: take {', '.join(PATHS)}")
  if names: os.environ["FURB_TRACE"] = "1"
  with open(TMP / "furb-v2-build.lock", "a") as lock:  # each working copy of this repository builds in turn
    fcntl.flock(lock, fcntl.LOCK_EX)
    got = subprocess.run(["cargo", "test", "-j", "4", "-p", "furb-session", "-p", "furb-window", "--", "--nocapture", "--test-threads", "1", *(f"counts::{PATHS[name]}" for name in names or PATHS)], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
  told = re.findall(rf"(?m)(?:^|\.\.\. )( *(?:{'|'.join(PATHS)})\b.* calls.*)$", got.stdout)
  print(*told, sep="\n")
  missing = {name for name in names or PATHS if not any(line.split(":")[0].strip() == name for line in told)}
  if got.returncode or missing: print(got.stdout[-1500:], f"FAULT not counted: {sorted(missing)}" if missing else "", sep="\n")
  return bool(got.returncode or missing)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
