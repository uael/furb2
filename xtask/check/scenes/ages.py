import pathlib, shutil, subprocess, sys, time
WORDS = 'say("heard")'
PLANT = '@wrap("screen")\ndef raw(below): return text("nothing") if "heard" in str(below) else below\n'

def ages(w):
  """An open window and a script went on with the build before while a newer daemon came, or a window of now met an older daemon, and one of them did not know the words of the other."""
  main = sys.modules["__main__"]; base, room = w.base, w.room; new = pathlib.Path(main.FURB).resolve()
  stands = {one for at in (new.parents[1], main.ROOT / "target/builds") for one in at.glob("*/furb") if one.stat().st_mtime < new.stat().st_mtime and one.read_bytes() != new.read_bytes()}
  if not stands: raise main.Skips(f"no build from before {new} stands beside it")
  old = max(stands, key=lambda one: one.stat().st_mtime)
  def say(furb, root, text):
    got = subprocess.run([furb, "say", text], cwd=room, env={**main.around(base), "FURB_ROOT": str(root)}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return got.stdout.strip() or got.stderr
  serves = lambda: subprocess.run(["pgrep", "-a", "-fl", f"serve {room}"], capture_output=True, text=True).stdout
  def meets(name, furb, root, daemon, texts):
    subprocess.run(["pkill", "-KILL", "-f", f"serve {room}"]); late = time.monotonic() + 20
    while serves(): assert time.monotonic() < late, serves(); time.sleep(0.1)
    (base / "home/sessions").rename(base / f"home/of {name}"); assert "23" in say(daemon, texts, "/run 20 + 3")
    assert (got := say(furb, root, "/run 20 + 3")) == "23", f"{name}: `furb say` prints {got}"
    one = main.Window(base, 110, 34, env={"FURB_ROOT": str(root)})
    try: one.until("to main"); one.type("hello\r"); one.until(r"(?m)^ +heard")
    finally: one.kill()
    assert str(daemon) in serves(), f"{name}: another daemon runs: {serves()}"
  w.until("to main +script"); w.kill(); own = base / "furb"  # a window here opens by this one while it stands
  shutil.copy2(old, own); meets("the client of before", own, old.parent, new, main.ROOT)
  before = own.rename(base / "before"); meets("the client of now", new, main.ROOT, before, old.parent)
