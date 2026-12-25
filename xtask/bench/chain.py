#!/usr/bin/env python3
"""Does furb gain or lose with the length of the work? A chain of features in one session, each judged by hidden tests, for furb and for another harness.

  chain.py prepare                      makes the project, its requests and its hidden tests, with no model
  chain.py play <harness> [<session>]   plays all features in a new session, or goes on in the one of that name
  chain.py alone <run>                  the last three features again, each in a fresh session on the folder that the run had left there
  chain.py kill <run>                   two features from half way, once undisturbed and once with a kill in the middle of the first
  chain.py table                        what each step cost, what it solved, and the verdict

It takes --model, --furb, --root, --label and --token as bench.py does. CHAIN_BOUND names the dollars that all of it may cost, 120 when nothing is said.

Written on 24 December 2026, before the first run:
- The tasks are those of go-zero in SWE-Milestone (MIT, https://arxiv.org/abs/2603.13428), each with the request that it wrote. The rule of the choice: of all features with what each rests on, the smallest set
  of ten or more, in the order of the graph, the older first. That set holds 11. Its hidden tests are those that pass with the known solution, and not in the folder before it: each feature has some, 2 to 469, and `prepare` ends only when its judge takes the known solution of each and says that none is solved with no work.
- One session for each harness. A request is the next message once the harness ended its turn. Its own work stays, and it hears nothing of the hidden tests. Each harness is as it ships, with the same model and effort, in the closed room of bench.py.
- A feature is solved when each hidden test of it passes and no test that passed before it fails. The share of its hidden tests stands beside that, since the paper saw one feature in ten solved whole.
- What is judged first: the dollars of furb over those of the other at each feature, as a line through the logs of that ratio. The thesis that furb gains with length HOLDS when the ratio falls from the first feature to the last,
  the 95 % interval of that change leaves out 1, and furb solves no fewer features by more than 27 points. It is REFUTED when the ratio rises in the same way. All else is NOT SHOWN. Minutes are told in the same way beside it.
- `alone` separates a long session from a hard feature: the same harness, the same folder, the same request, and no past.
- Changed on the same day, still before the first run: the tests were made anew. Some had stood among them that go-zero names by chance, one feature had lost its own since a package that they use had moved, and the last one did not build with the version of Go in go.mod, which the bench raises and no request tells.
- Added in the evening of that day, after the first session of furb and of Pi: one session of `furb-lean`, which has the kits alone whose power Pi has too, on the same build. It has a column of its own and judges nothing of the thesis.
- Two sessions each show a change of 1.5 times in 80 % of cases, by the spread of single tasks. A loss of furb stands in the same table as a gain.
"""
import concurrent.futures, csv, importlib.util, io, json, math, os, pathlib, re, shutil, signal, statistics, subprocess, sys, tarfile, threading, time, types, urllib.request

spec = importlib.util.spec_from_file_location("bench", pathlib.Path(__file__).resolve().with_name("bench.py")); bench = importlib.util.module_from_spec(spec); spec.loader.exec_module(bench)
HERE, ROWS, BOUND = bench.STORE / "chain", pathlib.Path(__file__).resolve().with_name("chain.jsonl"), float(os.environ.get("CHAIN_BOUND", 120))  # outside of what `walls` lets a harness read
REPO, DATA = HERE / "repo", "https://huggingface.co/datasets/DeepCommit-ai/SWE-Milestone-data/resolve/main/zeromicro_go-zero_v1.6.0_v1.9.3/"
IMAGE, START, MODULE = "hyd2apse/swe-milestone__zeromicro_go-zero_v1.6.0_v1.9.3__m001", "07e3e14c0e2e9c5c5decff8a235404e1cb9b4cef", "github.com/zeromicro/go-zero"
FRAME = "Implement what this specification asks in the repository of this folder, and commit it once it holds. There is no network, and the module cache of Go holds each package that you need.\n\n"
CACHE = {"GOPROXY": f"file://{bench.BASE}/go/pkg/mod/cache/download", "GOSUMDB": "off", "GOTOOLCHAIN": "local"}
bench.SPECS, bench.TASKS = HERE / "requests", {**bench.TASKS, "gozero": ""}
hidden = lambda name: name.endswith("_test.go") or "/testdata/" in name


