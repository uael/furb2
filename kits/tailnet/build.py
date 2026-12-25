"""build: the node of this kit for one system, as a release brings it along: python3 build.py TARGET OUT, such as aarch64-apple-darwin. xtask/dist.py puts what stands in OUT into the folder of this kit.

It needs Go. The same text gives the same bytes on each machine, and its digest is the name of the file, so a node of another text is never taken for it."""
import glob, gzip, hashlib, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.join(os.path.dirname(os.path.realpath(__file__)), "node")
GOES = {"aarch64-apple-darwin": ("darwin", "arm64"), "aarch64-unknown-linux-musl": ("linux", "arm64"), "x86_64-unknown-linux-musl": ("linux", "amd64")}

def digest():
  now = hashlib.sha256()
  for name in "go.mod", "go.sum", "main.go", "tags":
    with open(os.path.join(HERE, name), "rb") as file: now.update(file.read())
  return now.hexdigest()
def tags():
  with open(os.path.join(HERE, "tags")) as file: return file.read().strip()
def version():
  """The Go that builds the node, on each machine the same: a newer one gives other bytes, so the sha256 of a release would change with the machines of GitHub."""
  with open(os.path.join(HERE, "go.mod")) as file: return "go" + re.search(r"(?m)^go (\S+)", file.read())[1]
def go():
  """The Go of this machine, or None. A program that a window starts has a short PATH, and macOS at GitHub keeps Go outside of it. Whichever it is, it fetches the version that go.mod names."""
  kept = sorted(glob.glob(os.path.join(os.environ.get("RUNNER_TOOL_CACHE") or os.path.expanduser("~/hostedtoolcache"), "go/*/*/bin/go")), key=lambda one: [int(n) for n in re.findall(r"\d+", one.split(os.sep)[-4])])
  return shutil.which("go") or next((one for one in ("/opt/homebrew/bin/go", "/usr/local/go/bin/go", "/usr/local/bin/go", *kept[-1:]) if os.path.exists(one)), None)
def ran(*words, **env):
  return subprocess.run([go() or sys.exit("No Go stands on this machine, and it is needed once. On a Mac: brew install go. Elsewhere: https://go.dev/dl"), *words], cwd=HERE, env=dict(os.environ, CGO_ENABLED="0", GOFLAGS="", GOWORK="off", GOTOOLCHAIN=version(), **env), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
def built(to, **env): return ran("build", "-buildvcs=false", "-tags", tags(), "-trimpath", "-ldflags", "-s -w", "-o", to, ".", **env)

def notices(**env):
  """The licenses of all that the node holds: Go and each module of others."""
  got = ran("list", "-deps", "-tags", tags(), "-f", "{{with .Module}}{{if .Dir}}{{.Path}} {{.Version}}\t{{.Dir}}{{end}}{{end}}", ".", **env)
  if got.returncode: sys.exit(got.stdout)
  those = {name: at for name, _, at in (line.partition("\t") for line in got.stdout.splitlines()) if at and at != HERE}
  those["Go"] = ran("env", "GOROOT").stdout.strip()
  told = []
  for name, at in sorted(those.items()):
    texts = [one for one in sorted(os.listdir(at)) if re.match(r"(?i)(licen[sc]e|copying|notice|patents)", one) and not one.endswith(".go") and os.path.isfile(os.path.join(at, one))]
    if not texts: sys.exit(f"{name} brings no text of its license")
    for one in texts:
      with open(os.path.join(at, one), errors="replace") as file: told.append(f"For {name}, {one}:\n\n{file.read().strip()}\n")
  return ("\n" + "=" * 100 + "\n").join(told)

def main(target, out):
  env = dict(zip(("GOOS", "GOARCH"), GOES[target]))
  os.makedirs(os.path.join(out, "node"))
  with tempfile.TemporaryDirectory() as at:
    got = built(os.path.join(at, "node"), **env)
    if got.returncode: sys.exit(got.stdout)
    with open(os.path.join(at, "node"), "rb") as whole, open(os.path.join(out, "node", digest() + ".gz"), "wb") as raw, gzip.GzipFile("", "wb", 9, raw, mtime=0) as file: shutil.copyfileobj(whole, file)
  with open(os.path.join(out, "node", "NOTICES"), "w") as file: file.write(notices(**env))

if __name__ == "__main__": main(*sys.argv[1:])
