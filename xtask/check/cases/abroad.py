import sqlite3, subprocess
def abroad(s):
  """An agent reached one of another session only by a command, so a stop of its question left that one at work, and a start lost what the command waited for."""
  tells, waits = ["answer('seven for ' + asking.get().asker)"], ["await bash('sleep 300')"]
  room = s.folder / "b"; room.mkdir()
  made = subprocess.run([s.program, "sessions", "new", "b"], cwd=s.folder, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
  law(not made.returncode, "furb sessions new says", made.stderr)
  other, me = made.stdout.strip(), f"main@{s.place.name}"
  def there(kind, field=slice(None)):
    db = sqlite3.connect(f"file:{s.place.parent / other / 'main/log'}?mode=ro", uri=True, timeout=10)
    try: return [json.loads(said)[field] for said, in db.execute("select said from entry where kind = ? order by row", (kind,))]
    finally: db.close()
  try:
    got = s.answer(s.ask("a", f"answer([await ask(str, 'how many', 'main@{other}', {tells}), await ask(str, 'and by name', 'main@b', {tells})])"), most=90)
    law(got == [f"seven for {me}"] * 2, "the other session answers", got)
    got = s.answer(s.ask("b", f"answer([await talk('main@{other}', say='a word'), sorted(one['name'] for one in await talk('main@{other}', look='', agents=True))])"), most=60)
    law(got == ["main", ["main"]], "a word and a look there give", got)
    law([one[1] for one in there("message") if one[4] == "a word"] == [me], "the word stands there as", there("message"))
    got = s.answer(s.ask("c", "try: await ask(str, 'x', 'main@nowhere')\nexcept Refused as why: answer(str(why))"), most=60)
    law("no session has the name nowhere" in got, "a session that is none gives", got)

    # A kill here loses no question that waits there, and asks it once.
    s.ask("d", f"one = ask(str, 'slow first', 'main@{other}', {waits})\nanswer(await one)")
    s.until("the slow question there", 60, lambda: any(one[3] == "slow first" for one in there("ask")))
    s.again()
    link = "select row from entry where kind = 'ask' and said like '%slow first%'"
    db = sqlite3.connect(f"file:{s.place.parent / other / 'main/log'}?mode=ro", uri=True); [[row]] = db.execute(link).fetchall(); db.close()
    ran = subprocess.run([s.program, "--in", other, "say", f"/run answer('late', 'ask{row}')"], env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    law(not ran.returncode, "the answer there gives", ran.stderr)
    s.until("the answer after a kill", 60, lambda: any(said[2:4] and "late" in said for said in s.said("answer")))

    # A question that its agent takes back ends there too.
    s.ask("e", f"two = ask(str, 'slow second', 'main@{other}', {waits})\nwhile not (await bash('ls')).count('free'): await asyncio.sleep(0.1)\ntwo.cancel()\nanswer(1)")
    s.until("the second question there", 60, lambda: any(one[3] == "slow second" for one in there("ask")))
    (s.work / "free").touch()
    s.until("the stop there", 60, lambda: there("stop"))
    s.until("the end of the call here", 60, lambda: not s.rows("select 1 from call where name like 'ask%'"))
    law([one[3] for one in there("ask")].count("slow first") == 1, "asked there:", there("ask"))
    s.until("the end of each link", 20, lambda: subprocess.run(["pgrep", "-P", str(s.daemon.pid), "-f", "furb socket"], capture_output=True).returncode)
  finally: subprocess.run(["pkill", "-KILL", "-f", f"serve {room.resolve()}"])
