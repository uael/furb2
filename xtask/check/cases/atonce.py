def atonce(s):
  """Each agent asked its model as soon as it could, so many at one moment met the limit of an account, and nobody could set how many. One above the number waits with nothing lost."""
  import sys
  runs, goes, toml = s.folder / "runs", s.folder / "goes", s.folder / "h/furb.toml"
  runs.mkdir(); goes.mkdir()
  (s.folder / "h/kits/scripted/script.py").write_text(f"""#!{sys.executable}
import json, pathlib, time
agent = pathlib.Path.cwd().parts[-3]
runs, goes = pathlib.Path({str(runs)!r}), pathlib.Path({str(goes)!r})
if agent != "main":
  (runs / agent).touch()
  while not (goes / agent).exists(): time.sleep(0.02)
  (runs / f"{{agent}}.end").touch()
print(json.dumps({{"text": "say('heard')" if agent == "main" else "answer(1)"}}), flush=True)
print(json.dumps({{"done": {{"used": 9}}}}), flush=True)
""")
  toml.write_text('at_once = "3"\n' + (toml.read_text() if toml.exists() else "")); s.again()
  asked = {}
  ran = lambda agent: (runs / agent).exists()
  now = lambda: sorted(one.name for one in runs.iterdir() if "." not in one.name and not (runs / f"{one.name}.end").exists())
  lines = lambda agent: [json.loads(row) for out in (s.place / agent / "jobs").glob("reply*/out") for row in out.read_text().splitlines()]
  waits = lambda agent: ([row["waits"] for row in lines(agent) if "waits" in row] or [""])[-1]
  def ask(agent, model="scripted"):
    s.send({"key": agent, "to": agent, "begin": {"model": model, "given": {"by": "main"}}})
    [got] = s.send({"key": f"ask {agent}", "to": agent, "ask": "say 1", "answer_type": "int"})
    asked[agent] = f"ask{got['row']}"
    s.until(f"{agent} asks or waits", 60, lambda: ran(agent) or waits(agent))
  def go(*agents):
    for agent in agents: (goes / agent).touch()
  def ends(agent): law(s.answer(asked[agent], agent, most=60) == 1, agent, "gave", s.said("answer", agent))

  for n in range(6): ask(f"k{n}")
  law(now() == ["k0", "k1", "k2"], "of six agents with three places these ask", now())
  law(waits("k5") == "3 at once is the most for all models, and 2 came first. /config at_once changes it", "one that waits says", waits("k5"))
  s.send({"key": "word", "to": "main", "say": "hi"})
  s.until("an answer to a person while all places are taken", 30, lambda: s.said("say"))
  law(now() == ["k0", "k1", "k2"], "beside a person these ask", now())
  s.send({"key": "stop", "to": "k5", "stop": asked["k5"]})
  s.until("the end of one that waited and was stopped", 30, lambda: not s.rows("select name from call", "k5"))
  go("k0"); ends("k0"); s.until("the next one", 30, lambda: ran("k3"))
  law(now() == ["k1", "k2", "k3"] and not ran("k5"), "the one that waited longest is not next", now())
  said = len(lines("k4")); s.end(); s.begin_again()
  s.until("k4 to wait on after a kill, or to ask", 60, lambda: len(lines("k4")) > said or ran("k4"))
  law(now() == ["k1", "k2", "k3"], "after a kill these ask", now(), {agent: ([(one.name, sorted(it.name for it in one.iterdir())) for one in (s.place / agent / "jobs").glob("reply*")], s.rows("select name from call", agent), lines(agent)[-2:]) for agent in ("k1", "k2", "k3", "k4")})

  try: why = s.gives('/config at_once "scripted none"')
  except Exception as said: why = said
  law("above 0" in str(why), "what is no bound is taken:", why)
  s.gives('/config at_once "1"'); s.until("the new number", 30, lambda: waits("k4")[:9] == "1 at once")
  go("k1"); ends("k1")
  law(now() == ["k2", "k3"], "with a smaller number while they work these ask", now())
  s.gives('/config at_once "9, scripted-b 1, */high 1"'); s.until("a place by the new number", 30, lambda: ran("k4"))
  go("k2", "k3", "k4")
  for agent in "k2", "k3", "k4": ends(agent)

  for agent, model in ("b0", "scripted-b"), ("b1", "scripted-b"), ("c0", "scripted/high"), ("c1", "scripted/high"), ("a0", "scripted"): ask(agent, model)
  law(now() == ["a0", "b0", "c0"], "with a bound for one model and one for an effort these ask", now())
  law(waits("b1")[:36] == "1 at once is the most for scripted-b" and waits("c1")[:32] == "1 at once is the most for */high", "they say", waits("b1"), waits("c1"))
  go("a0", "b0", "b1", "c0", "c1")
  for agent in "a0", "b0", "b1", "c0", "c1": ends(agent)
  law(not ran("k5"), "one that was stopped while it waited asked a model")
