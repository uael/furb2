def stuck(s):
  """Each kit went off for two minutes, and a person got a question for each of 41 agents, though all went on by themselves once the kits were back."""
  from kills import ROOT
  toml, names = s.folder / "h/furb.toml", ["main", "one", "two"]
  off = 'model = "scripted"\n' + "".join(f"kits.{one.parent.name}.on = false\n" for one in sorted((ROOT / "kits").glob("*/kit.toml")))  # those of a stranger do not stand below the root
  law(s.answer(s.ask("a", "await start_agent('one')\nawait start_agent('two')\nanswer(2)")) == 2, "no agents began")
  (s.folder / "h/kits/scripted/words").write_text("answer(7)")
  asks = {name: s.ask(f"before {name}", to=name) for name in names}
  law(all(s.answer(id, name) == 7 for name, id in asks.items()), "with the kit there is no answer, so this proves nothing"); s.rest()
  toml.write_text(off + "kits.scripted.on = false\n")
  s.until("an end of the kit", 20, lambda: "false" in s.gives("/config kits.scripted.on").splitlines()[0])
  asks = {name: s.ask(f"after {name}", to=name) for name in names}
  to_people = lambda name: [said for said in s.said("ask", name) if said[2][:1] == "@"]
  s.until("a word of each agent", 30, lambda: all(map(to_people, names)))
  for name in names:
    [(_, _, to, answer_type, text, how)] = to_people(name)
    law(answer_type == "None" and how and how[0].get("state") == "stuck" and "no kit that is on answers" in how[0]["why"], name, "asks", to, how, text)
  toml.write_text(off + "kits.scripted.on = true\n")
  law(all(s.answer(id, name) == 7 for name, id in asks.items()), "an answer differs once the kit is back")
  s.until("the end of all that ran, the question to people too", 20, lambda: not s.calls())  # a look of a kit for its files can end after the answer
  law([len(to_people(name)) for name in names] == [1, 1, 1], "people read", [to_people(name) for name in names])
