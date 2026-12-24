import pathlib, subprocess, sys, time

WORDS = 'await bash("echo two > a")\nsay("it is written")'
PLANT = pathlib.Path(sys._getframe().f_code.co_filename).resolve().parents[3] / "kits/rewind", "return below or not a.by and", "return below or False and"

def quiets(w):
  """While furb keeps the files after an answer, which takes seconds here, the foot says that the work is done and counts nothing that he did not ask for."""
  (w.base / "room/a").write_text("one\n")
  subprocess.run("git init -q && git add a && git config filter.slow.clean 'sleep 4; cat' && mkdir -p .git/info && echo 'a filter=slow' > .git/info/attributes", shell=True, cwd=w.base / "room", check=True)
  w.until("to main +script"); w.type("go\r"); w.until(r"(?m)^ +it is written"); w.rest(1.5)  # with the copy counted, Done comes only after it
  end = time.monotonic() + 3
  while time.monotonic() < end:
    foot = w.rest(0.2).rstrip().split("\n")[-1]
    assert "Running" not in foot, foot
