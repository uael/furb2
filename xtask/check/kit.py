"""kit.py KIT [--walks N] [--only WORDS] [--scenes]: is a kit right? In seconds, with no build and no daemon. KIT is a name in kits/, or a folder,
such as the clone of a repository of its own: furb-NAME holds the kit NAME, as /install takes it.

It plays the scenes of its check.py, then each planted fault against them, then N random orders (100) in which the kit is on, and says what breaks. A planted fault that no scene
sees is named, since only luck would find it. --only plays the scenes and the planted faults whose name holds these words, and --scenes the scenes
alone with whether each planted fault still finds its place, as each landing does that changes the kit.

  kit.py KIT --play STEP...    plays these steps in turn and prints all that the agent reads, and what is still open. A step is
    a program                  what the model answers, such as "print(await page('https://x.y'))". It is asked by a person who says "go on"
    /command words             a command of a person
    fail TEXT, end JSON        how the next open call ends: as a fault, or with this value. Without one each call ends well by itself
    hold                       from here no call ends by itself, but by fail or end
    copy, off, on, tick        a copy of the agent, the kit goes, it comes back, the clock reaches the next timer
    set NAME JSON              a setting takes another value
"""
# /// script
# requires-python = "==3.15.*"
# [tool.furb.example]
# when = "change"
# reads = [".agents/skills/kits", "xtask/check/kit.py", "xtask/check/orders.py", "crates/furb-agent/text", "crates/furb-agent/interpreter/kernel.py"]
# args = [".agents/skills/kits/green", "--walks", "20"]
# [tool.furb.kit]
# when = "asked"
# reads = ["xtask/check/kit.py", "xtask/check/orders.py", "crates/furb-agent/text", "crates/furb-agent/interpreter/kernel.py", "kits"]
# args = [".agents/skills/kits/green"]
# ///
import json, os, pathlib, re, signal, sys, tomllib, traceback, types

SEED = 7

def taken(kit):
  """Put a kit from any folder among those that xtask/check/orders.py knows, and give its name."""
  folder = next((one for one in (orders.root / "kits" / kit, pathlib.Path(kit)) if (one / "agent.py").is_file()), None)
  if not folder: sys.exit(f"{kit} is no folder with an agent.py, and no kit. There are: {', '.join(sorted(orders.GIVEN))}")
  name, given = re.sub("^furb-(kit-)?", "", pathlib.Path(os.path.abspath(folder)).name), tomllib.loads((folder / "kit.toml").read_text())
  orders.TEXTS[name] = (folder / "agent.py").read_text()
  orders.GIVEN[name] = {"folder": f"/kits/{name}", **{key: one["default"] for key, one in given.get("settings", {}).items()}}
  orders.CHECKS[name] = check = types.ModuleType(f"check of {name}")
  if (folder / "check.py").is_file(): exec(compile((folder / "check.py").read_text(), str(folder / "check.py"), "exec"), check.__dict__)
  return name

BOUNDS = (signal.SIGPROF, signal.ITIMER_PROF, 30), (signal.SIGALRM, signal.ITIMER_REAL, 300)
def bounded(what, f, *words):
  """What f gives, or the fault that it raises. One with no end after 30 s of its processor, or 5 minutes, is named with the place where it stands, and ends the run: on a full machine a good walk took over 30 s by the clock."""
  def hangs(_, frame): print(f"{what} has no end. After 30 s of work or 5 minutes it stands at:\n{''.join(traceback.format_stack(frame)[-6:])}", flush=True); os._exit(1)
  for sign, clock, most in BOUNDS: signal.signal(sign, hangs); signal.setitimer(clock, most)
  try: return f(*words)
  except orders.Broken as x: return f"{x}"  # a law says all that is wrong, and its place is always the same
  except Exception as x: return "".join(line for line in traceback.format_exception(x, limit=-3) if line.strip(" ~^\n"))
  finally:
    for _, clock, _ in BOUNDS: signal.setitimer(clock, 0)

def unnamed(check):
  """Each scene that somebody wrote and did not name in SCENES. One that another function calls is a part of that one."""
  those = [f for f in vars(check).values() if isinstance(f, types.FunctionType)]
  plays = {*getattr(check, "SCENES", {}).values(), *(f for f in those if any(f.__name__ in one.__code__.co_names for one in those))}
  return [k for k, f in vars(check).items() if k[0] != "_" and isinstance(f, types.FunctionType) and f.__module__ == check.__name__ and f.__code__.co_varnames[:f.__code__.co_argcount] == ("texts", "Walk") and f not in plays]

