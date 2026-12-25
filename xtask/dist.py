"""dist: the release of furb: for each system an archive that stands anywhere, with the interpreter, the texts, the kits, the licenses and the notices beside the program, and the script that installs it.

  cargo xtask release [OUT]    OUT is target/dist when none is named

OUT gets furb-<system>.tar.gz for each one, the same folder open beside it, install.sh with their sha256, and the packages for pip, npm and cargo. It publishes nothing, and its last lines are the commands that do.
It builds on a Mac on arm64, as the interpreter does, with zig for the C of the dependencies on Linux. It takes the last commit alone, in a clone below target,
which stays for the next release: the first one takes some half an hour, and each later one builds only what changed."""
import gzip, hashlib, json, os, pathlib, re, shutil, subprocess, sys, tarfile, tempfile, time, urllib.request
import notices, packages

ROOT = pathlib.Path(__file__).resolve().parents[1]
PARTS = "crates/furb-agent/text", "crates/furb-window/widgets", "kits", "crates/furb-agent/interpreter/kernel.py"
INTERPRETER = "crates/furb-agent/interpreter"
MAC = "aarch64-apple-darwin"
TARGETS = {MAC: "", "aarch64-unknown-linux-musl": "aarch64-linux-musl", "x86_64-unknown-linux-musl": "x86_64-linux-musl"}  # each with its name in zig
# The compiler of C. The build of a crate names the target in the way of Rust, which zig does not read.
CC = """#!/bin/sh
for word; do shift; case $word in --target=*) ;; *) set -- "$@" "$word" ;; esac; done
exec zig cc -target {} -fno-sanitize=undefined "$@"
"""

def ran(*command, at=ROOT, **env):
  return subprocess.run(command, cwd=at, check=True, env={**os.environ, **env}, stdout=subprocess.PIPE, text=True).stdout

def tool(name, text):
  path = ROOT / "target" / name
  path.parent.mkdir(exist_ok=True)
  path.write_text(text)
  path.chmod(0o755)
  return str(path)

def built(target, *more):
  """The program for a system, and nothing of the open work of others: its folder of builds is its own."""
  env, zig, under = {"CARGO_PROFILE_RELEASE_STRIP": "true"}, TARGETS[target], target.replace("-", "_")
  if zig: env |= {f"CC_{under}": tool(f"{zig}-cc", CC.format(zig)), f"AR_{under}": tool("zig-ar", '#!/bin/sh\nexec zig ar "$@"\n'), f"CARGO_TARGET_{under.upper()}_LINKER": "rust-lld"}
  ran("nice", "-n", "10", "cargo", "build", "--locked", "-j", "4", "-p", "furb", "--release", "--target", target, "--target-dir", "target/for-all", *more, **env)
  return ROOT / "target/for-all" / target / "release/furb"

def compiled(compiler, target, interpreter):
  """The interpreter as a system runs it, so that a first start there compiles nothing. It takes up to a minute of processor, so it is kept for as long as nothing that it is made of changes."""
  made = hashlib.sha256(b"".join(path.read_bytes() for path in (interpreter / "interpreter.wasm", ROOT / "Cargo.lock", ROOT / "crates/furb-agent/src/host.rs"))).hexdigest()[:16]
  kept = pathlib.Path.home() / f".cache/furb-v2/for-others/{target}-{made}.cwasm"
  if not kept.exists():
    with tempfile.TemporaryDirectory() as at:
      shutil.copy2(interpreter / "interpreter.wasm", at)
      ran(str(compiler), "compile", at, target)
      kept.parent.mkdir(parents=True, exist_ok=True)
      new = kept.with_suffix(f".{os.getpid()}")
      shutil.copy2(next(pathlib.Path(at).glob("*.cwasm")), new); new.replace(kept)
  return {f"{INTERPRETER}/{hashlib.sha256((interpreter / 'interpreter.wasm').read_bytes()).hexdigest()[:12]}.cwasm": kept} | imported(compiler, interpreter)

def imported(furb, interpreter):
  """The memory that holds the modules of the kernel and nothing else, which a first start takes seconds to make. The interpreter alone reads it, so one serves each system.
  A furb with no kit makes it in a home of its own, once for as long as nothing that it is made of changes."""
  made = hashlib.sha256(b"".join(path.read_bytes() for path in (interpreter / "interpreter.wasm", ROOT / "crates/furb-agent/src/host.rs", ROOT / INTERPRETER / "kernel.py"))).hexdigest()[:16]
  kept = pathlib.Path.home() / f".cache/furb-v2/for-others/imports-{made}"
  if not kept.exists():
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
        while not (found := [one for one in home.glob(".cache/furb-v2/imports/*") if re.fullmatch(r"[0-9a-f]{64}\.[0-9a-f]{12}", one.name)]):
          if daemon.poll() is not None or time.monotonic() > until: sys.exit(f"furb made no memory of the modules: {(home / 'said').read_text(errors='replace')[-2000:]}")
          time.sleep(0.1)
      finally: daemon.kill(); daemon.wait()
      new = kept.with_suffix(f".{os.getpid()}")
      new.mkdir(parents=True); shutil.copy2(found[0], new); new.replace(kept)
  one, = kept.iterdir()
  return {f"{INTERPRETER}/{one.name}": one}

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
  with urllib.request.urlopen("https://api.github.com/repos/astral-sh/python-build-standalone/releases/latest", timeout=30) as said: files = json.load(said)["assets"]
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

