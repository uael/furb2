import socket

def newname(s):
  """An agent that lived kept the name of its birth for ever. With a new one its open calls go on, also over a kill, each client hears of it once, its first name still finds it, and no other agent gets either."""
  s.answer(s.ask("a", "for name in ('look', 'window', 'kid'): await start_agent(name)\nanswer(1)"), most=60)
  s.answer(s.ask("w", "answer(1)", to="window"), "window", 60); s.rest(60)
  names = lambda key: sorted(one["name"] for one in s.send({"look": key, "agents": True})[0]["agents"])
  def reads(entries, most):
    """What a client hears that has these rows, until it heard so many new names or the time is over."""
    link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket")); link.settimeout(0.5)
    link.sendall((json.dumps({"entries": entries}) + "\n").encode())
    got, rest = [], b""
    def hears(many=2):
      nonlocal got, rest
      end = time.monotonic() + most
      while sum("named" in one for one in got) < many and time.monotonic() < end:
        try: rest += link.recv(65536)
        except socket.timeout: continue
        *whole, rest = rest.split(b"\n"); got += [json.loads(line) for line in whole]
      return got
    return hears
  s.send({"key": "end", "to": "window", "end": "keep"})
  s.ask("q", "answer(await ask(int, 'Q', 'look', first_programs=[\"await bash('touch begun; until [ -e free ]; do sleep 0.1; done')\\nanswer(7)\"]))")
  s.until("command of look", 60, lambda: s.file("begun") is not None)
  why = [s.send({"key": f"no{n}", "to": to, "rename": new})[0] for n, (to, new) in enumerate([("look", "kid"), ("look", "window"), ("look", "main"), ("look", "a/b"), ("look", "stop"), ("nobody", "some")])]
  law(all("refused" in one for one in why), "a name that cannot be was taken:", why)
  [got] = s.send({"key": "r", "to": "look", "rename": "docs"}); s.end()  # the kill comes right behind the row
  law(got.get("agent") == "docs", "the new name was not kept:", got)
  s.begin_again()
  law(names("n") == ["docs", "kid", "main", "window"], "after a kill there live", names("m"))
  law("refused" in s.send({"key": "took", "to": "kid", "rename": "look"})[0], "another agent got the first name of docs")
  law(s.send({"key": "r", "to": "look", "rename": "docs"})[0].get("row") == got["row"], "the same line said again took the name once more")
  told = [one["named"] for one in reads({"main": 0, "look": 0, "window": 0}, 20)(1) if "named" in one]
  law([(one["was"], one["is"]) for one in told] == [("look", "docs")], "a client that has the first name heard", told)
  late = reads({"main": 0, "docs": 0, "window": 0}, 3)()
  law(late and not any("named" in one for one in late), "a client that has the new names heard them again:", [one for one in late if "named" in one])
  (s.work / "free").touch()
  law(s.until("answer to main", 60, lambda: [said[3] for said in s.said("answer") if said[3] == 7]), "main got no answer")
  law(sum("Q" in str(said) for said in s.said("ask", "look", calls=False)) == 1, "the question came twice:", s.said("ask", "look", calls=False))
  for n, name in enumerate(("look", "docs")):
    law(s.answer(s.ask(f"o{n}", f"answer(await ask(int, 'P{n}', '{name}', first_programs=['answer({n})']))"), most=60) == n, "a question to", name, "has no answer")
  s.rest(60)
  s.send({"key": "x", "to": "docs", "command": "/clear"})
  s.until("the name again after a way back", 60, lambda: len(s.said("named", "look", calls=False)) == 2)
  law(names("p") == ["docs", "kid", "main", "window"], "after a way back there live", names("o"))
  live = reads({"main": 0, "docs": 0, "window": 0, "kid": 0}, 20)
  s.send({"key": "k", "to": "kid", "rename": "child"})
  live(1)  # who reads later hears the name of then alone
  law(s.send({"key": "back", "to": "kid", "rename": "kid"})[0].get("agent") == "kid", "an agent does not get its first name again")
  heard = [(one["named"]["was"], one["named"]["is"]) for one in live() if "named" in one]
  law(heard == [("kid", "child"), ("child", "kid")], "a client that reads along heard", heard)
