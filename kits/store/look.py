#!/usr/bin/env python3
"""What the list of kits asks of the machine of the session. It only reads, and keeps what GitHub said in the home of furb.

stdin {}                              {"made": [kit, ..], "came": {name: where it came from}}: what was made for this session, and what was installed
      {"others": words}               {"kits": [kit, ..], "all": how many there are}: what others published, by stars. GitHub is asked once a day for the same words
      {"kit": name}                   {"kit": all that is known of one that stands here}
      {"repo": "ada/furb-x", "kit": name}  the same of one that nobody installed, read from its newest commit and not run
What cannot be told is {"why": words}. It runs on the python3 of the machine, 3.9 on macOS."""
import ast, io, json, os, pathlib, re, subprocess, sys, tarfile, threading, time, urllib.error, urllib.parse, urllib.request

TOPIC, DAY, SOON, MOST, MAKER = "furb-kit", 86400, 600, 8_000_000, 22837557  # most: bytes of a repository, since a kit is text. maker: who makes furb, by the number that GitHub gave him
API, WEB = os.environ.get("GITHUB_API_URL", "https://api.github.com"), os.environ.get("GITHUB_SERVER_URL", "https://github.com")
OWN = pathlib.Path(__file__).resolve().parents[1]  # the kits that came with furb
FILES = "kit.toml", "agent.py", "window.py"
PARTS = {"top": "a line at the top of the window", "room": "the page", "screen": "the page", "list": "the page", "input": "the input", "steers": "the row of the model", "foot": "the foot", "counts": "the foot", "offers": "the foot", "side": "the side", "near": "the sessions", "work": "the wishes", "changed": "the changed files",
  "context": "the context", "accounts": "the accounts", "talk": "each message", "program": "each program", "ask": "each question", "card": "the row of an agent", "call": "each act", "inks": "the colors", "theme": "the colors", "deeds": "the list of ctrl+p", "says": "what you send", "welcome": "the first page"}


def home():
  return pathlib.Path(os.environ["FURB_SESSION"]).parents[1]


def bare(name):
  return re.sub(r"^furb-(kit-)?", "", name)


def fetched(address, most=MOST):
  """What stands at an address, or an OSError whose words a person can act on."""
  try:
    with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "furb"}), timeout=8) as got: said = got.read(most + 1)
  except urllib.error.HTTPError as no:
    if no.code in (403, 429): raise OSError("GitHub answers no more questions for now. It takes them again within the hour")
    raise OSError("GitHub knows no such repository" if no.code == 404 else "GitHub answered with the error %d" % no.code)
  except OSError: raise OSError("GitHub cannot be reached from here")
  if len(said) > most: raise OSError("it is larger than %d MB, which no kit needs" % (most // 1_000_000))
  return said


def kept(name, last, asks):
  """What asks() gives, from the disk while it is young. When GitHub cannot be asked, an older answer is better than none."""
  at = home() / "repos/.seen" / (re.sub(r"[^\w.-]+", "+", name)[:120] + ".json")
  try: old, age = json.loads(at.read_text()), time.time() - at.stat().st_mtime
  except (OSError, ValueError): old, age = None, last
  if age < last: return old
  try: new = asks()
  except OSError:
    if old is None: raise
    return old
  at.parent.mkdir(parents=True, exist_ok=True)
  part = at.with_suffix(".%d" % os.getpid())
  part.write_text(json.dumps(new))
  os.replace(str(part), str(at))
  return new


def side_by_side(f, those):
  """f of each, all at once. One that fails gives None."""
  got = [None] * len(those)
  def one(n):
    try: got[n] = f(those[n])
    except (OSError, ValueError): pass
  threads = [threading.Thread(target=one, args=(n,), daemon=True) for n in range(len(those))]
  for each in threads: each.start()
  until = time.monotonic() + 7
  for each in threads: each.join(max(0, until - time.monotonic()))
  return got


def said(toml, key):
  """A text of kit.toml. No reader of TOML comes with this python."""
  found = re.search(r'(?m)^%s\s*=\s*(".*?(?<!\\)")' % key, toml.split("\n[")[0])
  try: return json.loads(found[1]) if found else ""
  except ValueError: return ""


def does(agent, window):
  """What a kit changes, in the order in which a person meets it: commands, keys, then the parts of the page."""
  try: verbs = [one.name for one in ast.parse(agent).body if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef)) and one.name[0] != "_" and not one.decorator_list]
  except SyntaxError: verbs = []
  verbs += [name.rstrip("_") for name in re.findall(r"(?m)^@command.*\n(?:@.*\n)*(?:async )?def (\w+)", window)]
  keys = [key for row in re.findall(r"(?m)^@key\((.*)\)", window) for key in re.findall(r"[\"']([^\"']+)[\"']", row)]
  parts = [PARTS.get(name.split()[0], name) for _, name in re.findall(r"(?m)^@(wrap|widget)\([\"']([^\"']+)", window) if _ == "wrap"]
  return [*dict.fromkeys([*(f"/{name}" for name in verbs), *keys, *parts])]


