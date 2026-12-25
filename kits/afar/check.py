"""The sessions of other machines stand in the list of this one, each with the name of its machine, and one that is away says so. A press goes on there."""
import contextlib, json, os, shutil, sqlite3, subprocess, sys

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
    w.until("Clean car on mini"); w.type("go\r"); w.until("You are welcome")
    w.until(r"▪ mini *\n.*Clean car +shop"); w.shown("lists_far")
    w.press(*w.find("Clean car +shop"), 2); w.until("Keep it at the top"); assert "Rename it" not in w.text(), w.text(); w.shown("lists_far_menu"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Keep it at the top)")
    asks = subprocess.Popen([w.furb, "say", "/run await ask(bool, 'May I wax it?', '@people')"], cwd=shop, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try: w.until("(?m)Clean car +shop.* asks")
    finally: asks.kill(); asks.wait()
    w.type("/sessions\r"); w.until("Search sessions"); w.until("asleep.* away"); w.until(r"\? Clean car +mini +May I wax it"); w.shown("lists_far_all"); w.type("\x1b"); w.until(r"(?s)\A(?!.*Search sessions)")
    w.press(*w.find("Clean car +shop")); w.until("Wash the car"); w.until("answers main"); w.type("\r"); w.until("to main +script"); w.type("And the wheels\r"); w.until("And the wheels")
    for _ in range(200):
      if any("And the wheels" in said for said in _said(mini, id)): break
      w.rest(0.1)
    else: raise AssertionError(f"his word did not reach the other machine: {_said(mini, id)}")
  finally:
    subprocess.run(["pkill", "-KILL", "-f", f"serve {shop}"])

def on_machine(w):
  """Before the first words the row of the input says on which machine they go to work, and a press there lists those that his ssh knows and no host of git. One that sleeps leaves him where he is and says why. On mini a session begins with what he wrote, in no folder or in a project that he has there, the same press leads back to the session that he left, and that machine stands in his list from then on."""
  tools, there, mini, shop = (w.base / name for name in ("tools", "there", "mini", "shop"))
  w.until("to main +script"); w.kill(); w.daemon()
  for one in tools, there, shop: one.mkdir()
  shutil.copytree(w.base / "home", mini, symlinks=True, ignore=shutil.ignore_patterns("sessions", "state"))
  (tools / "ssh").write_text(SSH.format(base=w.base)); (tools / "ssh").chmod(0o755); (there / "furb").symlink_to(w.furb)
  furb = lambda *words: subprocess.run([w.furb, *words], cwd=shop, env={**os.environ, "FURB_HOME": str(mini), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True, timeout=120).stdout.strip()
  def opens(at): w.rest(1); w.press(*w.find(rf"(?<=   ){at}(?=   | *$)")); w.until("Search your machines")
  try:
    furb("say", "Wash the car")
    w.size, w.env = (150, 40), {"PATH": f"{tools}:{os.environ['PATH']}"}; w.open(); w.until("to main +script.*   here   ▪ " + w.room.name); w.type("Paint it"); w.until("┃ Paint it")
    opens("here"); w.until("this machine +you are here"); w.until("(?m)^ +mini "); assert "github.com" not in w.text() and "corp" not in w.text(), w.text(); w.shown("on_machine")
    w.type("asleep\r"); w.until("No session began on asleep: Operation timed out", 30); w.until("┃ Paint it"); w.shown("on_machine_away")
    opens("here"); w.press(*w.find("(?<=  )mini(?= )")); w.until("to main +script.*   mini", 60); w.until("┃ Paint it"); w.shown("on_machine_there")
    opens("mini"); w.until("mini +you are here"); w.shown("on_machine_back"); w.press(*w.find("this machine")); w.until("to main +script.*   here   ▪ " + w.room.name, 60); w.until("┃ Paint it")
    opens("here"); w.until("shop on mini +1 session", 60); w.shown("on_machine_places"); w.press(*w.find("shop on mini")); w.until("What shall we do in shop", 60); w.until("to main +script.*   mini"); w.until("┃ Paint it"); w.shown("on_machine_shop")
    w.type("\r"); w.until("You are welcome")
    assert "asleep" not in (w.base / "home/state/afar/been.json").read_text(), "one that he never reached stands in his list"
    assert any("Paint it" in said for one in json.loads(furb("sessions", "--json"))["sessions"] if one["folder"] == str(shop.resolve()) for said in _said(mini, one["id"])), "his words did not reach a session of shop there"
  finally:
    subprocess.run(["pkill", "-KILL", "-f", f"serve (/private)?({shop}|{mini})"])

def _said(home, id):
  with contextlib.closing(sqlite3.connect(f"file:{home / 'sessions' / id / 'main/log'}?mode=ro", uri=True)) as log: return [json.loads(one)[4] for one, in log.execute("select said from entry where kind = 'message'")]

WAY = """#!{python}
# In place of the program of another kit that leads to mini with no ssh: its first line says what it is for.
import json, os, subprocess, sys
line = sys.stdin.buffer.raw.readline(); words = json.loads(line).get("sessions")
env = {{**os.environ, "FURB_HOME": "{base}/mini", "FURB_AGENT": ""}}
if words is not None: sys.exit(subprocess.run(["{furb}", "sessions", *(["--json", "--watch"] if words is True else [one.replace("~", "{base}") for one in words])], cwd="{base}", env=env).returncode)
run = subprocess.Popen(["{furb}", "socket"], cwd="{base}", env=env, stdin=subprocess.PIPE)
while line: run.stdin.write(line); run.stdin.flush(); line = sys.stdin.buffer.raw.readline()
run.stdin.close(); run.wait()
"""

def leads_far(w):
  """He names no machine and has no ssh. A program that comes into the folder ways while the window is open brings the sessions of mini, a press goes on there, and one begins there. When it leaves, they leave the list."""
  mini, shop, ways, tools = w.base / "mini", w.base / "shop", w.base / "home/ways", w.base / "tools"
  w.until("to main +script"); w.kill(); w.daemon()
  for one in shop, ways, tools: one.mkdir()
  shutil.copytree(w.base / "home", mini, symlinks=True, ignore=shutil.ignore_patterns("sessions", "state", "ways"))
  (tools / "ssh").write_text("#!/bin/sh\necho no ssh here >&2; exit 255\n"); (tools / "ssh").chmod(0o755)
  furb = lambda *words: subprocess.run([w.furb, *words], cwd=shop, env={**os.environ, "FURB_HOME": str(mini), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True, timeout=120).stdout.strip()
  try:
    furb("say", "Wash the car"); id = json.loads(furb("sessions", "--json"))["sessions"][0]["id"]; furb("sessions", "rename", id, "Clean car")
    w.size, w.env = (198, 50), {"PATH": f"{tools}:{os.environ['PATH']}"}; w.open(); w.until("to main +script"); assert "Clean car" not in w.text(), w.text()
    way = ways / "mini"; (ways / ".mini").write_text(WAY.format(python=sys.executable, base=w.base, furb=w.furb)); (ways / ".mini").chmod(0o755); (ways / ".mini").rename(way)
    w.until("Clean car on mini", 60); w.type("go\r"); w.until("You are welcome"); w.until(r"▪ mini *\n.*Clean car +shop"); w.shown("leads_far")
    w.press(*w.find("Clean car +shop")); w.until("Wash the car"); w.until("to main +script"); w.type("And the wheels\r"); w.until("And the wheels")
    for _ in range(200):
      if any("And the wheels" in said for said in _said(mini, id)): break
      w.rest(0.1)
    else: raise AssertionError(f"his word did not reach the other machine: {_said(mini, id)}")
  finally:
    subprocess.run(["pkill", "-KILL", "-f", f"serve (/private)?({shop}|{mini})"])

WINDOWS = {"leads_far": ('say("You are welcome.")', leads_far), "lists_far": ('say("You are welcome.")', lists_far), "on_machine": ('say("You are welcome.")', on_machine, {".ssh/config": "Host mini asleep\n  HostName 10.0.0.7\nHost *.corp\n  User ada\nHost github.com\n  User git\n"})}
WINDOW_PLANTS = {"leads_far": ("if machine in led else [*SSH", "if False else [*SSH", "watch.py"), "lists_far": ('(line["sessions"], line["wrong"], line["ways"]) if line', '([], [], []) if line'), "on_machine": ('if rest == "git":', 'if False:', "hosts.py")}
