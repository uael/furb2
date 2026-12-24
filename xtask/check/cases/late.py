def late(s):
  """A command that ran out of time raised also with ok=None, so its program ended there, and the words named no limit."""
  runs = "bash('echo ready; sleep 600', timeout=2{more})"
  got, code = s.answer(s.ask("a", f"try: got = await {runs.format(more=', ok=None')}; got = [got, got.code]\nexcept Refused as why: got = [str(why), 'none, since it raised']\nanswer(got)"))
  law(code == 124 and got.startswith("ready\n") and got.endswith("[ended after 2 s, its timeout]\n"), "with ok=None its program goes on with", code, got)
  why = s.answer(s.ask("b", f"try: got = str(await {runs.format(more='')})\nexcept Refused as why: got = str(why)\nanswer(got)"))
  law(why.startswith("exit 124: echo ready") and "ready\n" in why and "[ended after 2 s, its timeout]" in why, "without it the agent reads", why)
