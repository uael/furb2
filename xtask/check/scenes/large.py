WORDS = '''await make_kit("longs", window="""@command
def longs(): emit("fill", " ".join(f"word{n}" for n in range(5000)))""")
say("It is " + "ready")'''
PLANT = '@wrap("foot")\ndef _(below):\n  for _ in range(4000): sum(range(1000))\n  return below\n'

def large(w):
  """A key in a draft of 5,000 words, and one while the files of a folder of 100,000 are listed, each costs what one image of the screen leaves."""
  import judged, subprocess, sys
  bound = 200 if sys.platform == "darwin" else 400  # there it is time, and a machine of GitHub takes up to twice as long
  files = "".join(f"part{n // 1000}/file{n % 1000}.txt\n" for n in range(100_000))
  git = lambda *of, said="": subprocess.run(["git", *of], cwd=w.room, input=said, text=True, check=True)
  git("init", "-q"); git("update-index", "--index-info", said="".join(f"100644 {'1' * 40}\t{path}\n" for path in files.splitlines())); git("update-index", "--skip-worktree", "--stdin", said=files)  # git knows them all, and none is written
  def costs(words, sees):
    spent = []
    for n, sign in enumerate(words, 1):
      w.rest(0.4); was = judged.work(w.pid); w.type(sign); w.until(sees(words[:n])); w.rest(0.1); spent.append(judged.work(w.pid) - was)
    return sorted(spent)
  w.until("to main +script"); w.type("go\r"); w.until(r"(?m)^ +It is ready"); w.until("Done")
  w.type("@file"); w.until(r"part\d+/file\d+\.txt", 60); took = costs("7777", lambda said: f"@file{said}")
  assert took[len(took) // 2] < bound, f"a key over the files took {took} million instructions"
  w.type("\x1b"); w.rest(0.5); w.type("\x15"); w.type("/longs\r"); w.until("word4999"); took = costs("abcdefg", lambda said: f"word4999{said}")
  assert took[len(took) // 2] < bound, f"a key in the long draft took {took} million instructions"
