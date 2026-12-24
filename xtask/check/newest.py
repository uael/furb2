"""newest: each crate that furb names, the compiler, the actions of .github, and what the interpreter is built from, against the newest stable version of each. It asks the network, so no change waits for it: a job of the expert of the tools calls it each Monday."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.newest]
# when = "asked"
# ///
import json, pathlib, re, subprocess, sys, tomllib, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[2]

def page(url):
  with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "furb"}), timeout=60) as got: return got.read().decode()

def order(version):
  """A version as a value to compare. One before its release comes under it."""
  number, _, early = version.partition("+")[0].partition("-")
  return [int(part) for part in number.split(".")], not early, early

def crate(name):
  """The newest stable version of a crate that nobody took back, from the index that cargo reads."""
  low = name.lower()
  place = f"{len(low)}/{low}" if len(low) < 3 else f"3/{low[0]}/{low}" if len(low) == 3 else f"{low[:2]}/{low[2:4]}/{low}"
  rows = map(json.loads, page(f"https://index.crates.io/{place}").splitlines())
  return max((row["vers"] for row in rows if not row["yanked"] and "-" not in row["vers"].partition("+")[0]), key=order)

def main():
  metadata = json.loads(subprocess.run(["cargo", "metadata", "--no-deps", "--format-version", "1"], cwd=ROOT, check=True, capture_output=True, text=True).stdout)
  named = {one["name"] for package in metadata["packages"] for one in package["dependencies"] if one["source"]}
  held = {}
  for row in tomllib.loads((ROOT / "Cargo.lock").read_text())["package"]:
    if row["name"] in named: held[row["name"]] = max(row["version"], held.get(row["name"], row["version"]), key=order)
  build = (ROOT / "crates/furb-agent/interpreter/build.sh").read_text()
  python, sdk = re.search(r"PYTHON=Python-((\d+\.\d+)\.\d+)", build), re.search(r"SDK=wasi-sdk-([\d.]+)-", build)
  rust = tomllib.loads((ROOT / "rust-toolchain.toml").read_text())["toolchain"]["channel"]
  with ThreadPoolExecutor(8) as pool: newest = dict(zip(held, pool.map(crate, held)))
  rows = [(name, held[name], newest[name]) for name in sorted(held)]
  rows.append(("rust", rust, tomllib.loads(page("https://static.rust-lang.org/dist/channel-rust-stable.toml"))["pkg"]["rust"]["version"].split()[0]))
  rows.append(("python", python[1], max(re.findall(rf'href="({re.escape(python[2])}\.\d+)/"', page("https://www.python.org/ftp/python/")), key=order)))
  rows.append(("wasi-sdk", sdk[1], re.search(r"wasi-sdk-(\d+)", json.loads(page("https://api.github.com/repos/WebAssembly/wasi-sdk/releases/latest"))["tag_name"])[1] + ".0"))
  for name, own in sorted(set(re.findall(r"uses: ([\w-]+/[\w-]+)@v(\d+)", "\n".join(one.read_text() for one in (ROOT / ".github/workflows").glob("*.yml"))))):
    rows.append((name, own, re.match(r"v?(\d+)", json.loads(page(f"https://api.github.com/repos/{name}/releases/latest"))["tag_name"])[1]))
  late = [f"{name} is {own}, and {new} is out" for name, own, new in rows if order(own) < order(new)]
  print(f"{len(rows)} looked at, {len(late)} behind", *late, sep="\n")
  return bool(late)

if __name__ == "__main__": sys.exit(main())
