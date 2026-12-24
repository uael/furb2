"""installs: does one line bring furb to a person who has none, bring a newer one, and take it away again?

It plays it whole with the program of this tree in an archive that is made at that moment, as xtask/dist.py makes one: from an empty HOME, with no cache, no Rust and no variable of furb, until a new terminal finds furb and its
first screen stands. Then a newer furb comes while his session is open, and that session takes it. At the end furb goes, and his sessions stay.
His python3 is too old, or there is none, so the script brings one for furb. xtask/check/installer.py plays each word of that script with its planted faults.

  python3 xtask/check/installs.py [DIR [SYSTEM]]    DIR is a release that xtask/dist.py made, whose archive for this system it then plays,
                                                    or that for SYSTEM alone, as aarch64-unknown-linux-musl, in a container that has curl and nothing else"""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte"]
# [tool.furb.installs]
# when = "after"
# builds = true
# reads = ["xtask/dist.py", "xtask/install.sh", "xtask/check/installer.py"]
# ///
import fcntl, os, pathlib, pty, select, shlex, shutil, signal, struct, subprocess, sys, termios, time
sys.dont_write_bytecode = True
import pyte
from kills import FURB, ROOT, TMP, goes
from installer import ENGINE, HERE, NAMES, Person, dist, older

IMAGE = """FROM ubuntu:24.04
RUN apt-get update -q && apt-get install -yq --no-install-recommends curl ca-certificates && useradd -m -s /bin/bash ada
"""
class Boxed(Person):
  """The same on Linux, in a container."""
  def __init__(self, base, target):
    super().__init__(base)
    subprocess.run(["docker", "build", "-q", "--platform", (system := f"linux/{'arm64' if 'aarch64' in target else 'amd64'}"), "-t", (image := f"furb-check-install-{target[:6]}"), "-"], input=IMAGE, text=True, check=True, stdout=subprocess.DEVNULL)
    self.box = subprocess.run(["docker", "run", "-d", "--rm", "--init", "--platform", system, image, "sleep", "1200"], capture_output=True, text=True, check=True).stdout.strip()
    self.target, self.shell, self.home, self.python = target, "bash", pathlib.PurePosixPath("/home/ada"), dist.pythons()  # it has no python3, so the real one comes
    self.own = target[:6] == HERE[:6]  # else the machine is played, and each process there names the player as its program
    self.at = self.at.replace("127.0.0.1", "host.docker.internal")
    self.data, self.link = self.home / ".local/share/furb", self.home / ".local/bin/furb"
  def words(self, folder, *words, more=()): return ["docker", "exec", *more, "-u", "ada", "-w", str(folder), "-e", "HOME=/home/ada", "-e", "SHELL=/bin/bash", "-e", "TERM=xterm-256color", "-e", "LANG=C.UTF-8", self.box, *words]
  def opens(self): os.execvp("docker", self.words(self.home / "shop", "bash", "-ic", "furb", more=["-it"]))
  def leaves(self): subprocess.run(["docker", "kill", self.box], capture_output=True)
  def run(self, line):
    got = subprocess.run(self.words(self.home, "sh", "-c", line), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
    return got.returncode, got.stdout + got.stderr

class Window:
  """furb in a new terminal of his."""
  def __init__(self, he):
    self.screen, self.began = pyte.Screen(120, 40), time.monotonic()
    self.stream = pyte.ByteStream(self.screen)
    self.pid, self.fd = pty.fork()
    if not self.pid: he.opens()
    fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 120, 0, 0))
  def until(self, word, most=30):
    while word not in (text := "\n".join(line.rstrip() for line in self.screen.display if line.strip())):
      if time.monotonic() - self.began > most: raise AssertionError(f"{word!r} did not come in {most} s. The screen:\n{text}")
      if select.select([self.fd], [], [], 0.2)[0]:
        try: self.stream.feed(os.read(self.fd, 1 << 16))
        except OSError: raise AssertionError(f"the window ended before {word!r}. The screen:\n{text}") from None
    return time.monotonic() - self.began
  def end(self):
    """He says /quit. One that does not go is killed."""
    began = time.monotonic()
    try:
      os.write(self.fd, b"/quit\r")
      while time.monotonic() - began < 20:
        if select.select([self.fd], [], [], 0.2)[0] and not os.read(self.fd, 1 << 16): break
    except OSError: pass
    gone = time.monotonic() - began < 20
    try: os.kill(self.pid, signal.SIGKILL)
    except ProcessLookupError: pass
    os.waitpid(self.pid, 0); os.close(self.fd)
    return gone

