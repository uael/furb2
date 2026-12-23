"""pair.py [--times N] 'COMMAND' 'OTHER' ['SLOWER']: is OTHER slower or faster than COMMAND, on a machine where others work too?

  python3 .agents/skills/measure/pair.py --times 15 'FURB_ROOT=$PWD target/ready/furb --help' 'FURB_ROOT=$PWD ../old/target/ready/furb --help'

It runs them in turn, first the one and then the other first, so a load that comes and goes meets both. For each it gives the median of the seconds
of processor and of the clock, then the median of the differences within each pair and in how many pairs the second one was slower. It calls it
slower or faster only when so many pairs agree that a coin does it in less than 2 of 100 runs. SLOWER is a control, known to be slower: when it
does not read so, this measure sees nothing.
The processor time is that of the command and of what it waited for. What a daemon does for it is not in it. A command that fails ends all."""
import argparse, math, os, resource, statistics, subprocess, sys, time

def once(command):
  at, before = time.monotonic(), resource.getrusage(resource.RUSAGE_CHILDREN)
  got = subprocess.run(command, shell=True, stdin=subprocess.DEVNULL, capture_output=True, text=True)
  if got.returncode: sys.exit(f"it ended with {got.returncode}: {command}\n{(got.stdout + got.stderr)[-1500:]}")
  after = resource.getrusage(resource.RUSAGE_CHILDREN)
  return after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime, time.monotonic() - at

def main():
  ask = argparse.ArgumentParser(usage=__doc__)
  ask.add_argument("commands", nargs="+"); ask.add_argument("--times", type=int, default=11)
  given = ask.parse_args()
  if not 2 <= len(given.commands) <= 3 or given.times < 7: sys.exit(__doc__)
  for command in given.commands: once(command)  # the first run also fills the caches of the disk
  took = [[] for _ in given.commands]
  for n in range(given.times):
    for i in sorted(range(len(took)), reverse=n % 2): took[i].append(once(given.commands[i]))
  print(f"{given.times} pairs, a load of {os.getloadavg()[0]:.0f} on {os.cpu_count()} cores")
  seen = []
  for i, command in enumerate(given.commands):
    said = []
    for kind, name in enumerate(("processor", "clock")):
      mine = [one[kind] for one in took[i]]
      line = f"{name} {statistics.median(mine) * 1000:.1f} ms"
      if i:
        apart = [b[kind] - a[kind] for a, b in zip(took[0], took[i])]
        more = sum(one > 0 for one in apart)
        chance = 2 * sum(math.comb(given.times, k) for k in range(max(more, given.times - more), given.times + 1)) / 2 ** given.times
        word = "no difference shown" if chance > 0.02 else "slower" if more * 2 > given.times else "faster"
        line += f" ({statistics.median(apart) * 1000:+.1f}, slower in {more} of {given.times}: {word})"
        if not kind: seen.append(word)
      said.append(line)
    print(f"{'ABC'[i]} {', '.join(said)} | {command[:90]}")
  if len(seen) == 2 and seen[1] != "slower": sys.exit("the control does not read slower, so this measure sees nothing")

if __name__ == "__main__": main()
