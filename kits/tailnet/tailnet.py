#!/usr/bin/env python3
"""tailnet: turns the node of this machine on and off, and says who comes through it. Usage: tailnet.py [on | off | logout | end DEVICE | let DEVICE]

The node is node/main.go. It stands with its key and all that it keeps in the folder tailnet of furb, and the system starts it at each login of the person."""
import gzip, hashlib, json, os, plistlib, shutil, subprocess, sys, time
sys.dont_write_bytecode = True
import build

HERE = os.path.dirname(os.path.realpath(__file__))
HOME = os.path.realpath(os.environ.get("FURB_HOME") or os.path.expanduser("~/.furb"))
AT, NODE = HOME + "/tailnet", HOME + "/tailnet/node"
MAC = sys.platform == "darwin"
LABEL = "furb-tailnet" + ("-" + hashlib.sha256(HOME.encode()).hexdigest()[:8]) * bool(os.environ.get("FURB_HOME"))  # another home of furb has a node of its own
SERVICE = os.path.expanduser(f"~/Library/LaunchAgents/{LABEL}.plist" if MAC else f"~/.config/systemd/user/{LABEL}.service")

def ran(*words, **more): return subprocess.run(words, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, **more)
def put(path, text, mode):
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path + ".new", "wb") as file: os.fchmod(file.fileno(), mode); file.write(text)
  os.replace(path + ".new", path)

def made():
  """The node of this text of the kit. A release brings it along, and elsewhere it is built here, once for each change of its text."""
  now, new = build.digest(), NODE + ".new"
  try:
    with open(AT + "/node.of") as file: was = file.read()
  except OSError: was = ""
  if was == now and os.path.exists(NODE): return False
  if os.path.exists(f"{HERE}/node/{now}.gz"):
    with gzip.open(f"{HERE}/node/{now}.gz") as whole, open(new, "wb") as file: shutil.copyfileobj(whole, file)
    os.chmod(new, 0o755)
  else:
    got = build.built(new)
    if got.returncode: sys.exit("The node was not built, and nothing changed:\n" + got.stdout[-2000:])
  os.replace(new, NODE); put(AT + "/node.of", now.encode(), 0o600)
  return True

def serves(on):
  """Let the system start the node now and at each login, or never again."""
  words = {name: os.environ[name] for name in ("PATH", "SHELL", "LANG", "HOME", "FURB_HOME", "FURB_ROOT", "FURB_INTERPRETER", "FURB_TAILNET_CONTROL", "FURB_TAILNET_NAME") if os.environ.get(name)}  # a daemon that the node starts gives them to each command
  if MAC:
    place = f"gui/{os.getuid()}"
    ran("launchctl", "bootout", f"{place}/{LABEL}")
    for _ in range(100):  # it answers before the node has ended
      if ran("launchctl", "print", f"{place}/{LABEL}").returncode: break
      time.sleep(0.1)
    if not on: return
    put(SERVICE, plistlib.dumps({"Label": LABEL, "ProgramArguments": [NODE, "serve", HOME], "RunAtLoad": True, "KeepAlive": True, "ProcessType": "Interactive", "AbandonProcessGroup": True, "EnvironmentVariables": words, "StandardErrorPath": AT + "/why"}), 0o600)
    got = ran("launchctl", "bootstrap", place, SERVICE)
  else:
    if not on: ran("systemctl", "--user", "disable", "--now", LABEL); return
    quoted = lambda word: '"' + word.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$") + '"'
    rows = [f"Environment={quoted(name + '=' + word)}" for name, word in words.items()]
    put(SERVICE, "\n".join(["[Unit]", "Description=furb in the tailnet of this person", "[Service]", *rows, f"ExecStart={quoted(NODE)} serve {quoted(HOME)}", "Restart=always", "RestartSec=2", "KillMode=process", "[Install]", "WantedBy=default.target", ""]).encode(), 0o600)
    ran("systemctl", "--user", "daemon-reload"); ran("systemctl", "--user", "enable", LABEL); got = ran("systemctl", "--user", "restart", LABEL)
    ran("loginctl", "enable-linger")  # else it ends with the last login of the person
  if got.returncode: sys.exit("The system does not start the node: " + got.stdout.strip()[-600:])

