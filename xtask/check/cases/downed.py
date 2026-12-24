def downed(s):
  """After the machine went down an agent read that somebody had killed its command, and people read nothing: nobody knew since when all stood still, nor what was cut."""
  import re, signal, struct, subprocess
  told = lambda: [said[4] for said in s.said("message", calls=False) if said[1] == "furb"]
  work = "try: await bash('echo $$ > {0}; sleep 600')\nexcept Refused as why: answer(str(why))"
  s.answer(s.ask("a", "answer(await start_agent('kid'))"), most=60)
  asks = {name: s.ask(f"work of {name}", work.format(f"by {name}".replace(" ", "")), to=name) for name in ("main", "kid")}
  for name in asks: s.until(f"the command of {name}", 60, lambda: s.file(f"by{name}"))
  s.again(); s.answer(s.ask("b", "answer(2)"), most=60)
  law(not told(), "after a kill of furb alone, which cuts nothing, people read", told())
  s.end()
  subprocess.run(["pkill", "-9", "-f", f"keep {s.place}"[1:]], check=False)  # also a second supervisor that waits behind the first, or it takes the job over
  for claim in s.place.glob("*/jobs/*/claim"):  # as a machine leaves it that went down: nothing runs, and all that it kept is older than its start
    if not (claim.parent / "end").exists():
      supervisor, group = struct.unpack_from("<II", claim.read_bytes())
      for end, which in (os.kill, supervisor), (os.killpg, group):
        try: end(which, signal.SIGKILL)
        except ProcessLookupError: pass
    for one in claim, claim.with_name("job.json"): os.utime(one, (10**9, 10**9))
  s.begin_again(); s.until("the word to people", 60, told)
  law(re.search(r"for (less than a minute|\d+ min)", told()[0]) and " of main " in told()[0] and " of kid " in told()[0] and "2 in all" in told()[0], "people read", told())
  for name, ask in asks.items():
    got = s.answer(ask, name, 60)
    law("the machine went down while it ran" in got, name, "reads", got)
  s.rest(); s.again(); s.rest()
  law(len(told()) == 1, "after one more start people read", told())
  s.until("a copy of the log of kid", 60, lambda: [one for one in (s.place / "kid/spares").glob("*") if one.name.isdigit()])
  s.end()
  for log in s.place.glob("kid/log*"): log.unlink()
  s.begin_again(); s.until("the word on the log that came back", 60, lambda: len(told()) == 2)
  law("log of kid" in told()[1] and "went down" not in told()[1], "of a log that came back people read", told()[1])
