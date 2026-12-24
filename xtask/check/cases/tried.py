def tried(s):
  """A text that no agent of a session could take was found only once it stood there: a trial took one log, and an agent that lived something else refused it."""
  kit = s.folder / "h/kits/tells"  # one that stands: a new one that does not run brings nothing, and its agent goes on
  kit.mkdir(); (kit / "kit.toml").write_text('about = "It tells."\ndefault = true\n'); (kit / "agent.py").write_text("N = 1\n"); s.again()
  s.answer(s.ask("a", "answer(1)")); s.rest()
  for name in "second", "third":
    s.send({"key": name, "to": name, "begin": {"model": "", "given": {}}}); s.answer(s.ask(f"on {name}", "seen = 1\nanswer(1)", to=name), name)
  s.send({"key": "end third", "to": "third", "end": "keep"}); s.until("its end", 30, lambda: s.rows("select ended from life", "third") == [(1,)])
  import subprocess
  def tries(text, log=None):
    at = s.folder / "ask"; at.mkdir(exist_ok=True)
    (at / "ask.json").write_text(json.dumps({"log": str(log or s.place), "snapshots": str(s.folder / "h/snapshots"), "kit": "tells", "text": text, "given": {}}))
    got = subprocess.run([str(s.program), "try", str(at), "serve", str(s.work)], env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return got.returncode, dict(json.loads(line) for line in got.stdout.splitlines()), got.stderr
  code, told, err = tries("N = 2\n")
  law((code, told) == (0, {"main": None, "second": None}), "a good text is told as", code, told, err)
  code, told, err = tries("if me.name == 'second': raise ValueError('it does not fit')\n")
  law(code == 0 and told.get("main", 1) is None and "it does not fit" in str(told.get("second")), "a text that one agent refuses is told as", code, told, err)
  (empty := s.folder / "none").mkdir()
  code, told, err = tries("N = 2\n", empty)
  law(code != 0 and "no agent lives" in err, "a folder with no agent is told as", code, told, err)
