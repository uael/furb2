"""installs: does one line bring furb to a person who has none, bring a newer one, and take it away again?

`person` plays it whole with the program of this tree in an archive that is made at that moment, as xtask/dist.py makes one: from an empty HOME, with no cache, no Rust and no variable of furb, until a new terminal finds furb and its
first screen stands. Then a newer furb comes while his session is open, and that session takes it. At the end furb goes, and his sessions stay.
`script` plays each word of xtask/install.sh with archives that hold a stand-in, and each planted fault is one edit of the script that its law must see.

  python3 xtask/check/installs.py [DIR [SYSTEM]]    DIR is a release that xtask/dist.py made, whose archive for this system `person` then plays,
                                                    or that for SYSTEM alone, as aarch64-unknown-linux-musl, in a container that has curl and nothing else"""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte"]
# [tool.furb.installs]
# when = "after"
# builds = true
# reads = ["xtask/dist.py", "xtask/install.sh"]
# ///
import fcntl, functools, http.server, json, os, pathlib, platform, pty, select, shutil, signal, struct, subprocess, sys, termios, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
import pyte
from kills import FURB, ROOT, TMP, goes
sys.path.insert(0, str(ROOT / "xtask"))
import dist

HERE = next(target for target in dist.TARGETS if target.startswith({"arm64": "aarch64", "aarch64": "aarch64", "x86_64": "x86_64"}[platform.machine()]) and ("apple" in target) == (sys.platform == "darwin"))
ENGINE = "crates/furb-agent/text/engine.py"
CHANGES = {1: "aaaaaaaaa feat: The first furb\n"}
CHANGES[2] = "bbbbbbbbb fix: A lost word comes back\nbbbbbbbb1 feat(window)!: Doors open by themselves\nbbbbbbbb2 test: Nothing for a person\n" + CHANGES[1]
CHANGES[3] = "ccccccccc The sea is blue\n" + CHANGES[2]
NAMES = {n: f"0.1.0-{text[:9]}" for n, text in CHANGES.items()}
IMAGE = """FROM ubuntu:24.04
RUN apt-get update -q && apt-get install -yq --no-install-recommends curl ca-certificates && useradd -m -s /bin/bash ada
"""
PLANTS = [  # the law that sees it, and the edit of xtask/install.sh
  ("a wrong archive", '= "$wanted" ] || fail', '= "$wanted" ] || true || fail'), ("a furb of others", '"$DATA"/*) ;; *) fail', '*) ;; none) fail'), ("another system", '*) target=none ;;', '*) target=aarch64-apple-darwin ;;'),
  ("what a session reads", '*"$one"*) ;;', 'none) ;;'), ("an older one goes", '  sweep "$before"\n', ''), ("what is new", 'if (++many <= 8) line[many] = $0', 'many++'), ("what is new", '^(refactor|test|', '^(refactor|'),
  ("his shell", '[ -z "$(tail -c 1 "$file" 2>/dev/null)" ] || echo', 'true || echo'), ("the same again", 'if ! grep -qsF "$MARK" "$file"; then', 'if true; then'), ("it goes", 'grep -vF "$MARK"', 'cat; true'), ("it goes", 'stand | while read -r one; do rm -rf', 'stand | while read -r one; do true'),
]

class Site(http.server.SimpleHTTPRequestHandler):
  def log_message(self, *_): pass

def served(folder):
  """The address of a folder, as the releases of a repository have one."""
  site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Site, directory=str(folder)))
  threading.Thread(target=site.serve_forever, daemon=True).start()
  return f"http://127.0.0.1:{site.server_port}"

