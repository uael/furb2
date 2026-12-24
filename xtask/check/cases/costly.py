def costly(s):
  """A provider told the price of a reply as an object. The log took no such reply, so the daemon ended for all agents, and each next one ended at the same reply."""
  import sys
  kit, odd = s.folder / "h/kits/scripted", [{"usd": {"total_cost": 0.2}}, {"usd": "free"}, {"read": 7.5}, {"written": [1]}, {"new": 1e300}, {"out": 2**64 - 1}, {"read": 2**63 - 1}, {"read": 2**63 - 1, "usd": -1, "who": {}}]
  (kit / "script.py").write_text(f"""#!{sys.executable}
import json, pathlib, time
n = sum(name.startswith("reply") for name, _ in json.loads(pathlib.Path("ask.json").read_text())["history"])
while not pathlib.Path({str(s.folder)!r}, f"goes{{n}}").exists(): time.sleep(0.01)
print(json.dumps({{"text": f"say('heard {{n}}')"}}), flush=True)
print(json.dumps({{"done": {{"used": 1000, **{odd!r}[min(n, {len(odd) - 1})]}}}}), flush=True)
""")
  ends = lambda: [one for one in s.jobs.glob("reply*/end")]
  for n, cost in enumerate(odd):
    s.send({"key": f"hi{n}", "to": "main", "say": "hi"})
    s.until("a reply that waits", 60, lambda: s.rows("select 1 from call where name glob 'reply*'"))
    stuck = n % 2 == 0  # as a session that ended at that reply: its end stands on the disk, and each start brings it again
    if stuck: s.until("its job", 60, lambda: len([*s.jobs.glob("reply*/claim")]) > len(ends())); s.end()
    was = len(ends()); (s.folder / f"goes{n}").touch()
    if stuck:
      limit = time.monotonic() + 60
      while len(ends()) == was and time.monotonic() < limit: time.sleep(0.01)
      s.begin_again()
    s.until(f"what the reply that cost {cost} says", 60, lambda: any(said[4] == f"heard {n}" for said in s.said("say"))); s.rest(60)
  law(s.answer(s.ask("a", "answer(6 * 7)")) == 42, "the session does not go on")
