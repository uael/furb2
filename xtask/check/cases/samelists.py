def samelists(s):
  """Each window that opened got the list of commands of each agent, 40 KB each: 3.5 MB for 87 of them, so its page stood behind them for a minute and more on a busy machine."""
  import socket
  names = {"main", *(f"kid{n}" for n in range(5))}
  s.answer(s.ask("a", "for n in range(5): await start_agent(f'kid{n}')\nanswer(1)"), most=60); s.rest()
  s.until("the commands of all", 40, lambda: all(s.said("commands", name) for name in names))
  link, lines, rest = socket.socket(socket.AF_UNIX), [], b""
  link.connect(str(s.place / "socket")); link.settimeout(1)
  def hears(what, done):
    nonlocal rest
    until = time.monotonic() + 20
    while not done():
      law(time.monotonic() < until, "no", what, "came, but", [[*line][0] for line in lines])
      try: *whole, rest = (rest + link.recv(1 << 20)).split(b"\n")
      except TimeoutError: continue
      lines.extend(map(json.loads, whole))
  told = lambda: [name for line in lines for name in line.get("commands", ())]
  pasts = lambda: [line["view"] for line in lines if "past" in line]
  try:
    link.sendall(b'{"window": true, "view": "main", "most": 5}\n'); hears("past", pasts)
    law(told() == ["main"], "a window that looks at main got the commands of", told())
    link.sendall(b'{"view": "kid3", "most": 0}\n'); hears("commands of kid3", lambda: "kid3" in told())
    link.sendall(b'{"view": "kid3", "most": 1}\n'); hears("past of kid3", lambda: "kid3" in pasts())
    law((told(), pasts()) == (["main", "kid3"], ["main", "kid3"]), "then it got the commands of", told(), "and the past of", pasts())
  finally: link.close()