class Person:
  """Somebody with a HOME of his own and what his system brings, and nothing else."""
  target, own = HERE, True
  def __init__(self, base):
    self.home, self.site = base / "h", base / "site"
    self.home.mkdir(parents=True); self.site.mkdir()
    self.at, self.data, self.link = served(self.site), self.home / ".local/share/furb", self.home / ".local/bin/furb"
    self.shell = "zsh" if sys.platform == "darwin" else "bash"
    self.file = self.home / f".{self.shell}rc"
    self.env = {"HOME": str(self.home), "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "SHELL": f"/bin/{self.shell}", "TERM": "xterm-256color", "LANG": "en_US.UTF-8", "USER": "ada"}
  def opens(self): os.chdir(self.home / "shop"); os.execve(self.env["SHELL"], [self.shell, "-ic", "furb"], self.env)
  def leaves(self): pass
  def run(self, line, **more):
    got = subprocess.run(["/bin/sh", "-c", line], env=self.env | more, cwd=self.home, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return got.returncode, got.stdout + got.stderr
  def offer(self, n, folder, text, when=0):
    """Put a release at the address, with its archive and its script."""
    folder.joinpath("changes").write_text(CHANGES[n])
    sums = {self.target: dist.packed(folder, self.site / f"furb-{self.target}.tar.gz", when or 1_700_000_000 + n, 1)}
    (self.site / "install.sh").write_text(dist.script(sums, NAMES[n], self.at, text))
  def line(self, *words, **more): return self.run(f"curl -fsSL {self.at}/install.sh | sh" + " -s --" * bool(words) + "".join(f" {word}" for word in words), **more)
  def stands(self): return sorted(one.name for one in self.data.glob("*")) if self.data.exists() else []

class Boxed(Person):
  """The same on Linux, in a container."""
  def __init__(self, base, target):
    super().__init__(base)
    subprocess.run(["docker", "build", "-q", "--platform", (system := f"linux/{'arm64' if 'aarch64' in target else 'amd64'}"), "-t", (image := f"furb-check-install-{target[:6]}"), "-"], input=IMAGE, text=True, check=True, stdout=subprocess.DEVNULL)
    self.box = subprocess.run(["docker", "run", "-d", "--rm", "--init", "--platform", system, image, "sleep", "1200"], capture_output=True, text=True, check=True).stdout.strip()
    self.target, self.shell, self.home = target, "bash", pathlib.PurePosixPath("/home/ada")
    self.own = target[:6] == HERE[:6]  # else the machine is played, and each process there names the player as its program
    self.at = self.at.replace("127.0.0.1", "host.docker.internal")
    self.data, self.link = self.home / ".local/share/furb", self.home / ".local/bin/furb"
  def words(self, folder, *words, more=()): return ["docker", "exec", *more, "-u", "ada", "-w", str(folder), "-e", "HOME=/home/ada", "-e", "SHELL=/bin/bash", "-e", "TERM=xterm-256color", "-e", "LANG=C.UTF-8", self.box, *words]
  def opens(self): os.execvp("docker", self.words(self.home / "shop", "bash", "-ic", "furb", more=["-it"]))
  def leaves(self): subprocess.run(["docker", "kill", self.box], capture_output=True)
  def run(self, line):
    got = subprocess.run(self.words(self.home, "sh", "-c", line), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
    return got.returncode, got.stdout + got.stderr

def script(base, text):
  """The law that this script breaks first, with what was seen, or nothing."""
  he, stand_in = Person(base), base / "furb"
  (stand_in / ENGINE).parent.mkdir(parents=True); (stand_in / ENGINE).write_text("")
  (stand_in / "furb").write_text("#!/bin/sh\necho a stand-in\n"); (stand_in / "furb").chmod(0o755)
  he.file.write_text("alias ll='ls -l'")  # its last line has no end
  offer = lambda n: he.offer(n, stand_in, text)
  offer(1)
  code, said = he.run(f"PATH={tool(base, 'uname', 'echo SunOS sun4u')}:$PATH; curl -fsSL {he.at}/install.sh | sh")
  if not code or "SunOS sun4u" not in said or "It runs on:" not in said or he.data.exists(): return "another system", said
  whole = (he.site / f"furb-{HERE}.tar.gz").read_bytes()
  (he.site / f"furb-{HERE}.tar.gz").write_bytes(whole[:-9] + b"x" + whole[-8:])
  code, said = he.line()
  if not code or "not the one of this release" not in said or he.stands() or he.link.is_symlink(): return "a wrong archive", said
  (he.site / f"furb-{HERE}.tar.gz").write_bytes(whole)
  he.link.parent.mkdir(parents=True, exist_ok=True); he.link.write_text("of others")
  code, said = he.line()
  if not code or "does not come from here" not in said or he.link.is_symlink() or he.link.read_text() != "of others": return "a furb of others", said
  he.link.unlink()
  code, said = he.line()
  if code or he.stands() != [NAMES[1]] or he.link.resolve() != (he.data / NAMES[1] / "furb").resolve() or "open a new terminal" not in said: return "the first one", said
  if (got := he.run(f"{he.shell} -ic 'command -v furb && alias ll'")) [0] or str(he.link) not in got[1] or "ls -l" not in got[1]: return "his shell", got
  code, said = he.line()
  if code or "stands here already" not in said or he.file.read_text().count("installer of furb") != 1: return "the same again", said
  (old := he.home / ".furb/sessions/0123456789ab").mkdir(parents=True); (old / ".build").symlink_to(he.data / NAMES[1])
  (old / "build.json").write_text(json.dumps({"good": "18a-9", "root": str(he.data / NAMES[1]), "bad": "", "starts": 0, "why": ""}))
  offer(2); code, said = he.line()
  if code or "  - Doors open by themselves\n" not in said or "and 1 repair\n" not in said or "The first furb" in said or "Nothing for" in said: return "what is new", said
  offer(3); code, said = he.line()
  if code or NAMES[1] not in he.stands(): return "what a session reads", (said, he.stands())
  shutil.rmtree(old); offer(2); he.line(); offer(3); code, said = he.line()
  if code or he.stands() != [NAMES[2], NAMES[3]]: return "an older one goes", (said, he.stands())
  old.mkdir(); code, said = he.line("--remove")
  file = he.file.read_text() if he.file.exists() else ""
  if code or he.data.exists() or he.link.is_symlink() or file.rstrip("\n") != "alias ll='ls -l'" or not old.exists(): return "it goes", (said, he.stands(), file)

def tool(base, name, text):
  """A folder with one program, for the front of a PATH."""
  (at := base / f"with-{name}").mkdir(exist_ok=True); (at / name).write_text(f"#!/bin/sh\n{text}\n"); (at / name).chmod(0o755)
  return at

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
    session = he.run("cd .furb/sessions && echo *")[1].strip()
    (folder / ENGINE).write_text((folder / ENGINE).read_text() + "\n# newer\n"); he.offer(2, folder, text)
    code, said = he.line()
    if code or "Doors open" not in said: return f"the line for a newer one ended with {code}: {said}"
    print(f"the open session took a newer furb after {until(f'basename $(readlink .furb/sessions/{session}/.build)', NAMES[2], 60):.1f} s\n{said}", flush=True)
    if "42" not in (got := he.run(f"cd shop && {he.link} say '/run 6 * 7'"))[1]: return f"the agent of the newer furb answers nothing: {got}"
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
  if left := [str(one) for one in (he.data, he.link, he.home / ".furb/furbs", he.home / ".furb/furb") if stands(one)]: return f"it left {left}"
  if not stands(he.home / ".furb/sessions" / session): return "it took the sessions of the person away"
  runs = he.run("if [ -d /proc/self ]; then cat /proc/[0-9]*/cmdline | tr '\\0' ' '; else ps -axo command=; fi")[1]
  if "sleep 600" in runs and he.target != HERE or f"{he.home}/" in runs: return f"it left what runs: {[line for line in runs.splitlines() if str(he.home) in line][:5] or runs[-600:]}"
  print(said)

def main():
  base, text = goes(TMP / f"furb-installs/{os.getpid()}"), (ROOT / "xtask/install.sh").read_text()
  if sys.argv[2:]:
    try: why = person(base / "p", pathlib.Path(sys.argv[1]).resolve(), sys.argv[2])
    except AssertionError as fault: why = str(fault)
    finally: shutil.rmtree(base, ignore_errors=True)
    return print(f"FAULT {why}" if why else "no fault") or bool(why)
  if gone := [old for _, old, _ in PLANTS if text.count(old) != 1]: return print("FAULT the place of a planted fault is gone:", *gone, sep="\n") or 1
  faults = []
  try:
    with ThreadPoolExecutor(6) as pool:
      whole = pool.submit(person, base / "p", pathlib.Path(sys.argv[1]).resolve() if sys.argv[1:] else None)
      plays = [pool.submit(script, base / str(n), text.replace(old, new) if old else text) for n, (_, old, new) in enumerate([("", "", ""), *PLANTS])]
      if why := plays[0].result(): faults.append(f"FAULT {why[0]}: {why[1]}")
      for (law, old, _), play in zip(PLANTS, plays[1:]):
        if (seen := play.result()) is None or seen[0] != law: faults.append(f"NOT SEEN {law}: {old!r}, and what broke is {seen}")
      try:
        if why := whole.result(): faults.append(f"FAULT {why}")
      except AssertionError as why: faults.append(f"FAULT {why}")
  finally: shutil.rmtree(base, ignore_errors=True)
  print(*faults, f"{len(PLANTS)} planted faults, {len(faults)} faults", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