def main():
  out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "target/dist").resolve()
  if out.exists() and any(out.iterdir()) and not (out / "install.sh").exists(): sys.exit(f"{out} holds no release of furb, so it stays: name another one")
  address = re.search(r"github\.com[:/](.+?)(\.git)?$", (origin := ran("git", "remote", "get-url", "origin").strip()))
  if not address: sys.exit("origin is no repository of GitHub, and the script has to say where its archives stand")
  if "--clone" not in sys.argv:  # the open work of others stays out of a release, and what builds it is of the same commit
    if not (clone := ROOT / "target/release-of").exists(): ran("git", "clone", "-q", "--shared", "--no-checkout", str(ROOT), str(clone))
    # It reads the objects of this folder, so it fetches nothing: a fetch fails while a copy for a try is being made here.
    for words in (("checkout", "-q", "--force", "--detach", ran("git", "rev-parse", "HEAD").strip()), ("remote", "set-url", "origin", origin)): ran("git", *words, at=clone)
    sys.exit(subprocess.run([sys.executable, "-B", clone / "xtask/dist.py", out, "--clone"], cwd=clone).returncode)
  commit, when = ran("git", "log", "-1", "--format=%h %ct", "--abbrev=9").split()
  version = re.search(r'(?m)^version = "(.+)"', (ROOT / "crates/furb/Cargo.toml").read_text())[1]
  ran(f"{INTERPRETER}/build.sh")
  ran("rustup", "target", "add", *TARGETS)
  interpreter = pathlib.Path.home() / ".cache/furb-v2/interpreter"
  out.mkdir(parents=True, exist_ok=True)
  (changes := out / "changes").write_text(ran("git", "log", "--first-parent", "--format=%h %s", "--abbrev=9"))
  files = {path: ROOT / path for path in ran("git", "ls-files", *PARTS).splitlines()} | {f"{INTERPRETER}/{one}": interpreter / one for one in ("interpreter.wasm", "library.json")} | {"changes": changes}
  python = next(path for path in interpreter.glob("Python-*.tar.xz") if path.name in (ROOT / INTERPRETER / "interpreter.lock").read_text())
  (told := out / "NOTICES").write_text(notices.notices(TARGETS, notices.beside(python)))
  files |= {"LICENSE": ROOT / "LICENSE", "LICENSE-KITS": ROOT / "LICENSE-KITS", "NOTICES": told}
  # One furb compiles the interpreter for each system. The release for the Mac takes its place in the folder of the builds, so it does all of it first.
  compiler, sums = built(MAC, "--features", "furb-agent/everywhere"), {}
  modules = {target: compiled(compiler, target, interpreter) for target in TARGETS}
  for target in TARGETS:
    laid(out / target, files | modules[target] | {"furb": built(target)})
    sums[target] = packed(out / target, out / f"furb-{target}.tar.gz", int(when))
    print(f"{out / f'furb-{target}.tar.gz'}: {(out / f'furb-{target}.tar.gz').stat().st_size / 1e6:.1f} MB", flush=True)
  name, page, bring = f"{version}-{commit}", f"https://github.com/{address[1]}/releases", pythons()
  (out / "install.sh").write_text(script(sums, name, f"{page}/latest/download", bring))
  wheel, npm, crate = packages.made(out, script(sums, name, f"{page}/download/v{version}", bring), name, address[1], int(when))  # a package takes its own release for good, and never the archives of a later one
  print(f"{out / 'install.sh'}: installs {version} of {commit}. To give it to all, first the release, since the packages fetch from it:",
    f"  gh release create v{version} --target {ran('git', 'rev-parse', 'HEAD').strip()} --title v{version} --generate-notes --latest {' '.join(str(out / f'furb-{target}.tar.gz') for target in TARGETS)} {out / 'install.sh'}",
    f"  uv publish {wheel}", f"  npm publish --access public {npm}", f"  cargo publish --manifest-path {crate / 'Cargo.toml'}", sep="\n")

if __name__ == "__main__": main()
