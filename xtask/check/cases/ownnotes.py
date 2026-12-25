def ownnotes(s):
  """An agent that keeps notes asked a command for its own folder first, and then wrote a path of 70 letters each time."""
  s.answer(s.ask("begin", "answer(await start_agent('kid'))"))
  got = {who: s.answer(s.ask(who, f"""await write("$TMPDIR/notes.md", "{who}\\n")
await bash('echo more >> "$TMPDIR/notes.md"')
got = [str(await read("$TMPDIR/notes.md")), [name for name, _ in await files(["$TMPDIR/*.md"])]]
me.cwd = "$TMPDIR"
got += [str(await read("notes.md")), str(await bash("cat notes.md"))]
me.cwd = "."
answer([*got, str(await bash("ls -A"))])""", to=who), who) for who in ("main", "kid")}
  for who, (text, names, below, told, work) in got.items():
    law(text == below == told == f"{who}\nmore\n" and names == ["$TMPDIR/notes.md"], f"{who} finds in its own folder", [text, names, below, told])
    law("TMPDIR" not in work, "a note stands in the folder of the work", work)
  # The session was begun inside of a command of another one.
  s.env["FURB_SESSION"] = "/none"; s.again()
  got = s.answer(s.ask("where", "answer(str(await bash('echo $FURB_SESSION')))"), most=60).strip()
  law(got == str(s.place.resolve()), "a command finds its session at", got)
