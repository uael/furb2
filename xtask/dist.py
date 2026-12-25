"""dist: the release of furb: for each system an archive that stands anywhere, with the interpreter, the texts, the kits, the licenses and the notices beside the program, and the script that installs it.

  cargo xtask release [COMMIT]    brings the release of a commit, or of the last one, into target/dist

GitHub builds and proves it by .github/workflows/release.yml, each system on a machine of its own, and this begins that run when none stands. It compares the sha256 of each file, opens each archive beside itself,
and publishes nothing: its last lines are the commands that do. The workflow has two words of its own here:

  python3 xtask/dist.py part TARGET OUT    what a machine of that system alone can make: the program, and the interpreter as that system runs it
  python3 xtask/dist.py join PARTS OUT     the release from the parts of each system, on any machine that has cargo and zig"""
import gzip, hashlib, json, os, pathlib, re, shutil, subprocess, sys, tarfile, tempfile, time, urllib.request
import notices, packages

ROOT = pathlib.Path(__file__).resolve().parents[1]
PARTS = "crates/furb-agent/text", "crates/furb-window/widgets", "kits", "crates/furb-agent/interpreter/kernel.py"
INTERPRETER = "crates/furb-agent/interpreter"
MAC = "aarch64-apple-darwin"
TARGETS = MAC, "aarch64-unknown-linux-musl", "x86_64-unknown-linux-musl"

def ran(*command, at=ROOT, **env):
  return subprocess.run(command, cwd=at, check=True, env={**os.environ, **env}, stdout=subprocess.PIPE, text=True).stdout

def made(furb, target, interpreter):
  """What a furb of a system brings beside the texts: the interpreter, and all that a first start would else make for itself, which takes up to a minute."""
  own = pathlib.Path(tempfile.mkdtemp())
  for one in ("interpreter.wasm", "library.json"): shutil.copy2(interpreter / one, own)
  ran(str(furb), "compile", own, target)  # with its system named, it asks for no more than each processor of that system has
  return {f"{INTERPRETER}/{one.name}": one for one in (*own.iterdir(), imported(furb, own))} | {"furb": pathlib.Path(furb)}

def of_kits(target):
  """What a kit builds for a system by its build.py, such as a program in another language. All that this writes goes into the folder of the kit."""
  out = pathlib.Path(tempfile.mkdtemp())
  for one in sorted((ROOT / "kits").glob("*/build.py")): ran(sys.executable, "-B", str(one), target, str(out / "kits" / one.parent.name))
  return {str(one.relative_to(out)): one for one in out.rglob("*") if one.is_file()}

def imported(furb, interpreter):
  """The memory that holds the modules of the kernel and nothing else, which a first start takes seconds to make. A furb with no kit makes it in a home of its own."""
  with tempfile.TemporaryDirectory(dir="/tmp") as at:  # a socket has a short path
    home = pathlib.Path(at).resolve()
    for part in ("room", "furb/kits"): (home / part).mkdir(parents=True)
    for part in PARTS:
      if part == "kits": continue
      (home / "furb" / part).parent.mkdir(parents=True, exist_ok=True)
      (home / "furb" / part).symlink_to(ROOT / part)
    env = {"HOME": at, "PATH": os.environ["PATH"], "SHELL": "/bin/sh", "TERM": "dumb", "FURB_ROOT": str(home / "furb"), "FURB_INTERPRETER": str(interpreter)}
    with open(home / "said", "wb") as said: daemon = subprocess.Popen([str(furb), "serve", str(home / "room")], stdin=subprocess.PIPE, stdout=said, stderr=said, env=env)
    try:
      until = time.monotonic() + 120
      while not (found := [*home.glob(".cache/furb-v2/imports/[!.]*")]):  # one that is not whole yet begins with a point
        if daemon.poll() is not None or time.monotonic() > until: sys.exit(f"furb made no memory of the modules: {(home / 'said').read_text(errors='replace')[-2000:]}")
        time.sleep(0.1)
    finally: daemon.kill(); daemon.wait()
    return pathlib.Path(shutil.copy2(found[0], tempfile.mkdtemp()))

def laid(new, files):
  """The folder of a furb, from {path: file}."""
  if new.exists(): shutil.rmtree(new)
  for name, source in files.items():
    (new / name).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, new / name)

