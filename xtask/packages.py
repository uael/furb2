"""packages: furb for a person who installs by pip, npm or cargo. xtask/dist.py calls it for each release.

Each package holds one script: the installer of its own release, and a line that becomes the furb which that brought. So the first start fetches what fits the machine, each later one starts at once,
and nothing of furb is written down twice. It puts no link into ~/.local/bin and no line into the file of a shell, since the package manager gives the command its place."""
import base64, hashlib, json, sys, zipfile
sys.dont_write_bytecode = True

SAYS = "A harness in which each reply of a model is a Python program that runs at once, in a session that people and models share"
START = """#!/bin/sh
# furb @NAME@: the first start brings it, and from then on this is that program.
at=${XDG_DATA_HOME:-${HOME:?names no folder}/.local/share}/furb/.bin/furb
case $(readlink "$at" 2>/dev/null) in */@NAME@/furb) [ -x "$at" ] ;; *) false ;; esac || sh -s -- --package >&2 <<'FURB_INSTALLER' || exit
@INSTALLER@FURB_INSTALLER
exec "$at" "$@"
"""
MAIN = """//! Starts furb. The first start brings the release of this version, by the script that each other package of furb has too.
use std::{env, os::unix::process::CommandExt, process::Command};

fn main() {
  let why = Command::new("/bin/sh").args(["-c", include_str!("furb.sh"), "furb"]).args(env::args_os().skip(1)).exec();
  eprintln!("furb: /bin/sh does not start: {why}");
  std::process::exit(1);
}
"""

def starter(installer, name): return START.replace("@NAME@", name).replace("@INSTALLER@", installer)

def made(out, installer, name, repository, when):
  """The three packages below a folder: a wheel, an archive of npm and a crate. A wheel puts the script itself among the commands, and cargo needs a program that starts it."""
  import dist
  start, version, page = starter(installer, name), name.rsplit("-", 1)[0], f"https://github.com/{repository}"
  readme, license = f"# furb\n\n{SAYS}.\n\nIt runs on a Mac with Apple silicon, on Linux and in WSL 2. More: {page}\n", (dist.ROOT / "LICENSE").read_text()
  (wheel := out / f"furb-{version}-py3-none-any.whl").unlink(missing_ok=True)
  info = f"furb-{version}.dist-info"
  files = {f"furb-{version}.data/scripts/furb": start, f"{info}/licenses/LICENSE": license, f"{info}/WHEEL": "Wheel-Version: 1.0\nGenerator: furb\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
    f"{info}/METADATA": f"Metadata-Version: 2.4\nName: furb\nVersion: {version}\nSummary: {SAYS}\nProject-URL: Source, {page}\nLicense-Expression: AGPL-3.0-only\nLicense-File: LICENSE\nRequires-Python: >=3.9\nDescription-Content-Type: text/markdown\n\n{readme}"}
  digest = lambda text: base64.urlsafe_b64encode(hashlib.sha256(text.encode()).digest()).rstrip(b"=").decode()
  files[f"{info}/RECORD"] = "".join(f"{path},sha256={digest(text)},{len(text.encode())}\n" for path, text in files.items()) + f"{info}/RECORD,,\n"
  with zipfile.ZipFile(wheel, "w", zipfile.ZIP_DEFLATED) as zipped:
    for path, text in files.items():
      one = zipfile.ZipInfo(path); one.compress_type, one.external_attr = zipfile.ZIP_DEFLATED, (0o100755 if path.endswith("/furb") else 0o100644) << 16
      zipped.writestr(one, text)
  about = {"name": f"@{repository.split('/')[0]}/furb", "version": version, "description": SAYS, "license": "AGPL-3.0-only", "repository": {"type": "git", "url": f"git+{page}.git"}, "bin": {"furb": "furb"}, "os": ["darwin", "linux"]}
  crate = f"""[package]
name = "furb"
version = "{version}"
edition = "2024"
description = "{SAYS}"
license = "AGPL-3.0-only"
repository = "{page}"
readme = "README.md"

[workspace]  # it stands alone, also below a folder that has a workspace
"""
  for folder, those in (out / "npm", {"package/package.json": json.dumps(about, indent=2) + "\n", "package/furb": start}), (out / "crate", {"Cargo.toml": crate, "src/main.rs": MAIN, "src/furb.sh": start}):
    for path, text in (those | {("package/" if folder.name == "npm" else "") + more: words for more, words in (("README.md", readme), ("LICENSE", license))}).items():
      (at := folder / path).parent.mkdir(parents=True, exist_ok=True); at.write_text(text); at.chmod(0o755 if path.endswith("/furb") else 0o644)
  dist.packed(out / "npm", npm := out / f"furb-{version}-npm.tgz", when)
  return wheel, npm, out / "crate"
