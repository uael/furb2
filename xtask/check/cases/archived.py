def archived(s):
  """A person could put no session away: each one that he had done with stood in his list for ever, and no row said on which branch it works and of which project it is."""
  import pty, queue, subprocess, threading
  id, mark = s.place.name, s.place / "archived"
  def furb(*words, code=0, **env):
    got = subprocess.run([s.program, "sessions", *words], cwd=s.folder, env={**s.env, **env}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    law(got.returncode == code, "furb sessions", *words, "ends with", got.returncode, got.stdout + got.stderr)
    return (got.stderr if code else got.stdout).strip()
  row = lambda one=id, **env: next(row for row in json.loads(furb("--json", **env))["sessions"] if row["id"] == one)
  git = lambda *words, at=s.work: subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b", *words], cwd=at, env=s.env, check=True, capture_output=True, timeout=60)
  put = lambda *words: [json.loads(line) for line in furb("archive", "--json", *words).splitlines()]
  below, tree, house, more = s.work / "a/b", s.folder / "tree", s.folder / "house", []
  law(row()["archived"] is None, "never put away it is", row())
  git("init", "-b", "main"); git("commit", "--allow-empty", "-m", "one")
  law(row()["branch"] == "main", "on main it says", row()["branch"])
  git("checkout", "-b", "red/door"); below.mkdir(parents=True); git("worktree", "add", "-b", "blue", str(tree))
  watch = subprocess.Popen([s.program, "sessions", "--json", "--watch"], cwd=s.folder, env=s.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
  told, window = queue.Queue(), None
  threading.Thread(target=lambda: [told.put(line) for line in watch.stdout], daemon=True).start()
  def comes(what):
    while not what(one := next(one for one in json.loads(told.get(timeout=60))["sessions"] if one["id"] == id)): pass
    return one
  try:
    more = [furb("new", str(at)) for at in (below, tree)]
    law([row(one)["branch"] for one in (id, *more)] == ["red/door", "red/door", "blue"], "below the root and in a worktree they say", [row(one)["branch"] for one in (id, *more)])
    root, plain = str(s.work.resolve()), house / "plain"; plain.mkdir(parents=True); more += [furb("new", str(plain))]
    law([row(one)["project"] for one in (id, *more[:2])] == [root] * 3, "one project is told as", [row(one)["project"] for one in (id, *more)])
    git("init", at=house); alone = row(more[2], HOME=str(house))
    law(row(more[2])["project"] == str(house.resolve()), "below the root of a repository the project is", row(more[2]))
    law(alone["project"] == str(plain.resolve()) and alone["branch"] is None, "of a home that stands in git it says", alone)
    kept, apart, twin = s.folder / "kept", s.folder / "apart", s.folder / "twin"  # what git keeps lies in neither of these two folders of work
    git("init", f"--separate-git-dir={kept}", str(apart)); git("commit", "--allow-empty", "-m", "one", at=apart); git("worktree", "add", "-b", "pink", str(twin), at=apart)
    more += [furb("new", str(at)) for at in (apart, twin)]
    law(row(more[3])["project"] == row(more[4])["project"] and row(more[4])["branch"] == "pink", "a checkout with its git elsewhere and its worktree say", row(more[3]), row(more[4]))
    git("checkout", "-b", "green"); comes(lambda one: one["branch"] == "green")
    git("checkout", "--detach"); law(row()["branch"] is None, "on no branch it says", row()["branch"])
    s.send({"key": "work", "to": "main", "command": "/run asyncio.create_task(bash('sleep 100')); 1"})
    comes(lambda one: one["state"] == "works")
    law(put(id) == [{"id": id, "did": True}] and put(id)[0]["did"], "it is not put away")
    now = comes(lambda one: one["archived"])
    law(now["state"] == "works" and time.time() - 60 < now["archived"] <= time.time(), "put away it is", now)
    law(id not in (plain := furb()) and "1 archived" in plain and more[0] in plain, "the list for a person says", plain)
    s.send({"key": "agent", "to": "main", "say": "hi", "by": "main@1"})
    law(row()["archived"], "a word of an agent brought it back")
    put("--off", id); law(comes(lambda one: not one["archived"])["state"] == "works", "brought back it no longer works")
    put(id); s.send({"key": "word", "to": "main", "say": "and one more thing"})
    law(row()["archived"] is None and id in furb(), "after a word of the person it is still put away")
    put(id); s.send({"key": "word", "to": "main", "say": "and one more thing"}); law(row()["archived"], "a word that came a second time brought it back")
    law("no session has the name nosuch" in furb("archive", "nosuch", id, code=1) and row()["archived"], "one that is not there held up the other")
    ours, other = pty.openpty()
    window = subprocess.Popen([s.program, "--in", id], cwd=s.folder, env={**s.env, "TERM": "xterm-256color"}, stdin=other, stdout=other, stderr=other, start_new_session=True)
    threading.Thread(target=lambda: [None for _ in iter(lambda: os.read(ours, 9999), b"")], daemon=True).start()
    s.until("window that brings it back", 60, lambda: not mark.exists() or law(window.poll() is None, "the window ended by itself"))
  finally:
    for one in (watch, window):
      if one: one.kill(); one.wait()
    for at in (below, tree, house / "plain", s.folder / "apart", s.folder / "twin"): subprocess.run(["pkill", "-KILL", "-f", f"serve {at.resolve()}"])
