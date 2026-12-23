import signal, struct

def closed(s):
  """A command closed the files that it inherited and its supervisor was killed. The agent heard that it runs no more, while it ran on and no stop reached it."""
  command = 'for n in {3..255}; do eval "exec $n>&-"; done; echo $$ > new; mv new began; while :; do sleep 600; done'
  id = s.ask("a", f"try: got = str(await bash({command!r}))\nexcept (Refused, asyncio.CancelledError) as why: got = str(why)\nanswer(got)")
  group = int(s.until("command", 20, lambda: s.file("began")))
  held = lambda claim: struct.unpack_from("<II", claim.read_bytes())
  [claim] = [claim for claim in s.jobs.glob("bash*/claim") if held(claim)[1] == group]
  first = held(claim)[0]; os.kill(first, signal.SIGKILL)
  try:
    s.until("second supervisor", 20, lambda: held(claim)[0] != first)
    s.send({"key": "stop", "to": "main", "stop": claim.parent.name})
    s.until("answer", 20, lambda: s.said("answer"))
    law("killed from outside" not in s.answer(id), "the command runs, and the agent reads", s.answer(id))
    s.dies(group)
  finally:
    try: os.killpg(group, signal.SIGKILL)
    except (ProcessLookupError, PermissionError): pass
