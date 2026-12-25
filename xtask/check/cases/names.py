def names(s):
  """A session was called by the first words that anybody said there, cut in the middle: a greeting, or a notice of furb."""
  import subprocess
  toml = s.folder / "h/furb.toml"; toml.write_text(toml.read_text().replace("kits.projects.names = false", "kits.projects.names = true"))
  (s.folder / "h/kits/scripted/words").write_text("""if asking.get().id == 'room': say('ok')
else: answer('' if 'hello' in next(said for name, said in history if name == asking.get().id) else 'Red door')""")
  s.env.update(PATH=f"{os.path.dirname(s.program)}:{os.environ['PATH']}", TERM="dumb")  # the command of the kit finds this furb, and not that of who plays this
  s.again()
  def row():
    got = subprocess.run([s.program, "sessions", "--json"], cwd=s.folder, env=s.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return next(one for one in json.loads(got.stdout)["sessions"] if one["id"] == s.place.name)
  asked = lambda: [one for name in s.agents() if name != "main" for one in s.said("answer", name) if str(one[1])[:3] == "ask"]
  s.send({"key": "notice", "to": "main", "say": "speed brings kits.memory.without", "by": "main@1"})
  s.send({"key": "a", "to": "main", "say": "hello"})
  s.until("model that reads the greeting", 60, asked)
  law((one := row())["name"] == s.work.name and (one["named"], one["first"]) == ("folder", "hello"), "after a greeting it is", one)
  s.send({"key": "b", "to": "main", "say": "Repair the login of the tracker"})
  s.until("name", 60, lambda: row()["named"] == "model"); law(row()["name"] == "Red door", "it is named", row())
  law("Blue door" in (got := s.gives("/rename_session Blue door")), "he is told", got)
  before = len(s.said("say")); s.send({"key": "c", "to": "main", "say": "And the logout"})
  s.until("reply to it", 60, lambda: len(s.said("say")) > before)
  law((one := row())["named"] == "person" and one["name"] == "Blue door" and len(asked()) == 2, "after his own name it is", one, "and asked were", asked())
