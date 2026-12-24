"""older.py [REVISION..]: does a kit of each release go on working in the furb of now? A person who wrote one is never asked to follow what furb changes.

Each kit of that release, and the example of the skill `kits`, takes the place of its name among the kits of now, as one that somebody keeps in his own folder does, and plays the scenes that came with it on the engine of now.
A release is a tag `v*`. Before the first one nothing is promised, so it plays the kits that stand here, to show that it can. The control: the same kits on an engine without one of its names must break."""
# /// script
# requires-python = "==3.15.*"
# [tool.furb.older]
# when = "after"
# reads = ["kits", "crates/furb-agent/text", "crates/furb-agent/interpreter/kernel.py", "xtask/check/orders.py", "xtask/check/kit.py", "xtask/check/older.py"]
# ///
import io, multiprocessing, os, pathlib, subprocess, sys, tarfile, tempfile
if os.environ.get("PYTHONHASHSEED") != "0": os.execve(sys.executable, [sys.executable, "-B", *sys.argv], {**os.environ, "PYTHONHASHSEED": "0"})
import orders, kit
kit.orders = orders
GONE = "to_inbox"  # a name of the engine that kits call

def git(*words): return subprocess.run(["git", *words], cwd=pathlib.Path(__file__).resolve().parents[2], stdout=subprocess.PIPE, check=True).stdout

def kits(revision, at):
  """The folder of each kit of that release."""
  with tarfile.open(fileobj=io.BytesIO(git("archive", revision, "kits", ".agents/skills/kits/green"))) as those: those.extractall(at, filter="data")
  return sorted(one.parent for one in [*at.glob("kits/*/check.py"), *at.glob(".agents/skills/kits/green/check.py")] if one.with_name("agent.py").exists())

def played(given):
  """The scenes of one kit that break, and how many it has."""
  folder, control = given
  name = kit.taken(folder)
  if control: orders.TEXTS["engine"] = orders.TEXTS["engine"].replace(f"def {GONE}(", f"def {GONE}_(")
  scenes = getattr(orders.CHECKS[name], "SCENES", {})
  return name, len(scenes), {one: said for one, f in scenes.items() if (said := kit.bounded(f"the scene {one!r} of {name}", f, orders.TEXTS, orders.Walk))}

def main(revisions):
  tags = revisions or git("tag", "--list", "v*").decode().split()
  bad = 0
  with tempfile.TemporaryDirectory() as top, multiprocessing.get_context("fork").Pool(maxtasksperchild=1) as pool:
    for one in tags or ["HEAD"]:
      those = kits(one, pathlib.Path(top) / one.replace("/", "_"))
      said = pool.map(played, [(folder, False) for folder in those], 1)
      broken = {(name, scene): why for name, _, found in said for scene, why in found.items()}
      bad += bool(broken) or not those
      print(f"{one}: {sum(n for _, n, _ in said)} scenes of {len(those)} kits, {len(broken)} break" + " (no release yet: these are the kits of now)" * (not tags))
      for (name, scene), why in broken.items(): print(f"  {name}, {scene}: {' '.join(str(why).split())[-300:]}")
    if not any(found for *_, found in pool.map(played, [(folder, True) for folder in those if folder.name == "green"], 1)): bad = 1; print(f"NOT SEEN: the engine without {GONE}()")
  return bool(bad)

if __name__ == "__main__":
  orders.quiet()
  code = main(sys.argv[1:])
  sys.stdout.flush(); orders.shutil.rmtree(orders.tempfile.tempdir, ignore_errors=True)
  os._exit(code)