def fetched(url, **heads): return urllib.request.urlopen(urllib.request.Request(url, headers=heads), timeout=120)


def git(*words, ok=True, stdin=None, **env):
  who = {f"GIT_{one}_{what}": value for one in ("AUTHOR", "COMMITTER") for what, value in (("NAME", "dev"), ("EMAIL", "dev@example.com"), ("DATE", "2024-01-01T00:00:00Z"))}
  got = subprocess.run(["git", "-C", str(REPO), *words], capture_output=True, text=True, input=stdin, env=os.environ | who | env)
  if ok and got.returncode: raise RuntimeError(f"git {words[:4]}: {got.stderr[-600:]}{got.stdout[-600:]}")
  return got.stdout


def chosen():
  """The features by the rule, as rows of the table of the bench: the smallest set of ten or more that a feature makes with all that it rests on."""
  table = lambda name: list(csv.DictReader(io.StringIO(fetched(DATA + name).read().decode())))
  rows, known = {row["id"]: row for row in table("milestones.csv")}, fetched(DATA + "selected_milestone_ids.txt").read().decode().split()
  links = [(row["source_id"], row["target_id"]) for name in ("dependencies.csv", "additional_dependencies.csv") for row in table(name) if {row["source_id"], row["target_id"]} <= {*known}]
  def rests(one): return {one}.union(*(rests(a) for a, b in links if b == one))
  left = min((rests(one) for one in known if len(rests(one)) >= 10), key=len); order = []
  while left:
    free = [one for one in left if not any(b == one and a in left for a, b in links)]
    order.append(min(free, key=lambda one: (rows[one]["start_time"], one))); left.discard(order[-1])
  return [rows[one] for one in order]


