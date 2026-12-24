def sofar(s):
  """An agent that owed a word on a command after a minute had no way to see what it wrote so far: one told a count that it had read nowhere."""
  id = s.ask("a", """slow = bash("echo one; echo two >&2; until [ -e go ]; do sleep 0.05; done; echo three")
while "two" not in (seen := await slow.so_far()): await asyncio.sleep(0.05)
await bash("touch go")
answer([str(seen), str(await slow), str(await slow.so_far())])""")
  got = s.answer(id, most=30)
  law(got == ["one\ntwo\n", "one\ntwo\nthree\n", "one\ntwo\nthree\n"], "what a command wrote so far reads", got)
