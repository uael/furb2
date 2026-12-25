"""notices: under which license each thing comes that a release of furb holds, and the notices that go along with it.

xtask/check/licenses.py holds each crate of Cargo.lock to FITS, and xtask/dist.py puts what `notices` gives into each archive. Nothing here is a list of crates: Cargo.lock names them, and each brings its own text."""
import html, json, pathlib, re, subprocess, tarfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
# What may be part of a program under AGPL-3.0-only. One that is not here needs a look at its text first.
FITS = {"MIT", "Apache-2.0", "Apache-2.0 WITH LLVM-exception", "BSD-2-Clause", "BSD-3-Clause", "ISC", "BSL-1.0", "CC0-1.0", "Zlib", "Unlicense", "Unicode-3.0", "MPL-2.0"}
MIT = """MIT License

Copyright (c) {}

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

def ran(*command, at=ROOT): return subprocess.run(command, cwd=at, check=True, stdout=subprocess.PIPE, text=True).stdout

def crates(at=ROOT):
  """Each crate of others in Cargo.lock, for whichever system, with all that its Cargo.toml says."""
  return [one for one in json.loads(ran("cargo", "metadata", "--format-version", "1", "--locked", at=at))["packages"] if one["source"]]

def fits(license):
  """Whether furb may hold what comes under this license, such as `MIT OR GPL-2.0-only`. An older crate writes / for OR."""
  words = [word.strip() for word in re.split(r"(\(|\)|/|\bAND\b|\bOR\b)", license or "") if word.strip()]
  try: return bool(eval(" ".join({"AND": "and", "OR": "or", "/": "or", "(": "(", ")": ")"}.get(word) or str(word in FITS) for word in words)))
  except SyntaxError: return False

def own_texts(crate):
  """What a crate says of its license: its files, those of the C and the Rust of others in its folders too."""
  folder = pathlib.Path(crate["manifest_path"]).parent
  found = [path for path in sorted(folder.rglob("*")) if re.fullmatch(r"(?i)(un)?licen[sc]es?([-_.](?!rs$|html$)[\w-]+)*|copyright([-_.](txt|md))?|notice([-_.](txt|md))?", path.name) and path.is_file()]
  return [path.read_text(errors="replace").strip() for path in found]

def notices(targets, beside=()):
  """The text of all notices, for the crates that the program holds on these systems and for `beside`, which is [(what it is, its text)]."""
  held = set(re.findall(r"(?m)^(\S+) v(\S+)", ran("cargo", "tree", "--locked", "-p", "furb", "-e", "normal", "--prefix", "none", "--format", "{p}", *(word for target in targets for word in ("--target", target)))))
  those, texts = [one for one in crates() if (one["name"], one["version"]) in held], {}
  given = {one["id"]: own_texts(one) for one in those}
  for one in those:
    # Some crates of a larger whole bring no file. That of MIT needs the name of its authors, and the text of any other is the same for all.
    mine = given[one["id"]] or ([MIT.format(", ".join(one["authors"]) or f"the authors of {one['name']}, {one['repository']}")] if "MIT" in one["license"] else next((given[like["id"]] for like in those if like["license"] == one["license"] and given[like["id"]]), []))
    if not mine: raise LookupError(f"{one['name']} {one['version']} brings no text of its license, {one['license']}")
    for text in mine: texts.setdefault(" ".join(text.split()), (text, []))[1].append(f"{one['name']} {one['version']}")
  line = "\n\n" + "=" * 100 + "\n"
  return "\n".join([
    "furb is licensed under AGPL-3.0-only, as the file LICENSE says, and LICENSE-KITS adds what a kit may do. It holds the work of others, whose licenses and notices stand here.", "",
    "The source of each crate stands at the address behind its license, unchanged, as MPL-2.0 asks for those under it.", "",
    *(f"{one['name']} {one['version']}: {one['license']}, https://crates.io/crates/{one['name']}/{one['version']}" for one in sorted(those, key=lambda one: one["name"])),
    *(f"{line}For {', '.join(names)}:\n\n{text}" for text, names in texts.values()), *(f"{line}For {what}:\n\n{text.strip()}" for what, text in beside)]) + "\n"

def beside(python):
  """What the program and the interpreter hold and no crate names: the library of Rust, the two libraries of C, and Python from the archive of its source."""
  rust, zig = pathlib.Path(ran("rustc", "--print", "sysroot").strip()) / "share/doc/rust", pathlib.Path(re.search(r'lib_dir"?\s*[=:]\s*"(.+?)"', ran("zig", "env"))[1])
  with tarfile.open(python) as tar: of_python = "\n\n".join(tar.extractfile(f"{python.name.removesuffix('.tar.xz')}/{name}").read().decode() for name in ("LICENSE", "Doc/license.rst"))
  told = re.sub(r"\n\s*\n+", "\n\n", html.unescape(re.sub(r"<[^>]+>", "", (rust / "COPYRIGHT-library.html").read_text())))
  return [("the standard library of Rust", told), ("the library of C on Linux, musl", (zig / "libc/musl/COPYRIGHT").read_text()), *((f"the library of C in the interpreter, {name}", (zig / "libc/wasi" / name).read_text()) for name in ("LICENSE", "LICENSE-APACHE-LLVM", "LICENSE-MIT", "libc-bottom-half/cloudlibc/LICENSE", "libc-top-half/musl/COPYRIGHT")), ("Python, which runs in the interpreter, and what it holds", of_python)]
