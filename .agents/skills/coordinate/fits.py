"""fits.py <folder of a draft> [<path that goes>..]: what a landing of this draft would refuse now, asked in a second before a long proof and not after it.

It names a text over its bound, lines that no wall has room for, and each file in which another has open lines at yours. It ends with 1 when it names one."""
import pathlib, subprocess, sys, tempfile
sys.path.insert(0, "xtask/check")
import lines
root, net, bad = pathlib.Path(sys.argv[1]), {}, []
for file in filter(pathlib.Path.is_file, root.rglob("*")):
  name, now = str(file.relative_to(root)), file.read_bytes()
  old = subprocess.run(["git", "show", f"main:{name}"], capture_output=True).stdout
  try: was, new = old.decode(), now.decode()
  except UnicodeDecodeError: continue
  for text, sign in (new, 1), (was, -1):
    for kind, n in lines.ships(name, text).items(): net[kind] = net.get(kind, 0) + sign * n
  most = next((most for one, most in lines.TEXTS.items() if name.endswith(one)), None)
  if most and len(new) > max(most, len(was)): bad.append(f"{name} is {len(new) - max(most, len(was))} signs over its bound")
  here = pathlib.Path(name)
  if old and here.exists() and here.read_bytes() not in (old, now):
    with tempfile.NamedTemporaryFile() as base:
      base.write(old); base.flush()
      if subprocess.run(["git", "merge-file", "-p", "-q", file, base.name, here], capture_output=True).returncode: bad.append(f"{name} has open lines of another at yours: see git diff, and ask him whether they are whole")
for name in sys.argv[2:]:
  for kind, n in lines.ships(name, subprocess.run(["git", "show", f"main:{name}"], capture_output=True, text=True, check=True).stdout).items(): net[kind] = net.get(kind, 0) - n
held = lines.held("main", ".")
for kind, n in net.items():
  free = lines.ALLOWED.get(kind, held.get(kind, 0)) - held.get(kind, 0)
  print(f"{kind}: {n:+} lines, and {max(free, 0)} stand free")
  if n > max(free, 0): bad.append(f"{n - max(free, 0)} lines of {kind} have no room")
print(*bad or ["nothing here stops a landing"], sep="\n")
if bad: sys.exit(1)
