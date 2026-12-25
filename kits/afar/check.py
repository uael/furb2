"""The sessions of other machines stand in the list of this one, each with the name of its machine, and one that is away says so. A press goes on there."""
import contextlib, json, os, shutil, sqlite3, subprocess

SSH = """#!/bin/sh
# In place of ssh: mini is a home beside this one, and each other machine sleeps.
while [ "$1" != -- ]; do shift; done
name=$2; shift 2
[ "$name" = mini ] || {{ echo "ssh: connect to host $name port 22: Operation timed out" >&2; exit 255; }}
cd "{base}" && exec env FURB_HOME="{base}/mini" PATH="{base}/there:$PATH" sh -c "$*"
"""

def lists_far(w):
  """He names two machines in the setting while the window is open. The session of the one that runs comes into the list with its state, a question there shows, the one that sleeps is told as away, and a press goes on in that session, where his next word arrives."""
  tools, there, mini, shop = (w.base / name for name in ("tools", "there", "mini", "shop"))
  w.until("to main +script"); w.kill(); w.daemon()
  for one in tools, there, shop: one.mkdir()
  shutil.copytree(w.base / "home", mini, symlinks=True, ignore=shutil.ignore_patterns("sessions", "state"))
  (tools / "ssh").write_text(SSH.format(base=w.base)); (tools / "ssh").chmod(0o755); (there / "furb").symlink_to(w.furb)
  env = {**os.environ, "FURB_HOME": str(mini), "FURB_AGENT": ""}
  furb = lambda *words: subprocess.run([w.furb, *words], cwd=shop, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True, timeout=120).stdout.strip()
  try:
    furb("say", "Wash the car"); id = json.loads(furb("sessions", "--json"))["sessions"][0]["id"]; furb("sessions", "rename", id, "Clean car")
    w.size, w.env = (198, 50), {"PATH": f"{tools}:{os.environ['PATH']}"}; w.open(); w.until("to main +script")
    settings = w.base / "home/furb.toml"; settings.write_text((settings.read_text() if settings.exists() else "") + '\nkits.afar.machines = ["mini", "asleep"]\n')
    w.until(r"▪ mini *\n.*Clean car +shop"); w.shown("lists_far")
    w.press(*w.find("Clean car +shop"), 2); w.until("keep it at the top"); assert "rename it" not in w.text(), w.text(); w.shown("lists_far_menu"); w.type("\x1b"); w.until(r"(?s)\A(?!.*keep it at the top)")
    asks = subprocess.Popen([w.furb, "say", "/run await ask(bool, 'May I wax it?', '@people')"], cwd=shop, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try: w.until("(?m)Clean car +shop.* asks")
    finally: asks.kill(); asks.wait()
    w.type("/sessions\r"); w.until("Search sessions"); w.until("asleep.* away"); w.until(r"▪ mini *\n +(\? )?Clean car "); w.shown("lists_far_all"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Search sessions)")
    w.press(*w.find("Clean car +shop")); w.until("Wash the car"); w.until("answers main"); w.type("\r"); w.until("to main +script"); w.type("And the wheels\r"); w.until("And the wheels")
    for _ in range(200):
      if any("And the wheels" in said for said in _said(mini, id)): break
      w.rest(0.1)
    else: raise AssertionError(f"his word did not reach the other machine: {_said(mini, id)}")
  finally:
    subprocess.run(["pkill", "-KILL", "-f", f"serve {shop}"])

def _said(home, id):
  with contextlib.closing(sqlite3.connect(f"file:{home / 'sessions' / id / 'main/log'}?mode=ro", uri=True)) as log: return [json.loads(one)[4] for one, in log.execute("select said from entry where kind = 'message'")]

WINDOWS = {"lists_far": ('say("You are welcome.")', lists_far)}
WINDOW_PLANTS = {"lists_far": ('line["sessions"] if line else []', '[]')}
