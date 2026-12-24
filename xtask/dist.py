"""dist: the folder of furb for Linux on arm64, which stands anywhere: a static program with the interpreter, the texts and the kits beside it.

  cargo xtask release [OUT]    OUT is target/linux when none is named

It builds on a Mac on arm64, as the interpreter does, with zig for the C of the dependencies."""
import os, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

TARGET = "aarch64-unknown-linux-musl"
# The compiler of C. The build of a crate names the target in the way of Rust, which zig does not read.
CC = """#!/bin/sh
for word; do shift; case $word in --target=*) ;; *) set -- "$@" "$word" ;; esac; done
exec zig cc -target aarch64-linux-musl -fno-sanitize=undefined "$@"
"""

def ran(*command, **env):
  return subprocess.run(command, cwd=ROOT, check=True, env={**os.environ, **env}, stdout=subprocess.PIPE, text=True).stdout

def tool(name, text):
  path = ROOT / "target" / name
  path.parent.mkdir(exist_ok=True)
  path.write_text(text)
  path.chmod(0o755)
  return str(path)

def main():
  out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "target/linux").resolve()
  if out.exists() and not (out / "crates/furb-agent/text/engine.py").exists(): sys.exit(f"{out} holds no folder of furb, so it stays: name another one")
  interpreter = pathlib.Path.home() / ".cache/furb-v2/interpreter"
  ran("crates/furb-agent/interpreter/build.sh")
  ran("rustup", "target", "add", "--toolchain", "1.100.1", TARGET)
  under = TARGET.replace("-", "_")
  env = {f"CC_{under}": tool("zig-cc", CC), f"AR_{under}": tool("zig-ar", '#!/bin/sh\nexec zig ar "$@"\n'),
    f"CARGO_TARGET_{under.upper()}_LINKER": "rust-lld", "CARGO_PROFILE_RELEASE_STRIP": "true"}
  build = ["nice", "-n", "10", "cargo", "build", "-j", "4", "-p", "furb"]
  ran(*build, "--release", "--target", TARGET, **env)
  ran(*build)  # the one for this machine, which compiles the interpreter for the target

  new = out.with_name(out.name + ".new")
  if new.exists(): shutil.rmtree(new)
  files = {name: ROOT / name for name in ran("git", "ls-files", "crates/furb-agent/text", "crates/furb-window/widgets", "kits", "crates/furb-agent/interpreter/kernel.py").splitlines()}
  files |= {"furb": ROOT / "target" / TARGET / "release/furb", "interpreter/interpreter.wasm": interpreter / "interpreter.wasm", "interpreter/library.json": interpreter / "library.json"}
  for name, source in files.items():
    (new / name).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, new / name)
  ran(str(ROOT / "target/debug/furb"), "compile", str(new / "crates/furb-agent/interpreter"), TARGET)
  if out.exists(): shutil.rmtree(out)
  new.rename(out)
  print(f"{out}: {sum(f.stat().st_size for f in out.rglob('*') if f.is_file()) / 1e6:.1f} MB in {len(files) + 1} files")

if __name__ == "__main__": main()
