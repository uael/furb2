"""Look at the window of furb: plays steps of check/play.py on the real program, in a home of its own, and prints the screen at each `look` and at the end.

uv run -q --no-project -p 3.14 --with pyte python -B check/look.py [KIT] 'open 70x28' 'wait 1' look 'type /branches' 'key enter' past
KIT is a folder with a kit.toml, wherever it lies: it is on beside the kits of furb. `past` prints what the model read last. The steps stand at the top of check/play.py, and the model says "heard: .." unless a step `model` gives its program."""
import pathlib, sys, time
import play

def shown(world): return "\n".join(f"{n:>3} {row}" for n, row in enumerate(world.face.text().split("\n"), 1)) if world.face else "No window is open: begin with the step open"

def main(steps):
  world, bad = play.World(), False
  try:
    if steps and (kit := pathlib.Path(steps[0]).expanduser().resolve()).joinpath("kit.toml").exists():
      name = kit.name.removeprefix("furb-")
      (world.home / "kits").mkdir()
      (world.home / "kits" / name).symlink_to(kit)
      with (world.home / "furb.toml").open("a") as file: file.write(f"[kits.{name}]\non = true\n")
      steps = steps[1:]
    for step in [*steps, "wait 0.3", "look"]:
      begun = time.monotonic()
      try: step in ("look", "past") or world.step(step)
      except (play.Red, OSError) as why: bad = f"RED at `{step}`: {why}"
      print(bad or f"-- {step}" + f", {1000 * (time.monotonic() - begun):.0f} ms" * (step not in ("look", "past")))
      if step == "past": print(world.given())
      if step == "look" or bad: print(shown(world))
      if bad: break
    faults = world.home / "faults"
    if faults.exists() and faults.stat().st_size: print("-- the daemon says\n" + faults.read_text()[-3000:])
    print(*(f"-- {one}" for one in world.told[-5:]), *(f"-- the window ended with {code}: {one.wrote[-300:]!r}" for one in world.windows if (code := one.process.poll()) is not None), sep="\n")
  finally: world.end()
  return bool(bad)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
