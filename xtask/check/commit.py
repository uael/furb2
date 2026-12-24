"""commit.py: what git calls after each commit. It sends the commit to origin beside the work, once public.py finds nothing private in it, and says at once what the quick checks find wrong in it.

It refuses nothing: the commit stands, and the next one repairs it. What an earlier commit of this working copy was told already is named in one line. A push that failed is told at the next commit, which carries it. xtask/check/all.py puts the hook in its place."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb]  # no check: git calls it
# ///
import os, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for name in [name for name in os.environ if name[:4] == "GIT_"]: del os.environ[name]  # git names this repository to its hook, and a check that makes one of its own would commit here
PUSH = 'python3 -B xtask/check/public.py HEAD > "$0.new" 2>&1 && git push -q origin HEAD > "$0.new" 2>&1 < /dev/null && : > "$0.new"; mv "$0.new" "$0"'  # what strangers may not read stays here, and GitHub also speaks of a push that went through

def main():
  branch = subprocess.run(["git", "branch", "--show-current"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
  log = ROOT / "target/push.log"
  log.parent.mkdir(exist_ok=True)
  if log.exists() and (why := log.read_text().strip()): print(f"the push of the commit before failed, and this one carries it: {why[-600:]}")
  own = os.environ.get("SSH_AUTH_SOCK", "")  # it can name a socket that is gone, while the agent of macOS lives
  if sys.platform == "darwin" and not os.path.exists(own): own = subprocess.run(["launchctl", "getenv", "SSH_AUTH_SOCK"], capture_output=True, text=True).stdout.strip()
  if branch: subprocess.Popen(["sh", "-c", PUSH, log], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env={**os.environ, "SSH_AUTH_SOCK": own})
  got = subprocess.run([sys.executable, "-B", "xtask/check/all.py", "--quick"], cwd=ROOT, capture_output=True, text=True)
  told, known = [], ROOT / "target/quick.txt"
  before = known.read_text().splitlines() if known.exists() else []
  for part in re.split(r"(?m)^(?=\S)", got.stdout + got.stderr):
    if ": holds (" in part or part.startswith("held before") or not part.strip(): continue
    name, lines = part.split(":")[0], part.rstrip().splitlines()
    new = [line for line in lines[1:] if f"{name}:{line}" not in before] if len(lines) > 1 else lines
    print("\n".join([lines[0], *new[:20]]) if new and before else f"{name} fails as before this commit: cargo xtask check {name}")
    told += [f"{name}:{line}" for line in lines]
  known.write_text("\n".join(told or ["all held"]))

if __name__ == "__main__": main()
