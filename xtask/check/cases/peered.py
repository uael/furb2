import shutil
from kills import ROOT
def peered(s):
  """A stranger could only believe that his own way for agents to work together needs no change of furb. Here is one, `xtask/check/peers`, with each kit of furb off."""
  toml, home = s.folder / "h/furb.toml", s.folder / "h/kits"
  shutil.copytree(ROOT / "xtask/check/peers", home / "peers")
  (home / "scripted/words").write_text("for p in [p for p in asks.values() if p.id != 'room']: answer('right', p.id) if me.name != 'main' else None")
  s.rest(); toml.write_text('model = "scripted"\nkits.scripted.on = true\nkits.peers.on = true\n' + "".join(f"kits.{one.parent.name}.on = false\n" for one in sorted((ROOT / "kits").glob("*/kit.toml"))))
  s.again()
  does = lambda key, program, most=60: s.answer(s.ask(key, program), most=most)
  law((got := does("alone", "answer([n for n in ('start_agent', 'fork', 'decide', 'wish') if n in globals()])")) == [], "a kit of furb is still on:", got)
  met = "while len([part for part in (await peers()).values() if part]) < 2: await asyncio.sleep(0.1)\n"
  got = does("team", "await asyncio.gather(join('api', 'the server'), join('ui', 'the page'))\n" + met + "answer(await peers())")
  law(got == {"main": "", "api": "the server", "ui": "the page"}, "who is here:", got)
  got = does("twice", "try: got = await join('api', 'x')\nexcept Refused as why: got = str(why)\nanswer(got)")
  law("is here already" in str(got), "a name that is taken gives", got)
  law((got := does("asks", "answer(await everyone('Is your part done?'))")) == {"api": "right", "ui": "right"}, "they answer", got)
  law((got := does("votes", "answer(await settle('Which way?', ['left', 'right']))")) == "right", "they decide", got)
  for name in ("api", "ui"): s.until(f"the decision reaches {name}", 20, lambda: any(said[4] == "Decided: right" for said in s.said("message", name, calls=False)))
  s.end(); s.begin_again()  # each has its own past, so a kill of all changes nothing
  law((got := does("after", "answer([await peers(), await everyone('And now?')])")) == [{"main": "", "api": "the server", "ui": "the page"}, {"api": "right", "ui": "right"}], "after a kill", got)
  law((got := does("leaves", "await leave('ui')\nanswer(await peers())")) == {"main": "", "api": "the server"}, "once one left", got)
