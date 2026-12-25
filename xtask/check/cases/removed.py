def removed(s):
  """A session that a person was done with stood on his disk for ever, and one whose folder he deleted by hand came back empty from the window that was open on it."""
  import pathlib, pty, pwd, re, shutil, subprocess, sys, threading
  id, env = s.place.name, {name: value for name, value in s.env.items() if name != "XDG_DATA_HOME"}
  # macOS takes the trash of the one who runs this, whatever HOME says, so what this play put there is taken out again.
  bin = pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir, ".Trash") if sys.platform == "darwin" else pathlib.Path(env["HOME"], ".local/share/Trash/files")
  def furb(*words, code=0, env=env):
    got = subprocess.run([s.program, "sessions", *words], cwd=s.folder, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    law(got.returncode == code, "furb sessions", *words, "ends with", got.returncode, got.stdout + got.stderr)
    return (got.stderr if code else got.stdout).strip()
  rows = lambda: [row["id"] for row in json.loads(furb("--json"))["sessions"]]
  other = furb("new", ".")
  s.send({"key": "work", "to": "main", "command": "/run asyncio.create_task(bash('echo $$ > pid; sleep 1000')); 1"})
  s.until("command at work", 60, lambda: (s.work / "pid").exists() and (s.work / "pid").read_text().strip())
  pid = int((s.work / "pid").read_text())
  one, end = pty.openpty()
  window = subprocess.Popen([s.program, "--in", id], cwd=s.folder, env={**s.env, "TERM": "xterm-256color"}, stdin=end, stdout=end, stderr=end, start_new_session=True)
  seen = []
  threading.Thread(target=lambda: [seen.append(got) for got in iter(lambda: os.read(one, 9999), b"")], daemon=True).start()
  try:
    s.until("window that is open", 60, lambda: b"to main" in b"".join(seen))
    law("no session has the name nosuch" in furb("remove", "nosuch", code=1) and id in rows(), "a word that means none")
    law([json.loads(line) for line in furb("remove", "--json", id).splitlines()] == [{"id": id, "did": True}], "it is not removed")
    law(rows() == [other], "after it the list has", rows())
    try: os.kill(pid, 0); law(False, "its command still runs")
    except ProcessLookupError: pass
    law((s.work / "pid").exists(), "its folder of work went along")
    def head():  # the first row as it stands: each letter glows by itself, so the words never come in one piece
      cells, column = {}, 0
      for at, _, sign in re.findall(r"\x1b\[([0-9;]*H)|(\x1b(?:\[[0-9;?]*[a-zA-Z]|\][^\x07\x1b]*(?:\x07|\x1b\\)|.))|(.)", b"".join(seen).decode(errors="replace"), re.S):
        if at: row, column = ([int(n or 1) for n in at[:-1].split(";")] + [1])[:2]
        elif sign and column: cells[row, column] = sign; column += 1
      return "".join(cells.get((1, n), " ") for n in range(1, 200)).strip()
    end = time.monotonic() + 30  # not until(), which gives up once the daemon of the case is gone
    while "was removed" not in head(): law(window.poll() is None and time.monotonic() < end, "the window does not say so:", head()); time.sleep(0.2)
    time.sleep(3)
    law(not s.place.exists() and rows() == [other], "the window that was open made it anew:", [str(one) for one in s.place.parent.iterdir()])
    law((bin / id / "main/log").exists(), "it does not lie in", bin)
    def far(**asks):  # what a window on another machine says first, and what it hears back
      link = subprocess.Popen([s.program, "socket"], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
      try: link.stdin.write(json.dumps({"open": str(s.work), "session": None, **asks}) + "\n"); link.stdin.flush(); return json.loads(link.stdout.readline())
      finally: link.kill(); link.wait()
    law((said := far()).get("session") == id, "a link to the first session of the folder, which is", id, "says", said)
    beside = furb("new", str(s.work))
    law((said := far(session=beside.partition("-")[2])).get("session") == beside, "a link to", beside, "says", said)
    subprocess.run(["pkill", "-KILL", "-f", f"serve .*{s.folder.name}"])
    end = time.monotonic() + 20  # one that was killed holds the lock for a moment
    while subprocess.run(["pgrep", "-f", f"serve .*{s.folder.name}"], stdout=subprocess.DEVNULL).returncode == 0: law(time.monotonic() < end, "a session that was killed still runs"); time.sleep(0.05)
    s.place.rename(s.folder / "deleted")  # by a new name, since what watches a command still writes there
    law(id in far(stood=id).get("why", "") and not s.place.exists(), "a link that stood in it before makes it anew")
  finally:
    window.kill(); window.wait(); shutil.rmtree(bin / id, ignore_errors=True)
    subprocess.run(["pkill", "-KILL", "-f", f"serve .*{s.folder.name}"])
  s.begin_again()
