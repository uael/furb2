def daily(s):
  """What an agent did each day of a week in the harness before this one had no check here: notes beside the project, the input of a command, its errors apart, another folder, a step until it holds, and its own function by its name."""
  s.answer(s.ask("a", "def mine(): return 'kept'", "answer(str(await bash('mkdir -p lib; cd lib; pwd; echo first > \"$TMPDIR/note\"')))"))
  got = s.answer(s.ask("b", """got = {"input": str(await bash("tr a-z A-Z", "given"))}
got["output"] = str(await bash('{ echo out; echo err >&2; } 2> "$TMPDIR/errors"'))
got["errors"] = str(await bash('cat "$TMPDIR/errors"'))
at = str(await bash('echo "$TMPDIR"')).strip()
got["note"] = str(await read(at + "/note"))
me.cwd = "lib"
got["folder"] = str(await bash("pwd")).strip().split("/")[-1]
await write("made", "here")
got["file"] = str(await bash("cat made"))
me.cwd = "."
tries = 0
while not await ask(bool, "does it hold?", first_programs=[f"answer({tries} == 2)"]): tries += 1
got["tries"] = tries
forget([], "nothing of it")
got["source"] = inspect.getsource(mine).strip()
answer(got)"""))
  law(got == {"input": "GIVEN", "output": "out\n", "errors": "err\n", "note": "first\n", "folder": "lib", "file": "here", "tries": 2, "source": "def mine(): return 'kept'"}, "an agent got", got)
