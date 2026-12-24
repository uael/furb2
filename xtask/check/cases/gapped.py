def gapped(s):
  """Who watched a session lost what an agent did while the link was cut, when it had been silent before, had just begun or had got another name since, and read it twice when that was the second one."""
  import collections, signal, subprocess, threading
  for name in "quiet", "old":
    s.send({"key": name, "to": name, "begin": {"model": "", "given": {}}})
    s.until(name, 30, lambda: s.stands(name))
  s.rest()
  watch = subprocess.Popen([s.program, "watch", "--last", "0"], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)
  lines, first = [], ["main", "quiet", "old", "late"]
  threading.Thread(target=lambda: lines.extend(map(json.loads, iter(watch.stdout.readline, ""))), daemon=True).start()
  come = lambda: collections.Counter(({"blue": "old", "green": "old"}.get(line["entry"]["agent"], line["entry"]["agent"]), line["entry"]["row"]) for line in [*lines] if "entry" in line)
  try:
    s.until("line that says what is open", 30, lambda: any("open" in line for line in lines))
    at, begun = next((n, line["rows"]) for n, line in enumerate(lines) if "open" in line)
    law(not any("entry" in line for line in lines[:at]) and begun.keys() == {"main", "quiet", "old"}, "before the first entry stand", lines)
    s.gives("/rename old blue")
    s.send({"key": "one", "to": "blue", "command": "/run 1+1"})
    s.rest()
    s.until("word of the agent with another name", 20, lambda: any(line["entry"]["agent"] == "blue" and "/run 1+1" in line["entry"]["said"] for line in lines if "entry" in line))
    watch.send_signal(signal.SIGSTOP)  # so all that follows happens while its link is cut
    s.again()
    for name in "quiet", "blue": s.send({"key": f"two {name}", "to": name, "command": "/run 40+2"})
    s.gives("/rename blue green")
    s.send({"key": "late", "to": "late", "begin": {"model": "", "given": {}}})
    s.until("late", 30, lambda: s.stands("late"))
    s.rest()
    want = lambda: {(agent, row): 1 for agent in first for row, in s.rows("select row from entry", agent) if row > begun.get(agent, 0)}
    law({"quiet", "old", "late"} <= {agent for agent, _ in want().keys() - come().keys()}, "nothing was said while the link was cut, so this proves nothing")
    watch.send_signal(signal.SIGCONT)
    end = time.monotonic() + 30
    while come() != want() and time.monotonic() < end: time.sleep(0.1)
    got, all_ = come(), want()
    law(got == all_, "lost:", sorted(all_.keys() - got.keys())[:6], "twice:", sorted(key for key, n in got.items() if n > 1)[:6], "from nowhere:", sorted(got.keys() - all_.keys())[:6])
  finally: watch.kill(); watch.wait()