def packed(folder, archive, when, tight=9):
  """The archive of a folder, the same bytes each time, for its sha256. A session knows a build by the time and the size of its program, so all in it bears the time of its commit."""
  with open(archive, "wb") as raw, gzip.GzipFile("", "wb", tight, raw, mtime=0) as out, tarfile.open(fileobj=out, mode="w", format=tarfile.USTAR_FORMAT) as tar:
    for path in sorted(folder.rglob("*")):
      if path.is_dir(): continue
      one = tar.gettarinfo(path, str(path.relative_to(folder)))
      one.uid = one.gid = 0; one.uname = one.gname = ""; one.mtime = when; one.mode = 0o755 if one.mode & 0o100 else 0o644
      with open(path, "rb") as data: tar.addfile(one, data)
  return hashlib.sha256(archive.read_bytes()).hexdigest()

def pythons():
  """The newest Python 3.14 that stands anywhere: the beginning of its address, and the sha256 for each system. The installer brings it where a machine has none that fits,
  so no release holds one, and each release names the newest of its day. One for Linux with glibc runs on nearly each, and that with musl on Alpine."""
  token = os.environ.get("GH_TOKEN")  # without one all machines behind an address share 60 calls an hour, and those of GitHub share theirs with strangers
  asked = urllib.request.Request("https://api.github.com/repos/astral-sh/python-build-standalone/releases/latest", headers={"Authorization": f"Bearer {token}"} if token else {})
  with urllib.request.urlopen(asked, timeout=30) as said: files = json.load(said)["assets"]
  sums, at = {}, ""
  for system in [MAC, *(f"{cpu}-unknown-linux-{libc}" for cpu in ("aarch64", "x86_64") for libc in ("gnu", "musl"))]:
    one, = [one for one in files if re.fullmatch(rf"cpython-3\.14\.\d+\+\d+-{system}-install_only_stripped\.tar\.gz", one["name"])]
    at, sums[system] = one["browser_download_url"].replace("%2B", "+").removesuffix(f"-{system}-install_only_stripped.tar.gz"), one["digest"].removeprefix("sha256:")
  return at, sums

def script(sums, name, at, python, text=""):
  """The installer of one release: its name, the address of its files and of a Python, and what each must be."""
  text = text or (ROOT / "xtask/install.sh").read_text()
  listed = lambda those: "\n".join(f"{sum_} {system}" for system, sum_ in those.items())
  for mark, value in {"@FROM@": at, "@NAME@": name, "@SUMS@": listed(sums), "@PYTHON@": python[0], "@PYTHONS@": listed(python[1])}.items(): text = text.replace(mark, value)
  return text

def source(folder):
  """The archive of the Python that interpreter.lock names, for its license."""
  name, version, wanted = re.search(r'"(Python-([\d.]+)\.tar\.xz)" = "(\w+)"', (ROOT / INTERPRETER / "interpreter.lock").read_text()).groups()
  with urllib.request.urlopen(f"https://www.python.org/ftp/python/{version}/{name}", timeout=60) as said: (folder / name).write_bytes(whole := said.read())
  if hashlib.sha256(whole).hexdigest() != wanted: sys.exit(f"{name} of python.org is not the one that interpreter.lock names")
  return folder / name

def part(target, out):
  ran("cargo", "build", "--locked", "-p", "furb", "--release", "--target", target, CARGO_PROFILE_RELEASE_STRIP="true")
  laid(out, made(ROOT / "target" / target / "release/furb", target, pathlib.Path.home() / ".cache/furb-v2/interpreter") | of_kits(target))

