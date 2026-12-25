import re, statistics, subprocess
WORDS = 'say("They are here.")'
PLANT = """@complete("@")
def _(so): return [[p, "", "", "file"] for p in reversed(look(paths=so))]
_.sorts = True
"""

def letters(w):
  """In a folder of 100,000 files the nearest of all files with one name stands first behind `@`, and the list follows each letter within a tenth of a second."""
  w.resize(66, 40); w.until("Describe a task")
  words = "quartz", "velvet"  # what fits one letter more lies one folder deeper, so no answer to the letters before it holds the first row
  row = lambda word, n: "s/" * (n - 1) + word[:n]
  same = [at + "config.rs" for at in ("", "a/", "a/b/", "a/b/c/")]
  files = [*same, *(f"{row(word, n)}{i:03}" for word in words for n in range(1, 7) for i in range(120)), *(f"part{n % 97}/unit{n % 1009}/item{n}.rs" for n in range(100_000))]
  git = lambda *of, said="": subprocess.run(["git", *of], cwd=w.room, input=said, text=True, check=True)
  git("init", "-q"); git("update-index", "--index-info", said="".join(f"100644 {'1' * 40}\t{path}\n" for path in files)); git("update-index", "--skip-worktree", "--stdin", said="\n".join(files))  # git knows them all, and none is written
  w.type("@config.rs"); w.until("(?s)" + r"\W*\n.*".join(f"≡ {re.escape(path)}" for path in same)); w.type("\x15"); w.until("Describe a task")
  took = []
  for word in words:
    w.type("@")
    for n in range(1, 7): w.rest(0.3); w.type(word[n - 1]); took.append(w.until(rf"(?m)^\W*≡ {row(word, n)}000\W*$"))
    w.type("\x15"); w.until("Describe a task")
  assert statistics.median(took) < 0.1, f"the list came {[round(one * 1000) for one in took]} ms after each letter"