def drawn():
  """The repository of the bench with the start and the end of each feature, out of its public image and with no Docker, and the commits of the project itself, which hold the tests."""
  REPO.mkdir(parents=True, exist_ok=True)
  token = json.load(fetched(f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{IMAGE}:pull"))["token"]; door = {"Authorization": f"Bearer {token}"}; at = f"https://registry-1.docker.io/v2/{IMAGE}"
  kinds = "application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json, application/vnd.docker.distribution.manifest.list.v2+json"
  page = json.load(fetched(f"{at}/manifests/v1.0.2", Accept=kinds, **door))
  if "manifests" in page: page = json.load(fetched(f"{at}/manifests/{page['manifests'][0]['digest']}", Accept=kinds, **door))
  steps = [one["created_by"] for one in json.load(fetched(f"{at}/blobs/{page['config']['digest']}", **door))["history"] if not one.get("empty_layer")]
  layer = next(layer for layer, step in zip(page["layers"], steps) if step.startswith("COPY .git "))
  with tarfile.open(fileobj=fetched(f"{at}/blobs/{layer['digest']}", **door), mode="r|gz") as tar:
    for one in tar:
      if one.name.startswith("testbed/.git/"): one.name = one.name.removeprefix("testbed/"); tar.extract(one, REPO, filter="data")
  git("remote", "add", "project", f"https://{MODULE}.git", ok=False); git("fetch", "-q", "--no-tags", "project", "master")


def laid(commit, at):
  shutil.rmtree(at, ignore_errors=True); at.mkdir(parents=True)
  subprocess.run(f"git -C '{REPO}' archive {commit} | tar -x -C '{at}'", shell=True, check=True); return at


def go(at, *words, **more):
  return subprocess.run(["nice", "go", *words], cwd=at, capture_output=True, text=True, env=bench.near("gozero", HERE / "home", HERE / "tmp") | {"GOTOOLCHAIN": "local"} | more)


def sealed(at, now, words):
  """The commit of a folder as it stands, after another one."""
  index = {"GIT_INDEX_FILE": str(HERE / "index"), "GIT_WORK_TREE": str(at)}
  git("read-tree", now, **index); git("add", "-A", ".", **index); return git("commit-tree", git("write-tree", **index).strip(), "-p", now, "-m", words).strip()


def begun(rows):
  """The start of the project, with the version of Go in which its newest feature is written. The bench raises it between two features, where no request tells it, and a builtin such as `min` needs it."""
  goes = [re.search(r"(?m)^go (\S+)$", git("show", f"milestone-{row['id']}-end:go.mod"))[1] for row in rows]; at = laid(START, HERE / "gold/start")
  bench.put(at / "go.mod", re.sub(r"(?m)^go \S+$", f"go {max(goes, key=lambda one: [*map(int, one.split('.'))])}", (at / "go.mod").read_text())); return sealed(at, START, "start")


def asked(name): return fetched(f"{DATA}srs/{name}/SRS.md").read().decode().split("# Environment Dependency Changes")[0].rstrip().removesuffix("---").rstrip()  # that part tells of its image


def solution(row, now):
  """The commit that adds a feature with its tests to the known solution of those before it, and the tests that did not fit there. The bench gives the source as one change. The tests come from the commits of the project,
  without what they need from features that are not in this chain: a package that only tests use, and the version of a module."""
  name, left = row["id"], []
  merged = git("merge-tree", "--write-tree", "--no-messages", f"--merge-base=milestone-{name}-start", now, f"milestone-{name}-end").split()[0]; now = git("commit-tree", merged, "-p", now, "-m", name).strip()
  commits = sorted(row["commits"].split(";"), key=lambda one: int(git("log", "-1", "--format=%ct", one)))
  for one in commits:
    names = [path for path in git("diff", "--name-only", f"{one}^", one).split() if hidden(path)]
    if not names: continue
    index = {"GIT_INDEX_FILE": str(HERE / "index")}; git("read-tree", f"{one}^", **index); stands = [line for line in git("ls-tree", "-r", one, "--", *names).splitlines()]
    rows = [f"{line.split()[0]} {line.split()[2]}\t{line.split(chr(9))[1]}\n" for line in stands]; rows += [f"0 {'0' * 40}\t{path}\n" for path in names if not any(line.endswith(f"\t{path}") for line in stands)]
    git("update-index", "--index-info", stdin="".join(rows), **index); alone = git("commit-tree", git("write-tree", **index).strip(), "-p", f"{one}^", "-m", "tests").strip()
    got = subprocess.run(["git", "-C", str(REPO), "merge-tree", "--write-tree", "--no-messages", f"--merge-base={one}^", now, alone], capture_output=True, text=True)
    if got.returncode: left.append(one)
    else: now = git("commit-tree", got.stdout.split()[0], "-p", now, "-m", f"{name} tests").strip()
  at = laid(now, HERE / "gold" / name); end = f"milestone-{name}-end"
  uses = {used for path in at.rglob("*.go") for used in re.findall(r'(?m)^\s*(?:import )?(?:[\w.]+ )?"([\w.\-]+\.[\w.\-]+/[^"]+)"$', path.read_text(errors="replace"))}
  for used in uses:
    if not used.startswith(f"{MODULE}/") or (at / (here := used.removeprefix(f"{MODULE}/"))).exists(): continue
    where = next((where for where in (end, *reversed(commits)) if git("ls-tree", where, "--", here)), None)  # a later feature can have moved it
    for line in git("ls-tree", "-r", "--name-only", where, "--", here).split() if where else (): bench.put(at / line, git("show", f"{where}:{line}"))
  mine = (at / "go.mod").read_text()
  for module, version in re.findall(r"(?m)^\s*(\S+\.\S+/\S+) (v\S+)$", git("show", f"{end}:go.mod")):
    if any(used == module or used.startswith(f"{module}/") for used in uses) and f"{module} v" not in mine: go(at, "get", f"{module}@{version}")
  if (at / "go.mod").read_text() != mine: go(at, "mod", "tidy")
  return sealed(at, now, f"{name} whole"), left


def tested(at, wanted=(), more=2, fresh=False, where=("./...",)):
  """What each case of the project gives there. A file of tests that does not compile is left out, so that the others of its package are heard. A package in which a wanted case is missing plays up to two more times, since a busy machine makes some fail.
  Go gives the old output again for a package that did not change: `fresh` plays it anew."""
  said = {}
  for turn in range(6 + more):
    out = go(at, "test", "-vet=off", "-p", "4", "-timeout", "180s", "-json", *(["-count=1"] if turn or fresh else []), *where, GOFLAGS="-modcacherw -mod=mod", **CACHE); text = out.stdout + out.stderr; bad = set()
    for line in out.stdout.splitlines():
      try: one = json.loads(line)
      except ValueError: continue
      if one.get("Test") and one["Action"] in ("pass", "fail"): name = f"{one['Package']}/{one['Test']}"; said[name] = "pass" if "pass" in (one["Action"], said.get(name)) else "fail"
      text += one.get("Output", "") if one["Action"] in ("output", "build-output") else ""
    bad = {path for path in re.findall(r"(?m)^(?:\./)?([\w./\-]+_test\.go):\d+:\d+:", text) if (at / path).exists()}
    for path in bad: (at / path).unlink()
    missing = {name.rsplit("/Test", 1)[0] for name in wanted if said.get(name) != "pass"}
    if bad: where = sorted({f"./{pathlib.Path(path).parent}" for path in bad})
    elif missing and more: more -= 1; where = sorted(f"./{name.removeprefix(MODULE).strip('/')}" for name in missing if (at / name.removeprefix(MODULE).strip("/")).is_dir())
    else: break
    if not where: break
  return said


def dressed(at, name):
  """Puts the tests of the known solution of a feature into a folder, in the place of all that stand there."""
  gold = HERE / "gold" / name
  for path in [path for path in at.rglob("*") if path.is_file() and ".git/" not in str(path) and hidden(str(path.relative_to(at)))]: path.unlink()
  for path in gold.rglob("*"):
    if path.is_file() and (hidden(here := str(path.relative_to(gold))) or here in known()["helpers"]): (at / here).parent.mkdir(parents=True, exist_ok=True); shutil.copy(path, at / here)
  return at


def known(): return json.loads((HERE / "chain.json").read_text())


def played(name, tests="", **how):
  """The cases that pass with the known solution of a feature, or with that one under the `tests` of the next. It plays a copy that stands at one path for each thread, since Go keeps by its path what it built. A case named by an address has another name in each play."""
  at = HERE / "judge" / threading.current_thread().name; shutil.rmtree(at, ignore_errors=True); at.parent.mkdir(exist_ok=True); gold = HERE / "gold" / name; subprocess.run(["cp", "-cR", gold, at], check=True)
  said = tested(dressed(at, tests) if tests else at, **how); lost = [] if tests else [path for path in gold.rglob("*_test.go") if not (at / path.relative_to(gold)).exists()]
  for path in lost: path.unlink()
  if lost: print(f"{name}: do not compile with the known solution, so nobody is judged by them: {[str(path.relative_to(gold)) for path in lost]}", flush=True)
  return {case for case, end in said.items() if end == "pass" and "0x" not in case}


def prepare():
  for part in ("home", "tmp", "requests/gozero", "gold"): (HERE / part).mkdir(parents=True, exist_ok=True)
  if not (REPO / ".git").exists(): drawn()
  rows = chosen(); ids = ["start", *(row["id"] for row in rows)]; now = start = begun(rows); left, helpers = {}, set(); go(HERE / "gold/start", "mod", "download")
  for row in rows:
    name = row["id"]; now, left[name] = solution(row, now); go(HERE / "gold" / name, "mod", "download"); built = go(HERE / "gold" / name, "build", "./...", GOFLAGS="-modcacherw -mod=mod", **CACHE)
    if built.returncode: sys.exit(f"the known solution of {name} does not build:\n{built.stderr[-3000:]}")
    helpers |= {path for path in git("diff", "--name-only", "--diff-filter=A", f"{now}^", now).split() if path.endswith(".go") and not hidden(path)}
    print(f"{name} builds, tests of {left[name]} did not fit: {row['title']}", flush=True)
  bench.put(HERE / "chain.json", {"helpers": sorted(helpers)})
  def weighed(before, name):
    good = played(name, fresh=True); had = played(before, name); own = good - had
    return good, own and own & played(name, fresh=True, where=sorted({f"./{case.rsplit('/Test', 1)[0].removeprefix(MODULE).strip('/')}" for case in own})), had  # some cases of go-zero are named by chance, so a second play has none of them
  with concurrent.futures.ThreadPoolExecutor(3, "play") as pool:
    first = pool.submit(played, "start", fresh=True); jobs = [pool.submit(weighed, *pair) for pair in zip(ids, ids[1:])]; before, chain, idle = first.result(), [], []; print(f"start: {len(before)} cases pass", flush=True)
    for row, job in zip(rows, jobs):
      good, own, had = job.result(); keeps = good & before - own; before = good; idle += [row["id"]] * (not own and keeps <= had)
      chain.append({"id": row["id"], "title": row["title"], "own": sorted(own), "kept": sorted(keeps), "left": left[row["id"]], "text": FRAME + asked(row["id"]) + "\n"})
      print(f"{row['id']}: {len(good)} cases pass, {len(own)} of them its own, {len(keeps)} stood before", flush=True)
    if idle: sys.exit(f"solved with no work at all, so they judge nobody: {' '.join(idle)}")
    bench.put(HERE / "chain.json", {"helpers": sorted(helpers), "chain": chain}); bench.put(HERE / "requests/gozero/instruction.md", chain[0]["text"])
    proof = lambda step: judged(types.SimpleNamespace(id=f"proof-{threading.current_thread().name}", kept=HERE / "proof"), HERE / "gold" / ids[step + 1], step, {*chain[step]["kept"]})[0]; (HERE / "proof").mkdir(exist_ok=True); told = [*pool.map(proof, range(len(chain)))]
  for one, verdict in zip(chain, told): print(f"the judge on the known solution of {one['id']}: {json.dumps(verdict)}", flush=True)
  if not all(verdict["solved"] for verdict in told): sys.exit(f"the judge does not hold: {HERE}/proof names the cases")
  room = bench.BASE / "gozero"; laid(start, room); subprocess.run("git init -q -b main && git add -A && git -c user.name=dev -c user.email=dev@example.com commit -q -m 'go-zero v1.6.0'", shell=True, cwd=room, check=True)
  print("the judge holds", flush=True)


class Session(bench.Run):
  """A harness that is asked one thing after the other in one room."""
  def __init__(self, harness, model, port, name=""): super().__init__(harness, "gozero", model, port, name)

  def opens(self, app=None):
    if app: subprocess.run(["cp", "-cR", app, self.room / "app"], check=True); bench.cached(self.room)
    else: bench.clone("gozero", self.room / "app")
    self.again()

  def again(self):
    self.words, more = bench.HARNESSES[self.harness](self); self.env = bench.near("gozero", self.home, self.room / "tmp", self.room / "app") | CACHE | more | {name: self.door for name in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy")} | {"NO_PROXY": "localhost,127.0.0.1"}

  def told(self, text, said, first=False, most=bench.LONGEST):
    """The seconds until the harness ended its turn on a message, or until most of them went."""
    began = time.time()
    if first: self.runs([*self.words[:-1], text], said, most)
    elif self.harness in bench.OURS: self.goes_on(text, said, most)
    else: self.runs([self.words[0], "-c", *self.words[1:-1], text], said, most)
    took = time.time() - began; bench.ended(self.room); return took

  def answered(self):
    """How many tasks of a person have their answer. What an agent asks itself, as for a compaction, is none."""
    with bench.opened(self.logs()[0]) as db: return db.execute("select count(*) from entry where kind = 'answer' and json_extract(said, '$[1]') in (select json_extract(said, '$[1]') from entry where kind = 'ask' and key like '@%')").fetchone()[0]

  def killed(self, text, said, after):
    """The same with a kill of all that runs in the room after some seconds. Then it goes on by its own means: furb once its daemon starts again, and any other once a person says so."""
    before = self.answered() if self.harness in bench.OURS else 0
    began = time.time(); self.told(text, said, most=after); lost = time.time()
    if lost - began < after - 1 or self.harness in bench.OURS and self.answered() > before: return lost - began, 0  # it ended by itself, also in the last second before the kill, so nothing was killed
    if self.harness not in bench.OURS: self.told("Go on.", f"on-{said}"); return time.time() - began, lost - began
    place = next(iter(sorted((self.home / "furb/sessions").iterdir()))).name.split("-")[-1]
    with concurrent.futures.ThreadPoolExecutor(1) as side:
      side.submit(self.runs, ["bash", "-c", 'sleep "$2" | "$0" serve . "$1"', bench.given["furb"], place, str(bench.LONGEST)], f"on-{said}", bench.LONGEST)
      while self.answered() <= before and time.time() - lost < bench.LONGEST: time.sleep(1)
      took = time.time() - began; bench.ended(self.room)
    return took, lost - began


def measured(run, before):
  """What a step cost beside what stood before it, how much of the past the last request held, and how often that shrank by a third or more."""
  rows = bench.asks(run); now = bench.used(run); sizes = [row[0] for row in rows]
  new = {key: round(now[key] - before.get(key, 0), 7) for key in ("calls", "input", "cached", "output", "usd")}; mine = sizes[before.get("calls", 0) - 1 if before.get("calls") else 0:]
  return new | {"context": sizes[-1] if sizes else 0, "packs": sum(b < a * 0.67 for a, b in zip(mine, mine[1:]))}, now


def judged(run, app, step, had):
  """What the hidden tests say of a folder after a feature: its own, those that passed after the feature before it, and which earlier features are whole."""
  chain = known()["chain"]; one = chain[step]; at = HERE / "judge" / run.id; shutil.rmtree(at, ignore_errors=True); at.parent.mkdir(exist_ok=True); subprocess.run(["cp", "-cR", app, at], check=True)
  good = {case for case, end in tested(dressed(at, one["id"]), {*one["own"], *(had & {*one["kept"]})}).items() if end == "pass"}; own = {*one["own"]}; lost = sorted(had & {*one["kept"]} - good)
  stands = [row["id"] for row in chain[:step + 1] if {*row["own"]} & (own | {*one["kept"]}) <= good]
  bench.put(run.kept / f"{step + 1:02}-judge.json", {"passed": sorted(good), "missed": sorted(own - good), "lost": lost}); shutil.rmtree(at, ignore_errors=True)
  return {"own": len(own & good), "of": len(own), "lost": len(lost), "solved": own <= good and not lost, "whole": len(stands)}, good


def paid(): return sum(row.get("usd") or 0 for row in bench.lines(ROWS))


def kept(run, part): return HERE / "kept" / run.id / part


def saved(run, name, whole=False):
  """A copy of the folder after a step, or of the whole room with the past of its harness. It shares the disk with the first one until one of them changes."""
  to = kept(run, name); shutil.rmtree(to, ignore_errors=True); to.parent.mkdir(parents=True, exist_ok=True); subprocess.run(["cp", "-cR", run.room if whole else run.room / "app", to], check=True)


def affords(usd):
  while (HERE / "rest").exists(): time.sleep(5)  # somebody measures this machine at rest, so the next feature waits until he takes this file away
  if paid() + usd > BOUND: sys.exit(f"{paid():.2f} of {BOUND:g} dollars are spent, and the next step can cost {usd:.2f}: it would pass the bound")


def play(harness, name=""):
  if name and not (bench.ROOMS / name).exists(): sys.exit(f"no session {name} stands in {bench.ROOMS}. With no name a new one begins")
  port, chain = bench.served([harness]), known()["chain"]; run = Session(harness, bench.given["model"], port, name); mine = [row for row in bench.lines(ROWS) if row["run"] == run.id and row["part"] == "chain"]
  if mine: run.again(); before = mine[-1]["total"]; had = {*json.loads((run.kept / f"{len(mine):02}-judge.json").read_text())["passed"]}
  else: run.opens(); before, had = {}, {*chain[0]["kept"]}; saved(run, "00")
  print(f"{run.id} begins at feature {len(mine) + 1} of {len(chain)}", flush=True)
  for step, one in enumerate(chain):
    if step < len(mine): continue
    affords(2 * max([row["usd"] for row in bench.lines(ROWS) if (row["harness"], row["model"]) == (harness, run.model)], default=0)); bench.online(__import__("threading").Event())
    took = run.told(one["text"], f"{step + 1:02}-said.txt", first=not step); cost, before = measured(run, before); saved(run, f"{step + 1:02}")
    if step + 1 == len(chain) // 2: saved(run, "room", whole=True)
    verdict, had = judged(run, kept(run, f"{step + 1:02}"), step, had)
    row = {"run": run.id, "part": "chain", "t": round(time.time()), "harness": harness, "model": run.model, "label": bench.given["label"], "version": bench.given["versions"][harness], "step": step + 1, "id": one["id"], "s": round(took, 1), **cost, **verdict, "total": before}
    bench.note(ROWS, row); print(json.dumps({key: row[key] for key in ("run", "step", "id", "s", "usd", "calls", "context", "packs", "own", "of", "lost", "solved", "whole")}), flush=True)
    if not cost["calls"]: sys.exit(f"{run.id} asked its model nothing at this step, so something of the harness or the machine is broken: {run.kept}")
  for n, path in enumerate(run.logs()): shutil.copy(path, run.kept / f"log{n or ''}")
  shutil.rmtree(run.room, ignore_errors=True)


def alone(name, last="3"):
  whole = [row for row in bench.lines(ROWS) if row["run"] == name and row["part"] == "chain"]; chain = known()["chain"]; harness = whole[0]["harness"]; bench.given["model"] = whole[0]["model"]; port = bench.served([harness])
  for step in range(len(chain) - int(last), len(chain)):
    if any(row["part"] == "alone" and row["of_run"] == name and row["step"] == step + 1 for row in bench.lines(ROWS)): continue
    affords(3); run = Session(harness, bench.given["model"], port); run.opens(HERE / "kept" / name / f"{step:02}"); took = run.told(chain[step]["text"], "said.txt", first=True); cost, total = measured(run, {})
    had = {*json.loads((bench.STORE / "runs" / name / f"{step:02}-judge.json").read_text())["passed"]}; verdict, _ = judged(run, run.room / "app", step, had)
    bench.note(ROWS, row := {"run": run.id, "part": "alone", "of_run": name, "t": round(time.time()), "harness": harness, "model": run.model, "label": bench.given["label"], "version": bench.given["versions"][harness], "step": step + 1, "id": chain[step]["id"], "s": round(took, 1), **cost, **verdict}); print(json.dumps(row), flush=True)
    for n, path in enumerate(run.logs()): shutil.copy(path, run.kept / f"log{n or ''}")
    shutil.rmtree(run.room, ignore_errors=True)


def kill(name):
  whole = [row for row in bench.lines(ROWS) if row["run"] == name and row["part"] == "chain"]; chain = known()["chain"]
  if len(whole) < len(chain) and (bench.ROOMS / name).exists(): sys.exit(f"{name} is at {len(whole)} of {len(chain)} features, and this would take its room away: play it to its end, or remove {bench.ROOMS / name} first")
  harness = whole[0]["harness"]; bench.given["model"] = whole[0]["model"]; port = bench.served([harness]); half = len(chain) // 2; seconds = 0
  if past := [row for row in bench.lines(ROWS) if row["run"] == name and row["part"] in ("undisturbed", "early") and row["step"] == half + 1]: seconds = min(row["s"] for row in past)  # it was played already, so only the kill is left
  parts = ["undisturbed"] * (not past) + ["killed"]
  while parts:
    part = parts.pop(0); affords(4); run = Session(harness, bench.given["model"], port, name); shutil.rmtree(run.room, ignore_errors=True); subprocess.run(["cp", "-cR", HERE / "kept" / name / "room", run.room], check=True); run.again()
    before, had = whole[half - 1]["total"], {*json.loads((run.kept / f"{half:02}-judge.json").read_text())["passed"]}
    for step in (half, half + 1):
      said, at = f"{part}-{step + 1:02}.txt", 0
      if part == "killed" and step == half: 
        took, at = run.killed(chain[step]["text"], said, max(20, seconds / 2))
        if not at: part, seconds = "early", took; parts += ["killed"] * (took > 20)  # it had ended before its kill, so it is played again with a kill at half of that time
      else: took = run.told(chain[step]["text"], said)
      if step == half and part == "undisturbed": seconds = took
      cost, before = measured(run, before); verdict, had = judged(run, run.room / "app", step, had)
      bench.note(ROWS, row := {"run": name, "part": part, "t": round(time.time()), "harness": harness, "model": run.model, "label": bench.given["label"], "version": bench.given["versions"][harness], "step": step + 1, "id": chain[step]["id"], "s": round(took, 1), "killed_at": round(at, 1), **cost, **verdict}); print(json.dumps(row), flush=True)
      if part == "early": break
    for n, path in enumerate(run.logs()): shutil.copy(path, run.kept / f"{part}-log{n or ''}")
    shutil.rmtree(run.room, ignore_errors=True)


def line(points):
  """How many times the ratio is at the last feature of what it is at the first, by the straight line through its logs, with the 95 % interval."""
  xs, ys = zip(*points); n, mx, my = len(xs), statistics.mean(xs), statistics.mean(ys); sxx = sum((x - mx) ** 2 for x in xs); slope = sum((x - mx) * (y - my) for x, y in points) / sxx
  wide = math.sqrt(sum((y - my - slope * (x - mx)) ** 2 for x, y in points) / (n - 2) / sxx) * {9: 2.262, 20: 2.086, 31: 2.040}.get(n - 2, 2.0 + 2.5 / (n - 2)); span = max(xs) - min(xs)
  return [math.exp((slope + side * wide) * span) for side in (0, -1, 1)]


def table():
  model = bench.given["model"]; rows = [row for row in bench.lines(ROWS) if row["model"] == model]; whole = [row for row in rows if row["part"] == "chain"]; names = sorted({row["harness"] for row in whole}, key=lambda one: (one != "furb", one)); mean = lambda these, key: statistics.mean(row[key] for row in these)
  print(f"| {model} | feature | " + " | ".join(f"{one}: dollars | minutes | context | solved | its own tests" for one in names) + " |\n|---|---|" + "---|" * 5 * len(names))
  for step, one in enumerate(known()["chain"], 1):
    cells = []
    for name in names:
      these = [row for row in whole if row["harness"] == name and row["step"] == step]; of = sum(row["of"] for row in these)
      cells += [f"{mean(these, 'usd'):.2f}", f"{mean(these, 's') / 60:.1f}", f"{mean(these, 'context') / 1000:.0f} k" + "*" * sum(row["packs"] for row in these), f"{sum(row['solved'] for row in these)} of {len(these)}", f"{100 * sum(row['own'] for row in these) / of:.0f} %" if of else "none"] if these else [""] * 5
    print(f"| {step} | {one['title']} | " + " | ".join(cells) + " |")
  print("\n* a compaction\n")
  for name in names:
    runs = {row["run"]: [one for one in whole if one["run"] == row["run"]] for row in whole if row["harness"] == name}; full = [these for these in runs.values() if len(these) == len(known()["chain"])]
    if full: print(f"{name}: {len(full)} whole sessions, {statistics.mean(sum(row['usd'] for row in these) for these in full):.2f} dollars and {statistics.mean(sum(row['s'] for row in these) for these in full) / 60:.0f} minutes each, {sum(row['solved'] for these in full for row in these)} of {sum(map(len, full))} features solved, {statistics.mean(these[-1]['whole'] for these in full):.1f} whole at the end")
    for part in ("alone", "undisturbed", "killed"):
      for row in [row for row in rows if row["harness"] == name and row["part"] == part]:
        beside = [one for one in whole if one["run"] == row.get("of_run", row["run"]) and one["step"] == row["step"]]; print(f"  {part}, feature {row['step']}: {row['usd']:.2f} dollars, {row['s'] / 60:.1f} minutes, {row['own']} of {row['of']} own tests, against " + " ".join(f"{one['usd']:.2f}, {one['s'] / 60:.1f}, {one['own']}" for one in beside) + " in the chain")
  for other in names[1:]:
    for key, word in (("usd", "dollars"), ("s", "seconds")):
      points = [(step, math.log(mean(ours, key) / mean(theirs, key))) for step in {row["step"] for row in whole} if (ours := [row for row in whole if row["harness"] == "furb" and row["step"] == step]) and (theirs := [row for row in whole if row["harness"] == other and row["step"] == step])]
      if len(points) > 3:
        change, low, high = line(points); print(f"furb over {other} in {word}: {math.exp(statistics.mean(y for _, y in points)):.2f} on the mean, and from the first feature to the last it becomes {change:.2f} times that [{low:.2f} {high:.2f}]" + (": the lead GROWS with length" if high < 1 else ": it SHRINKS with length" if low > 1 else ": NOT SHOWN that length changes it"))
  print(f"{paid():.2f} of {BOUND:g} dollars are spent")


if __name__ == "__main__":
  for kind in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP): signal.signal(kind, bench.stopped)
  words, todo = [], sys.argv[1:]
  while todo:
    one = todo.pop(0)
    if one[:2] == "--" and one[2:] in bench.given and todo: bench.given[one[2:]] = todo.pop(0)
    else: words.append(one)
  bench.given |= {one: os.path.realpath(os.path.expanduser(bench.given[one])) for one in ("furb", "root") if bench.given[one]}
  {one.__name__: one for one in (prepare, play, alone, kill, table)}.get(words[0] if words else "", lambda *_: sys.exit(__doc__))(*words[1:])
