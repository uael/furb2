"""loop.py PID [SECONDS] [DEPTH]: what the main thread of a program did on macOS, each share with the functions that asked for it.

`sample` counts a wait for the disk as it counts work, so a share is time that nothing else on that thread had. `kevent` is rest."""
import collections, pathlib, re, subprocess, sys, tempfile
pid, seconds, depth = sys.argv[1], *(int(n) for n in (sys.argv[2:4] + ["20", "4"][len(sys.argv[2:4]):]))
with tempfile.TemporaryDirectory() as folder:
  out = pathlib.Path(folder, "out")
  subprocess.run(["sample", pid, str(seconds), "5", "-file", out], capture_output=True, check=True)
  rows = out.read_text(errors="replace").splitlines()
plain = lambda name: re.sub(r"^_R\w*?furb_(\w+?)(?=\d|N)", r"\1:", re.sub(r"\s+\(in .*|\s+\[0x.*", "", name).strip())[:70]
start = next(n for n, row in enumerate(rows) if "com.apple.main-thread" in row)
nodes, stack = [], []
for row in rows[start:]:
  if nodes and re.match(r"\s{0,4}\d+ Thread_", row): break
  if not (found := re.match(r"([\s+!:|]*)(\d+) (.*)", row)): continue
  deep, count = len(found[1]), int(found[2])
  while stack and stack[-1][0] >= deep: stack.pop()
  node = [deep, count, found[3], count, [one[2] for one in stack]]
  if stack: stack[-1][3] -= count
  stack.append(node)
  nodes.append(node)
whole, leaf, asked = nodes[0][1], collections.Counter(), collections.Counter()
for _, _, name, own, above in nodes:
  leaf[plain(name)] += own
  asked[plain(name), " < ".join(plain(one) for one in [one for one in above if "furb_" in one][::-1][:depth])] += own
for title, counts, most in ("what it did", leaf, 10), ("who asked", asked, 20):
  print(title)
  for name, count in counts.most_common(most):
    if count * 200 > whole: print(f"  {count / whole:4.0%} {name if isinstance(name, str) else ' < '.join(name)}")
