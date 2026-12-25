import shutil, signal, stat, subprocess

def stubborn(s):
  """One job that could not be stopped at the end of `furb run` kept each other one running, and nobody was told which."""
  mark = f"600.{os.getpid()}"
  home = s.folder.parents[2] / f"furb-{os.getpid()}"  # a session of a run has a longer name, and the path of its socket has a bound
  shutil.copytree(s.folder / "h", home, ignore=shutil.ignore_patterns("sessions", "*.part", "*.new"))
  (home / "kits/scripted/words").write_text(f"""four = [bash('exec sleep {mark}') for _ in range(4)]
answer(await bash('''until [ "$(pgrep -f '^sleep {mark}' | wc -l)" -eq 4 ]; do sleep 0.05; done
cd "$TMPDIR/.."; one=$(grep -l 'exec slee[p] {mark}' jobs/*/job.json | head -1); one=$PWD/${{one%/*}}
chmod 500 "$one"; echo "$one"'''))""")
  found = lambda what: subprocess.run(["pgrep", "-f", what], capture_output=True, text=True).stdout.split()
  one = subprocess.Popen([s.program, "run", "go"], cwd=s.work, env=s.env | {"FURB_HOME": str(home)}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
  try:
    out, err = one.communicate(timeout=60)
    stuck = [str(folder) for folder in home.glob("sessions/*/*/jobs/*") if not folder.stat().st_mode & stat.S_IWUSR]
    law(len(stuck) == 1, "no job was made one that cannot be stopped, so this proves nothing", out[-300:], err[-600:])
    law(len(found(f"^sleep {mark}")) == 1, "one job cannot be stopped, and of the four there run", len(found(f"^sleep {mark}")), err[-600:])
    law(not one.returncode and stuck[0].split("/sessions/")[1] in err.splitlines()[-1], "the run ends with", one.returncode, "and must give its answer and say which job goes on:", err[-600:])
  finally:
    one.kill()
    for folder in home.glob("sessions/*/*/jobs/*"): folder.chmod(0o700)
    for pid in found(f"^sleep {mark}"): os.kill(int(pid), signal.SIGKILL)
    s.until("end of what watched the jobs", 60, lambda: not found(str(home)))
    shutil.rmtree(home, ignore_errors=True)
