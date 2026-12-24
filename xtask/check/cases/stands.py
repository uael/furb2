import shutil, subprocess

def stands(s):
  """An agent that only told people how it stands, as one that plans first, ended the `furb run` that waited for its answer. A question to a person still ends one, since nobody is there."""
  home = s.folder.parents[2] / f"furb-{os.getpid()}s"  # a session of a run has a longer name, and the path of its socket has a bound
  shutil.copytree(s.folder / "h", home, ignore=shutil.ignore_patterns("sessions"))
  def run(state):
    (home / "kits/scripted/words").write_text(f"""told = furb.call('ask', '@people', 'None', 'so it stands', {state})
await bash('echo it goes on')
answer('all is done')""")
    got = subprocess.run([s.program, "run", "go"], cwd=s.work, env=s.env | {"FURB_HOME": str(home)}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=90)
    return got.returncode, got.stdout.strip(), got.stderr[-600:]
  try:
    got = run([{"state": "plan", "goes": True, "who": "@ada", "wake": "/plan no"}])
    law(got[:2] == (0, "all is done"), "one that says that its work goes on ends with", got)
    for state in [], [{"state": "pause"}]:
      got = run(state)
      law(got[0] and "it asks a person, and nobody is there: so it stands" in got[2], f"one that waits for a person, with {state}, ends with", got)
  finally: shutil.rmtree(home, ignore_errors=True)