def asks(**words):
  """What the node answers, or None when none serves."""
  if not os.path.exists(AT + "/socket"): return None
  got = subprocess.run([NODE, "ask", HOME, json.dumps(words)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
  if got.returncode == 0: return json.loads(got.stdout)
  if "/tailnet on" in got.stderr: return None
  sys.exit(got.stderr.strip())

def until(holds, most):
  """What the node answers once this holds, or as it stands after so many seconds."""
  end = time.monotonic() + most
  while True:
    now = asks(status=True)
    if now and holds(now) or time.monotonic() > end: return now
    time.sleep(0.2)

def soon(now):
  """Whether the sign-in ends within 30 days. Tailscale lets one end after 180, and the phone then finds nothing."""
  return bool(now["ends"]) and now["ends"] < time.strftime("%Y-%m-%dT", time.gmtime(time.time() + 30 * 86400))
def day(at): return at[:16].replace("T", " ")
def told(now):
  if not now: return "This machine is not in your tailnet, so your phone and your other machines do not reach its sessions. /tailnet on turns it on"
  if now["state"] != "Running":
    if now["url"]: return f"Sign this machine in to Tailscale once, on this page: {now['url']}\nThen /tailnet shows the code for your phone"
    return {"NeedsMachineAuth": "This machine waits for the yes of who administers your tailnet", "NeedsLogin": "The sign-in of this machine has ended, so nothing reaches its sessions. /tailnet on signs it in again"}.get(now["state"], f"This machine is not in your tailnet yet: Tailscale says {now['state']}. /tailnet looks again")
  rows = [f"{now['name'].split('.')[0]} is in the tailnet of {now['login']}. On your phone open furb and point its camera here:", "", now["code"]]
  if soon(now): rows[1:1] = ["", f"**Its sign-in ends on {day(now['ends'])}**, and nothing reaches its sessions then. " + (f"Sign it in anew on this page: {now['url']}" if now["url"] else "/tailnet on signs it in anew")]
  for one in now["machines"]:
    if one["own"]: rows.append(f"- **{one['name']}**: " + ("`furb " + one["name"] + ":` opens a session there" if one["online"] else f"away since {day(one['seen'])}"))
  windows = now["windows"]
  for id, one in sorted(now["devices"].items(), key=lambda row: row[1]["last"], reverse=True):
    open_ = windows.get(id, 0)
    rows.append(f"- {one['name']} ({one['os'] or 'unknown'}{', ' + one['login'] if one['login'] != now['login'] else ''}): " + (f"ended. `/tailnet let {one['name']}`" if one["ended"] else (f"{open_} open now" if open_ else f"last here {day(one['last'])}") + f". `/tailnet end {one['name']}`"))
  return "\n".join(rows)

def main(act="", device=""):
  if act == "on":
    os.makedirs(AT, 0o700, exist_ok=True); os.chmod(AT, 0o700)
    was = None if made() else asks(status=True)
    if not was: serves(True)
    anew = was and not was["url"] and (was["state"] == "NeedsLogin" or soon(was))
    if anew: asks(login=True)
    now = until(lambda now: now["url"] or now["state"] == "Running" and not anew, 30)
    if not now: sys.exit("The node ended: " + (open(AT + "/why").read().strip()[-600:] if os.path.exists(AT + "/why") else "it says nothing"))
  elif act == "off" or act == "logout":
    if act == "logout": asks(logout=True)
    serves(False)
    for one in (SERVICE, AT + "/socket"):
      if os.path.exists(one): os.remove(one)
    ways = HOME + "/ways"
    for one in os.listdir(ways) if os.path.isdir(ways) else []:
      with open(f"{ways}/{one}") as file: ours = NODE in file.read()
      if ours: os.remove(f"{ways}/{one}")
    try: os.rmdir(ways)
    except OSError: pass  # none stands, or another program put one there
    if act == "logout": shutil.rmtree(AT, ignore_errors=True)
    now = None
  elif act in ("end", "let"):
    now = asks(status=True) or sys.exit(told(None))
    those = [id for id, one in now["devices"].items() if device in (id, one["name"])]
    if len(those) != 1: sys.exit(f"{device!r} names {len(those)} devices of " + (", ".join(f"{one['name']} ({id})" for id, one in now["devices"].items()) or "none that came in"))
    now = asks(**{act: those[0]})
  elif act: sys.exit(f"{act!r} is none of on, off, logout, end DEVICE and let DEVICE")
  else: now = asks(status=True)
  print(told(now))

if __name__ == "__main__": main(*sys.argv[1:])
