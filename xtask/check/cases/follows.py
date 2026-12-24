def follows(s):
  """After a new model of the session only the first agent and those begun later took it: each one that lived already kept the older one."""
  s.answer(s.ask("a", "await start_agent('helper'); await start_agent('fixed', 'scripted'); answer(1)"))
  s.answer(s.ask("copies", "await fork('copied', source='fixed'); await fork('chosen', model='scripted'); await fork('taken', source='helper'); answer(1)"))
  s.gives("/start_agent writer")
  names, own = ("main", "writer", "helper", "taken", "fixed", "copied", "chosen"), ("fixed", "copied", "chosen")
  before = {name: s.answer(s.ask("was " + name, "answer(me.model)", to=name), name) for name in names}
  law(set(before.values()) == {"scripted"}, "they began with other models, so this proves nothing:", before)
  told = s.gives("/config model scripted-two place=session")
  after = {name: s.answer(s.ask("now " + name, "answer(me.model)", to=name), name) for name in names}
  law(after == {**dict.fromkeys(names, "scripted-two"), **dict.fromkeys(own, "scripted")}, "who has which model:", after, told)
  s.gives("/start_agent late")
  late = s.answer(s.ask("now late", "answer(me.model)", to="late"), "late")
  law(late == "scripted-two", "an agent that began after the change has the model", late)
