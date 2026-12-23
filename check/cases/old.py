"""What furb-land did wrong, played once more on the real program. check/lessons.toml names each by its cause."""

def unlogged(s):
  """A log that is gone beside the jobs that it named gave the output of an old command to a new one, which never ran."""
  s.answer(s.ask("a", "answer((await bash('echo old')).strip())")); s.rest(); s.end()
  for one in (s.place / "main").glob("log*"): one.unlink()
  s.start()
  s.until("why it does not begin", 20, lambda: s.daemon.poll() is not None)
  law("is gone" in s.told() and str(s.place) in s.told(), "nobody reads what is gone and what to do:", s.told())
  law((s.place / "main").is_dir(), "what still stood is gone too")

def cased(s):
  """Two agents whose names differ in the case of a letter shared one folder on a disk that ignores it, so one got the output of the other."""
  got = s.answer(s.ask("a", """got = []
for n in ('Review', 'review'): got.append(await ask(str, 'x', await start_agent(n), first_programs=[f"answer((await bash('echo {n}')).strip())"]))
answer(got)"""), most=30)
  law(got == ["Review", "review"], "the two agents give", got)

def uncopied(s):
  """A write that a kill cut left its hidden copy in the folder of the person for ever."""
  hidden = lambda: [p.name for p in s.work.iterdir() if p.name[0] == "." and p.name != ".furb"]
  s.ask("a", "for n in range(200): await write('big', str(n) * 9_000_000)"); s.until("a hidden copy", 20, hidden); s.end()
  law(hidden(), "no copy stood there at the kill, so this proves nothing")
  s.begin_again(); s.send({"key": "k", "to": "main", "stop": s.said("ask", calls=False)[-1][1]}); s.until("a folder without it", 20, lambda: not hidden())

def unasked(s):
  """`furb ask` waited for ever once somebody else had stopped its question."""
  (s.folder / "h/kits/scripted/words").write_text("await asyncio.sleep(60)")
  p = subprocess.Popen([FURB, "ask", "hi"], cwd=s.work, env=s.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
  try:
    s.until("the ask", 20, lambda: s.said("ask", calls=False)); [(row,)] = s.rows("select max(row) from entry where kind = 'ask'")
    s.send({"key": "x", "to": "main", "stop": f"ask{row}"})
    code = p.wait(10); told = p.stdout.read(); law(code == 1 and "stop" in told, "it ends with", code, told)
  finally: p.kill()

def unread(s):
  """The text of the engine was away for a moment, as while git changes a branch, and the daemon ended with all that ran."""
  s.end(); texts = s.folder / "root"; texts.mkdir()
  for one in "text", "kits", "interpreter", "window": shutil.copytree(ROOT / one, texts / one)
  s.env = {**s.env, "FURB_ROOT": str(texts)}; s.begin_again(); s.answer(s.ask("a", "answer(1)"))
  engine, away = texts / "text/engine.py", texts / "away"
  engine.rename(away); time.sleep(2); law(s.daemon.poll() is None, "the daemon ended:", s.told())
  away.rename(engine); law(s.answer(s.ask("b", "answer(2)")) == 2, "it answers no more")

def halved(s):
  """Half a character, as an emoji cut in two, ended the daemon at each start."""
  for n, code in enumerate(("print(chr(0xd83d)); answer(1)", "answer(chr(0xd83d))", "await bash('echo ' + chr(0xd83d)); answer(1)", "say(chr(0xd83d)); answer(1)", "await write('f', chr(0xd83d)); answer(1)", "answer({chr(0xd83d): 1})")):
    s.ask(f"a{n}", code); time.sleep(0.5); law(s.daemon.poll() is None, code, "ends the daemon:", s.told())
  s.again(); law(s.answer(s.ask("z", "answer(2)")) == 2, "it answers no more after a start")
