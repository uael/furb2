"""The wall: each story of check/stories.toml is red until its play ran green on the real program.

uv run -q --no-project -p 3.14 --with pyte python -B check/wall.py [OWNER or STORY ..] [--red] [--kills | --deaf]

It builds furb, plays all, and prints for each owner how many are green, red and without a play, then the first reds in the order in which he meets them. A play that was not red like that at the last wall
goes once more with less beside it, so a loaded machine makes no red. target/wall.jsonl keeps each count with its hour, and target/wall.json why each red is red. --red plays what was red there. --kills ends the daemon at moments of chance while each play goes on.
--deaf plays them on a furb with nobody in it, where each play that is green is blind."""
import atexit, concurrent.futures, collections, contextlib, fcntl, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, tomllib
if "--deaf" in sys.argv: os.environ["FURB_PLAYED"] = str(pathlib.Path(__file__).resolve().parent / "deaf/furb")
import play

EXPERTS = "core", "daemon", "tui", "painter", "models", "knowledge", "proofs"
FIRST = {"real": "work-day.thin", "window": "work-day.window"}  # without these no other play of that kind can hold, and each would wait for its time

def owner(story): return story.who if story.who in EXPERTS else "kits outside"

def judged(story, kills=0):
  try: return play.play(story, kills)
  except Exception as fault: return f"the play itself: {fault!r}", ""

def laws():
  """Which laws of check/laws.toml nothing holds, and which name a holder that is gone."""
  held = {law: by for part in tomllib.loads((play.root / "check/laws.toml").read_text()).values() for law, by in part.items()}
  plays = {one.name for one in play.stories() if one.steps}
  tests = "".join(one.read_text() for where in ("check/engine.py", "kits/*/check.py", "crates/*/src/**/*.rs", "crates/*/tests/**/*.rs") for one in play.root.glob(where))
  gone = [by for by in held.values() if by[:6] == "story:" and by[7:] not in plays or re.match("engine|kit|rust", by) and by.partition(": ")[2] not in tests]
  return f"{len(held)} laws, {sum(not by for by in held.values())} that nothing holds yet" + f", and gone: {gone}" * bool(gone)

def main():
  with contextlib.suppress(PermissionError): os.nice(10)  # a command of an agent stands at the lowest place already
  begun, asked, kills = time.time(), [one for one in sys.argv[1:] if one[0] != "-"], 5 * ("--kills" in sys.argv)
  last = json.loads(kept.read_text()) if (kept := play.root / "target/wall.json").exists() else {}
  if "--red" in sys.argv: asked = [*last]
  those = [one for one in play.stories() if not asked or any(word in (owner(one), one.who) or one.name.startswith(word) for word in asked)]
  built = subprocess.run(["cargo", "build", "-q", "-p", "furb"], cwd=play.root, env={**os.environ, "CARGO_BUILD_WARNINGS": "warn"}, capture_output=True, text=True) if "FURB_PLAYED" not in os.environ else None
  if built and built.returncode: print("It does not build:", *re.findall(r"(?m)^error.*(?:\n +-->.*)?", built.stderr)[:3], sep="\n")
  plays, all_, why = [one for one in those if one.steps and (one.way != "model" or "FURB_ACCOUNTS" in os.environ)], {one.name: one for one in play.stories()}, {}
  if "--deaf" in sys.argv:
    with concurrent.futures.ProcessPoolExecutor(8) as pool: blind = [one.name for one, got in zip(plays, pool.map(judged, plays)) if not got and one.way != "count"]
    sys.exit(f"BLIND: {blind}" if blind else f"{len(plays)} plays are red on a furb with nobody in it")
  turn = open(kept.with_suffix(".turn"), "w")
  try: fcntl.flock(turn, fcntl.LOCK_EX | fcntl.LOCK_NB)
  except OSError: print("Another wall runs, and this one begins at its end", flush=True), fcntl.flock(turn, fcntl.LOCK_EX)
  still = pathlib.Path(tempfile.mkdtemp(prefix="fw", dir="/tmp"))
  if built:  # the program and its texts as they stand now, whatever others write or build meanwhile
    for one in ("crates/furb-agent", "crates/furb-client/widgets", "kits"): shutil.copytree(play.root / one, still / one)
    shutil.copytree(pathlib.Path.home() / ".cache/furb/interpreter", still / "interpreter", ignore=lambda _, names: {*names} - {"interpreter.wasm", "library.json"})  # where a release has it
    play.FURB = pathlib.Path(shutil.copy2(play.FURB, still / "furb"))
    os.environ |= {"FURB_PLAYED": str(play.FURB), "STILL": str(still)}
  atexit.register(shutil.rmtree, still, True)
  judged(play.Story("ready", "proofs real 1 | A new interpreter is compiled once\nsay Hello\nsee/150 heard: Hello"))
  dead = {way: got[0] for way, name in FIRST.items() if any(one.way == way for one in plays) and (got := judged(all_[name]) and judged(all_[name]))}
  dead |= {"window": dead["real"]} if "real" in dead else {}
  go = []
  for one in plays:
    if one.way in dead: why[one.name] = f"{FIRST[one.way]} is red {dead[one.way]}", ""
    else: go.append(one)
  with concurrent.futures.ProcessPoolExecutor(int(os.environ.get("WALL", 5))) as pool:
    for one, got in zip(go, pool.map(judged, go, [kills] * len(go))): why[one.name] = got
  again = [one for one in go if why[one.name] and why[one.name][0] != last.get(one.name, [""])[0]]
  with concurrent.futures.ProcessPoolExecutor(2) as pool:
    for one, got in zip(again, pool.map(judged, again, [kills] * len(again))): why[one.name] = got
  counts = collections.defaultdict(lambda: [0, 0, 0])
  for one in those: counts[owner(one)][2 if one.name not in why else 1 if why[one.name] else 0] += 1
  print(f"{time.strftime('%H:%M')}, {time.time() - begun:.0f} s\n{'':14}{'green':>6}{'red':>6}{'no play':>9}")
  for name, row in sorted(counts.items(), key=lambda one: EXPERTS.index(one[0]) if one[0] in EXPERTS else 9): print(f"{name:14}{row[0]:>6}{row[1]:>6}{row[2]:>9}")
  print(f"{'all':14}" + "".join(f"{sum(column):>{wide}}" for column, wide in zip(zip(*counts.values()), (6, 6, 9))))
  if not asked: print(laws())
  reds = [one for one in those if why.get(one.name)]
  for one in reds[:22]: print(f"{one.hour} {one.who} {one.name}: {why[one.name][0][:150]}")
  kept.parent.mkdir(exist_ok=True)
  kept.write_text(json.dumps({name: got for name, got in last.items() if name not in {one.name for one in those}} | {one.name: why[one.name] for one in reds}, indent=1))
  if not asked:
    with (play.root / "target/wall.jsonl").open("a") as file: file.write(json.dumps({"at": time.strftime("%F %T"), "kills": bool(kills), **counts}) + "\n")
  sys.exit(bool(reds))

if __name__ == "__main__": main()
