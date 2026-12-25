def downed(s):
  """After the machine went down an agent read that somebody had killed its command, and people read nothing: nobody knew since when all stood still, nor what was cut."""
  import re, signal, struct, subprocess
  told = lambda: [said[4] for said in s.said("message", calls=False) if said[1] == "furb"]
  work = "try: await bash('echo $$ > {0}; sleep 600')\nexcept Refused as why: answer(str(why))"
  s.answer(s.ask("a", "answer(await start_agent('kid'))"), most=60)
  large = work.replace("sleep 600", "exec python3 -c \"import time; all = bytearray(b\\'x\\') * (600 << 20); time.sleep(600)\"")
  asks = {name: s.ask(f"work of {name}", which.format(f"by{name}"), to=name) for name, which in (("main", large), ("kid", work))}
  for name in asks: s.until(f"the command of {name}", 60, lambda: s.file(f"by{name}"))
  s.until("the memory of the command of main", 60, lambda: [one for one in s.place.glob("main/jobs/*/claim") if one.stat().st_size >= 32 and struct.unpack_from("<Q", one.read_bytes(), 16)[0] > 56 * 10**7])  # all of it, since the first look comes while it still grows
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
  law(told()[0].count("(`echo $$ > by") == 2, "people read no command by its words", told())
  for name, ask in asks.items():
    got = s.answer(ask, name, 60)
    law("the machine went down while it ran" in got, name, "reads", got)
    held = re.search(r"It held up to ([\d.]+) GB of the [\d.]+ GB", got)
    law(held and float(held[1]) > 0.5 if name == "main" else "Nobody saw it hold more than" in got, "of the memory of its command", name, "reads", got)
  s.rest(); s.again(); s.rest()
  law(len(told()) == 1, "after one more start people read", told())
  s.until("a copy of the log of kid", 60, lambda: [one for one in (s.place / "kid/spares").glob("*") if one.name.isdigit()])
  s.end()
  for log in s.place.glob("kid/log*"): log.unlink()
  s.begin_again(); s.until("the word on the log that came back", 60, lambda: len(told()) == 2)
  law("log of kid" in told()[1] and "went down" not in told()[1], "of a log that came back people read", told()[1])
