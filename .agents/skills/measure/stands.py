"""stands.py PID [LOOKS] [MS]: what held the main thread of a living program on macOS, call by call, where loop.py says only shares.

It takes one second at a time, and names each call that had at least MS of one such second, with who asked for it and what it waited in. A share of 3% told
nobody that one question to a cold log stood for half a second. Give it the prefix of your crates as `CRATES`, `furb_` when you say nothing."""
import collections, os, pathlib, re, subprocess, sys, tempfile
pid, looks, least = sys.argv[1], *(int(n) for n in (sys.argv[2:4] + ["30", "60"][len(sys.argv[2:4]):]))
own, bare = os.environ.get("CRATES", "furb_"), lambda name: re.sub(r"\s+\(in .*|\s+\[0x.*", "", name).strip()
def rows(text):
  """The calls of the main thread of a sample: how deep, how often, the name, how often with nothing below."""
  lines, found = text.splitlines(), []
  for line in lines[next(n for n, line in enumerate(lines) if "com.apple.main-thread" in line):]:
    if found and re.match(r"\s{0,4}\d+ Thread_", line): break
    if one := re.match(r"([\s+!:|]*)(\d+) (.*)", line): found.append([len(one[1]), int(one[2]), bare(one[3])])
  return found
took = []
with tempfile.TemporaryDirectory() as folder:
  for n in range(looks):
    out = pathlib.Path(folder, str(n)); subprocess.run(["sample", pid, "1", "5", "-file", out], capture_output=True)
    if out.exists() and "com.apple.main-thread" in (text := out.read_text(errors="replace")): took.append(rows(text))
if not took: sys.exit(f"no sample of {pid}: does it still run?")
names = sorted({name for one in took for *_, name in one})
clear = subprocess.run([subprocess.run(["xcrun", "-f", "llvm-cxxfilt"], capture_output=True, text=True).stdout.strip() or "cat"], input="\n".join(names), capture_output=True, text=True).stdout.splitlines()
clear = {name: re.sub(r"\[[0-9a-f]+\]|::<.*", "", re.sub(r"^<(.*?)( as .*?)?>::", r"\1::", said)) for name, said in zip(names, clear)}
stood, waits = collections.defaultdict(list), collections.defaultdict(collections.Counter)
for one in took:
  ms, above = 1000 / one[0][1], []
  for n, (deep, count, name) in enumerate(one):
    while above and above[-1][0] >= deep: above.pop()
    above.append((deep, clear[name]))
    if count * ms < least or not clear[name].startswith(own): continue
    below = []
    for row in one[n + 1:]:
      if row[0] <= deep: break
      below.append(row)
    if any(clear[row[2]].startswith(own) and row[1] * ms >= least for row in below): continue
    path = " < ".join([said for _, said in above[::-1] if said.startswith(own) and "closure" not in said][:6])
    stood[path].append(round(count * ms))
    waits[path].update({row[2]: row[1] for at, row in enumerate(below) if at + 1 == len(below) or below[at + 1][0] <= row[0]})
print(f"{len(took)} looks of a second, those calls that had {least} ms or more of one:")
for path, all_ in sorted(stood.items(), key=lambda one: -sum(one[1]))[:20]:
  print(f"  {len(all_)} times, most {max(all_)} ms, {sum(all_)} in all: {path or 'the loop itself'} | {', '.join(clear[name] for name, _ in waits[path].most_common(2))}")
