import kills, subprocess, sys

def outside(s):
  """A check that ran in a hook of git committed into the branch that it judged, since git names that repository to all that it starts."""
  own = s.folder / "own"
  git = lambda *words: subprocess.run(["git", "-c", "user.name=ada", "-c", "user.email=ada@example.com", "-c", "commit.gpgsign=false", *words], cwd=own, capture_output=True, text=True, check=True).stdout
  own.mkdir(); (own / "mine").write_text("mine\n")
  git("init", "-q"); git("add", "mine"); git("commit", "-qm", "mine")
  seen = lambda: [git(*words) for words in (("log", "--all", "--oneline"), ("ls-files", "-s"), ("status", "--short"), ("config", "--local", "--list"))]
  was, hook = seen(), {**os.environ, "GIT_DIR": str(own / ".git"), "GIT_INDEX_FILE": str(own / ".git/index")}
  for words in ("xtask/check/breaks.py", "look"), ("kits/store/try.py",), ("xtask/check/orders.py", "1", "7"):
    python = ["uv", "run", "-q", "--no-project", "-p", "3.15", "python"] if "orders" in words[0] else [sys.executable]
    ran = subprocess.run([*python, "-B", *words], cwd=kills.ROOT, env=hook, capture_output=True, text=True, timeout=100)
    law(seen() == was, f"{words[0]} changed the repository that git named to it:", *seen())
    law(not ran.returncode, words[0], "fails in a hook:", (ran.stdout + ran.stderr)[-600:])
