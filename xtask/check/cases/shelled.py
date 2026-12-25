import pty, shutil, subprocess

def shelled(s):
  """A script could not say in which form it wants its answer, a question of a run ended the work that was paid for, though somebody sat there, and nobody could read from a shell what an agent did."""
  words = s.folder / "h/kits/scripted/words"
  def furb(*said, code=0, env={}):
    got = subprocess.run([s.program, *said], cwd=s.work, env=s.env | env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    law(got.returncode == code, "furb", *said, "ends with", got.returncode, got.stdout, got.stderr[-900:])
    return (got.stderr if code else got.stdout).strip()
  words.write_text("""await bash('echo a red door | tr a-z A-Z')
try: answer('There are 42')
except Refused: answer({'n': 42})""")
  law(json.loads(furb("ask", "--type", "dict[str, int]", "how many?")) == {"n": 42}, "the answer has another form")
  furb("ask", "--type", "nosuch", "how many?", code=1)
  law(furb("ask", "how many?") == "There are 42", "after a wrong type it answers no more")
  bash = next(f"bash{row}" for row, said in s.rows("select row, said from entry where kind = 'bash' and cause > 0") if "a red door" in said)
  got = subprocess.run([s.program, "say"], cwd=s.work, env=s.env, input="/run 40 + 2", capture_output=True, text=True, timeout=60)
  law(got.stdout.strip() == "42", "a command that comes by a pipe alone gives", got.stdout, got.stderr[-900:])
  law("how many?" in (past := furb("log")) and "There are 42" in past, "its past is", past[-900:])
  law(furb("log", "main", bash) == "A RED DOOR", bash, "gave", furb("log", "main", bash))
  law("nobody" in furb("log", "nobody", code=1), "one that is not there has a past")
  (built := s.folder / "0.1.0-0123abcde").mkdir()
  law(furb("--version", env={"FURB_ROOT": str(built)}).endswith(" (0123abcde)") and str(s.folder.resolve()) in furb("-V"), "the version is", furb("-V"))
  home = s.folder.parents[2] / f"furb-{os.getpid()}t"  # a session of a run has a longer name, and the path of its socket has a bound
  shutil.copytree(s.folder / "h", home, ignore=shutil.ignore_patterns("sessions", "*.part", "*.new"))
  (home / "kits/scripted/words").write_text("answer(f\"{await ask(int, 'How many doors?', '@people')} doors\")")
  ours, theirs = pty.openpty()
  try:
    run = subprocess.Popen([s.program, "run", "go"], cwd=s.work, env=s.env | {"FURB_HOME": str(home)}, stdin=theirs, stdout=subprocess.PIPE, stderr=theirs, text=True)
    os.write(ours, b"many\n7\n")
    law((out := run.communicate(timeout=90)[0].strip()) == "7 doors" and run.returncode == 0, "at a terminal the run ends with", run.returncode, out, os.read(ours, 9000).decode()[-900:])
  finally: run.kill(); os.close(ours); os.close(theirs); shutil.rmtree(home, ignore_errors=True)
