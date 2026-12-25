import shutil, signal, sqlite3, subprocess

def cutask(s):
  """The link of a run was cut while its agent asked a person, so the run never read the question, and waited for an answer to what it had not shown."""
  home = s.folder.parents[2] / f"furb-{os.getpid()}q"  # a session of a run has a longer name, and the path of its socket has a bound
  shutil.copytree(s.folder / "h", home, ignore=shutil.ignore_patterns("sessions", "*.part", "*.new"))
  env = s.env | {"FURB_HOME": str(home)}
  (home / "kits/scripted/words").write_text("""if me.name == 'kid': answer('blue')
else:
  kid = await start_agent('kid', first_programs=["await bash('until [ -e go ]; do sleep 0.1; done')\\nawait ask(str, 'Which color?', '@people')"])
  answer(await ask(str, 'go on', kid))""")
  run = subprocess.Popen([s.program, "run", "go"], cwd=s.work, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
  other = None
  def held(kind):
    logs = [*(home / "sessions").glob("*/kid/log")]
    if not logs: return False
    db = sqlite3.connect(f"file:{logs[0]}?mode=ro", uri=True)
    try: return db.execute("select count(*) from entry where kind = ? and cause > 0", [kind]).fetchone()[0]
    except sqlite3.OperationalError: return False
    finally: db.close()
  try:
    s.until("the command", 60, lambda: held("bash"))
    run.send_signal(signal.SIGSTOP)
    place = next((home / "sessions").glob("*/main")).parent
    words = ["serve", str(s.work.resolve()), place.name.rsplit("-", 1)[1]]
    law(not subprocess.run(["pkill", "-KILL", "-f", " ".join(words)]).returncode, "no daemon of the run is found by", words, subprocess.run(["pgrep", "-fl", "serve"], capture_output=True, text=True).stdout[-900:])
    other = subprocess.Popen([s.program, *words], cwd=s.work, env=env, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    (s.work / "go").write_text(""); s.until("the question", 60, lambda: held("ask"))
    run.send_signal(signal.SIGCONT)
    try: out, told = run.communicate(timeout=60)
    except subprocess.TimeoutExpired: law(False, "after a cut the run waits for an answer to a question that it never showed")
    law((run.returncode, out) == (0, "blue\n") and "kid asks: Which color?\nnobody is there" in told, "after a cut the run ends with", run.returncode, out, told[-900:])
  finally:
    run.send_signal(signal.SIGCONT); run.kill()
    if other: other.kill(); other.wait()
    shutil.rmtree(home, ignore_errors=True)
