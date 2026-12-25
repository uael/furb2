"""A stand-in of GitHub for the checks of the kit store: its search, a repository by its name, a file, the archive of a commit, and git over plain HTTP. Start it by serve({"ada/furb-x": repo}), or by itself to look at the list by hand."""
# /// script
# [tool.furb]
# ///
import http.server, json, os, pathlib, subprocess, sys, tempfile, threading, time, urllib.parse

GIT = dict(GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="ada", GIT_AUTHOR_EMAIL="ada@example.com", GIT_COMMITTER_NAME="ada", GIT_COMMITTER_EMAIL="ada@example.com")


class GitHub:
  """repos holds each repository as {"files", "stars", "id", "owner", ..}, and folder their clones. asked is each path that was asked for, and down what every request gets in place of an answer."""
  def __init__(self, folder):
    self.folder, self.repos, self.asked, self.down = pathlib.Path(folder), {}, [], 0
    hub = self

    class Answers(http.server.BaseHTTPRequestHandler):
      def log_message(self, *_): pass
      def gives(self, said, code=200):
        self.send_response(code); self.send_header("Content-Length", str(len(said))); self.end_headers(); self.wfile.write(said)
      def do_GET(self):
        hub.asked.append(self.path)
        said = None if hub.down else hub.answers(urllib.parse.urlsplit(self.path))
        self.gives(b"" if said is None else said, hub.down or (404 if said is None else 200))
    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Answers)
    self.server.daemon_threads = True
    self.address = "http://127.0.0.1:%d" % self.server.server_port
    self.env = dict(GITHUB_API_URL=self.address + "/api", GITHUB_SERVER_URL=self.address)
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def git(self, at, *words, when=""):
    return subprocess.run(["git", *words], cwd=str(at), env=dict(os.environ, **GIT, **{"GIT_%s_DATE" % who: when for who in ("AUTHOR", "COMMITTER") if when}), check=True, stdout=subprocess.PIPE).stdout

  def put(self, name, files, title="first", **more):
    """A repository, or a new commit of it, pushed as it was made."""
    more = {"at": time.time(), **more}
    at = self.folder / name
    if not at.exists(): at.mkdir(parents=True); self.git(at, "init", "-q", "-b", "main")
    for path, text in files.items():
      (at / path).parent.mkdir(parents=True, exist_ok=True); (at / path).write_text(text)
    self.git(at, "add", "-A"); self.git(at, "commit", "-qm", title, when="@%d +0000" % more["at"]); self.git(at, "update-server-info")
    self.repos[name] = {"stars": 0, "id": 1000 + len(self.repos), "owner": 100, "license": "MIT", "about": "", **self.repos.get(name, {}), **more}
    return at

  def row(self, name):
    one = self.repos[name]
    return {"id": one["id"], "name": name.split("/")[1], "full_name": name, "owner": {"login": name.split("/")[0], "id": one["owner"]}, "stargazers_count": one["stars"], "archived": False, "description": one["about"],
      "license": {"spdx_id": one["license"]}, "pushed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(one["at"]))}

  def answers(self, at):
    parts = at.path.strip("/").split("/")
    if parts[:2] == ["api", "search"]:
      words = urllib.parse.parse_qs(at.query)["q"][0].split()[1:]
      rows = sorted((self.row(name) for name in self.repos if all(word in name + self.repos[name]["about"] for word in words)), key=lambda one: -one["stargazers_count"])
      return json.dumps({"total_count": len(rows), "items": rows[:100]}).encode()
    if parts[:2] == ["api", "repos"]: name = "/".join(parts[2:4]); return json.dumps(self.row(name)).encode() if name in self.repos else None
    name, rest = "/".join(parts[:2]), parts[2:]
    if name not in self.repos: return None
    here = self.folder / name
    if rest[:1] == ["raw"]: ran = subprocess.run(["git", "show", "%s:%s" % (rest[1], "/".join(rest[2:]))], cwd=str(here), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); return None if ran.returncode else ran.stdout
    if rest[:1] == ["archive"]: return self.git(here, "archive", "--format=tar.gz", "--prefix=%s-x/" % name.split("/")[1], rest[1].split(".")[0])
    file = here / ".git" / "/".join(rest)
    return file.read_bytes() if file.is_file() else None


POCKET = {"kit.toml": 'title = "Pocket"\nabout = "A small page of this session, to read on a phone."\n[settings.port]\ntype = "number"\ndefault = 4180\nabout = "On which port the page stands"\n',
  "agent.py": '"""pocket: `pocket()` gives the address of a small page of this session, for a phone."""\n\n# What follows is in no text that you read at your start.\ndef pocket():\n  """The address of the page for a phone"""\n  return bash(f"node {settings[\'folder\']}/pocket.js")\n',
  "window.py": '@wrap("top")\ndef _(below): return column(below, text("POCKET stands"))\n', "pocket.js": 'console.log("https://phone.example")\n', "README.md": "# Pocket\n"}


def some(hub):
  """What the list shows by hand: two kits of two makers, one that came with furb already, and one repository that only bears the topic."""
  hub.put("someone/furb-pocket", POCKET, stars=7, owner=7, at=time.time() - 150 * 86400)
  hub.put("maker/furb-speech", {"kits/voice/kit.toml": 'title = "Voice"\nabout = "Talk with a session from your phone."\n', "kits/voice/agent.py": '"""voice: a person talks with this session from his phone."""\n', "kits/subtitles/kit.toml": 'title = "Subtitles"\nabout = "Read what is said on this machine."\n', "kits/subtitles/agent.py": '"""subtitles"""\n'}, stars=41, owner=22837557, at=time.time() - 3 * 86400)
  hub.put("other/furb-old", {"README.md": "of before"}, stars=90)


if __name__ == "__main__":
  hub = GitHub(tempfile.mkdtemp()); some(hub)
  print(json.dumps(hub.env), flush=True)
  sys.stdin.read()
