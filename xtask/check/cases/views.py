def views(s):
  """A window that opened read the last 400 rows of each of 16 agents, 10,336 lines, most of them of agents that nobody looked at."""
  import socket
  TALK = ("say", "ask", "answer", "message", "command", "answered")
  link, rest, new = None, b"", []
  def reads(*lines, until):
    """Say lines, and give all that comes up to the first line that `until` picks."""
    nonlocal rest
    link.settimeout(20); link.sendall("".join(json.dumps(line) + "\n" for line in lines).encode())
    got = []
    while not (got and until(got[-1])):
      while b"\n" not in rest: rest += link.recv(1 << 20)
      line, _, rest = rest.partition(b"\n"); got.append(json.loads(line))
      if "entry" in got[-1]: new.append(got[-1]["entry"])
    return got
  def past(line): return "past" in line
  def rows(entries): return [(one["agent"], one["row"]) for one in entries]
  def shows(agent, kinds): return [(agent, row) for row, kind in s.rows("select row, kind from log order by row", agent) if kind in kinds]
  for name in ("one", "two"): s.send({"key": name, "to": name, "begin": {"model": "", "given": {}}})
  def works(n):
    for name in ("main", "one", "two"): s.answer(s.ask(f"{name} {n}", f"say('{n}')\nawait files(['*'])\nawait bash('echo {n}')\nanswer({n})", to=name), name)
  for n in range(4): works(n)
  s.rest()
  def opens():
    """What a window reads first, once the disk has each row: a row that it does not have yet comes later as a new one."""
    nonlocal link, rest
    link, rest = socket.socket(socket.AF_UNIX), b""; new.clear(); link.connect(str(s.place / "socket"))
    got = reads({"window": True, "view": "main", "most": 10}, until=past)
    return got if got[-1]["rows"] == {agent: s.rows("select max(row) from log", agent)[0][0] for agent in s.agents()} else link.close()
  *small, first = s.until("a window that names the last row of each agent", 20, opens)
  law({"you", "agents", "open"} <= {key for line in small for key in line} and not any("entry" in line for line in small), "before its past a window reads", small)
  law(len(first["past"]) == 10 and first["view"] == "main" and first["before"], "a past of 10 is", first)
  got, line = first["past"], first
  while line["before"]:
    line = reads({"view": "main", "before": line["before"], "most": 7}, until=past)[-1]
    law(0 < len(line["past"]) <= 7, "a part of 7 is", line); got = line["past"] + got
  law(got == sorted(got, key=lambda one: one["at"]), "the parts stand in the order of time", rows(got))
  own = [one for one in rows(got) if one[0] == "main"]
  law({*shows("main", (*TALK, "bash", "created"))} <= {*own} and len({*own}) == len(own), "main shows of itself", own)
  law([one for one in rows(got) if one[0] != "main"] and sorted(one for one in rows(got) if one[0] != "main") == shows("one", TALK) + shows("two", TALK), "main shows of others", rows(got))
  law(not any(one["said"][0] in ("kit", "commands") or one["said"][0] == "files" and one["said"][1] is None for one in got), "what only a kit looks for shows")
  other = reads({"view": "one", "before": None, "most": 4000}, until=past)[-1]
  law({agent for agent, _ in rows(other["past"])} == {"one"} and {*shows("one", ("bash", *TALK))} <= {*rows(other["past"])} and other["before"] is None, "the view of one is", other)
  works(5); s.rest()
  last = {agent: s.rows("select max(row) from log", agent)[0][0] for agent in s.agents()}
  while {one["agent"]: one["row"] for one in new} != last: reads(until=lambda line: "entry" in line)
  whole = reads({"view": "main", "before": None, "most": 4000}, until=past)[-1]
  law({*rows(whole["past"])} <= {*rows(got + new)} and not {*rows(got)} & {*rows(new)}, "a row is lost or twice between the past and what is new", {*rows(whole["past"])} - {*rows(got + new)}, {*rows(got)} & {*rows(new)})
  # A copy shows what it took over where a person looks at it, and nowhere else.
  s.send({"key": "copy", "to": "copy", "begin": {"model": "", "given": {}, "source": "one"}})
  s.answer(s.ask("of copy", "say('here'); answer(1)", to="copy"), "copy"); s.rest()
  born = s.rows("select max(row) from log where kind = 'created'", "copy")[0][0]
  took = [one for one in shows("copy", ("bash", *TALK)) if one[1] < born]
  own = rows(reads({"view": "copy", "before": None, "most": 4000}, until=past)[-1]["past"])
  law(took and {*took} <= {*own} and len({*own}) == len(own), "a copy shows of what it took over", own, "and not", {*took} - {*own})
  whole = rows(reads({"view": "main", "before": None, "most": 4000}, until=past)[-1]["past"])
  law(("copy", born) not in took and not {*took} & {*whole} and any(name == "copy" for name, _ in whole), "main shows of a copy", [one for one in whole if one[0] == "copy"])
  s.gives("/rename one other")
  got, line = [], {"before": None}
  for n in range(400):
    line = reads({"view": "main", "before": line["before"], "most": 7}, until=past)[-1]; got += rows(line["past"])
    if not line["before"]: break
  law(line["before"] is None and len(got) == len({*got}) and {"other", "two", "copy", "main"} == {name for name, _ in got}, "the past of a session in which one got another name ends with", line["before"], len(got) - len({*got}), "rows twice")
  law(rows(reads({"view": "other", "before": {"other": 1 << 53}, "most": 1}, until=past)[-1]["past"]), "the last row of an agent by its name of now is not given")
  link.close()
  law("reads along" in s.answer(s.ask("agent", "try: answer(await asyncio.wait_for(talk('main', view='main'), 9))\nexcept Exception as why: answer(str(why) or repr(why))")), "an agent that asks for a view waits for ever")
