def fifty(s):
  """With many agents at work a word of a person waited for more than a minute: each step of each agent held the one loop until the disk had it."""
  import json, socket, threading
  names = [f"one{i}" for i in range(50)]
  s.send(*[{"key": name, "to": name, "begin": {"model": "", "given": {"bare": True}}} for name in names])
  for name in names: s.ask(f"work of {name}", "while True: say('on'); await asyncio.sleep(0.05)", to=name)
  window = socket.socket(socket.AF_UNIX); window.connect(str(s.place / "socket"))
  window.sendall(json.dumps({"entries": {}, "last": 0, "window": True}).encode() + b"\n")
  def reads():
    try:
      while window.recv(1 << 20): pass
    except OSError: pass
  threading.Thread(target=reads, daemon=True).start()
  s.until("work of each", 60, lambda: s.rows("select 1 from entry where kind = 'say' limit 1", "one49"))
  took = []
  for n in range(20):
    began = time.monotonic(); s.send({"key": f"w{n}", "to": "main", "say": "a word", "for": "@people"}); took.append(time.monotonic() - began); time.sleep(0.1)
  steps = sum(s.rows("select count(*) from log where cause = 0", f"one{i}")[0][0] for i in range(50))
  print(f"    {steps} steps of 50 agents, a word is kept after {sorted(took)[10] * 1000:.0f} ms, and after {max(took) * 1000:.0f} at most")
  law(sorted(took)[-3] < 1 and max(took) < 5, "with 50 agents at work a word was kept only after", [round(one, 2) for one in took], "s")  # one or two can meet another command that takes the whole machine