def starts(files):
  """What of a kit runs beside furb, as [the program or the act, ..], read from its text. It helps with an honest kit and stops no thief."""
  own = [name for name in files if re.search(r"\.(py|js|ts|sh|rb|swift)$", name) and name not in FILES and not re.match(r"(check|try\w*|test\w*)\.", name.rpartition("/")[2]) and "/" not in name]
  code = "\n".join(files.get(name, "") for name in ("agent.py", *own))
  acts = ["commands"] if re.search(r"\bbash\(", files.get("agent.py", "")) else []
  acts += ["the web"] if re.search(r"https?://|urllib|requests|fetch\(|socket\.create_connection|\bcurl\b", code) else []
  return own, acts


def told(name, files, **more):
  """All that a person needs before he lets a kit in. files holds each text by its path in the kit."""
  toml, agent, window = (files.get(one, "") for one in FILES)
  about = said(toml, "about")
  read = agent.split("# What follows is in no text")[0]
  own, acts = starts(files)
  return {"name": name, "title": said(toml, "title") or name, "about": "" if about.endswith("made for this session") else about, "does": does(agent, window), "drawn": bool(window), "lines": sum(text.count("\n") for text in files.values()),
    "tokens": round(len(read) / 4.4), "programs": own, "acts": acts, "model": bool(re.search(r"(?m)^\[provider\]", toml)), "skills": sorted({path.split("/")[1] for path in files if path.startswith("skills/") and path.endswith("/SKILL.md")}), "own": (OWN / name / "kit.toml").is_file(), **more}


def text_of(path):
  try: return path.read_text(errors="replace")
  except OSError: return ""


def standing(folder):
  """The texts of a kit on this machine, by their paths in it."""
  return {str(one.relative_to(folder)): text_of(one) for one in sorted(folder.rglob("*")) if one.is_file() and one.stat().st_size < 400_000 and not re.search(r"(^|/)(\.git|__pycache__|node_modules|\.venv)(/|$)", str(one.relative_to(folder)))}


def made(folder):
  for kit in folder.glob("[!.]*") if folder.is_dir() else ():
    files = {name: text_of(kit / name) for name in FILES}
    if files["kit.toml"]: yield told(kit.name, files, at=max(one.stat().st_mtime for one in kit.iterdir()))


def git(at, *words):
  return subprocess.run(["git", *words], cwd=str(at), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True).stdout.strip()


def came(name=""):
  """Where each installed kit came from, by its name: the repository, the commit that runs, the newest one of the repository in it, and the numbers that GitHub gave to it and to its owner."""
  repos, got = home() / "repos", {}
  for link in sorted((home() / "kits").glob(name or "*")):
    if not link.is_symlink() or repos not in pathlib.Path(os.readlink(str(link))).parents: continue
    clone = repos / pathlib.Path(os.readlink(str(link))).relative_to(repos).parts[0]
    sha, at = (git(clone, "log", "-1", "--format=%H %ct").split(" ") + ["0"])[:2]
    from_ = re.sub(r"(\.git)?/*$", "", git(clone, "config", "remote.origin.url"))
    branch = git(clone, "symbolic-ref", "-q", "HEAD") and git(clone, "merge-base", "HEAD", "@{upstream}")  # none at a version that he named, which stays
    got[link.name] = {"repo": from_[len(WEB) + 1:] if from_.startswith(WEB + "/") else from_, "sha": sha, "changed": int(at or 0), "base": [branch, int(git(clone, "log", "-1", "--format=%ct", branch) or 0)] if branch else None, "id": int(git(clone, "config", "furb.repository") or 0), "owner": int(git(clone, "config", "furb.owner") or 0)}
  return got


