def askedby(s):
  """The words of an agent of another session stood there as those of the person, so it was obeyed as he is, and a guest could have spoken for one."""
  import subprocess
  # both sessions read these words: a late word of the other one wakes the first agent too, which once answered the next ask of the case
  (s.folder / "h/kits/scripted/words").write_text("p = asking.get()\nif '@' in p.asker[1:]:\n  say('a word before', p.asker)\n  answer(f'seven for {p.asker}')")
  room = s.folder / "b"; room.mkdir()
  made = subprocess.run([s.program, "sessions", "new", "b"], cwd=s.folder, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
  law(not made.returncode, "furb sessions new says", made.stderr)
  other, me = made.stdout.strip(), f"main@{s.place.name}"
  furb = lambda *words: f"[(await bash({subprocess.list2cmdline([str(s.program), '--in', other, *words])!r}, ok=None))]"
  try:
    got = s.answer(s.ask("a", f"[one] = {furb('ask', 'how many')}\nanswer([str(one), one.code])"), most=60)
    law(got[1] == 0 and f"seven for {me}" in got[0] and "main: a word before" in got[0], "the other session answers", got)
    got = s.answer(s.ask("b", f"[one] = {furb('say', '/run 40 + 2')}\n[two] = {furb('say', '/allow carl read')}\nanswer([str(one).strip(), one.code, str(two), two.code])"), most=60)
    law(got[:2] == ["42", 0], "a command of an agent there gives", got)
    law(got[3] and "only a person gives a right" in got[2], "an agent gives a right there:", got)
    at = s.place.parent / other / "main/log"
    import sqlite3
    db = sqlite3.connect(f"file:{at}?mode=ro", uri=True)
    s.answer(s.ask("c", f"say('it is \"done\" now', 'main@{other}')\nsay('lost words', 'main@nowhere')\nanswer(1)"), most=60)
    s.until("the words of an agent in the other session", 30, lambda: [one for one, in db.execute("select said from entry where kind = 'message' and said like '%now%'") if json.loads(one)[1] == me and json.loads(one)[4].endswith('it is "done" now')])
    s.until("the word that nobody got", 30, lambda: any("no session has the name nowhere" in str(one) for one in s.rows("select said from entry where kind = 'done'")))
    said = [json.loads(one) for one, in db.execute("select said from entry where kind in ('ask', 'command') and cause = 0 order by row")]; db.close()
    law([one[5] if one[0] == "ask" else one[1] for one in said] == [me, me], "who spoke stands there as", said)
  finally: subprocess.run(["pkill", "-KILL", "-f", f"serve {room.resolve()}"])
  s.allow("bob", "speak")
  [got] = s.send({"key": "f", "to": "main", "command": "/run 1", "by": "main@1"}, who="bob")
  law("not command" in got.get("why", ""), "a guest who may speak gives a command by the name of an agent:", got)
  [got] = s.send({"key": "g", "to": "main", "say": "hi", "by": "main@1"}, who="bob")
  law("only who may command" in got.get("why", ""), "a guest speaks for an agent:", got)
  for line in {"say": "hi", "by": "@ada"}, {"say": "hi", "by": "main"}, {"say": "hi", "by": "a.b@1"}, {"answer": "ask1", "value": 1, "by": "main@1"}:
    [got] = s.send({"key": json.dumps(line), "to": "main", **line})
    law("why" in got, "this line is taken:", line, got)
  s.send({"key": "h", "to": "main", "say": "hello", "by": "main@1"})
  law([one[1] for one in s.said("message", calls=False) if one[4] in ("hi", "hello")] == ["main@1"], "the log holds", s.said("message", calls=False))
