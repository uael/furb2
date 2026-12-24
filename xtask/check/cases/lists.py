def lists(s):
  """A person who has no login for the one model that an agent names for small work had agents that waited for ever, and he could not say which of his models are for that."""
  home = s.folder / "h"; mine = home / "furb.toml"
  s.end()
  for name in "aa", "bb", "cc":
    folder = home / "kits" / name; folder.mkdir(parents=True); program = folder / "it.py"
    lists = f'cheap = "{name}-small/low"\n' if name != "cc" else ""
    (folder / "kit.toml").write_text(f'about = "One."\ndefault = true\n[provider]\nmodels = ["{name}-small", "{name}-big"]\nprogram = "it.py"\nwho = true\n{lists}efforts = {{ "*" = ["low", "high"] }}\n[settings.size]\ntype = "number"\ndefault = 1\nabout = "A size"\n')
    who = f'{{m: {{"why": "nobody is signed in"}} if __import__("os").path.exists("{folder}/out") else {{"who": "you"}} for m in ("{name}-small", "{name}-big")}}'
    program.write_text(f"#!/usr/bin/env python3\nimport json, sys\nprint(json.dumps({who} if sys.argv[1:] == ['who'] else {{'done': {{'used': 1}}}}))\n")
    program.chmod(0o755)
    (folder / "agent.py").write_text(f'"""{name}: a kit with a size."""\n')
  out = lambda name, to: (home / "kits" / name / "out").write_text("") if to else (home / "kits" / name / "out").unlink()
  def begun(id, name):
    """The model with which an agent begins that another one names so."""
    name = s.answer(s.ask(id, f"try: answer(await start_agent('{id}1', '{name}'))\nexcept Refused as why: answer('refused: ' + str(why))", "str"), most=60)
    if name.startswith("refused"): return name
    return json.loads(s.rows("select said from entry order by row limit 1", name)[0][0])[2]
  mine.write_text(mine.read_text() + "kits.claude.on = false\nkits.codex.on = false\n")
  out("aa", True); s.start(); s.until("the door", 60, s.say).close()
  law((got := begun("a", "cheap")) == "bb-small/low", "the first of the providers that is signed in is", got)
  law((got := begun("b", "strong")) == 'scripted', "with no model for hard work an agent begins with", got)
  mine.write_text(mine.read_text() + 'cheap = ["aa-small", "gone/x", "cc-small/high", "bb-small"]\nstrong = ["bb-big/high"]\nmodels.cheap.kits.cc.size = 5\n')
  s.answer(s.ask("c", "answer(await config('cheap'))", "str"), most=60)
  law((got := begun("d", "cheap")) == "cc-small/high", "the first of his list that answers is", got)
  law((got := begun("e", "strong")) == "bb-big/high", "his model for hard work is", got)
  law("cc-small/high" in str(got := s.answer(s.ask("f", "answer(str(await model('cheap')) + ' ' + me.model)", "str"), most=60)), "/model cheap gives", got)
  s.answer(s.ask("g", "answer(1)", "int"), most=60)                 # what the new model brings stands before a later ask
  law(s.rows("""select 1 from entry where said like '["kit",%"cc"%"size":%5%'"""), "a kit does not have the size that he gave his cheap models")
  got = s.answer(s.ask("h", "answer(str(await asyncio.gather(model('cheap'), effort('low'))) + ' ' + me.model)", "str"), most=60)
  law(got.endswith(" cc-small/low"), "an effort that was said while his cheap model was still sought is lost", got)
  got = s.answer(s.ask("i", "try: answer(str(await config('model', 'strong')))\nexcept Refused as why: answer('refused: ' + str(why))", "str"), most=60)
  law(not got.startswith("refused") and 'model = "strong"' in mine.read_text(), "the model of each new session cannot be his strong one", got)
  law((got := s.answer(s.ask("j", "answer(me.model)", "str"), most=60)) == "bb-big/high", "with model = strong an agent works with", got)
