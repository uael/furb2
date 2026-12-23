def prompts(s):
  """An agent reads what a command wrote so far and answers its prompt, with no stop: before, it knew no way but to wait for the limit of the command."""
  got = s.answer(s.ask("a", """asks = bash("rm -f $TMPDIR/in; mkfifo $TMPDIR/in; exec 3<>$TMPDIR/in; printf 'your name? '; read -r name <&3; echo hello $name", timeout=60)
so_far = await bash(f"until grep 'name?' $TMPDIR/../jobs/{asks.id}/out 2> /dev/null; do sleep 0.1; done", timeout=60)
await bash("echo Ada > $TMPDIR/in")
answer([str(so_far).strip(), str(await asks).strip()])"""))
  law(got == ["your name?", "your name? hello Ada"], "what it read while the command ran, and its end after the answer:", got)