def proved(name, walks, words, alone=False):
  check, bad, faults = orders.CHECKS[name], 0, set()
  holds, scenes = {}, {one: f for one, f in getattr(check, "SCENES", {}).items() if words in one}
  for one, f in getattr(check, "SCENES", {}).items():
    if fault := bounded(f"the scene {one!r}", f, orders.TEXTS, orders.Walk): bad += 1; print(f"SCENE {one}: {'the same fault' if fault in faults else fault}"); faults.add(fault)
    else: holds[one] = f
  if bad: print(f"{bad} of {len(scenes)} scenes broke, so no planted fault and no walk was played: play these alone by --only, and the whole once they hold"); return True
  plants = [plant for plant in getattr(check, "PLANTS", []) if words in plant[0]]
  lost = [f"PLANT {fault}: its place stands {count} times in agent.py, and must stand once" for fault, old, _ in plants if (count := orders.TEXTS[name].count(old)) != 1]
  if alone: print(*lost, f"{len(holds)} scenes hold", sep="\n"); return bool(lost)
  missed = lost + [f"SCENE {one}: it stands in no SCENES, so nothing plays it" for one in unnamed(check)]  # told last: one that stood above 126 that were seen was cut off by a `tail`, and the whole was played again for its name
  for fault, old, new in plants:
    if orders.TEXTS[name].count(old) != 1: continue
    wrong = {**orders.TEXTS, name: orders.TEXTS[name].replace(old, new)}
    saw = next((one for one, f in holds.items() if bounded(f"the scene {one!r} with the planted fault {fault!r}", f, wrong, orders.Walk)), None)
    if saw: print(f"seen by {saw!r}: {fault}")
    else: missed.append(f"PLANT {fault}: no scene sees it")
  bad += len(missed); print(*missed, sep="\n", end="\n" * bool(missed))
  broken = [fault for n in range(walks * (not words)) if n % 4 and (fault := bounded(f"walk {n}", walked, name, n))]
  for fault in broken[:3]: print(f"WALK {fault[:1500]}")
  print(f"{len(scenes)} scenes, {len(plants)} planted faults, {walks * (not words)} walks: {bad + len(broken)} faults")
  if not scenes and not plants: print("nothing was played, so nothing is proved")
  return bool(bad or broken or not scenes)

def walked(name, n):
  """A walk with this kit and a random part of the others."""
  class With(orders.Walk):
    def __init__(self, texts, kits, *more): super().__init__(texts, [*dict.fromkeys([*kits, name])], *more)
  fault, seen = orders.walk(orders.TEXTS, SEED, n, Walk=With)
  return fault and "\n  ".join([fault, *(json.dumps(event)[:200] for event in seen[-6:])])

def play(name, steps):
  """What an agent with this kit reads of these steps, as a model would see it."""
  w, at, held = orders.Walk(orders.TEXTS, [name]), 0, False
  print(f"-- at its start it reads of the kit:\n{orders.TEXTS[name].partition('# What follows is in no text')[0].strip()}\n")
  def settles():
    while not held and (one := next(((n, a) for n, a in w.open.items() if a[0] != "reply" and (a[0] != "ask" or a[2][0][:1] == "@" and not any("state" in x for x in a[2][3] if isinstance(x, dict)))), None)): print(f"   {one[0]} {json.dumps(one[1][2])[:200]} ends well"); w.give(one[0], w.good(one[1][0], one[1][2]))
  replies = lambda: [n for n, a in w.open.items() if a[0] == "reply"]
  for step in steps:
    print(f">> {step}")
    word, _, rest = step.partition(" ")
    other = [n for n, a in w.open.items() if a[0] != "reply"]
    if step[0] == "/": w.command(step)
    elif step == "hold": held = True
    elif step == "copy": w.copy(); at = min(at, len(w.furb.history))
    elif step == "off": w.on.discard(name); w.step("kit", name, None)
    elif step == "on": w.on.add(name); w.step("kit", *w.kits[name])
    elif step == "tick": w.tick() if w.clock is not None else print("   no timer runs")
    elif word == "set": key, _, value = rest.partition(" "); w.kits[name][2] = {**w.kits[name][2], key: json.loads(value)}; w.step("kit", *w.kits[name])
    elif word in ("fail", "end") and other: w.give(other[0], [1, rest] if word == "fail" and w.open[other[0]][0] == "bash" else None if word == "fail" else json.loads(rest), rest if word == "fail" and w.open[other[0]][0] != "bash" else None)
    elif word in ("fail", "end"): print("   no call is open. Say hold before the step that makes one")
    else:
      if not replies(): w.say("")
      settles() if not replies() else None
      w.give(replies()[0], [step, 100])
    settles()
    if len(w.furb.history) < at: at = 0; print("   its past was cut, and this is all of it now")
    for who, text in w.furb.history[at:]: print(f"   #{who}: {text}")
    at = len(w.furb.history)
    for who, text in w.furb.inbox: print(f"   #{who} (in its next turn): {text}")
  print("-- open:", {n: a[2] for n, a in w.open.items()} or "nothing", "| a timer runs" * (w.clock is not None))
  return False

def main():
  words = sys.argv[1:]
  if not words or words[0] in ("-h", "--help"): print(__doc__); return True
  name = taken(words[0])
  if "--play" in words: return play(name, words[words.index("--play") + 1:])
  alone = "--scenes" in words; words = [word for word in words if word != "--scenes"]; given = dict(zip(words[1::2], words[2::2]))
  if wrong := given.keys() - {"--walks", "--only"}: sys.exit(f"there is no {', '.join(wrong)}. {__doc__}")
  return proved(name, int(given.get("--walks", 100)), given.get("--only", ""), alone)

if __name__ == "__main__":
  if os.environ.get("PYTHONHASHSEED") != "0": os.execve(sys.executable, [sys.executable, "-B", *sys.argv], {**os.environ, "PYTHONHASHSEED": "0"})  # so a walk comes again as it was
  import orders
  orders.quiet()
  code = main()
  sys.stdout.flush()
  orders.shutil.rmtree(orders.tempfile.tempdir, ignore_errors=True)
  os._exit(code)  # programs that still wait must not run while Python ends
