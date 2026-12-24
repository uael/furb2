def watched(s):
  """A window that shows the other sessions had to ask for the whole list again and again, so a question in one of them stood unseen for seconds."""
  import queue, subprocess, threading
  watch = subprocess.Popen([s.program, "sessions", "--json", "--watch"], cwd=s.folder, env=s.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
  told = queue.Queue()
  threading.Thread(target=lambda: [told.put(line) for line in watch.stdout], daemon=True).start()
  of = lambda line: [one for one in json.loads(line)["sessions"] if one["id"] == s.place.name]
  def comes(state):
    """The rows of this session as they are told, up to the first one in that state."""
    seen = []
    while not seen or seen[-1]["state"] != state: seen += of(told.get(timeout=60))
    return seen
  try:
    comes("rests")
    s.send({"key": "asks", "to": "main", "command": "/run await ask(str, 'Which door?', '@people')"})
    now = comes("asks")[-1]; law([one[2] for one in now["asks"]] == ["Which door?"], "it asks", now)
    before = s.rows("select count(*) from log")[0][0]
    for n in range(3): s.send({"key": f"say{n}", "to": "main", "command": f"/run {n}"})
    s.until("three commands more", 40, lambda: s.rows("select count(*) from log")[0][0] >= before + 3)
    more = []
    try:
      while True: more += of(told.get(timeout=2))  # some looks at the logs, so a line that only says a new time comes by itself and not with the next news
    except queue.Empty: pass
    s.send({"key": "red", "to": "main", "answer": now["asks"][0][1], "value": "red"})
    rows = [{k: v for k, v in one.items() if k not in ("at", "size")} for one in [now, *more, *comes("rests")]]
    law(all(a != b for a, b in zip(rows, rows[1:])), "a line came with nothing new", rows)
    watch.stdin.close(); law(watch.wait(20) == 0, "with its input gone it ends with", watch.returncode)
  finally: watch.kill(); watch.wait()
