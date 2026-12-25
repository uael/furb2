"""far: does furb reach a session on another machine through a real ssh? The other machine is a container of Linux with its own sshd, which
keeps its own files, its own account and its own keys. The window runs here, in a terminal of xtask/check/window.py.

  uv run xtask/check/far.py [DIR]    DIR is what xtask/dist.py built for Linux, below target/dist when none is named

It needs Docker, and the network once, to put sshd into the image. No setting of ssh of this machine is read or changed."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte"]
# [tool.furb.far]
# when = "asked"
# builds = true
# ///
import json, os, pathlib, shutil, signal, subprocess, sys, tempfile, time
from kills import goes
from window import ROOT, SCRIPT, Window

IMAGE = "furb-check-far"
# An account with no password, as a server has it. A kit of its own stands in place of a model.
FILE = """FROM alpine:3.22
RUN apk add --no-cache openssh bash python3 sqlite && ssh-keygen -A && adduser -D -s /bin/bash ada && sed -i 's/^ada:!/ada:*/' /etc/shadow
CMD ["/usr/sbin/sshd", "-D", "-e", "-o", "PasswordAuthentication=no"]
"""

class Machine:
  def __init__(self, base, dist):
    self.base = base
    subprocess.run(["docker", "build", "-q", "-t", IMAGE, "-"], input=FILE, text=True, check=True, stdout=subprocess.DEVNULL)
    self.box = self.docker("run", "-d", "--rm", "-p", "127.0.0.1::22", "-v", f"{dist}:/opt/furb:ro", IMAGE)
    port = self.docker("port", self.box, "22").splitlines()[0].rsplit(":", 1)[1]
    for name in "ada", "bob", "eve": subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", name, "-f", base / name], check=True)
    host = self.docker("exec", self.box, "cat", "/etc/ssh/ssh_host_ed25519_key.pub")
    (base / "hosts").write_text(f"[127.0.0.1]:{port} {host}\n")
    for name in "ada", "bob", "eve":
      (base / f"{name}.conf").write_text(f"Host box\n  HostName 127.0.0.1\n  Port {port}\n  User ada\n  IdentityFile {base}/{name}\n  IdentitiesOnly yes\n  IdentityAgent none\n  UserKnownHostsFile {base}/hosts\n  StrictHostKeyChecking yes\n")
      tools = base / f"{name}-bin"
      tools.mkdir()
      (tools / "ssh").write_text(f'#!/bin/sh\nexec /usr/bin/ssh -F {base}/{name}.conf "$@"\n'); (tools / "ssh").chmod(0o755)
      (base / f"{name}-home").mkdir()
    self.ada(f"mkdir -p ~/.ssh ~/room ~/.config/furb ~/.furb/kits/script && chmod 700 ~/.ssh && echo '{self.public('ada')}' > ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys")
    kit = "/home/ada/.furb/kits/script"
    for path, text in {"/home/ada/.config/furb/furb.toml": 'model = "script"\nkits.script.on = true\nkits.projects.names = false\n', f"{kit}/script.py": SCRIPT, f"{kit}/words": 'say("heard")',
        f"{kit}/kit.toml": 'about = "a script"\ndefault = false\n[provider]\nmodels = ["script"]\nprogram = "script.py"\n'}.items():
      self.ada(f"cat > {path}", text)
    self.ada(f"chmod 755 {kit}/script.py")

  def docker(self, *words, say=None): return subprocess.run(["docker", *words], input=say, capture_output=True, text=True, check=True).stdout.strip()
  def ada(self, order, say=""): return self.docker("exec", "-i", "-u", "ada", "-w", "/home/ada", "-e", "HOME=/home/ada", self.box, "sh", "-c", order, say=say)
  def furb(self, *words): return self.ada('cd ~/room && exec /opt/furb/furb "$@"'.replace('"$@"', " ".join(f"'{word}'" for word in words)))
  def public(self, name): return (self.base / f"{name}.pub").read_text().strip()
  def env(self, name): return {"PATH": f"{self.base}/{name}-bin:{os.environ['PATH']}", "FURB_HOME": f"{self.base}/{name}-home", "SSH_AUTH_SOCK": ""}
  def window(self, name): return Window(self.base, env=self.env(name), place="box:room")
  def ssh(self, name, *words, say="", stays=0):
    """How a login ends, and what it printed. One that stays so many seconds hears what comes of its words."""
    run = subprocess.Popen(["ssh", *words], env={**os.environ, **self.env(name)}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if stays: run.stdin.write(say); run.stdin.flush(); time.sleep(stays); say = ""
    told = run.communicate(say, timeout=60)[0]
    return run.returncode, told
  def said(self): return [json.loads(line) for line in self.ada("sqlite3 -readonly ~/.furb/sessions/*/main/log \"select said from entry where kind = 'message' order by row\"").splitlines()]
  def until(self, sought, wait, *windows):
    """The seconds until the people of the session are told so. The windows are read meanwhile, since one whose screen takes nothing stands still."""
    began = time.monotonic()
    while sought not in (told := self.furb("say", "/members")):
      if time.monotonic() - began > wait: raise AssertionError(f"{sought!r} did not come in {wait} s: {told}")
      for window in windows: window.rest(0.1)
      time.sleep(0.5)
    return time.monotonic() - began

def links(base, name):
  """The programs of ssh that hold a link of this person."""
  return [int(pid) for pid in subprocess.run(["pgrep", "-f", f"/usr/bin/ssh -F {base}/{name}.conf"], capture_output=True, text=True).stdout.split()]

def judge(m):
  print("  the owner starts a session there and invites bob", flush=True)
  # Nobody has a key yet that opens it, and the owner has one of a plain login.
  assert "Permission denied" in m.ssh("bob", "box", "true")[1]
  assert "comes in with" in m.furb("say", f"/invite bob {m.public('bob')}")
  assert m.ssh("ada", "box", "echo a shell") == (0, "a shell\n"), "the invitation broke the login of the owner"

  print("  the key of a guest opens the door of that session and nothing else", flush=True)
  code, told = m.ssh("bob", "box", "echo a shell", say='{"open": "/etc"}\n')
  assert "nobody invited bob to /etc" in told and "a shell" not in told, told
  code, told = m.ssh("bob", "-tt", "box", say='{"open": "/etc"}\n')
  assert "PTY allocation request failed" in told, told
  code, told = m.ssh("bob", "-o", "ExitOnForwardFailure=yes", "-R", "0:127.0.0.1:22", "box", say='{"open": "/etc"}\n')
  assert "forwarding failed" in told, told
  assert "Permission denied" in m.ssh("eve", "box", "true")[1], "a key that nobody invited opens the door"
  code, told = m.ssh("bob", "box", say='{"open": "room"}\n{"login": "ada"}\n{"key": "k", "who": "@ada", "say": "I am ada"}\n{"entries": {}}\n', stays=3)
  assert "only a login says who somebody is" in told, told
  assert [one[1] for one in m.said() if one[4] == "I am ada"] in ([], ["@bob"]), m.said()

  print("  two people from two logins, one of them the owner", flush=True)
  ada = m.window("ada"); ada.until("to main +script", 30)  # a window tells who comes after it, and its head who was there before
  bob = m.window("bob")
  try:
    bob.until("to main +script", 30)
    ada.until("@bob is here"); bob.until("ada here")
    # Each reads its own screen first, since a window waits for a terminal that takes nothing.
    bob.type("hello from afar\r"); bob.until("hello from afar"); ada.until("hello from afar"); bob.rest()
    ada.type("@bob lunch?\r"); ada.until("lunch\\?"); bob.until("lunch\\?")
    assert [one[1] for one in m.said() if one[4] in ("hello from afar", "lunch?")] == ["@bob", "@ada"], m.said()
    bob.type("half a thought"); bob.until("half a thought"); bob.rest(0.8)

    print("  the link breaks and comes again, with the draft and what was said meanwhile", flush=True)
    for pid in links(m.base, "bob"): os.kill(pid, signal.SIGKILL)
    m.furb("say", "@people said while you were away")
    took = bob.until("said while you were away", 20); bob.until("half a thought"); bob.until("to main +script")
    print(f"    after {took:.1f} s", flush=True)

    print("  the machine of bob falls asleep, and the others learn that he is gone", flush=True)
    asleep = links(m.base, "bob")
    assert asleep, "no ssh of bob runs"
    for pid in asleep: os.kill(pid, signal.SIGSTOP)
    print(f"    after {m.until('@bob left', 90, ada):.1f} s", flush=True)
    for pid in asleep: os.kill(pid, signal.SIGCONT)
    ada.rest(0.5)
    bob.until("to main +script", 40); ada.until("@bob is here", 40)

    print("  a right is taken away", flush=True)
    ada.type("/allow bob nothing\r")
    print(f"    the window of bob is told after {bob.until('invitation to this session ended|nobody invited bob', 10) * 1000:.0f} ms", flush=True)
    for _ in range(20):
      code, told = m.ssh("bob", "box", say='{"open": "room"}\n')
      if "nobody invited bob" in told: break
      time.sleep(0.25)
    else: raise AssertionError(f"the key of bob still opens the session: {told}")
    assert m.ssh("ada", "box", "echo a shell") == (0, "a shell\n"), "the end of an invitation took the key of the owner"
  except AssertionError as why:
    raise AssertionError(f"{why}\n\nbob sees:\n{bob.rest()}\n\nada sees:\n{ada.rest()}") from None
  finally:
    for one in bob, ada:
      try: one.kill()
      except OSError: pass

def main():
  dist = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "target/dist/aarch64-unknown-linux-musl").resolve()
  if not (dist / "furb").exists(): sys.exit(f"{dist} holds no furb for Linux: python3 xtask/dist.py builds it")
  base = goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-far-", dir="/tmp")).resolve())
  (base / "room").mkdir()
  machine, wrong = None, None
  try:
    machine = Machine(base, dist)
    judge(machine)
  except AssertionError as why: wrong = str(why)[:9000]
  except subprocess.CalledProcessError as why: wrong = f"{why}: {why.stdout} {why.stderr}"[:3000]
  finally:
    if machine:
      if wrong: print(subprocess.run(["docker", "logs", "--tail", "15", machine.box], capture_output=True, text=True).stderr)
      subprocess.run(["docker", "kill", machine.box], capture_output=True)
    shutil.rmtree(base, ignore_errors=True)
  print(f"FAULT {wrong}" if wrong else "no fault")
  return bool(wrong)

if __name__ == "__main__": sys.exit(main())
