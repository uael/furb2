"""installer: does each word of xtask/install.sh do what it says?

It plays the script with archives that hold a stand-in, as somebody with a HOME of his own, and each planted fault is one edit of the script that its law must see.
xtask/check/installs.py plays it with the real furb."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.installer]
# when = "after"
# on = "mac"
# reads = ["xtask/dist.py", "xtask/install.sh", "xtask/packages.py"]
# ///
import functools, gzip, http.server, json, os, platform, shutil, subprocess, sys, threading, zipfile, pathlib
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
from kills import ROOT, TMP, goes
sys.path.insert(0, str(ROOT / "xtask"))
import dist, packages

HERE = next(target for target in dist.TARGETS if target.startswith({"arm64": "aarch64", "aarch64": "aarch64", "x86_64": "x86_64"}[platform.machine()]) and ("apple" in target) == (sys.platform == "darwin"))
ENGINE = "crates/furb-agent/text/engine.py"
CHANGES = {1: "aaaaaaaaa feat: The first furb\n"}
CHANGES[2] = "bbbbbbbbb fix: A lost word comes back\nbbbbbbbb1 feat(window)!: Doors open by themselves\nbbbbbbbb2 test: Nothing for a person\n" + CHANGES[1]
CHANGES[3] = "ccccccccc The sea is blue\n" + CHANGES[2]
NAMES = {n: f"0.1.0-{text[:9]}" for n, text in CHANGES.items()}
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
    (python := base / "py/python/bin/python3").parent.mkdir(parents=True); python.write_text(f'#!/bin/sh\nexec {sys.executable} "$@"\n'); python.chmod(0o755)
    self.python = f"{self.at}/python", {system: dist.packed(base / "py", self.site / f"python-{system}-install_only_stripped.tar.gz", 1_700_000_000, 1) for system in (HERE, HERE.replace("musl", "gnu"))}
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
    (self.site / "install.sh").write_text(dist.script(sums, NAMES[n], self.at, self.python, text))
  def line(self, *words, **more): return self.run(f"curl -fsSL {self.at}/install.sh | sh" + " -s --" * bool(words) + "".join(f" {word}" for word in words), **more)
  def stands(self): return sorted(one.name for one in self.data.glob("*")) if self.data.exists() else []

def stands_in(base):
  """A person, and the folder of a furb that does nothing."""
  he, stand_in = Person(base), base / "furb"
  (stand_in / ENGINE).parent.mkdir(parents=True); (stand_in / ENGINE).write_text("")
  (stand_in / "furb").write_text("#!/bin/sh\necho a stand-in\n"); (stand_in / "furb").chmod(0o755)
  return he, stand_in

def script(base, text):
  """The law that this script breaks first, with what was seen, or nothing."""
  he, stand_in = stands_in(base)
  he.file.write_text("alias ll='ls -l'")  # its last line has no end
  offer = lambda n: he.offer(n, stand_in, text)
  offer(1)
  code, said = he.run(f"PATH={tool(base, 'uname', 'echo SunOS sun4u')}:$PATH; curl -fsSL {he.at}/install.sh | sh")
  if not code or "SunOS sun4u" not in said or "It runs on:" not in said or he.data.exists(): return "another system", said
  code, said = he.run(f"PATH={tool(base, 'uname', 'echo MINGW64_NT-10.0-26100 x86_64')}:$PATH; curl -fsSL {he.at}/install.sh | sh")
  if not code or "wsl --install" not in said or he.data.exists(): return "a shell of Windows", said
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

def login(base, text):
  """The same for bash on a Mac, whose login reads the first of three files and none after it."""
  he, stand_in = stands_in(base)
  he.offer(1, stand_in, text); (he.home / ".profile").write_text("export MINE=here\n")
  code, said = he.line(SHELL="/bin/bash")
  if code or (got := he.run("/bin/bash -lc 'echo $MINE; command -v furb'"))[1].split() != ["here", str(he.link)]: return "his login", said if code else (got, said)
  code, said = he.line("--remove", SHELL="/bin/bash")
  if code or (he.home / ".profile").read_text() != "export MINE=here\n": return "his login goes", said

def updates(base, text):
  """The same for a newer furb, and for its end."""
  he, stand_in = stands_in(base)
  he.file.write_text("alias ll='ls -l'\n")
  offer = lambda n: he.offer(n, stand_in, text)
  offer(1); he.line()
  (old := he.home / ".furb/sessions/0123456789ab").mkdir(parents=True); (old / ".build").symlink_to(he.data / NAMES[1])
  (old / "build.json").write_text(json.dumps({"good": "18a-9", "program": str(he.data / NAMES[1] / "furb"), "root": str(he.data / NAMES[1]), "opened": True, "starts": 0, "before": None, "left": None, "events": []}))
  offer(2); code, said = he.line()
  if code or "  - Doors open by themselves\n" not in said or "and 1 repair\n" not in said or "The first furb" in said or "Nothing for" in said: return "what is new", said
  offer(3); code, said = he.line()
  if code or NAMES[1] not in he.stands(): return "what a session reads", (said, he.stands())
  shutil.rmtree(old); (runs := he.data / NAMES[1] / "furb").unlink(); app = pathlib.Path(sys.base_prefix, "Resources/Python.app/Contents/MacOS/Python")  # the python3 of a framework of macOS only starts this one, and then the copy itself runs nowhere
  subprocess.run(["cp", app if app.exists() else os.path.realpath(sys.executable), runs], check=True)
  window = subprocess.Popen(["furb", "-c", "import time; time.sleep(300)"], executable=runs, env={**he.env, "PYTHONHOME": sys.base_prefix, "LD_LIBRARY_PATH": f"{sys.base_prefix}/lib"})  # on Linux the most of this Python stands in a library beside it
  try: offer(2); he.line(); offer(3); code, said = he.line(); gone = window.poll()
  finally: window.kill(); window.wait()
  if gone is not None: return "a window that lives", f"it ended by {gone}, so this proves nothing"
  if code or NAMES[1] not in he.stands(): return "what an open window runs", (said, he.stands())
  offer(2); he.line(); offer(3); code, said = he.line()
  if code or he.stands() != [NAMES[2], NAMES[3]]: return "an older one goes", (said, he.stands())
  old.mkdir(); code, said = he.line("--remove")
  file = he.file.read_text() if he.file.exists() else ""
  if code or he.data.exists() or he.link.is_symlink() or file.rstrip("\n") != "alias ll='ls -l'" or not old.exists(): return "it goes", (said, he.stands(), file)

def python_comes(base, text):
  """The same for what runs the kits, on a machine whose python3 is too old, or that has none."""
  he, stand_in = stands_in(base)
  line, aged, archives = f"curl -fsSL {he.at}/install.sh | sh", f"PATH={older(base)}:$PATH; ", {one: one.read_bytes() for one in he.site.glob("python-*")}
  own = he.data / NAMES[1] / "python"
  he.offer(1, stand_in, text)
  for one in archives: one.unlink()
  code, said = he.run(aged + line)
  if "one comes for furb alone" not in said: return "an older python3", said
  if code or not he.link.is_symlink() or "No model can answer yet" not in said or "\nRun the same line again\n" not in said: return "the words", said
  for one, whole in archives.items(): one.write_bytes(gzip.compress(gzip.decompress(whole), 9))
  code, said = he.run(aged + line)
  if code or own.exists() or "No model" not in said: return "a wrong Python", said
  for one, whole in archives.items(): one.write_bytes(whole)
  code, said = he.run(aged + line)
  if code or not (own / "first/python3").exists() or "No model" in said: return "an older python3", said
  code, said = he.run(f"PATH={base.parent}/none; {line}")
  if code or not (own / "bin/python3").exists() or (own / "first").is_symlink(): return "no python3", said

def python_stays(base, text):
  """The same for a newer furb there, and once a python3 stands that fits."""
  he, stand_in = stands_in(base)
  offer = lambda n: he.offer(n, stand_in, text)
  line, aged, own = f"curl -fsSL {he.at}/install.sh | sh", f"PATH={older(base)}:$PATH; ", lambda n: he.data / NAMES[n] / "python"
  offer(1); he.run(aged + line)
  for one in he.site.glob("python-*"): one.unlink()
  offer(2); code, said = he.run(f"{aged}PATH={own(1)}/bin:$PATH; {line}")
  if code or not own(2).is_symlink() and "No model" not in said: return "an agent runs it", said
  if "one comes" in said or not (own(2) / "first/python3").exists(): return "the same Python", said
  he.python = he.python[0], dict.fromkeys(he.python[1], "0" * 64)
  offer(3); code, said = he.run(aged + line)
  if code or not (own(3) / "first/python3").exists() or "No model" in said: return "that of the furb before", said
  code, said = he.line()
  if code or (own(3) / "first").is_symlink(): return "a good python3", said
  offer(1); he.line(); offer(2); code, said = he.line()
  if code or [one for one in he.stands() if one.startswith("python")]: return "a Python that nobody needs", (said, he.stands())

def stub(base, text):
  """The same for the python3 of a Mac without the developer tools."""
  he, stand_in = stands_in(base)
  he.offer(1, stand_in, text)
  for one in he.site.glob("python-*"): one.unlink()
  code, said = he.run(f"PATH={tool(base, 'xcode-select', 'exit 2')}:$PATH; curl -fsSL {he.at}/install.sh | sh")
  if code or "or bring one by  xcode-select --install" not in said: return "a stub", said

def package(base, text):
  """The same for the command that a package of pip, npm or cargo gives him, beside the one of the script."""
  he, stand_in = stands_in(base)
  own = base / "tools/furb"; own.parent.mkdir()
  he.link.parent.mkdir(parents=True); he.link.write_text("of others")  # as uv puts the command of a package there
  def comes(n):
    he.offer(n, stand_in, text); (out := base / f"out{n}").mkdir()
    wheel, _, crate = packages.made(out, (he.site / "install.sh").read_text(), NAMES[n], "ada/furb", 1_700_000_000)
    with zipfile.ZipFile(wheel) as zipped: words, = [zipped.read(one).decode() for one in zipped.namelist() if one.endswith("scripts/furb")]
    if words != (out / "npm/package/furb").read_text() or words != (crate / "src/furb.sh").read_text(): raise ValueError("the packages are not the same")
    own.write_text(words); own.chmod(0o755)
  comes(1); code, said = he.run(f"{own} hello")
  if code or "a stand-in" not in said or he.link.read_text() != "of others" or he.file.exists(): return "a package", said
  (he.site / f"furb-{HERE}.tar.gz").unlink(); code, said = he.run(str(own))
  if code or said != "a stand-in\n": return "its second start", said
  comes(2); code, said = he.run(str(own))
  if code or NAMES[2] not in os.readlink(he.data / ".bin/furb"): return "a newer package", said
  he.link.unlink(); he.offer(3, stand_in, text); code, said = he.line()
  if code or he.stands() != [".bin", NAMES[2], NAMES[3]]: return "the furb of a package", (said, he.stands())
  code, said = he.line("--remove")
  if code or he.data.exists(): return "a package goes", said

def tool(base, name, text):
  """A folder with one program, for the front of a PATH."""
  (at := base / f"with-{name}").mkdir(exist_ok=True); (at / name).write_text(f"#!/bin/sh\n{text}\n"); (at / name).chmod(0o755)
  return at

def older(base):
  """A folder whose python3 says that it is 3.8."""
  return tool(base, "python3", f"""exec {sys.executable} -c 'import sys; sys.version_info = (3, 8); exec(sys.argv[2])' "$@" """)

def without(at):
  """A folder with each program of this system but its python3."""
  at.mkdir(parents=True)
  for folder in ("/bin", "/usr/bin"):
    for one in os.listdir(folder):
      if not one.startswith("python") and not (at / one).is_symlink(): (at / one).symlink_to(f"{folder}/{one}")

PLANTS = {  # each play, and what it must see: its law, and the edit of xtask/install.sh that breaks it
  script: [
    ('a wrong archive', '= "$wanted" ] || fail', '= "$wanted" ] || true || fail'),
    ('a furb of others', '"$DATA"/*) ;; *) fail', '*) ;; none) fail'),
    ('another system', '*) target=none ;;', f'*) target={HERE} ;;'),
    ('a shell of Windows', 'case $on in MINGW*', 'case $on in none*'),
    ('his shell', '[ -z "$(tail -c 1 "$file" 2>/dev/null)" ] || echo', 'true || echo'),
    ('the same again', 'if ! grep -qsF "$MARK" "$file"; then', 'if true; then'),
  ],
  updates: [
    ('what a session reads', '*"$one"*) ;;', 'none) ;;'),
    ('what an open window runs', 'used=$(needed; if', 'used=$(needed; exit; if'),
    ('an older one goes', '  sweep "$before"\n', ''),
    ('what is new', 'if (++many <= 8) line[many] = $0', 'many++'),
    ('what is new', '^(refactor|test|', '^(refactor|'),
    ('it goes', 'grep -vF "$MARK"', 'cat; true'),
    ('it goes', 'stand | while read -r one; do rm -rf', 'stand | while read -r one; do true'),
  ],
  python_comes: [
    ('an older python3', '< (3, 9)', '< (3, 8)'),
    ('a wrong Python', '= "$must" ] && tar', '!= "" ] && tar'),
    ('no python3', 'bin "$own/first"; else rm -f "$own/first"; fi', 'bin "$own/first"; fi'),
    ('the words', '|| needs_python', '|| true'),
  ],
  python_stays: [
    ('the same Python', '[ -d "$at" ] || {', '{'),
    ('that of the furb before', '|| { [ -n "$before" ]', '|| { false'),
    ('an agent runs it', 'grep -v "^$DATA/.*/python/"', 'cat'),
    ('a Python that nobody needs', 'esac; rm -rf "$one"; done', 'esac; done'),
  ],
  login: [
    ('his login', 'for one in .bash_profile .bash_login .profile; do', 'for one in .bash_profile; do'),
    ('his login goes', ' "$HOME/.profile" "$HOME/.bashrc"', ' "$HOME/.bashrc"'),
  ],
  package: [
    ('a package', '[ "$BIN" = "$DATA/.bin" ] || case ":$PATH:" in', 'case ":$PATH:" in'),
    ('the furb of a package', 'readlink "$DATA/.bin/furb" "$HOME/.local/bin/furb" 2>/dev/null || :; ', ''),
    ('a package goes', ' "$DATA/.bin"; rmdir', '; rmdir'),
  ],
  stub: [
    ('a stub', '|| xcode-select -p >/dev/null 2>&1; }', '|| true; }'),
  ],
}
if sys.platform != "darwin": del PLANTS[stub], PLANTS[login]

def main():
  base, text, faults, many = goes(TMP / f"furb-installer/{os.getpid()}"), (ROOT / "xtask/install.sh").read_text(), [], sum(map(len, PLANTS.values()))
  if gone := [old for plants in PLANTS.values() for _, old, _ in plants if text.count(old) != 1]: return print("FAULT the place of a planted fault is gone:", *gone, sep="\n") or 1
  try:
    without(base / "none")
    with ThreadPoolExecutor(8) as pool:
      plays = [(law, old, pool.submit(play, base / f"{play.__name__}{n}", text.replace(old, new) if old else text)) for play, plants in PLANTS.items() for n, (law, old, new) in enumerate([("", "", ""), *plants])]
    for law, old, played in plays:
      seen = played.result()
      if not law and seen: faults.append(f"FAULT {seen[0]}: {seen[1]}")
      if law and (not seen or seen[0] != law): faults.append(f"NOT SEEN {law}: {old!r}, and what broke is {seen}")
  finally: shutil.rmtree(base, ignore_errors=True)
  print(*faults, f"{many} planted faults, {len(faults)} faults", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