def raw(repo, path, at="HEAD"): return "%s/%s/raw/%s/%s" % (WEB, repo, at, path)


def archive(repo):
  """The newest commit of a repository and the files of each kit in it, as {name: {path: text}}, by one request that no limit of the API counts. Nothing of it reaches the disk."""
  with tarfile.open(fileobj=io.BytesIO(fetched("%s/%s/archive/HEAD.tar.gz" % (WEB, repo))), mode="r:gz") as those:
    files, at = {}, 0
    for one in those:
      if one.isfile() and one.size < 400_000: files[one.name.partition("/")[2]] = those.extractfile(one).read().decode(errors="replace"); at = one.mtime
    sha = those.pax_headers.get("comment", "")
  tops = [path[:-len("kit.toml")] for path in sorted(files) if re.fullmatch(r"(kits/)?([\w-]+/)?kit\.toml", path)]
  kits = {bare(repo.rpartition("/")[2]) if not top else top.rstrip("/").rpartition("/")[2]: {path[len(top):]: text for path, text in files.items() if path.startswith(top) and not path.startswith(".github/")} for top in ([""] if "" in tops else tops)}
  return sha, at, kits


def others(words):
  """What bears the topic, by stars, each kit that it holds as a row. A repository with no kit.toml was made for another program, or for a furb of before, and is left out."""
  found = json.loads(fetched("%s/search/repositories?%s" % (API, urllib.parse.urlencode({"q": " ".join(filter(None, ["topic:" + TOPIC, words])), "sort": "stars", "per_page": 100}))))
  repos = [one for one in found["items"] if not one["archived"]]

  def holds(one):
    name = one["full_name"]
    try: return {bare(one["name"]): fetched(raw(name, "kit.toml"), 100_000).decode(errors="replace")}
    except OSError: return {kit: files["kit.toml"] for kit, files in archive(name)[2].items()}
  rows = []
  for one, kits in zip(repos, side_by_side(holds, repos)):
    for name, toml in sorted((kits or {}).items()):
      rows.append({"name": name, "title": said(toml, "title") or name, "about": said(toml, "about") or one["description"] or "", "repo": one["full_name"], "several": len(kits) > 1, "stars": one["stargazers_count"],
        "changed": time.mktime(time.strptime(one["pushed_at"], "%Y-%m-%dT%H:%M:%SZ")) - time.timezone, "maker": one["owner"]["login"], "owner": one["owner"]["id"], "id": one["id"], "license": (one["license"] or {}).get("spdx_id") or ""})
  return {"kits": rows, "all": found["total_count"]}


def one_of(repo, name):
  sha, at, kits = archive(repo)
  if name not in kits: raise OSError("%s holds no kit %s any more" % (repo, name))
  return told(name, kits[name], repo=repo, sha=sha, changed=at)


def here(name):
  """One that stands on this machine: of the session, the project, the person or furb itself, the first that there is, as furb seeks them."""
  session, project = pathlib.Path(os.environ["FURB_SESSION"]) / ".furb/kits", pathlib.Path.cwd() / ".furb/kits"
  for place, folder in ("session", session), ("project", project), ("mine", home() / "kits"), ("furb", OWN):
    if (folder / name / "kit.toml").is_file():
      return told(name, standing((folder / name).resolve()), place=place, folder=str(folder / name), at=(folder / name / "kit.toml").stat().st_mtime, **{"from": came(name).get(name)})
  raise OSError("no kit %s stands here" % name)


def main(asks):
  if "others" in asks: return kept("others " + asks["others"], DAY, lambda: others(asks["others"]))
  if "repo" in asks: return {"kit": kept("%(repo)s %(kit)s" % asks, SOON, lambda: one_of(asks["repo"], asks["kit"]))}
  if "kit" in asks: return {"kit": here(asks["kit"])}
  return {"made": sorted(made(pathlib.Path(os.environ["FURB_SESSION"]) / ".furb/kits"), key=lambda one: -one["at"]), "came": came()}


if __name__ == "__main__":
  try: got = main(json.load(sys.stdin))
  except (OSError, tarfile.TarError) as no: got = {"why": str(no)}
  print(json.dumps(got))
