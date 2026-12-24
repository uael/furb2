"""dist: the release of furb: for each system an archive that stands anywhere, with the interpreter, the texts and the kits beside the program, and the script that installs it.

  cargo xtask release [OUT]    OUT is target/dist when none is named

OUT gets furb-<system>.tar.gz for each one, the same folder open beside it, and install.sh with their sha256. It publishes nothing.
It builds on a Mac on arm64, as the interpreter does, with zig for the C of the dependencies on Linux. It takes the last commit alone, in a clone below target,
which stays for the next release: the first one takes some half an hour, and each later one builds only what changed."""
import gzip, hashlib, os, pathlib, re, shutil, subprocess, sys, tarfile, tempfile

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
  return {f"{INTERPRETER}/{hashlib.sha256((interpreter / 'interpreter.wasm').read_bytes()).hexdigest()[:12]}.cwasm": kept}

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

def script(sums, name, at, text=""):
  """The installer of one release: its name, the address of its files, and what each must be."""
  text = text or (ROOT / "xtask/install.sh").read_text()
  for mark, value in {"@FROM@": at, "@NAME@": name, "@SUMS@": "\n".join(f"{sum_} {target}" for target, sum_ in sums.items())}.items(): text = text.replace(mark, value)
  return text

def main():
  out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "target/dist").resolve()
  if out.exists() and any(out.iterdir()) and not (out / "install.sh").exists(): sys.exit(f"{out} holds no release of furb, so it stays: name another one")
  address = re.search(r"github\.com[:/](.+?)(\.git)?$", (origin := ran("git", "remote", "get-url", "origin").strip()))
  if not address: sys.exit("origin is no repository of GitHub, and the script has to say where its archives stand")
  if "--clone" not in sys.argv:  # the open work of others stays out of a release, and what builds it is of the same commit
    if not (clone := ROOT / "target/release-of").exists(): ran("git", "clone", "-q", "--shared", "--no-checkout", str(ROOT), str(clone))
    for words in (("fetch", "-q", str(ROOT), "HEAD"), ("checkout", "-q", "--force", "--detach", "FETCH_HEAD"), ("remote", "set-url", "origin", origin)): ran("git", *words, at=clone)
    sys.exit(subprocess.run([sys.executable, "-B", clone / "xtask/dist.py", out, "--clone"], cwd=clone).returncode)
  commit, when = ran("git", "log", "-1", "--format=%h %ct", "--abbrev=9").split()
  version = re.search(r'(?m)^version = "(.+)"', (ROOT / "crates/furb/Cargo.toml").read_text())[1]
  ran(f"{INTERPRETER}/build.sh")
  ran("rustup", "target", "add", *TARGETS)
  interpreter = pathlib.Path.home() / ".cache/furb-v2/interpreter"
  out.mkdir(parents=True, exist_ok=True)
  (changes := out / "changes").write_text(ran("git", "log", "--first-parent", "--format=%h %s", "--abbrev=9"))
  files = {path: ROOT / path for path in ran("git", "ls-files", *PARTS).splitlines()} | {f"{INTERPRETER}/{one}": interpreter / one for one in ("interpreter.wasm", "library.json")} | {"changes": changes}
  # One furb compiles the interpreter for each system. The release for the Mac takes its place in the folder of the builds, so it does all of it first.
  compiler, sums = built(MAC, "--features", "furb-agent/everywhere"), {}
  modules = {target: compiled(compiler, target, interpreter) for target in TARGETS}
  for target in TARGETS:
    laid(out / target, files | modules[target] | {"furb": built(target)})
    sums[target] = packed(out / target, out / f"furb-{target}.tar.gz", int(when))
    print(f"{out / f'furb-{target}.tar.gz'}: {(out / f'furb-{target}.tar.gz').stat().st_size / 1e6:.1f} MB", flush=True)
  (out / "install.sh").write_text(script(sums, f"{version}-{commit}", f"https://github.com/{address[1]}/releases/latest/download"))
  print(f"{out / 'install.sh'}: installs {version} of {commit}")

if __name__ == "__main__": main()