def joined(parts, out):
  """The release: an archive for each system, the script, the packages for pip, npm and cargo, and the sha256 of each file."""
  address = re.search(r"github\.com[:/](.+?)(\.git)?$", ran("git", "remote", "get-url", "origin").strip())[1]
  commit, when = ran("git", "log", "-1", "--format=%h %ct", "--abbrev=9").split()
  version, sums = re.search(r'(?m)^version = "(.+)"', (ROOT / "Cargo.toml").read_text())[1], {}
  out.mkdir(parents=True)
  with tempfile.TemporaryDirectory() as at:
    (changes := (at := pathlib.Path(at)) / "changes").write_text(ran("git", "log", "--first-parent", "--format=%h %s", "--abbrev=9"))
    (told := at / "NOTICES").write_text(notices.notices(TARGETS, notices.beside(source(at))))
    files = {path: ROOT / path for path in ran("git", "ls-files", *PARTS).splitlines()} | {"changes": changes, "LICENSE": ROOT / "LICENSE", "LICENSE-KITS": ROOT / "LICENSE-KITS", "NOTICES": told}
    for target in TARGETS:
      laid(at / target, files | {str(one.relative_to(parts / target)): one for one in (parts / target).rglob("*") if one.is_file()})
      (at / target / "furb").chmod(0o755)  # GitHub keeps no mode of a file between two jobs
      sums[target] = packed(at / target, archive := out / f"furb-{target}.tar.gz", int(when))
      print(f"{archive.name}: {archive.stat().st_size / 1e6:.1f} MB")
  name, page, bring = f"{version}-{commit}", f"https://github.com/{address}/releases", pythons()
  (out / "install.sh").write_text(script(sums, name, f"{page}/latest/download", bring))
  packages.made(out, script(sums, name, f"{page}/download/v{version}", bring), name, address, int(when))  # a package takes its own release for good, and never the archives of a later one
  shutil.rmtree(out / "npm")
  (out / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(one.read_bytes()).hexdigest()}  {one.relative_to(out)}\n" for one in sorted(out.rglob("*")) if one.is_file()))

def run_of(commit):
  """The run at GitHub that made the release of a commit, or that makes it now."""
  runs = [run for run in json.loads(ran("gh", "run", "list", "-w", "release.yml", "-L", "50", "--json", "databaseId,displayTitle,status,conclusion,url")) if run["displayTitle"] == f"release {commit}"]
  return next((run for run in runs if run["conclusion"] == "success"), None) or next((run for run in runs if run["status"] != "completed"), None)

def brought(word):
  commit, out, new = ran("git", "rev-parse", "--verify", f"{word}^{{commit}}").strip(), ROOT / "target/dist", ROOT / "target/dist.new"
  if not (run := run_of(commit)):
    ran("gh", "workflow", "run", "release.yml", "-f", f"commit={commit}")
    until = time.monotonic() + 90
    while not (run := run_of(commit)):
      if time.monotonic() > until: sys.exit("GitHub began no run of release.yml: gh run list -w release.yml")
      time.sleep(3)
  if not run["conclusion"]:
    print(f"GitHub builds and proves it: {run['url']}", flush=True)
    if subprocess.run(["gh", "run", "watch", str(run["databaseId"]), "--exit-status", "--interval", "20"], cwd=ROOT, stdout=subprocess.DEVNULL).returncode: sys.exit(f"this run did not end well, so it gives no release: {run['url']}")
  shutil.rmtree(new, ignore_errors=True)
  ran("gh", "run", "download", str(run["databaseId"]), "-n", "release", "-D", str(new))
  told = dict(reversed(line.split("  ", 1)) for line in (new / "SHA256SUMS").read_text().splitlines())
  here = {str(one.relative_to(new)): hashlib.sha256(one.read_bytes()).hexdigest() for one in new.rglob("*") if one.is_file() and one.name != "SHA256SUMS"}
  if wrong := sorted(name for name in told | here if told.get(name) != here.get(name)): sys.exit(f"{new} is not what the run made: {', '.join(wrong)}")
  for target in TARGETS:
    with tarfile.open(new / f"furb-{target}.tar.gz") as tar: tar.extractall(new / target, filter="data")
  shutil.rmtree(out, ignore_errors=True); new.rename(out)
  version, at = re.search(r"NEW='(.+?)-", (out / "install.sh").read_text())[1], out.relative_to(ROOT)
  print(f"{at}: the release {version} of {commit}, {len(told)} files, each with the sha256 of {run['url']}\nTo give it to all, first the release, since the packages fetch from it:",
    f"  gh release create v{version} --target {commit} --title v{version} --generate-notes --latest {' '.join(f'{at}/furb-{target}.tar.gz' for target in TARGETS)} {at}/install.sh",
    f"  uv publish {at}/furb-{version}-py3-none-any.whl", f"  npm publish --access public {at}/furb-{version}-npm.tgz", f"  cargo publish --manifest-path {at}/crate/Cargo.toml", sep="\n")

def main():
  match sys.argv[1:]:
    case ["part", target, out]: part(target, pathlib.Path(out).resolve())
    case ["join", parts, out]: joined(pathlib.Path(parts).resolve(), pathlib.Path(out).resolve())
    case [] | [_] as word: brought(*word or ["HEAD"])
    case _: sys.exit(__doc__)

if __name__ == "__main__": main()
