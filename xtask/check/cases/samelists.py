def samelists(s):
  """Each window that opened got the list of commands of each agent, 38 KB each, though nearly all agents have the same: 1.3 MB for 34 of them, so it stood 8 s and more behind a slow link."""
  import socket
  names = {"main", *(f"kid{n}" for n in range(5))}
  s.answer(s.ask("a", "for n in range(5): await start_agent(f'kid{n}')\nanswer(1)"), most=60); s.rest()
  s.until("the commands of all", 40, lambda: all(s.said("commands", name) for name in names))
  link, lines, rest, until = socket.socket(socket.AF_UNIX), [], b"", time.monotonic() + 20
  link.connect(str(s.place / "socket")); link.settimeout(1)
  told = lambda: {name for line in lines for name in line}
  try:
    link.sendall(b'{"entries": {}}\n')
    while not names <= told() and time.monotonic() < until:
      try: *whole, rest = (rest + link.recv(1 << 20)).split(b"\n")
      except TimeoutError: continue
      lines += [now for line in map(json.loads, whole) if (now := line.get("commands"))]
  finally: link.close()
  law(names <= told(), "commands came only of", sorted(told()))
  law(all(isinstance(line[its], list) if isinstance(its, str) else its for line in lines for its in line.values()), "a name stands for no list of its line")
  sent = [json.dumps(its) for line in lines for its in line.values() if not isinstance(its, str)]
  law(len(sent) == len({*sent}), len(sent), "lists were sent, and", len({*sent}), "differ,", sum(map(len, sent)), "bytes")
