def looksat(s):
  """When a session ended by any fault, it first read the log of each agent whole while nobody was answered, a minute with 12 agents."""
  import socket
  s.answer(s.ask("kid", "answer(await start_agent('kid'))")); s.answer(s.ask("x", "x = 41\nanswer(1)", to="kid"), "kid"); s.rest()
  s.ask("long", "await bash('sleep 60')")
  name = s.until("command", 30, lambda: [one for _, one in s.calls() if one.startswith("bash") and (s.jobs / one / "claim").exists()])[0]
  spares = s.place / "kid/spares"; spares.mkdir(exist_ok=True); spares.chmod(0)  # who looks at this log says that he cannot
  (s.jobs / name / "stop").symlink_to(s.jobs / name / "job.json/none")
  link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket")); link.sendall((json.dumps({"key": "ends", "to": "main", "stop": name}) + "\n").encode())
  try: s.daemon.wait(30)
  except Exception: law(False, "the daemon goes on after a stop that it cannot write", s.told())
  finally: spares.chmod(0o700); link.close()
  law("log of kid" not in s.told(), "a fault that names no log had each one read:", s.told())
  (s.jobs / name / "stop").unlink(); s.begin_again()
  law(s.answer(s.ask("y", "answer(x + 1)", to="kid"), "kid", 60) == 42, "the other agent does not go on")