def real(base):
  """The folder of the furb of this tree, as a release has it."""
  interpreter = pathlib.Path(os.environ.get("FURB_INTERPRETER") or pathlib.Path.home() / ".cache/furb-v2/interpreter")
  names = subprocess.run(["git", "ls-files", *dist.PARTS], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
  dist.laid(base / "furb", {name: ROOT / name for name in names if (ROOT / name).exists()} | {f"{dist.INTERPRETER}/{one}": interpreter / one for one in ("interpreter.wasm", "library.json")} | dist.compiled(FURB, HERE, interpreter) | {"furb": pathlib.Path(FURB)})
  return base / "furb"

def person(base, release=None, target=HERE):
  """What stands in the way of a person who has nothing, or nothing. It prints what each step took."""
  if release:
    (folder := base / "furb").mkdir(parents=True)
    subprocess.run(["tar", "-xzf", release / f"furb-{target}.tar.gz", "-C", folder], check=True)
  else: folder = real(base)
  he = Person(base) if target == HERE else Boxed(base, target)
  he.env["PATH"] = f"{older(base)}:{he.env['PATH']}"
  try: return lives(he, folder, (ROOT / "xtask/install.sh").read_text())
  finally: he.leaves()

def lives(he, folder, text):
  he.offer(1, folder, text)
  began = time.monotonic(); code, said = he.line(); took = time.monotonic() - began
  if code: return f"the first line ended with {code}: {said}"
  he.run("mkdir shop")
  stands = lambda path: not he.run(f"test -e {path} || test -L {path}")[0]
  def until(line, wanted, most):
    """The seconds until a command of his prints this."""
    began = time.monotonic()
    while (now := he.run(line)[1].strip()) != wanted:
      if time.monotonic() - began > most: raise AssertionError(f"after {most} s `{line}` says {now!r}, and not {wanted!r}")
      time.sleep(0.2)
    return time.monotonic() - began
  window, gone = Window(he), False
  try:
    first = window.until("to main")
    print(f"one line took {took:.1f} s, and the first screen stood {first:.1f} s after he typed furb, at a load of {os.getloadavg()[0]:.0f}\n{said}", flush=True)
    if stands(".cache/furb-v2/imports"): return "the first start imported the modules of the kernel anew, though the release brings the memory that holds them"
    session = he.run("cd .furb/sessions && echo *")[1].strip()
    (folder / ENGINE).write_text((folder / ENGINE).read_text() + "\n# newer\n"); he.offer(2, folder, text)
    code, said = he.line()
    if code or "Doors open" not in said: return f"the line for a newer one ended with {code}: {said}"
    print(f"the open session took a newer furb after {until(f'basename $(readlink .furb/sessions/{session}/.build)', NAMES[2], 60):.1f} s\n{said}", flush=True)
    runs = """/run str(await bash("command -v python3; python3 -c 'import ssl, sqlite3; print(6 * 7)'"))"""
    says = lambda: he.run(f"cd shop && {he.link} say {shlex.quote(runs)}")
    if "42" not in (got := says())[1] or f"{NAMES[2]}/python/" not in got[1]: return f"the agent of the newer furb has no python3 that fits: {got}"
    window.until("command -v python3")
    if "No such file" in (text := "\n".join(line.rstrip() for line in window.screen.display if line.strip())): return f"his first screen tells of a program that is missing:\n{text}"
    if he.own:
      if he.target == HERE:  # the control: without `first` the older one serves
        first = f"{he.data}/{NAMES[2]}/python/first"
        he.run(f"mv {first} {first}.gone"); got = says(); he.run(f"mv {first}.gone {first}")
        if f"{NAMES[2]}/python/" in got[1]: return f"NOT SEEN the Python of furb goes behind the older one: {got}"
      if (got := he.run(f"cd shop && {he.link} rollback"))[0]: return f"the way back to the furb before ended with {got}"
      if "42" not in (got := says())[1]: return f"after the way back no python3 fits: {got}"
    if not he.own: return print("not played, since no process of a machine that is played says what it runs: how furb goes")
    code, said = he.line("--remove")
    if not code or "still open" not in said or not stands(he.link): return f"furb went while a window was open: {code} {said}"
  finally: gone = window.end()
  if not gone: return "20 s after /quit the window is still there"
  he.run(f"cd shop && {he.link} say \"/run work = bash('echo > begun; sleep 600')\"")
  until("ls shop", "begun", 30)
  code, said = he.line("--remove")
  if not code or f"--in {session} stop" not in said or not stands(he.link): return f"furb went while a session worked: {code} {said}"
  if (got := he.run(f"{he.link} --in {session} stop"))[0]: return f"the line that the script names ended with {got}"
  code, said = he.line("--remove")
  if code: return f"the line that takes furb away ended with {code}: {said}"
  if left := [str(one) for one in (he.data, he.link, he.home / ".furb/furb") if stands(one)]: return f"it left {left}"
  if not stands(he.home / ".furb/sessions" / session): return "it took the sessions of the person away"
  runs = he.run("if [ -d /proc/self ]; then cat /proc/[0-9]*/cmdline | tr '\\0' ' '; else ps -axo command=; fi")[1]
  if "sleep 600" in runs and he.target != HERE or f"{he.home}/" in runs: return f"it left what runs: {[line for line in runs.splitlines() if str(he.home) in line][:5] or runs[-600:]}"
  print(said)

def main():
  base, given = goes(TMP / f"furb-installs/{os.getpid()}"), [pathlib.Path(one).resolve() if not n else one for n, one in enumerate(sys.argv[1:])]
  try: why = person(base, *given)
  except AssertionError as fault: why = str(fault)
  finally: shutil.rmtree(base, ignore_errors=True)
  print(f"FAULT {why}" if why else "no fault")
  return bool(why)

if __name__ == "__main__": sys.exit(main())
