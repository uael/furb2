def runended(s):
  """A link to the session of a run that was over began a daemon that ended at once, so a window opened there connected again and again, for ever."""
  import subprocess
  room = s.folder / "w2"; room.mkdir()
  def furb(*words, said=""): return subprocess.run([s.program, *words], cwd=room, env=s.env, input=said, capture_output=True, text=True, timeout=60)
  def link(at, once=None): return json.loads(furb("socket", said=json.dumps({"open": str(at), "session": once}) + "\n").stdout.splitlines()[0])
  # One sign for the run: with more the path of its socket is too long in the copy of `lessons.py --plant`.
  furb("serve", str(room), "a")  # with a stdin that is over, as that of a run that ended
  law([*(s.folder / "h/sessions").glob("*-a/main/log")], "no run began, so this proves nothing")
  law("opened" in link(s.work), "a session that lives does not open")
  got = link(room, "a")
  law("-a runs" in got.get("why", ""), "a run that is over gives", got)
