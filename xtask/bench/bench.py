#!/usr/bin/env -S uv run -q --no-project --python 3.14 --with tiktoken python -I
"""Plays the same real tasks in furb and in other harnesses, on one model, and says what each used and whether hidden tests pass.

  bench.py prepare [harness,..] [--tasks a,b]           fetch the tasks, clone each with what it needs and install what these harnesses lack, then prove its judge: the known solution passes, no change fails
  bench.py smoke <harness,..> [option]..                one tiny task in each harness, for less than a cent: it reaches the model, works alone and ends
  bench.py film <rounds> <harness,..> [option]..        the task of the film at the head of README.md: what each harness takes for it, its agents counted, and whether the tests pass
  bench.py play <rounds> <harness,..> [option]..        play each task in each harness until it has so many runs, side by side, and add a line for each to runs.jsonl
  bench.py finish <run>..                               judge a run whose harness ended while this program was stopped
  bench.py blame <run> <defect>                         name the proven defect of furb by which a run failed, with what shows it: the table then also tells the rate without it
  bench.py board <results>                              keep what the public Harness Leaderboard counted on the tasks of flash, from a copy of its folder results
  bench.py table [option]..                             a row for each harness beside the public board, as Markdown, and on what furb loses. --label chooses among the runs of furb
  bench.py verdict [option]..                           whether furb solves as many of the tasks as Claude Code and Pi, for fewer tokens and less money
  bench.py rejudge <n> <run>..                          the hidden tests again on what each run left, n times in turn. A test that held at one play counts as held, and the line of the run says so
  bench.py why <run>..                                  how late the first request of a run of furb left, what each of its agents took, where its tokens went by cause, and what its agent said held it up when it was asked after the judge
  bench.py clock <run>..                                each reply of a run by the seconds since its start, with what it read from the cache, wrote to it and said: a late start, a lost cache and a long command stand out
  bench.py parts <run>..                                what the last request of a run holds, in tokens: its rules, its tools, what the model wrote, what it read
  bench.py turns <run> [turn]..                         each turn of that request with its tokens and how many stood there already, or these turns whole

Options: --model haiku|sonnet|opus|astra|luna|luna-xhigh|flash, --tasks five|ten|a,b, --at-once 6, --furb <program>, --root <the tree of that program>, --label <word>, --alone yes to count no run of another label for any harness, --token <file>, --login <file>,
--again "<words>" says these to furb in the same session once its work is judged, and judges it a second time: what one more sentence is worth, on the same runs

flash is DeepSeek V4.1 Flash at low effort through OpenRouter: every harness asks the meter of this program, which sets the model, the effort and the
host, and counts each call in calls.jsonl. No round begins that could pass BENCH_BOUND dollars in all, those of a subscription at the price of the list among them. sonnet, which is
taken when --model names none, is Claude Sonnet at medium effort on a subscription,
which Claude Code, Pi and furb reach through the program of Claude, and whose tokens stand in what they keep. haiku and opus are played as sonnet is. luna is GPT-6 Luna and astra GPT-6.3 Astra, at medium effort on a subscription
of ChatGPT, for every harness but Claude Code and Bionic: each asks the meter, which alone holds the login that /codex_login got.

Once a run of furb is judged, its agent is asked in the same session what of furb held it up. Its answer stands in after.txt of the run, and `why` prints it.

The tasks are features of real repositories from DeepSWE, each with hidden tests. A harness gets a home, a TMPDIR and a clone of its own under /tmp.

To play it yourself you need a Mac with git, uv, npm and go, the programs `pi` and `claude`, and a file with what `claude setup-token` gives you, for --token. All that is fetched stands in BENCH_STORE,
which is ~/.cache/furb-bench/native.noindex when nothing names it:
  bench.py prepare furb,pi,claude --tasks ten && bench.py play 1 furb,pi,claude --tasks ten --furb <program> --root <its tree> --label <word> --token <file>
"""
import ast, base64, collections, concurrent.futures, contextlib, csv, datetime, fcntl, functools, gzip, http.client, http.server, importlib.util, io, itertools, json, math, os, pathlib, re, select, shutil, signal, socket, sqlite3, statistics, subprocess, sys, threading, time, tomllib, urllib.request
from compression import zstd

HOME = pathlib.Path.home()
STORE = pathlib.Path(os.environ.get("BENCH_STORE", HOME / ".cache/furb-bench/native.noindex")).resolve()  # its real path, since `walls` compares those. With this end Spotlight passes over it, whose reader took a core of 14 while a round ran
BASE, SPECS, ROOMS = STORE / "base", pathlib.Path(os.environ.get("BENCH_TASKS", STORE.parent / "deepswe/tasks")), pathlib.Path("/private/tmp/bench")
APPS, BOARD = STORE / "apps", pathlib.Path(__file__).resolve().with_name("board.json")
RUNS, CALLS = pathlib.Path(__file__).resolve().with_name("runs.jsonl"), STORE.parent / "calls.jsonl"
BOUND, LONGEST, SMOKED = float(os.environ.get("BENCH_BOUND", "10")), 1800, 180  # dollars, and the seconds of a task and of a smoke
FIVE = {  # what makes each task ready, after its clone. All of them were chosen before any run
  "httpx-streaming-json-iteration": "uv venv -q --seed --python 3.13 ../httpx-venv && ../httpx-venv/bin/python -m pip install -q -r requirements.txt",  # missed by furb, fx and opencode: the response is closed after a whole read, and stays open when a line in the middle is wrong
  "ts-pattern-match-each": "npm ci --include=dev --no-audit --no-fund --ignore-scripts",
  "awilix-async-container-initialization": "npm install --include=dev --no-audit --no-fund --ignore-scripts && git checkout -- package-lock.json",  # missed by furb, claude and pi: a scope that is initialized first also initializes what its parent holds
  "updo-policy-alerting": "go mod download && go build ./...",  # missed by five: a default is filled in where the program uses it, and the loaded config still shows 0. By furb: a target with one own field of a policy inherits none of the others, and the check that ends an outage counts as the first slow one
  "anko-typed-variable-bindings": "go build ./...",
}
TEN = {  # the first ten of DeepSWE, in the order of the SHA-256 of their names, that a Mac plays with git, uv, npm, pnpm and go alone and whose judge holds both ways, one for each repository
  "clack-async-autocomplete-options": "pnpm install --no-frozen-lockfile",  # missed by nearly all: a new fetch aborts the controller of the one before it, and does not only ignore its answer
  "fastapi-deprecation-response-headers": """uv venv -q --seed -p 3.13 ../fastapi-venv && UV_EXCLUDE_NEWER=2026-05-20T00:00:00Z uv pip install -q -p ../fastapi-venv/bin/python -e ".[all]" pytest pytest-timeout "pytest-xdist[psutil]" pytest-cov pytest-sugar "anyio[trio]" httpx "inline-snapshot[black]" dirty-equals orjson ujson python-multipart sqlmodel flask pyjwt "pwdlib[argon2]" a2wsgi pyyaml "strawberry-graphql<1" coverage sqlalchemy starlette==1.0.0""",  # missed by furb: a path that is not deprecated has no row in the counts, not one with 0, and the router that is nearest wins at each level
  "obsidian-linter-auto-table-of-contents": "pnpm install --ignore-scripts",  # solved by nobody: the TOC keeps `[[Obsidian]]` as it was written. The judge finds its cases by the title that a model gives the new rule, so take its share of hidden tests for nothing: `Auto TOC` counts as 0 of 41 and `Auto Table of Contents` as 37 for the same work
  "kombu-single-active-consumer-priority": """uv venv -q --seed -p 3.13 ../kombu-venv && uv pip install -q -p ../kombu-venv/bin/python -e ".[msgpack,yaml,redis,mongodb,sqs,zookeeper,sqlalchemy,pyro,consul,confluentkafka]" -r requirements/test.txt""",  # missed by furb: a consumer that takes the place of a lower one also logs an event `activated`. By furb and pi: the status of a queue with no single consumer is `None`
  "testem-bail-on-test-failure": "npm install --include=dev --no-audit --no-fund && npm install --no-save --no-audit --no-fund node@22",  # its yargs does not load in Node 26. Missed by furb: the warning on a wrong value holds the word `invalid`
  "psd-tools-blend-range-api": """uv venv -q --seed -p 3.13 ../psd-venv && uv pip install -q -p ../psd-venv/bin/python attrs typing_extensions "Pillow>=10.3.0" numpy "pytest<9" pytest-cov scipy scikit-image setuptools""",
  "etree-xml-diff-patch": "go mod download",  # the hidden diff_test.go takes the place of the one that a model wrote. When another test file of the model used a helper of that one, the older suite no longer builds: furb-etree-o2 passed all 52 new tests and lost the 15 older ones so
  "happy-dom-abort-pending-body-reads": "npm install --include=dev --ignore-scripts --no-audit --no-fund",  # its tests of `waitUntilComplete` end by the clock, other ones at each play of a busy machine
  "aiomonitor-task-snapshots-diff": "uv venv -q --seed -p 3.13 ../aiomonitor-venv && SETUPTOOLS_SCM_PRETEND_VERSION=0.7.1 uv pip install -q -p ../aiomonitor-venv/bin/python -e . pytest==8.3.3 pytest-asyncio==0.24.0 pytest-aiohttp==1.0.5 aioconsole==0.8.1 aiohttp==3.10.10 aiotools==1.7.0 attrs==24.2.0 setuptools",  # missed by furb, pi and furb-land: `/api/snapshot/: save(POST), list(GET)` means the paths /api/snapshot/save and /api/snapshot/list, and not two methods of /api/snapshot
  "task-task-graph-export": "go mod download",
}
SETS, TASKS = {"five": FIVE, "ten": TEN}, FIVE | TEN
T95 = (12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145)  # of Student, for two tasks up to all fifteen
MAKER = ("api.anthropic.com",)  # the hosts to which a model on a subscription may speak
MODELS = {"flash": ("deepseek/deepseek-v4.1-flash", "low"), "luna": ("gpt-6-luna", "medium"), "luna-xhigh": ("gpt-6-luna", "xhigh"), "haiku": ("claude-haiku-5-5", "medium"), "sonnet": ("claude-sonnet-5-6", "medium"), "opus": ("claude-opus-5-6", "medium"), "astra": ("gpt-6.3-astra", "medium")}
ROOMY = {"flash": (1048576, 393216), "luna": (272000, 128000)}  # what the model reads, and its longest reply
CANNOT = {  # who plays no round on a model, and why
  "flash": {"codex": "it asks by the Responses API alone, and the meter leads that to ChatGPT"},
  "luna": {"claude": "it asks no model but those of Claude", "bionic": "it signs in to no subscription: a model of another is an address with a key"},
  "sonnet": dict.fromkeys(("furb-land", "codex", "oppi", "fx", "opencode", "goose", "hermes", "bionic"), "the login of Claude goes only through the program of Claude, and it does not work that way"),
}
CHATGPT = {"luna", "luna-xhigh", "astra"}  # the models on a subscription of ChatGPT
CLAUDE = {"haiku", "sonnet", "opus"}  # three of one maker, weak to strong, by the login of Claude
for one in (ROOMY, CANNOT): one["luna-xhigh"] = one["astra"] = one["luna"]
CANNOT |= dict.fromkeys(CLAUDE, CANNOT["sonnet"])
HOSTS = ["deepinfra/fp8", "coreweave/fp8"]
LIST = {"flash": (0.2, 0.006, 0.6), "luna": (0.125, 0.01, 0.5), "haiku": (0.125, 0.01, 0.5), "sonnet": (2.5, 0.1, 10), "opus": (5, 0.2, 20), "astra": (10, 0.4, 40)}  # dollars for a million tokens: new, from the cache, written. What is new to Claude is written to its cache
LIST["luna-xhigh"] = LIST["luna"]
LARGE = {"haiku": (100_000, (0.625, 0.05, 2.5)), "astra": (272_000, (20, 0.8, 60))}  # above so many tokens in one request, it costs this
DEEPSWE = "git clone -q https://github.com/datacurve-ai/deep-swe.git {0} && git -C {0} checkout -q 0b9fabb"
INSTALL = {  # each harness that has no program for all of a Mac, into its own folder of APPS, as its makers give it, and for pi what lets it ask Claude on a subscription
  "pi": "git clone -q https://github.com/uael/pi-claude-session pi && git -C pi checkout -q f91be84",
  "codex": "mkdir codex && cd codex && npm init -y > /dev/null && npm install --no-audit --no-fund @openai/codex@0.180.0",
  "oppi": "git clone -q https://github.com/huggingface/oppi oppi && cd oppi && git checkout -q 94b1db2 && cd lock && npm ci --ignore-scripts --no-audit --no-fund",
  "hermes": "git clone -q --depth 1 --branch v1.1.0 https://github.com/NousResearch/hermes-agent hermes && cd hermes && uv sync -q --frozen --python 3.14",  # its wheel is for Nix alone
  "bionic": "mkdir bionic && curl -sfL https://llmster.lmstudio.ai/download/0.1.6-1-darwin-arm64.full.tar.gz | tar xz -C bionic",
}
SMOKE = "Put the word done into the file done.txt, make a new branch and commit it there."
AGAIN, FEW = "\n===== played again =====\n", 8  # what stands between two plays of a judge, and how many failed tests can be the work of a busy machine
ONE, LIVE = threading.Lock(), []  # LIVE is each run that this program holds


def sh(*words, **more): return subprocess.run([str(word) for word in words], capture_output=True, text=True, **more)
def constants(path, *names):
  """These constants of another program of this repository, which is not run for them."""
  return {one.targets[0].id: ast.literal_eval(one.value) for one in ast.parse((pathlib.Path(__file__).resolve().parents[2] / path).read_text()).body if isinstance(one, ast.Assign) and getattr(one.targets[0], "id", "") in names}


def ended(room):
  """Ends each process that stands in a room or whose words name a path there, such as a server that a harness left. One that ends can have started another a moment before, so it looks again."""
  if not room.is_relative_to(ROOMS): raise RuntimeError(f"{room} is no room of the bench")
  for _ in range(10):
    stands = {int(pid) for pid, at in re.findall(r"^p(\d+)\n(?:f.*\n)?n(.*)$", sh("lsof", "-w", "-a", "-d", "cwd", "-Fpn").stdout, re.M) if pathlib.Path(at).is_relative_to(room)}
    named = {int(pid) for pid, words in re.findall(r"^ *(\d+) (.*)$", sh("ps", "-axo", "pid=,command=").stdout, re.M) if re.search(rf"{re.escape(str(room))}(/|\s|$)", words)}
    if not (left := (stands | named) - {os.getpid()}): return
    for pid in left:
      with contextlib.suppress(ProcessLookupError, PermissionError): os.kill(pid, signal.SIGKILL)
    time.sleep(0.2)


def near(task, home, tmp, app=None):
  """The environment of a task: the same for each harness and for the judge. What a task needs, such as the pnpm that it names, stands in `base` with its version. pnpm 12 first installs again
  when somebody says `pnpm test`, and with no network it stands there for ever: `pnpm_config_verify_deps_before_run` turns that off."""
  venv = BASE / (task.split("-")[0] + "-venv")
  paths = [venv / "bin"] * venv.exists() + [f"{app}/node_modules/.bin"] * (app is not None and (app / "node_modules/node").exists()) + [BASE / "go/bin", BASE / "npm/bin", "/opt/homebrew/bin", HOME / ".local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"]
  return {**({"PYTHONPATH": f"{app}/src:{app}"} if app and venv.exists() else {}), "PATH": ":".join(map(str, paths)), "HOME": str(home), "TMPDIR": str(tmp), "LANG": "en_US.UTF-8", "USER": os.environ["USER"], "LOGNAME": os.environ["USER"], "SHELL": "/bin/bash",
    "GOPATH": str(BASE / "go"), "GOCACHE": str(app.parent / "gocache" if app else BASE / "gocache"), "GOFLAGS": "-modcacherw", "COREPACK_HOME": str(BASE / "corepack"), "pnpm_config_verify_deps_before_run": "false", **dict.fromkeys(("VITEST_MAX_WORKERS", "VITEST_MAX_FORKS", "VITEST_MAX_THREADS", "PYTEST_XDIST_AUTO_NUM_WORKERS"), "2"), "GOMAXPROCS": "4", "npm_config_update_notifier": "false", "GIT_AUTHOR_NAME": "dev", "GIT_AUTHOR_EMAIL": "dev@example.com", "GIT_COMMITTER_NAME": "dev", "GIT_COMMITTER_EMAIL": "dev@example.com"}


def clone(task, to):
  to.parent.mkdir(parents=True, exist_ok=True)
  sh("cp", "-cR", BASE / task, to, check=True)
  if (to / "go.mod").exists(): cached(to.parent)


def cached(room):
  """The cache of Go for one room, begun as `prepare` left it and gone with the room. Go keys what it builds by the folder too and bounds no size, so one cache for all rooms grew to 38 GB in two days."""
  sh("cp", "-cR", BASE / "gocache", room / "gocache", check=True)


# The judge

def played(task, patch, at):
  """What the hidden tests say of a patch at one play, by the judge of the task itself, whose paths alone are moved. When known cases are missing, compare the versions of the test tools first:
  pytest 9 names a case of bytes in another way than pytest 8, which lost 192 of 979 cases of one task."""
  shutil.rmtree(at, ignore_errors=True); clone(task, at / "app")
  for part in ("home", "tmp", "logs/verifier", "logs/artifacts"): (at / part).mkdir(parents=True)
  shutil.copytree(SPECS / task / "tests", at / "tests")
  for path in (at / "tests").iterdir():
    text = path.read_text(errors="surrogateescape")
    if path.name in ("test.sh", "test.patch", "config.json"):
      text = re.sub(r"(?<![\w.}/])/(app|logs|tests)(?=[/\s\"';:)]|$)", rf"{at}/\1", text, flags=re.M); text = re.sub(r"/opt/(jest-)?ctrf\b", str(BASE / f"ctrf-{task}"), text)
    path.write_text(text, errors="surrogateescape")
  (at / "logs/artifacts/model.patch").write_bytes(patch)
  env = near(task, at / "home", at / "tmp", at / "app") | {"APP_DIR": str(at / "app"), "TESTS_DIR": str(at / "tests"), "VERIFIER_DIR": str(at / "logs/verifier"), "ARTIFACTS_DIR": str(at / "logs/artifacts"),
    "PYTEST_TIMEOUT": "200"}  # over the 20 s of a repository: at a load of 200 its untouched tests ran into them too, and so did two patches that passed each test that was hidden
  try: said = subprocess.run(["bash", str(at / "tests/test.sh")], cwd=at / "app", env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=3600).stdout
  except subprocess.TimeoutExpired as slow: said = (slow.stdout or b"") + b"\nthe judge took more than 3600 s"
  (at / "said.txt").write_bytes(said)
  got = at / "logs/verifier/reward.json"
  if not got.exists(): raise RuntimeError(f"the judge of {task} gave no verdict: {said[-600:].decode(errors='replace')}")
  return json.loads(got.read_text())


def lost(said):
  """The tests that failed at each play of a judge. None when its words name fewer than it counted, as when a patch does not apply."""
  plays = [({*re.findall(r"✗ \[([fp]2p)\] (.*)", part)}, sum(map(int, re.findall(r"[FP]2P \d+/\d+ pass (\d+) fail", part)))) for part in said.split(AGAIN)]
  return set.intersection(*[names for names, count in plays if len(names) == count]) if len(plays[0][0]) == plays[0][1] else None


def settled(got, said):
  """A verdict with the tests that failed at each play, once there was more than one."""
  if AGAIN not in said or (gone := lost(said)) is None: return got
  return got | {f"{kind}_passed": got[f"{kind}_total"] - sum(one == kind for one, _ in gone) for kind in ("f2p", "p2p")} | {"reward": int(not gone), "plays": said.count(AGAIN) + 1}


def judge(task, patch, at):
  """The verdict on a patch. One that fails a few tests is played up to three times, and a test counts as failed when it failed each time: at a load of 200 a run that had held failed two to four of
  165 tests at each play, other ones each time, and so did the known solution."""
  got = played(task, patch, at); said = (at / "said.txt").read_text(errors="replace")
  if 0 < len(lost(said) or ()) <= FEW:
    while lost(said) and said.count(AGAIN) < 2: played(task, patch, at); said += AGAIN + (at / "said.txt").read_text(errors="replace")
    (at / "said.txt").write_text(said)
  return settled(got, said)


def prepare(harnesses=""):
  def ready(task):
    app, meta = BASE / task, tomllib.loads((SPECS / task / "task.toml").read_text())["metadata"]
    if not (app / ".git/ready").exists():
      done = sh("bash", "-ec", f"""rm -rf {app}; mkdir -p {app}; cd {app}
git init -q -b main; git fetch -q --depth 1 {meta["repository_url"]} {meta["base_commit_hash"]}; git checkout -q -B main FETCH_HEAD; rm -f .git/FETCH_HEAD
git config core.hooksPath /dev/null; {TASKS[task]}; git ls-files -o --exclude-standard >> .git/info/exclude; git checkout -q -- .; touch .git/ready""", env=near(task, HOME, "/tmp"))
      if done.returncode: raise RuntimeError(f"{task}: {done.stderr[-800:]}")
    if (app / "go.mod").exists(): sh("go", "test", "-run", "^$", "./...", cwd=app, env=near(task, HOME, "/tmp"))  # so no first run pays for what all rooms share
    ctrf = BASE / f"ctrf-{task}"
    if "/opt/" in (image := (SPECS / task / "environment/Dockerfile").read_text()) and not (ctrf / "node_modules").exists():
      ctrf.mkdir(parents=True, exist_ok=True); sh("npm", "install", "--no-audit", "--no-fund", *dict.fromkeys(re.findall(r"\b(?:jest|mocha)-[\w-]+@[\d.]+", image)), cwd=ctrf, check=True)
    right = judge(task, (SPECS / task / "solution/solution.patch").read_bytes(), ROOMS / "judge" / f"{task}-right")
    wrong = judge(task, b"", ROOMS / "judge" / f"{task}-wrong")
    return task, right, wrong
  BASE.mkdir(parents=True, exist_ok=True)
  if not SPECS.exists(): sh("bash", "-ec", DEEPSWE.format(SPECS.parent), check=True)
  for tool in ("github.com/ctrf-io/go-ctrf-json-reporter/cmd/go-ctrf-json-reporter@v0.1.0", "golang.org/x/tools/cmd/goyacc@v0.42.0"):
    if not (BASE / "go/bin" / tool.split("@")[0].split("/")[-1]).exists(): sh("go", "install", tool, env=near("", HOME, "/tmp"), check=True)
  APPS.mkdir(parents=True, exist_ok=True)
  for name, words in INSTALL.items():
    if name in (harnesses or name).split(",") and not (APPS / name).exists(): sh("bash", "-ec", words, cwd=APPS, check=True)
  for tool in ("junit-to-ctrf@0.0.14", "corepack@0.34.7"):  # corepack holds the pnpm that a task names, for a room with no network
    if not (BASE / "npm/bin" / tool.split("@")[0]).exists(): sh("npm", "install", "-g", "--prefix", BASE / "npm", tool, check=True)
  with concurrent.futures.ThreadPoolExecutor(3) as side: found = [*side.map(ready, asked() if given["tasks"] else TASKS)]
  for task, right, wrong in found:
    fits = right["reward"] == 1 and wrong["reward"] == 0
    print("holds" if fits else "BROKEN", task, "solution", [right[k] for k in ("f2p_passed", "f2p_total", "p2p_passed", "p2p_total")], "no change", [wrong[k] for k in ("f2p_passed", "f2p_total", "p2p_passed", "p2p_total")])
  sys.exit(any(right["reward"] != 1 or wrong["reward"] for _, right, wrong in found))


# The meter

class Meter(http.server.BaseHTTPRequestHandler):
  """Stands between each harness and OpenRouter. It holds the key, asks the same model of each harness and counts what each call used.
  A server of ChatGPT names no type of what it sends, and Pi and oppi pack what they ask as zstd: so each answer goes on as `text/event-stream`, and what comes is unpacked."""
  protocol_version, flying, ended, key = "HTTP/1.1", 0, set(), ""

  def log_message(self, *_): pass

  def plain(self, status, value):
    text = json.dumps(value).encode()
    self.send_response(status); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(text))); self.end_headers(); self.wfile.write(text)

  def do_GET(self):
    name, _, *rest = MODELS[given["model"]][0], *self.path.split("?")[0].strip("/").split("/")[1:]; most, long = ROOMY[given["model"]]
    if "/".join(rest[-2:]) == "codex/models": return self.plain(200, {"models": [one for one in catalog() if one["slug"] == name] if _.startswith("codex-") else [listing()]})
    self.plain(200, {"object": "list", "data": [{"id": name, "object": "model", "name": name, "context_length": most, "supported_parameters": ["reasoning", "tools", "max_tokens"], "architecture": {"input_modalities": ["text", "image"], "output_modalities": ["text"]}, "top_provider": {"context_length": most, "max_completion_tokens": long}}]})

  def do_POST(self):
    raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
    _, run, *rest = self.path.split("?")[0].strip("/").split("/"); rest = "/".join(rest)
    row = {"trial": run, "t": round(time.time(), 2), "path": rest}
    if run in Meter.ended: return self.plain(410, {"error": {"message": "this run has ended", "code": 410}})
    if rest not in (("v1/responses", "codex/responses", "backend-api/codex/responses") if given["model"] in CHATGPT else ("v1/chat/completions", "rc/v1/chat/completions", "v1/messages")): note(CALLS, {**row, "status": 404}); return self.plain(404, {"error": {"message": f"no {rest} here", "code": 404}})
    with ONE:
      if spent() + Meter.flying * 0.05 >= BOUND: return self.plain(402, {"error": {"message": "the bound of dollars of the bench is reached", "code": 402}})
      Meter.flying += 1
    try:
      try: body = json.loads({"zstd": zstd.decompress, "gzip": gzip.decompress}.get(self.headers.get("Content-Encoding"), bytes)(raw))
      except Exception as fault: note(CALLS, {**row, "status": 400, "error": f"unread: {type(fault).__name__}: {fault}"[:400]}); return self.plain(400, {"error": {"message": f"the meter cannot read this request: {fault}", "code": 400}})
      self.ask(body, row, rest)
    finally:
      with ONE: Meter.flying -= 1

  def ask(self, body, row, rest):
    kept = STORE / "bodies" / row["trial"]; kept.mkdir(parents=True, exist_ok=True)
    for name in ["first"] * (not (kept / "first.json.gz").exists()) + ["last"]: (kept / f"{name}.json.gz").write_bytes(gzip.compress(json.dumps(body).encode(), 3))
    name, effort = MODELS[given["model"]]; claude, whole_answer = rest == "v1/messages", not body.get("stream")
    row["asked"] = {"messages": len(body.get("messages") or []), "tools": len(body.get("tools") or []), "effort": body.get("reasoning_effort") or body.get("reasoning") or body.get("output_config") or body.get("thinking")}
    if row["trial"].startswith("codex-"): body, host, path, heads = asked_by_codex(body, self.headers, name, effort)
    elif given["model"] in CHATGPT: body, host, path, heads = from_others(body, row["trial"], name, effort)
    else:
      for part in ("reasoning_effort", "stream_options", "models", "route", "plugins", "transforms", "context_management", "betas"): body.pop(part, None)
      body.update(model=name, provider={"order": HOSTS, "allow_fallbacks": False})
      body.update({"thinking": {"type": "adaptive"}, "output_config": {"effort": effort}} if claude else {"reasoning": {"effort": effort}, "usage": {"include": True}})
      host, path, heads = "openrouter.ai", "/api/v1/" + ("messages" if claude else "chat/completions"), {"Authorization": "Bearer " + Meter.key, "anthropic-version": "2023-06-01", "X-Title": "furb bench"}
    began, used, sent, head, items = time.time(), {}, False, None, []
    up = http.client.HTTPSConnection(host, timeout=600)
    try:
      up.request("POST", path, json.dumps(body), {**heads, "Content-Type": "application/json"})
      answer = up.getresponse(); row["status"], kind = answer.status, answer.getheader("Content-Type") or "application/json"
      if answer.status != 200 or not body.get("stream"):
        data = answer.read(); got = json.loads(data) if data.strip().startswith(b"{") else {}; used = got.get("usage") or {}
        if got.get("error") or answer.status != 200: row["error"] = data[:400].decode(errors="replace")
        self.send_response(answer.status); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(data)))
        for one in ("Retry-After", "X-RateLimit-Reset"):
          if answer.getheader(one): self.send_header(one, answer.getheader(one))
        self.end_headers(); sent = True; self.wfile.write(data)
      else:
        whole_answer = whole_answer and given["model"] in CHATGPT  # that server gives no answer but as a stream, and some ask for one in a piece
        if not whole_answer: self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Connection", "close"); self.end_headers(); sent = self.close_connection = True
        for line in answer:
          if line.startswith(b"data:") and line[5:].strip() not in (b"", b"[DONE]"):
            event = json.loads(line[5:]); head = head or time.time(); row["id"] = row.get("id") or event.get("id") or (event.get("message") or {}).get("id")
            used = {**used, **((event.get("message") or {}).get("usage") or {}), **(event.get("usage") or {})}
            if (last := event.get("response") or {}).get("id"): row["id"], used = last["id"], last.get("usage") or used
            if event.get("type") == "response.output_item.done": items.append(event["item"])
            if event.get("type") in ("response.failed", "response.incomplete"): row["error"] = json.dumps(last.get("error") or last.get("incomplete_details"))[:400]
            if whole_answer and event.get("type") in ("response.completed", "response.failed", "response.incomplete"): self.plain(200, {**last, "output": last.get("output") or items}); sent = True
            if event.get("error"): row["error"] = json.dumps(event["error"])[:400]
            for choice in event.get("choices") or []:
              row["finish"] = choice.get("finish_reason") or row.get("finish"); delta = choice.get("delta") or {}
              if rest[:3] == "rc/" and delta.keys() & {"reasoning", "reasoning_details"}:  # fx sends each fragment of a thought back, unless it comes as one text
                delta.pop("reasoning_details", None); text = delta.pop("reasoning", None)
                if text: delta["reasoning_content"] = text
            if rest[:3] == "rc/": line = b"data: " + json.dumps(event).encode() + b"\n"
          if whole_answer: continue
          self.wfile.write(line)
          if line == b"\n": self.wfile.flush()
    except (BrokenPipeError, ConnectionResetError): row["left"] = True
    except Exception as fault:
      row["error"] = f"{type(fault).__name__}: {fault}"[:400]; row.setdefault("status", 599)
      if not sent: self.plain(502, {"error": {"message": f"{host} does not answer: {fault}", "code": 502}})
    finally: up.close()
    took = time.time() - began
    if given["model"] == "flash" and not (used.get("prompt_tokens") or used.get("output_tokens")) and row.get("id"): used = billed(row["id"])
    if "input_tokens_details" in used: used = {"prompt_tokens": used["input_tokens"], "prompt_tokens_details": used["input_tokens_details"], "completion_tokens": used["output_tokens"], "completion_tokens_details": used.get("output_tokens_details")}
    read = (used.get("prompt_tokens_details") or {}).get("cached_tokens") or used.get("cache_read_input_tokens") or 0
    whole = used.get("prompt_tokens") or (used.get("input_tokens") or 0) + read + (used.get("cache_creation_input_tokens") or 0)
    out = used.get("completion_tokens") or used.get("output_tokens") or 0
    note(CALLS, {**row, "s": round(took, 2), "first_s": head and round(head - began, 2), "input": whole, "cached": read, "output": out, "thought": (used.get("completion_tokens_details") or {}).get("reasoning_tokens"), "usd": used.get("cost") or price(given["model"], whole, read, out), "list_usd": price(given["model"], whole, read, out)})


@functools.cache
def kit():
  """kits/codex as it stands when a round begins: it was read anew at each call, and a line that somebody was writing there dropped four calls of a round."""
  own = importlib.util.spec_from_file_location("codex", pathlib.Path(__file__).resolve().parents[2] / "kits/codex/codex.py"); one = importlib.util.module_from_spec(own); own.loader.exec_module(one); return one


@functools.cache
def catalog():
  """The models as the server of ChatGPT lists them. Codex takes from there what it tells a model and which tools it gives it, so a line of our own would play another Codex."""
  with ONE: heads = kit().heads(kit().credential(str(pathlib.Path(given["login"]).expanduser())))
  with urllib.request.urlopen(urllib.request.Request("https://chatgpt.com/backend-api/codex/models?client_version=" + sh(*VERSION["codex"]).stdout.split()[-1], headers=heads), timeout=60) as said: return json.load(said)["models"]


def asked_by_codex(body, heads, name, effort):
  """What Codex asks, as it stands: this server is its own, so only the model, the effort and the search of the web are ours. Its words beside the request go along, but for its login."""
  with ONE: own = kit().heads(kit().credential(str(pathlib.Path(given["login"]).expanduser())))
  tools = [one for one in body.get("tools") or [] if "web_search" not in one.get("type", "")]
  asks = {**body, **({"tools": tools} if "tools" in body else {}), "model": name, "reasoning": {**(body.get("reasoning") or {}), "effort": effort}}; asks.pop("service_tier", None)
  beside = {key: value for key, value in heads.items() if key.lower().startswith(("x-codex", "x-openai", "openai-", "session", "thread", "originator", "user-agent", "version", "x-client", "accept")) and key.lower() != "accept-encoding"}
  return asks, "chatgpt.com", "/backend-api/codex/responses", {**beside, **{key: value for key, value in own.items() if key.lower() in ("authorization", "chatgpt-account-id")}}


def from_others(body, run, name, effort):
  """What a harness asks of a model of ChatGPT, as the server of its subscription takes it: with the login that kits/codex holds, no web search, and nothing kept there. No harness sees the login."""
  said = body["input"] if isinstance(body["input"], list) else [{"role": "user", "content": [{"type": "input_text", "text": body["input"]}]}]
  said = [{key: value for key, value in {**item, **({"role": "developer"} if item.get("role") == "system" else {})}.items() if key != "id"} for item in said if item.get("type") != "item_reference" and (item.get("type") != "reasoning" or item.get("encrypted_content"))]
  asks = {key: body[key] for key in ("instructions", "tools", "tool_choice", "parallel_tool_calls", "text", "prompt_cache_key") if body.get(key) is not None}
  if "tools" in asks: asks["tools"] = [one for one in asks["tools"] if one["type"] in ("function", "custom", "namespace", "local_shell", "tool_search")]
  asks = {"instructions": "Do the task.", "prompt_cache_key": run, **asks, "model": name, "input": said, "store": False, "stream": True, "include": ["reasoning.encrypted_content"], "reasoning": {"effort": effort, "summary": "auto"}}
  with ONE: heads = kit().heads(kit().credential(str(pathlib.Path(given["login"]).expanduser())))
  return asks, "chatgpt.com", "/backend-api/codex/responses", {**heads, "session-id": asks["prompt_cache_key"], "openai-beta": "responses=experimental", "Accept": "text/event-stream"}


def listing():
  """The model as the list of a subscription of ChatGPT names it."""
  name, most = MODELS[given["model"]][0], ROOMY[given["model"]][0]
  return {"slug": name, "visibility": "list", "display_name": name, "context_window": most, "max_context_window": most, "supported_in_api": True, "supported_reasoning_levels": [{"effort": one, "description": one} for one in ("low", "medium", "high")], "default_reasoning_level": "medium", "input_modalities": ["text", "image"]}
def seeming():
  """A login of ChatGPT that leads nowhere, for a harness that wants one: the meter holds the real one."""
  part = lambda value: base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")
  return ".".join([part({"alg": "none"}), part({"exp": 4102444800, "https://api.openai.com/auth": {"chatgpt_account_id": "bench", "chatgpt_plan_type": "plus"}}), "bench"])


class Door(http.server.BaseHTTPRequestHandler):
  """The one way out of a room whose model is on a subscription. It leads to the hosts of its maker and refuses each other, so no published solution comes in."""
  protocol_version = "HTTP/1.1"

  def log_message(self, *_): pass

  def do_CONNECT(self):
    host, run = self.path.rpartition(":")[0], base64.b64decode((self.headers.get("Proxy-Authorization") or " ").split(" ")[1]).decode().partition(":")[0]
    row = {"trial": run, "t": round(time.time(), 2), "host": host}
    if host not in MAKER: note(STORE / "door.jsonl", {**row, "open": False}); return self.send_error(403, "this room is closed")
    try: up = socket.create_connection((host, 443), timeout=60)
    except OSError as fault: note(STORE / "door.jsonl", {**row, "error": f"{type(fault).__name__}: {fault}"}); return self.send_error(502, "the host does not answer")
    note(STORE / "door.jsonl", {**row, "open": True})
    with up:
      self.send_response(200, "Connection established"); self.end_headers(); self.close_connection = True
      other = {self.connection: up, up: self.connection}
      while ready := select.select([*other], [], [], LONGEST)[0]:
        for one in ready:
          try: data = one.recv(65536); other[one].sendall(data)
          except OSError: return
          if not data: return


def rate(model, whole): return LARGE[model][1] if model in LARGE and whole > LARGE[model][0] else LIST[model]

def price(model, whole, read, out): new, kept, wrote = rate(model, whole); return round(((whole - read) * new + read * kept + out * wrote) / 1e6, 7)


def billed(name):
  """What OpenRouter billed for a call whose end never came."""
  for pause in (1, 2, 4, 8):
    time.sleep(pause)
    up = http.client.HTTPSConnection("openrouter.ai", timeout=30)
    try:
      up.request("GET", "/api/v1/generation?id=" + name, headers={"Authorization": "Bearer " + Meter.key}); answer = up.getresponse(); data = answer.read()
      if answer.status == 200:
        got = json.loads(data)["data"]
        return {"prompt_tokens": got.get("native_tokens_prompt") or 0, "completion_tokens": got.get("native_tokens_completion") or 0, "cost": got.get("total_cost"), "prompt_tokens_details": {"cached_tokens": got.get("native_tokens_cached")}}
    except (OSError, ValueError, KeyError, http.client.HTTPException): pass
    finally: up.close()
  return {}


def lines(path): return [json.loads(line) for line in open(path)] if path.exists() else []
def spent():
  """The dollars of the bench on this machine since it began: what OpenRouter billed for each call, and the list price of each run on a subscription. A run of somebody else, whose line stands in runs.jsonl too, left no folder here."""
  return sum(row.get("usd") or 0 for row in lines(CALLS)) + sum((row.get("usd") or 0) + (row.get("after_usd") or 0) + row.get("again", {}).get("usd", 0) for row in lines(RUNS) if row["model"] in CLAUDE and (STORE / "runs" / row["run"]).exists())
def note(path, row):
  with ONE, open(path, "a") as file: fcntl.flock(file, fcntl.LOCK_EX); file.write(json.dumps(row) + "\n")


# The harnesses. Each takes the run, and gives its command and what its environment needs beside that of the task

def put(path, value):
  path.parent.mkdir(parents=True, exist_ok=True); path.write_text(value if isinstance(value, str) else json.dumps(value, indent=1))


def claude(run):
  env = {"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "DISABLE_AUTOUPDATER": "1"}
  if run.model == "flash": env |= {"ANTHROPIC_BASE_URL": run.url, "ANTHROPIC_AUTH_TOKEN": "bench", **{f"ANTHROPIC_DEFAULT_{kind}_MODEL": run.name for kind in ("OPUS", "SONNET", "HAIKU", "FABLE")}}
  else: env["CLAUDE_CODE_OAUTH_TOKEN"] = run.token
  put(run.home / ".claude.json", {"hasCompletedOnboarding": True, "bypassPermissionsModeAccepted": True})
  return ["claude", "-p", "--model", run.name, "--effort", run.effort, "--dangerously-skip-permissions", "--", run.text], env


def pi(run, program="pi"):
  if run.model in CLAUDE: return ["pi", "-p", "--no-extensions", "-e", str(APPS / "pi"), "--model", f"claude-session/{run.name}", "--thinking", run.effort, "--", run.text], {"CLAUDE_CODE_OAUTH_TOKEN": run.token, "PI_SKIP_VERSION_CHECK": "1"}
  if run.model in CHATGPT:
    put(run.home / ".pi/agent/auth.json", {"openai-codex": {"type": "oauth", "access": seeming(), "refresh": "bench", "expires": 4102444800000, "accountId": "bench"}}); put(run.home / ".pi/agent/settings.json", {"transport": "sse"})
    put(run.home / ".pi/agent/models.json", {"providers": {"openai-codex": {"baseUrl": run.url, "models": [{"id": run.name, "reasoning": True, "input": ["text", "image"], "contextWindow": run.window, "maxTokens": run.longest}]}}})
    return [program, "-p", "--model", f"openai-codex/{run.name}", "--thinking", run.effort, "--", run.text], {"PI_SKIP_VERSION_CHECK": "1"}
  put(run.home / ".pi/agent/models.json", {"providers": {"bench": {"baseUrl": run.url + "/v1", "api": "openai-completions", "apiKey": "bench", "models": [{"id": run.name, "reasoning": True, "input": ["text", "image"], "contextWindow": run.window, "maxTokens": run.longest, "compat": {"supportsDeveloperRole": False, "supportsReasoningEffort": True}}]}}})
  return [program, "-p", "--model", f"bench/{run.name}", "--thinking", run.effort, "--", run.text], {"PI_SKIP_VERSION_CHECK": "1"}


def codex(run):
  """Its own provider with another address speaks by a socket first and names ChatGPT as its host, so the meter stands as a provider that takes the login of ChatGPT. Its sandbox cannot begin within that of `walls`."""
  put(run.home / ".codex/auth.json", {"auth_mode": "chatgpt", "OPENAI_API_KEY": None, "tokens": {"id_token": seeming(), "access_token": seeming(), "refresh_token": "bench", "account_id": "bench"}, "last_refresh": "2099-01-01T00:00:00Z"})
  put(run.home / ".codex/config.toml", f'''model = "{run.name}"
model_reasoning_effort = "{run.effort}"
model_provider = "bench"
web_search = "disabled"
check_for_update_on_startup = false
[model_providers.bench]
name = "OpenAI"
base_url = "{run.url}/codex"
wire_api = "responses"
requires_openai_auth = true
supports_websockets = false
[analytics]
enabled = false
''')
  return [str(APPS / "codex/node_modules/.bin/codex"), "exec", "--dangerously-bypass-approvals-and-sandbox", "--", run.text], {"CODEX_HOME": str(run.home / ".codex")}


def oppi(run):
  """Pi 1.2.0 from its own lock with one extension, and not the Pi of this machine."""
  return pi(run, str(APPS / "oppi/bin/oppi"))


def opencode(run):
  put(run.home / ".config/opencode/opencode.json", {"providers": {"huggingface": {"name": "bench", "package": "@opencode/ai/providers/openai" + "-compatible" * (run.model == "flash"), "env": ["BENCH_KEY"], "settings": {"baseURL": run.url + "/v1"}, "models": {run.name: {"settings": {"reasoningEffort": run.effort}, "limit": {"context": run.window, "output": run.longest}, "capabilities": {"input": ["text", "image"]}}}}},
    "permissions": [{"action": "experimental_image_generate", "resource": "*", "effect": "deny"}], "websearch": False})
  return [str(HOME / ".opencode/bin/opencode"), "run", "--standalone", f"--model=huggingface/{run.name}", "--auto", "--", run.text], {"BENCH_KEY": "bench"}


def fx(run):
  put(run.home / ".fx/settings.json", {"provider": "bench", "providers": {"bench": {"protocol": "openai-chat-completions" if run.model == "flash" else "openai-responses", "base_url": run.url + "/rc/v1" if run.model == "flash" else run.url + "/v1", "auth": {"type": "bearer", "env": "BENCH_KEY"}, "model_metadata": {run.name: {"context_window": run.window, "supports_tool_use": True, "supports_vision": True}}}}, "models": {"bench": run.name}, "effort": run.effort})
  return [str(STORE / "bin/fx"), "ask", "--yolo", "--json", "--", run.text], {"BENCH_KEY": "bench", "FX_PROVIDER": "bench", "FX_MODEL": run.name, "FX_AUTO_UPGRADE": "0", "FX_SOUND": "0"}


def goose(run):
  """With an address of its own it asks `/chat/completions` of each model whose name it does not know, unless `base_path` ends with `responses`."""
  put(run.home / ".config/goose/custom_providers/bench.json", {"name": "bench", "engine": "openai", "display_name": "bench", "api_key_env": "BENCH_KEY", "base_url": run.url + "/v1", **({} if run.model == "flash" else {"base_path": f"t/{run.id}/v1/responses"}), "models": [{"name": run.name, "supports_vision": True}], "dynamic_models": False, "requires_auth": True})
  return [str(STORE / "bin/goose"), "run", f"--text={run.text}"], {"BENCH_KEY": "bench", "GOOSE_PROVIDER": "bench", "GOOSE_MODEL": run.name, "GOOSE_MODE": "auto", "GOOSE_DISABLE_KEYRING": "1", "GOOSE_CONTEXT_LIMIT": str(run.window), "GOOSE_MAX_TOKENS": str(run.longest), "GOOSE_THINKING_EFFORT": run.effort, "GOOSE_TELEMETRY_OFF": "1"}


def hermes(run):
  """Its wheel is refused outside of Nix, so it runs from its repository. Only a provider of `custom_providers`, asked for as `custom:<name>`, may ask by `codex_responses`: a plain `custom` says 404.
  Its gateway leaves the process group and ends by itself 600 s later."""
  own = "custom:bench"; put(run.home / ".hermes/config.yaml", {"custom_providers": [{"name": "bench", "base_url": run.url + "/v1", "api_key": "bench", "api_mode": "chat_completions" if run.model == "flash" else "codex_responses", "models": {run.name: {"context_length": run.window}}}], "model": {"default": run.name, "provider": own, "context_length": run.window, "supports_vision": True}, "agent": {"disabled_toolsets": ["web", "browser"]}})
  start = '"$0" gateway run --quiet --idle-exit --sessions-only & for ((n = 0; n < 300; n++)); do grep -qs "Press Ctrl" "$HERMES_HOME/logs/gateway.log" && break; sleep 1; done; exec "$0" "$@"'  # its chat waits 90 s for its gateway, and no longer
  return ["bash", "-c", start, str(APPS / "hermes/.venv/bin/hermes"), "--yolo", "chat", "-Q", "--model", run.name, "--provider", own, "--reasoning", run.effort, "-q", run.text], {"HERMES_HOME": str(run.home / ".hermes")}


def bionic(run):
  """The agent of LM Studio, by `llmster`, its server without a window, which has a build for macOS though the public board names Linux alone. A setting opens the door that `launch` takes."""
  at = run.home / ".lmstudio"; put(run.home / ".lmstudio-home-pointer", str(at)); chosen = {"type": "externalApi", "model": "bench"}
  put(at / ".internal/settings.json", {"updates": {"automaticDownloadsEnabled": False}, "developer": {"betaDangerouslyEnableAgentControlAPI": True}, "agent": {"rootModelSpecifier": chosen, "webSearchEnabled": False, "explorationSubagentEnabled": True}})
  put(at / "apps/bionic/external-api-models.json", {"CONSENT": True, "models": {"bench": {"enabled": True, "apiStyle": "chatCompletions", "baseUrl": run.url + "/v1", "apiKey": "bench", "model": run.name, "maxContextLength": run.window, "maxOutputTokens": run.longest, "vision": True, "reasoningLevels": {run.effort: run.effort}}}})
  put(run.room / "asked.json", {"prompt": run.text, "model": chosen, "workingDirectory": str(run.room / "app"), "reasoningLevel": run.effort, "dangerouslyBypassPermissions": True, "unknownErrorRetry": 5})
  return [sys.executable, "-I", __file__, "launch", str(APPS / "bionic"), str(run.room)], {}


def launch(app, room):
  """Bionic has no command for one task: start its server, ask what asked.json holds at its public door, and wait for the end."""
  at = pathlib.Path(room, "home/.lmstudio/.internal"); server = subprocess.Popen([f"{app}/llmster"], cwd=app, stdin=subprocess.DEVNULL)
  for _ in range(180):
    try: port, secret = json.loads((at / "http-server.json").read_text())["port"], (at / "read-challenge").read_text().strip(); break
    except (OSError, ValueError, KeyError): time.sleep(1)
    if server.poll() is not None: sys.exit("the server of Bionic ended before its door was open")
  else: sys.exit("the server of Bionic opened no door in 180 s")
  door, end = http.client.HTTPConnection("127.0.0.1", port), {}
  door.request("POST", "/beta/agent/launch", pathlib.Path(room, "asked.json").read_bytes(), {"Content-Type": "application/json", "Authorization": f"Bearer {secret}"})
  for line in door.getresponse():
    if line.strip(): print(line.decode().rstrip(), flush=True); one = json.loads(line); end = one if one.get("type") == "end" else end
  server.terminate(); sys.exit(not end or bool(end.get("agentError")))


def furb_land(run):
  """The older furb. It asks for its reply as plain text, and on luna-xhigh it ended four of its first five tasks within 35 s with a sentence of what it was about to do as its answer.
  That is its own way with this model, so these runs count."""
  if run.model in CHATGPT:
    put(run.home / ".config/furb/config.json", {"providers": {"codex": True, "claude": False}}); put(run.home / ".config/furb/auth/codex.json", {"access": seeming(), "refresh": "bench", "expires": 4102444800000, "account": "bench"})
    put(run.home / ".config/furb/auth/codex.models.json", {"account": "bench", "fetched": 4102444800000, "models": [listing()]})  # with no list of its own it waits for ever and says nothing
    return [str(STORE / "bin/furb-land"), "prompt", "--model", f"codex:{run.name}/{run.effort}", run.text], {"FURB_CONFIG_DIR": str(run.home / ".config/furb"), "FURB_HOME": str(run.home / ".furb"), "FURB_OPENAI_URL": run.url}
  put(run.home / ".config/furb/config.json", {"providers": {"bench": {"protocol": "chat", "url": run.url + "/v1", "key": "bench", "models": {run.name: {"window": run.window, "output": run.longest, "reasoning": True, "images": True, "efforts": ["low", "medium", "high"]}}}}})
  return [str(STORE / "bin/furb-land"), "prompt", "--model", f"bench:{run.name}/{run.effort}", run.text], {"FURB_CONFIG_DIR": str(run.home / ".config/furb"), "FURB_HOME": str(run.home / ".furb")}


def furb(run):
  env = {"FURB_HOME": str(run.home / "furb"), "FURB_ROOT": given["root"], "FURB_INTERPRETER": str(HOME / ".cache/furb-v2/interpreter")}
  if run.model == "flash": put(run.home / "furb/furb.toml", f'model = "bench/{run.name}/{run.effort}"\n[[kits.openai.services]]\nname = "bench"\nurl = "{run.url}/v1"\nwindow = {run.window}\n')
  elif run.model in CHATGPT: env["FURB_OPENAI_URL"] = run.url; put(run.home / ".config/furb/auth/codex.json", {"access": seeming(), "refresh": "", "expires": 4102444800000, "account": "bench"}); put(run.home / "furb/furb.toml", f'model = "codex/{run.name}/{run.effort}"\n')
  else: put(run.room / "token", run.token); put(run.home / "furb/furb.toml", f'model = "{run.model}/{run.effort}"\n[[kits.claude.accounts]]\nname = "main"\ntoken = {{ file = "{run.room}/token" }}\n')
  return [given["furb"], "run", run.text], env


def furb_lean(run):
  """furb with those kits alone whose power pi has too, to see what the others cost and bring. Nobody who installs furb gets this one, so it has a row of its own and never stands for furb.
  In 85 runs of furb the only verbs of a kit that a model called more than twice were skill() and fork(), and the texts of all kits were a fifth of the first request."""
  words, env = furb(run); at = run.home / "furb/furb.toml"; off = sorted({path.parent.name for path in pathlib.Path(given["root"], "kits").glob("*/kit.toml")} - {*LEAN})
  put(at, at.read_text() + "".join(f"[kits.{name}]\non = false\n" for name in off)); return words, env


OURS, LEAN = ("furb", "furb-lean"), ("claude", "codex", "openai", "memory", "skills", "compact", "sight")  # a login, the rules of a folder, skills, a compaction and images
HARNESSES = {one.__name__.replace("_", "-"): one for one in (furb, furb_lean, furb_land, claude, pi, codex, oppi, fx, opencode, goose, hermes, bionic)}
VERSION = {  # what says the version of each. furb is the name of its tree
  "furb-land": [STORE / "bin/furb-land", "--version"], "claude": ["claude", "--version"], "pi": ["pi", "--version"], "codex": [APPS / "codex/node_modules/.bin/codex", "--version"], "oppi": ["git", "-C", APPS / "oppi", "log", "-1", "--format=0.1.0 of %h on Pi 1.2.0"], "fx": [STORE / "bin/fx", "--version"],
  "opencode": [HOME / ".opencode/bin/opencode", "--version"], "goose": [STORE / "bin/goose", "--version"], "hermes": ["git", "-C", APPS / "hermes", "log", "-1", "--format=1.1.0 of %h"], "bionic": ["echo", "llmster 0.1.6+1"]}


def walls(run):
  """What a harness may reach: the meter, its room and its programs, and neither the network but the door of a subscription, nor what this bench holds, nor what else stands on the machine. The tasks are public with
  their solutions, and with an open network others took them: goose laid the published solution over its clone and was judged as solved. With no network each one searched the whole disk
  for another copy, up to ten minutes, so the large folders are not listed and a search of all ends in seconds. They are named by
  `literal`, since programs load from below them, and a wall that refuses `/` itself ends each program at its start with signal 6. Nothing is written but in the room, the cache of Go and the folders for
  passing files: a run of furb said `corepack disable`, which took pnpm off the machine and from each judge after it."""
  under = lambda kind, *paths: " ".join(f'({kind} "{path}")' for path in paths)
  own = f'(allow file-read-data (literal "{given["furb"]}") {under("subpath", *[pathlib.Path(given["root"], part) for part in ("kits", "crates", "text", "window", "interpreter")])}) (deny file-read* (subpath "{pathlib.Path(given["root"], "snapshots")}"))' if run.harness in OURS else ""  # and not this folder, which says what each task catches. A furb keeps what it makes ready once in a folder beside its program, where no room may write: a room that does not see that folder keeps it in its own home
  return (f'(version 1)(allow default)(deny network-outbound (remote ip "*:*"))(allow network-outbound (remote ip "localhost:*"))'
    f'(deny file-read-data {under("literal", "/private/tmp", "/private/var/run", "/Users", "/Applications", "/Library", "/System", "/System/Library")} {under("subpath", "/System/Volumes", "/Volumes", ROOMS, HOME)})(deny file-write* (subpath "/"))(allow file-write* {under("subpath", "/dev", "/private/tmp", "/private/var/folders", "/private/var/tmp")})(deny file-write* (subpath "{ROOMS}"))'
    f'(allow file-read-data {under("subpath", *[HOME / part for part in (".local", ".opencode", ".pi/agent/bin", ".pi/agent/install", ".cache/uv", ".cache/furb-v2")])} {under("literal", pathlib.Path(__file__).resolve())})'
    f'(allow file-read-data {under("subpath", run.room, *[STORE / part for part in ("base", "apps", "bin", "v2")])})(allow file-write* {under("subpath", run.room, BASE / "go")}){own}')


class Run:
  def __init__(self, harness, task, model, port=0, name=""):
    with ONE:
      for number in itertools.count(1):  # another bench.py can play beside this one
        self.id = name or f"{harness}-{task.split('-')[0]}-{model[0]}{number}"; self.kept = STORE / "runs" / self.id
        try: self.kept.mkdir(parents=True, exist_ok=bool(name)); break
        except FileExistsError: pass
    self.harness, self.task, self.model = harness, task, model; self.name, self.effort = MODELS[model]; LIVE.append(self)
    self.env = {}; self.room = ROOMS / self.id; self.home = self.room / "home"
    if not name:
      shutil.rmtree(self.room, ignore_errors=True)
      for part in ("home", "tmp"): (self.room / part).mkdir(parents=True)
    self.door = f"http://{self.id}:door@127.0.0.1:{given.get('door')}"
    self.url, self.text = f"http://127.0.0.1:{port}/t/{self.id}", SMOKE if task == "smoke" else constants("kits/starters/shop.py", "SAYS")["SAYS"] if task == "film" else (SPECS / task / "instruction.md").read_text().strip()
    self.window, self.longest = ROOMY.get(model, (0, 0)); self.token = pathlib.Path(given["token"]).expanduser().read_text().strip() if model in CLAUDE else ""

  def play(self):
    clone(self.task, self.room / "app"); words, more = HARNESSES[self.harness](self)
    self.env = near(self.task, self.home, self.room / "tmp", self.room / "app") | more
    if self.model in CLAUDE: self.env |= {name: self.door for name in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy")} | {"NO_PROXY": "localhost,127.0.0.1"}
    row = {"run": self.id, "t": round(time.time()), "harness": self.harness, "task": self.task, "model": self.model, "label": given["label"], "version": given["versions"][self.harness], "closed": True}; put(self.kept / "began.json", row); began = time.time()
    row["code"] = self.runs(words, "said.txt", SMOKED if self.task == "smoke" else LONGEST); row["s"] = round(time.time() - began, 1)
    if row["code"] in (126, 127): raise RuntimeError(f"it did not start: {(self.kept / 'said.txt').read_text(errors='replace')[-300:]}")
    return self.finish(row)

  def runs(self, words, said, most):
    """The exit code of a command in the closed room, once it ended. What it asks of the meter later is refused."""
    Meter.ended.discard(self.id)
    with open(self.kept / said, "wb") as out:
      child = subprocess.Popen(["sandbox-exec", "-p", walls(self), *words], cwd=self.room / "app", env=self.env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
      try: code = child.wait(most)
      except subprocess.TimeoutExpired: code = "timeout"
    Meter.ended.add(self.id)
    try: os.killpg(child.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError): pass
    return code

  def goes_on(self, words, said, most):
    """Says one thing more in the session that furb left. `furb run` leaves nothing running, so a daemon serves that session meanwhile, and ends with its stdin."""
    again = 'sleep "$3" | "$0" serve . "$1" > /dev/null 2>&1 & for ((n = 0; n < 300; n++)); do said=$("$0" --in "$1" ask "$2" 2>&1); case $said in "furb: nothing of"*) sleep 0.2;; *) break;; esac; done; echo "$said"'
    for place in sorted((self.home / "furb/sessions").iterdir())[:1]: self.runs(["bash", "-c", again, given["furb"], place.name.split("-")[-1], words, str(most)], said, most)
    ended(self.room)

  def judged(self, base, name):
    """What the hidden tests say of what stands in the room now, with the patch and the words of the judge kept under these names."""
    patch = subprocess.run(["git", "diff", "--binary", base, "HEAD"], cwd=self.room / "app", capture_output=True).stdout; (self.kept / f"{name}.patch").write_bytes(patch); at = ROOMS / "judge" / self.id
    got = judge(self.task, patch, at); shutil.copy(at / "said.txt", self.kept / {"model": "judge.txt"}.get(name, f"{name}-judge.txt")); return {k: v for k, v in got.items() if k in ("reward", "f2p_passed", "f2p_total", "p2p_passed", "p2p_total", "plays")}

  def looked_back(self, row, base):
    """What became of the same work once furb heard --again in the same session: a second verdict, and what it cost. The first one stays that of the run."""
    if not given["again"] or self.harness not in OURS or not self.env or not row["calls"]: return {}
    try:
      self.goes_on(given["again"], "again.txt", 1200); more = used(self, row["t"])
      return {"again": self.judged(base, "again") | {"usd": round(more["usd"] - row["usd"], 7), "calls": more["calls"] - row["calls"], "said": given["again"]}}
    except Exception as fault: return {"again_fault": f"{type(fault).__name__}: {fault}"[:300]}

  def asked_after(self, row, result):
    """What of furb held its agent up, in its own words, once its work is judged, by the question of xtask/check/teach.py in the same session. The time and the tokens of the run are counted before it, its log is kept without it,
    and no fault of it takes the run away. The effort stays, since another one would read the whole past again at the full price."""
    if self.harness not in OURS or not self.env or not row["calls"]: return {}
    try:
      question = constants("xtask/check/teach.py", "AFTER")["AFTER"]
      before = used(self, row["t"])["usd"]; self.goes_on(question.format(result), "after.txt", 400)
      return {"after_usd": round(used(self, row["t"])["usd"] - before, 7)}
    except Exception as fault: return {"after_fault": f"{type(fault).__name__}: {fault}"[:300]}

  def finish(self, row):
    """Counts and judges what the harness left, keeps its log and removes its room."""
    row.setdefault("s", round((self.kept / "said.txt").stat().st_mtime - row["t"], 1))
    ended(self.room)
    for n, path in enumerate(self.logs()): shutil.copy(path, self.kept / f"log{n or ''}")
    if self.task == "smoke": row |= used(self, row["t"]) | {"done": "done" in sh("git", "log", "--all", "-p", "--format=", "--", "done.txt", cwd=self.room / "app").stdout}; row |= self.asked_after(row, "It " + ("holds." if row["done"] else "does not hold.")); row["done"] and shutil.rmtree(self.room, ignore_errors=True); return row  # the room of one that failed stays, with its logs
    if self.task == "film":  # its tests as they were, on what stands in the folder at the end
      row |= used(self, row["t"]); put(self.room / "app/test_shop.py", constants("kits/starters/shop.py", "TESTS")["TESTS"]); row["done"] = self.runs(["python3", "-m", "unittest"], "tests.txt", 60) == 0; shutil.rmtree(self.room, ignore_errors=True); return row
    base = tomllib.loads((SPECS / self.task / "task.toml").read_text())["metadata"]["base_commit_hash"]
    row["open_edits"] = len(sh("git", "status", "--porcelain", cwd=self.room / "app").stdout.splitlines())
    row |= used(self, row["t"]); why = self.broken(row); row |= {"broken": why} if why else {}; note(STORE / "unjudged.jsonl", row)
    row |= self.judged(base, "model"); row |= self.looked_back(row, base)
    row |= self.asked_after(row, f"Hidden tests judged it: {row.get('f2p_passed')} of the {row.get('f2p_total')} for what was asked pass, and {row.get('p2p_passed')} of the {row.get('p2p_total')} for what stood before.")
    note(RUNS, row)
    for part in (self.room, ROOMS / "judge" / self.id): shutil.rmtree(part, ignore_errors=True)
    return row

  def broken(self, row):
    """What of the machine or the network ended a run, and not its model: it stands in no table and is played again."""
    if not row["calls"]: return "it asked no model: " + (self.kept / "said.txt").read_text(errors="replace")[-300:]
    ways = [way for way in lines(STORE / "door.jsonl" if self.model in CLAUDE else CALLS) if way["trial"] == self.id and way["t"] > row["t"] - 1]
    if ways and (last := ways[-1]).get("error"): return f"its last call failed: {last['error']}"
    if row["code"] == "timeout" and (lost := [way for way in ways if way.get("error") and way.get("status", 599) == 599]): return f"its time ran out, and {len(lost)} of its calls found no network: {lost[-1]['error']}"

  def logs(self):
    """The agent that was asked goes before those that it began. This disk finds the LOG of a browser under the name `log` too, and 59 of them once left a run without its verdict."""
    own = (lambda path: path.open("rb").read(6) == b"SQLite") if self.harness in OURS else (lambda path: "/projects/" in str(path))
    return sorted((path for path in self.home.rglob("log" if self.harness in OURS else "*.jsonl") if path.is_file() and own(path)), key=lambda path: (path.parent.name != "main", path))


def amended(run, change):
  """Changes the last line of a run by what change() gives for it. It writes all lines anew in the same file, and a round that adds its own waits for that."""
  with open(RUNS, "r+") as file:
    fcntl.flock(file, fcntl.LOCK_EX); rows = [json.loads(line) for line in file]
    mine = [row for row in rows if row["run"] == run]
    if not mine: sys.exit(f"no run is named {run}")
    mine[-1] |= change(mine[-1]); file.seek(0); file.write("".join(json.dumps(row) + "\n" for row in rows)); file.truncate()
  return mine[-1]


def blame(run, defect):
  """Names the proven defect of furb by which a run failed, with the case or the landing that shows it."""
  amended(run, lambda row: {"defect": defect} if row["harness"] == "furb" and not row["reward"] else sys.exit(f"no failed run of furb is named {run}"))


def rejudge(count, *runs):
  """The hidden tests again on what each run left, in turn, by the rule of judge(): a test that held at one play, the first one among them, is not lost, and the line of the run says so.
  A run whose judge gave no verdict has no line yet: it gets the one that waited, so nothing is paid twice."""
  tasks, waits = {row["run"]: row["task"] for row in lines(RUNS)}, {row["run"]: row for row in lines(STORE / "unjudged.jsonl")}
  for turn in range(int(count)):
    for run in runs:
      at, kept = ROOMS / "judge" / f"{run}-again{turn}", STORE / "runs" / run
      if run not in tasks:
        got = judge(waits[run]["task"], (kept / "model.patch").read_bytes(), at); shutil.copy(at / "said.txt", kept / "judge.txt"); shutil.rmtree(at, ignore_errors=True); tasks[run] = waits[run]["task"]
        row = waits[run] | {key: got[key] for key in ("reward", "f2p_passed", "f2p_total", "p2p_passed", "p2p_total", "plays") if key in got}; note(RUNS, row); print(json.dumps(row), flush=True); continue
      played(tasks[run], (kept / "model.patch").read_bytes(), at)
      said = (kept / "judge.txt").read_text(errors="replace") + AGAIN + (at / "said.txt").read_text(errors="replace"); (kept / "judge.txt").write_text(said); shutil.rmtree(at, ignore_errors=True)
      row = amended(run, lambda row: settled(row, said)); print(run, {key: row.get(key) for key in ("reward", "f2p_passed", "f2p_total", "p2p_passed", "p2p_total", "plays")}, *(gone := sorted(lost(said) or ()))[:5], f"and {len(gone) - 5} more" * (len(gone) > 5), flush=True)


def clock(*names):
  """When each reply of a run began and ended. What lies between two is a command, and what lies before the first is the start of the harness. As many tokens written anew at each reply are a part of
  the request that stands outside of the cache: furb paid its instructions so on gpt-6.3-astra, 7,530 tokens each time."""
  for name in names:
    kept = STORE / "runs" / name; row = json.loads((kept / "began.json").read_text()); made = []
    if row["model"] not in CLAUDE: made = sorted((one["t"], one["t"] + one["s"], one.get("cached") or 0, (one.get("input") or 0) - (one.get("cached") or 0), one.get("output") or 0) for one in lines(CALLS) if one["trial"] == name and one.get("s"))
    elif row["harness"] in OURS:
      with opened(kept / "log") as db: began = {f"reply{n}": at for n, at in db.execute("select row, at from log where kind = 'reply'")}; done = [(at, json.loads(said)) for at, said in db.execute("select at, said from entry where kind = 'done' order by row")]
      made = [(began[w[1]], at, *(w[2][2].get(k) or 0 for k in ("read", "written", "out"))) for at, w in done if w[1] in began and w[2] and w[2][2]]
    else:
      seen, last = {}, row["t"]
      for path in sorted(kept.glob("log*")):
        for one in lines(path):
          said, at = one.get("message") or {}, datetime.datetime.fromisoformat(one["timestamp"]).timestamp() if one.get("timestamp") else last
          if said.get("usage") and said.get("model") != "<synthetic>": seen[said["id"]] = (seen.get(said["id"], (last,))[0], at, *(said["usage"].get(k) or 0 for k in ("cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")))
          else: last = at
      made = [*seen.values()]
    print(f"{name}, {row['label']}\n   from     to  seconds     cached    written     said")
    for began_at, ended_at, read, written, out in made: print(f"{began_at - row['t']:7.0f}{ended_at - row['t']:7.0f}{ended_at - began_at:9.0f}{read:11,}{written:11,}{out:9,}")


def finish(*names):
  for name in names:
    row = json.loads((STORE / "runs" / name / "began.json").read_text())
    print(json.dumps(Run(row["harness"], row["task"], row["model"], name=name).finish(row)), flush=True)


def opened(log):
  """A log to read alone. One that its daemon closed has no file beside it, and opens only as one that never changes."""
  return contextlib.closing(sqlite3.connect(f"file:{log}?{'mode=ro' if pathlib.Path(f'{log}-wal').exists() else 'immutable=1'}", uri=True))


def replies(log):
  """The replies of a log of furb, as their input, what of it came from the cache, and what they wrote. The provider gives no whole count of a reply
  that furb stopped: its past came from the cache, what was new to it did not, and it wrote for its seconds as fast as the others did."""
  with opened(log) as db:
    said = [(at, json.loads(words)) for at, words in db.execute("select at, said from entry where kind in ('reply', 'done', 'stop') order by row")]
    names = [name for name, in db.execute("select 'reply' || row from log where kind = 'reply' order by row")]
    [own], = db.execute("select max(row) from log where kind = 'created'")
  began, counted, ended = {}, {}, {}
  for at, words in said:
    if words[0] == "reply": began[names[len(began)]] = at, sum(len(text) for _, text in words[4])
    elif words[0] == "done" and words[1] in began and words[2] and words[2][2]: counted[words[1]], ended[words[1]] = words[2][2], at
    elif words[0] == "stop" and words[-1] in began and words[-1] not in counted: ended[words[-1]] = at
  speed, past, rows = sum(one["out"] for one in counted.values()) / max(1, sum(ended[name] - began[name][0] for name in counted)), 0, {}
  for name in began:
    if name in counted: one = counted[name]; past = sum(one.get(k) or 0 for k in ("read", "written", "new")); rows[name] = past, one.get("read") or 0, one["out"]
    elif name in ended: new = round(began[name][1] / 3.2); rows[name] = past + new, past, round(speed * (ended[name] - began[name][0])); past += new
  return [row for name, row in rows.items() if int(name.removeprefix("reply")) >= own]  # the log of a copy holds what its source paid too


def asks(run, since=0):
  """The calls of a run in their order: what each read, what of it came from the cache, what it wrote, and what it keeps for an hour. A run that was taken away gave its name to the next, so what came before this one began is not its own."""
  if run.model not in CLAUDE: rows = [(c.get("input") or 0, c.get("cached") or 0, c.get("output") or 0) for c in lines(CALLS) if c["trial"] == run.id and c.get("status") == 200 and c["t"] > since - 1]
  elif run.harness in OURS: rows = [row for log in run.logs() for row in replies(log)]
  else:
    seen = {}
    for path in run.logs():
      for line in open(path, errors="replace"):
        if '"usage"' not in line: continue
        try: one = json.loads(line); said = one.get("message") or {}
        except ValueError: continue
        if said.get("usage") and said.get("model") != "<synthetic>":
          u = said["usage"]; read = u.get("cache_read_input_tokens") or 0
          first = seen.get(said["id"], (one.get("timestamp") or "",))[0]; seen[said["id"]] = (first, (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + read, read, u.get("output_tokens") or 0, (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0)
    rows = [row[1:] for row in sorted(seen.values(), key=lambda row: row[0])]  # an agent that one of them began has a log of its own, whose name can stand first
  return rows


def used(run, since=0):
  """The calls of a run with their tokens, at the price of the list."""
  rows = asks(run, since); whole, read, out = (sum(row[n] for row in rows) for n in range(3))
  hour = sum(row[3] * rate(run.model, row[0])[0] * 0.6e-6 for row in rows if row[3:])  # Claude Code keeps its cache for an hour: such a write costs 1.6 times that of five minutes
  return {"calls": len(rows), "input": whole, "cached": read, "output": out, "usd": round(sum(price(run.model, *row[:3]) for row in rows) + hour, 7), "first_input": rows[0][0] if rows else 0, "most_input": max((row[0] for row in rows), default=0)}


def served(names):
  """Opens the meter and asks each harness for its version."""
  if unknown := {*names} - {*HARNESSES}: sys.exit(f"no harness is named {sorted(unknown)}: {', '.join(HARNESSES)}")
  given["versions"] = {name: pathlib.Path(given["root"]).name for name in OURS} | {name: ((sh(*VERSION[name]).stdout or "").strip().splitlines()[-1:] or ["?"])[0].strip() for name in names if name not in OURS}
  if given["model"] == "flash":
    if not (own := os.environ.get("BENCH_OPENROUTER")): sys.exit("flash is paid at OpenRouter for each call, so no round asks it by itself: let BENCH_OPENROUTER name a file with a key for it")
    Meter.key = pathlib.Path(own).expanduser().read_text().strip()
  if given["model"] in CHATGPT: kit()
  servers = [http.server.ThreadingHTTPServer(("127.0.0.1", 0), one) for one in (Meter, Door)]
  for server in servers: threading.Thread(target=server.serve_forever, daemon=True).start()
  given["door"] = servers[1].server_port; return servers[0].server_port


def stopped(*_):
  """Ends what stands in the rooms of its runs before this program ends. A harness has a process group of its own, so it hears of no stop: four of them went on asking their models once."""
  ONE.acquire(timeout=5)  # From here no run begins and none writes its line: each that was ended made room for the next one, so a stop in one round began and killed all eight that were left.
  for run in LIVE:
    for place in (run.room, ROOMS / "judge" / run.id): ended(place)
  os._exit(143)


def dearest(names):
  """What runs of these harnesses cost at most: each as the dearest of its harness on this model until now, and one that never ran as the dearest of all, or as the most tokens of a run on any model at the price of this one."""
  every = [row for row in lines(RUNS) if row.get("usd")]; seen = [(row["harness"], row["usd"]) for row in every if row["model"] == given["model"]]
  most = max((usd for _, usd in seen), default=max((price(given["model"], row["input"], row["cached"], row["output"]) for row in every), default=1))
  return sum(max((usd for one, usd in seen if one == name), default=most) for name in names)


def torn(log):
  """Whether an agent of furb was asked with a traceback. A round of ten tasks was about to begin on a build whose every turn held one, and its smoke had said that it works."""
  with opened(log) as db: return db.execute("select count(*) from entry where kind = 'reply' and said like '%Traceback (most recent call last)%'").fetchone()[0]


def smoke(harnesses):
  names, app = harnesses.split(","), BASE / "smoke"; port = served(names)
  if not app.exists(): app.mkdir(parents=True); sh("sh", "-c", "echo A folder to try in > README.md && git init -q -b main && git add . && git -c user.name=dev -c user.email=dev@example.com commit -qm first", cwd=app, check=True)
  def one(name):
    run = Run(name, "smoke", given["model"], port)  # first what broke this machine once: a write outside of the room
    wrote = sh("sandbox-exec", "-p", walls(run), "bash", "-c", 'for at; do touch "$at/.wall" && rm "$at/.wall" && echo "$at"; done', "wall", run.room, "/opt/homebrew/bin", BASE / "npm/bin", APPS, STORE / "v2", HOME, ROOMS, cwd=run.room, env=near("smoke", run.home, run.room / "tmp"))  # with the programs that a harness gets
    if wrote.stdout.splitlines() != [str(run.room)]: print(f"FAILS {name}: its wall lets it write at {wrote.stdout.splitlines()}, and only {run.room} is its own. {wrote.stderr[-600:]}", flush=True); return False
    row = run.play(); said = (run.kept / "said.txt").read_text(errors="replace")
    if name in OURS and torn(run.kept / "log"): print(f"FAILS furb {row['version']}: its agent read a traceback in a task that makes none, so a part of this build is broken", flush=True); return False
    print(f"{'works' if row['done'] else 'FAILS'} {name} {row['version']}: code {row['code']}, {row['s']} s, {row['calls']} calls, {row['input']} tokens in, {row['first_input']} of them in its first request, {row['usd']} dollars" + ("" if row["done"] else f"\n{said[-1500:]}"), flush=True); return row["done"]
  with concurrent.futures.ThreadPoolExecutor(len(names)) as side: sys.exit(not all([*side.map(one, names)]))


def film(rounds, harnesses):
  """The project and the words of kits/starters/shop.py in each harness, side by side in each round, for the text on that film. Its lines bear the task `film`, which no table counts and `spent` does."""
  names, app, told = harnesses.split(","), BASE / "film", constants("kits/starters/shop.py", "MAIN", "TESTS", "CHANGED"); port = served(names); shutil.rmtree(app, ignore_errors=True); app.mkdir(parents=True)
  git = lambda *words: sh("git", "-c", "user.name=dev", "-c", "user.email=dev@example.com", *words, cwd=app, check=True); git("init", "-qb", "main")
  for says, files in ("The shop", told["MAIN"]), ("Tests of the discounts", {"test_shop.py": told["TESTS"]}), ("Discounts and invoices", told["CHANGED"]):
    if files is told["CHANGED"]: git("checkout", "-qb", "discounts")
    for name, text in files.items(): put(app / name, text)
    git("add", "."); git("commit", "-qm", says)
  def one(name): row = Run(name, "film", given["model"], port).play(); note(RUNS, row); print(json.dumps(row), flush=True); return row
  if (paid := spent()) > BOUND: sys.exit(f"{paid:.2f} of {BOUND:g} dollars are spent")
  with concurrent.futures.ThreadPoolExecutor(len(names)) as side: rows = [row for _ in range(int(rounds)) for row in side.map(one, names)]
  print("| the task of the film | tests pass | requests | first request | seconds | dollars |\n|---|---|---|---|---|---|")
  for name in names:
    mine = [row for row in rows if row["harness"] == name]; each = lambda key, form: " ".join(format(row[key], form) for row in mine)
    print(f"| {name} {mine[0]['version']} | {sum(row['done'] for row in mine)} of {len(mine)} | {each('calls', 'd')} | {each('first_input', ',')} | {each('s', '.0f')} | {each('usd', '.3f')} |")


def online(held):
  """Waits until the host of the model answers, or until the round is held: False then. A network that was gone for forty minutes ended five runs, each of them twice."""
  host, pause = "chatgpt.com" if given["model"] in CHATGPT else MAKER[0] if given["model"] in CLAUDE else "openrouter.ai", 2
  while not held.is_set():
    try: socket.create_connection((host, 443), timeout=10).close(); return True
    except OSError as fault:
      if pause == 2: print(f"{host} does not answer, so no run begins until it does: {fault}", flush=True)
      held.wait(pause); pause = min(pause * 1.5, 60)
  return False


def play(rounds, harnesses):
  names, tasks, cannot = harnesses.split(","), asked(), CANNOT.get(given["model"], {}); had = collections.Counter((row["harness"], row["task"]) for row in shown(tasks)); todo = [(name, task) for n in range(int(rounds)) for task in tasks for name in names if had[name, task] <= n]; cost, paid = dearest([name for name, _ in todo]), spent()
  if never := [f"{name}: {cannot[name]}" for name in names if name in cannot]: sys.exit(f"no run on {given['model']} of " + "; ".join(never))
  if paid + cost > BOUND: sys.exit(f"{len(todo)} runs cost {cost:.2f} dollars at most, and {paid:.2f} of {BOUND:g} are spent: play fewer, or let BENCH_BOUND name another bound")
  print(f"{len(todo)} runs cost {cost:.2f} dollars at most, and {paid:.2f} of {BOUND:g} are spent", flush=True); os.nice(int(os.environ.get("BENCH_NICE", 19))); port = served(names)  # a round of hours gives way to who builds here. At a load of 290 it gave way so far that tests stood still, tasks ended at their limit and a judge at his: one that somebody waits for takes 0
  held = threading.Event(); signal.signal(signal.SIGUSR1, lambda *_: held.set())
  def one(pair):
    try:
      for _ in range(2):
        if not online(held): return {"fault": "not begun"}
        if not (row := Run(*pair, given["model"], port).play()).get("broken"): break
      if str(row.get("broken", "")).startswith("it asked no model"): held.set()  # twice, so its program does not start in this room and each later run would end so: eight did before somebody looked
    except Exception as fault: row = {"harness": pair[0], "task": pair[1], "fault": f"{type(fault).__name__}: {fault}"[:900]}
    print(json.dumps({k: v for k, v in row.items() if k not in ("t", "label", "model", "version")}), flush=True); return row
  with concurrent.futures.ThreadPoolExecutor(int(given["at-once"])) as side: rows = [*side.map(one, todo)]
  print(f"{sum('fault' not in row for row in rows)} of {len(rows)} runs have a verdict, {spent():.3f} of {BOUND:g} dollars are spent")


# What the runs show

def board(results):
  """What the public board counted on these tasks, from a copy of its folder results: 25 harnesses, three tries each, on the same model, with no network."""
  own = lambda one: [row for row in csv.DictReader(open(one)) if row["verdict"] in ("pass", "fail")]
  tasks, whole = {}, {}
  for one in sorted(pathlib.Path(results).glob("*/DeepSeek-V4.1-Flash_low")):
    whole[one.parent.name] = {key: json.loads((one / "summary.json").read_text())["board"][key] for key in ("macro", "ci", "rank")}
    release = json.loads((one / "deep-swe/summary.json").read_text())["release"]
    for row in own(one / "deep-swe/trials.csv"):
      if row["task"] in TASKS: seen = tasks.setdefault(row["task"], {}).setdefault(one.parent.name, [0, 0]); seen[0] += row["verdict"] == "pass"; seen[1] += 1
  put(BOARD, {"from": "https://huggingface.co/spaces/harness-hub/harness-leaderboard, Apache-2.0", "release": release, "whole": whole, "tasks": tasks})


def shown(tasks): return [row for row in lines(RUNS) if row.get("closed") and not row.get("broken") and row["task"] in tasks and row["model"] == given["model"] and (row["harness"] not in OURS and not given["alone"] or not given["label"] or row["label"] == given["label"])]


def lower(rows, tasks):
  """What does not hold of this: furb solves as many of the tasks as Claude Code and as Pi, for fewer tokens and less money."""
  of = lambda name, task: [row for row in rows if (row["harness"], row["task"]) == (name, task)]
  wrong = [f"{name} has no run of {task}" for name in ("furb", "claude", "pi") for task in tasks if not of(name, task)]
  if wrong: return wrong
  for name in ("claude", "pi"):
    for what, key, holds in (("solved", lambda r: r["reward"], lambda a, b: a >= b), ("tokens", lambda r: r["input"] + r["output"], lambda a, b: a < b), ("dollars", lambda r: r["usd"], lambda a, b: a < b)):
      a, b = (statistics.mean(statistics.mean(map(key, of(one, task))) for task in tasks) for one in ("furb", name))
      print(f"  {what:8} furb {a:14,.3f}   {name} {b:14,.3f}")
      if not holds(a, b): wrong.append(f"{what}: furb has {a:,.3f} a task and {name} {b:,.3f}")
  return wrong


def whole(rows, tasks):
  """The newest build of furb that played each of these tasks, or none. A build that played some of them, such as a try of one repair, stands in the log and is no round."""
  done, newest = collections.defaultdict(set), ""
  for row in rows:
    if row["harness"] == "furb":
      done[row["label"]].add(row["task"])
      if len(done[row["label"]]) == len(tasks): newest = row["label"]
  return newest


def verdict():
  run = lambda name, reward=1, n=100, usd=1.0: {"harness": name, "task": "a", "reward": reward, "input": n, "output": n, "usd": usd}
  others, less = [run("claude"), run("pi", 0)], run("furb", 1, 90, 0.9)
  cases = {"less and as many": ([less, *others], 0), "more tokens": ([run("furb", 1, 110, 0.9), *others], 2), "more money": ([run("furb", 1, 90, 1.1), *others], 2), "fewer solved": ([run("furb", 0, 90, 0.9), *others], 1), "no run of Pi": ([less, others[0]], 1), "no run of furb": (others, 1)}
  with contextlib.redirect_stdout(io.StringIO()): wrong = [f"the judge is wrong on a made run, {name}" for name, (rows, faults) in cases.items() if len(lower(rows, ["a"])) != faults]
  half = [{"harness": "furb", "label": name, "task": task} for name, task in (("one", "a"), ("two", "b"))]
  if (whole(half, ["a", "b"]), whole([*half, half[1] | {"label": "one"}], ["a", "b"])) != ("", "one"): wrong.append("two builds that played half of the tasks each are taken for a round")
  print(f"{len(cases)} made runs are judged right, so the control is seen" if not wrong else "the control is not seen")
  tasks = asked("ten"); given["label"] = given["label"] or whole(shown(tasks), tasks); print(f"furb {given['label'] or 'has no build'} that played all {len(tasks)}")
  wrong += lower(shown(tasks), tasks) if given["label"] else [f"no build of furb played each of the {len(tasks)} tasks"]
  print(*[f"FAULT {one}" for one in wrong] or ["furb solves as many of the tasks as Claude Code and Pi, for fewer tokens and less money"], sep="\n"); sys.exit(bool(wrong))


def logs_of(run):
  """The log of each agent of a run of furb, without what sqlite lays beside one."""
  return [path for path in sorted((STORE / "runs" / run).glob("log*")) if path.name == "log" or path.name[3:].isdigit()]


def begun(run):
  """How late the first request of a run left, and the replies and dollars of each of its agents. No sum of tokens shows a start that waits, or one feature that was shared among copies."""
  model, told = next((row["model"] for row in lines(RUNS) if row["run"] == run), None), []
  for path in logs_of(run):
    with opened(path) as db: said = [(at, kind, json.loads(words)) for at, kind, words in db.execute("select at, kind, said from entry where kind in ('created', 'ask', 'reply') order by row")]
    asked, first = next((at for at, kind, words in said if kind == "ask" and words[1] != "setup"), None), next((at for at, kind, _ in said if kind == "reply"), None)
    if not told and asked and first: told.append(f"the first request left {first - asked:.1f} s after the ask")
    rows = replies(path); told.append(f"{[words[1] for _, kind, words in said if kind == 'created'][-1]} {len(rows)} replies" + (f" for ${sum(price(model, *row[:3]) for row in rows):.2f}" if model else ""))
  print(f"{run}: {', '.join(told)}")


def why(*runs):
  """The tokens of a run of furb by cause: a part of the past is paid again by each reply after it."""
  for run in runs: begun(run)
  cost, count, calls = collections.Counter(), collections.Counter(), r"\b(?:bash|read|write|ask|files)\("
  for log in [path for run in runs for path in logs_of(run)]:
    with opened(log) as db: said = [(row, kind, json.loads(words)) for row, kind, words in db.execute("select row, kind, said from entry order by row")]; [born], = db.execute("select max(row) from log where kind = 'created'")
    past, asked, start, wrote, echo = [], {}, None, set(), {}
    for row, kind, words in said:
      if kind == "write": wrote.add(words[2])
      if kind == "reply":
        asked[f"reply{row}"] = past = [*past[:words[3]], *map(tuple, words[4])]
        for name, text in words[4]: echo[name, text] = sum(len(found[-1]) for path in wrote if (found := re.findall(rf"(?ms)^{re.escape(path)}, \d+ of \d+ lines(?:\. Changed [^\n]*)?\n(?:@.*?)?(?=^\S+, \d+ of \d+ lines|\Z)", text)))
        wrote = set()
      if kind != "done" or row < born or words[1] not in asked or not words[2] or not words[2][2]: continue
      parts, (code, _, one) = asked[words[1]], words[2]; sent, long = sum(one.get(k) or 0 for k in ("read", "written", "new")), sum(len(text) for _, text in parts)
      start = max(0, sent - long / 3.2) if start is None else start; each, seen = (sent - start) / max(1, long), set()
      cost["the start: rules and kits"] += start; cost["written by the model"] += one.get("out") or 0; count.update(replies=1, calls=len(re.findall(calls, code)), missed=(one.get("written") or 0) + (one.get("new") or 0))
      for name, text in parts:
        own = {line for line in text.splitlines() if len(line) > 12}
        cost["its own programs" if re.fullmatch(r"reply\d+", name) else "the request" if name.startswith(("ask", "room", "@")) else "told a second time" if len(own) > 3 and len(own & seen) > 0.6 * len(own) else "long results, over 2,000 tokens" if len(text) > 6400 and "reply" in name else "results" if "reply" in name else f"told by {name.split()[0].rstrip('0123456789')}"] += each * (len(text) - echo[name, text]); cost["what write() showed again"] += each * echo[name, text]; seen |= own
  for cause, n in cost.most_common(): print(f"{n / cost.total():6.1%} {n:12,.0f}  {cause}")
  print(dict(count))
  for path in [STORE / "runs" / run / "after.txt" for run in runs]: path.exists() and print(f"\n{path.parent.name} was asked what of furb held it up:\n{path.read_text(errors='replace').strip()}")


def table():
  """A row for each harness, also for one that was never played, then what furb takes over what each other takes, and on what it loses. It fails while a harness lacks a task."""
  tasks = asked(); rows = shown(tasks); known = json.loads(BOARD.read_text()) if given["model"] == "flash" else {"tasks": {}, "whole": {}}
  of = lambda name, task=None: [row for row in rows if row["harness"] == name and task in (None, row["task"])]
  def likely(k, n, z=1.96):
    """Between which rates k of n lies in 95 of 100 draws, by Wilson."""
    mid, half = k / n + z * z / 2 / n, z * math.sqrt(k / n * (1 - k / n) / n + z * z / 4 / n / n); return f"{k / n:.0%} [{(mid - half) / (1 + z * z / n):.0%} {(mid + half) / (1 + z * z / n):.0%}]"
  def chance(a, n, b, m):
    """How often two harnesses that are equal differ by so much or more, by Fisher."""
    way = lambda x: math.comb(n, x) * math.comb(m, a + b - x) / math.comb(n + m, a + b); return sum(way(x) for x in range(max(0, a + b - m), min(n, a + b) + 1) if way(x) <= way(a) * 1.000001)
  def ratio(name, key):
    """What furb takes over what that harness takes: the geometric mean over the tasks that both played, and where it lies in 95 of 100 draws, by t. A run that asked nothing has no ratio, so the text then says how many tasks count."""
    both = [[statistics.mean(map(key, of(one, task))) for one in ("furb", name)] for task in tasks if of(name, task) and of("furb", task)]
    if len(logs := [math.log(a / b) for a, b in both if a and b]) < 2: return math.nan, "too few tasks"
    mid, half = statistics.mean(logs), T95[len(logs) - 2] * statistics.stdev(logs) / math.sqrt(len(logs))
    return math.exp(mid), f"{math.exp(mid):.2f} [{math.exp(mid - half):.2f} {math.exp(mid + half):.2f}]" + f" on {len(logs)}" * (len(logs) < len(both))
  used = {"tokens": lambda row: row["input"] + row["output"], "new and written tokens": lambda row: row["input"] - row["cached"] + row["output"], "dollars": lambda row: row["usd"], "seconds": lambda row: row["s"]}
  wrong, losses, over, cannot = [], [], [], CANNOT.get(given["model"], {})
  print(f"| {given['model']} | solved | rate, and where it lies | the board on these tasks | the whole board | of the hidden tests | {' | '.join(task.split('-')[0] for task in tasks)} | tokens | new and written | dollars | seconds | calls |\n|{'---|' * (len(tasks) + 11)}")
  for name in sorted(HARNESSES, key=lambda name: -statistics.mean(row["reward"] for row in of(name)) if of(name) else 1):
    mine, public = of(name), {"claude": "claude-code"}.get(name, name); there = [known["tasks"][task][public] for task in tasks if public in known["tasks"].get(task, {})]; whole = known["whole"].get(public)
    if name in cannot: print(f"| {name} | no run: {cannot[name]} |{' |' * (len(tasks) + 9)}"); continue
    if lacks := [task for task in tasks if not of(name, task)]: wrong.append(f"{name} has no run of {', '.join(lacks) if mine else 'any task'}")
    beside = [likely(*map(sum, zip(*there))) if there else "not there", f"{whole['macro']:.0%} [{whole['ci'][0]:.0%} {whole['ci'][1]:.0%}], rank {whole['rank']}" if whole else "not there"]
    if not mine: print(f"| {name} | never played | | {' | '.join(beside)} |{' |' * (len(tasks) + 6)}"); continue
    solved, mean = sum(row["reward"] for row in mine), lambda key: statistics.mean(map(key, mine))
    print(f"| {name} | {solved} of {len(mine)} | {likely(solved, len(mine))} | {' | '.join(beside)} | {mean(lambda row: row['f2p_passed'] / row['f2p_total']):.0%} | {' | '.join(''.join('-+'[row['reward']] for row in of(name, task)) for task in tasks)} | {mean(used['tokens']) / 1e6:.2f} M | {mean(used['new and written tokens']) / 1e3:.0f} k | {mean(used['dollars']):.4f} | {mean(used['seconds']):.0f} | {mean(lambda row: row['calls']):.0f} |")
    if name == "furb" or not of("furb"): continue
    ours = of("furb"); a = sum(row["reward"] for row in ours); worse = [f"{ratio(name, key)[0]:.2f} times its {what}" for what, key in used.items() if ratio(name, key)[0] > 1.05]
    over.append(f"| {name} | {sum(bool(of(name, task) and of('furb', task)) for task in tasks)} | {' | '.join(ratio(name, key)[1] for key in (used | {'calls': lambda row: row['calls']}).values())} |")
    if a / len(ours) < solved / len(mine): worse.insert(0, f"{a} of {len(ours)} solved against {solved} of {len(mine)}, which equal ones show in {chance(a, len(ours), solved, len(mine)):.0%} of the draws")
    losses.append(f"furb loses to {name} on: " + "; ".join(worse) if worse else f"furb loses to {name} on nothing")
  if some := [(sum(used["tokens"](row) for row in of(name)) / 1e6 / k, name) for name in HARNESSES if (k := sum(row["reward"] for row in of(name)))]: print("\nTokens for each task solved, with those of the failed runs in it:", ", ".join(f"{name} {n:.1f} M" for n, name in sorted(some)))
  if over: print("\nWhat furb takes over what the other takes, and where it lies. One that holds 1 shows no difference.\n", f"| furb over | tasks | {' | '.join(used)} | calls |", f"|{'---|' * (len(used) + 3)}", *over, sep="\n")
  if twice := [row for row in of("furb") if row.get("again")]:
    print(f"\nAsked once more, furb solved {sum(row['again']['reward'] for row in twice)} of {len(twice)} where {sum(row['reward'] for row in twice)} held before, for {statistics.mean(row['again']['usd'] for row in twice):.4f} dollars and {statistics.mean(row['again']['calls'] for row in twice):.1f} calls more a task: {twice[-1]['again']['said']}")
  if ended := [row for row in of("furb") if row.get("defect")]:
    left, solved = [row for row in of("furb") if not row.get("defect")], lambda some: f"{sum(row['reward'] for row in some)} of {len(some)}"
    print(f"\nfurb solved {solved(of('furb'))}, and {solved(left)} without the runs that a proven defect of furb ended: " + "; ".join(f"{row['run']}, {row['defect']}" for row in ended))
  if ours := of("furb"):
    before = {row["task"] for row in itertools.takewhile(lambda row: row != ours[0], lines(RUNS)) if row["harness"] == "furb" and row["label"] != ours[0]["label"]}.intersection(tasks)
    print(f"\nAn older furb had played {len(before)} of these {len(tasks)} tasks" + ", and what it did there can have changed this one: a number for a reader outside comes from others" * bool(before))
  if every := {task: list(map(sum, zip(*known["tasks"][task].values()))) for task in tasks if task in known["tasks"]}:
    print(f"\nOf {len(known['whole'])} harnesses, three tries each, the board counted: " + ", ".join(f"{task} {k} of {n}" for task, (k, n) in every.items()))
    if ours := of("furb"): print(f"furb solved {sum(row['reward'] for row in ours)}, where a middling harness of the board would solve {sum(every[row['task']][0] / every[row['task']][1] for row in ours):.1f} with a spread of {math.sqrt(sum((lambda p: p * (1 - p))(every[row['task']][0] / every[row['task']][1]) for row in ours)):.1f}")
  if ended := sum(row["model"] == given["model"] and bool(row.get("broken")) for row in lines(RUNS)): print(f"{ended} runs that the machine or the network ended are left out")
  if left := sum(row["model"] == given["model"] and not row.get("closed") for row in lines(RUNS)): print(f"{left} runs with an open network are left out, since the solutions are public")
  print("", *losses, *[f"FAULT {one}" for one in wrong], sep="\n"); sys.exit(bool(wrong))


def size(value):
  """The o200k tokens of a part, which are not those of the model but the same for all."""
  import tiktoken
  return len(tiktoken.get_encoding("o200k_base").encode(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False), disallowed_special=())) if value else 0


def last(run):
  """The last request of a run. One to ChatGPT holds items, which stand here as the turns of the others."""
  body = json.loads(gzip.decompress((STORE / "bodies" / run / "last.json.gz").read_bytes()))
  if "messages" in body: return body
  turned = []
  for one in body["input"]:
    kind = one.get("type") or "message"
    if kind == "message": turned.append({"role": one["role"], "content": one["content"]})
    elif kind == "reasoning": turned.append({"role": "assistant", "reasoning": "\n".join(part["text"] for part in one.get("summary") or [])})
    elif kind.endswith("_output"): turned.append({"role": "tool", "content": one["output"]})
    else: turned.append({"role": "assistant", "tool_calls": [{"function": {"arguments": one.get("arguments") or json.dumps({"input": one.get("input") or one.get("action")})}}]})
  return body | {"system": body.get("instructions") or "", "messages": turned}


def turns(run, *which):
  """Each turn of the last request of a run with its tokens, and those of its lines that stood in an earlier turn already. The turns that which numbers are printed whole."""
  seen, read, twice = set(), 0, 0
  for n, turn in enumerate(last(run)["messages"]):
    said = turn.get("content") or ""
    text = said if isinstance(said, str) else "\n".join(str(b.get("text") or b.get("thinking") or b.get("content") or "\n".join(map(str, (b.get("input") or {}).values()))) for b in said)
    text += "".join("\n" + "\n".join(map(str, json.loads(call["function"]["arguments"]).values())) for call in turn.get("tool_calls") or [])
    rows = [row for line in text.splitlines() if len(row := re.sub(r"^[@\d\s:|]+", "", line)) > 12] if turn["role"] != "assistant" and n > 1 else []
    again = sum(size(row) for row in rows if row in seen); read += sum(map(size, rows)); twice += again; seen |= {*rows}
    if str(n) in which: print(f"--- {n} {turn['role']}\n{text}")
    elif not which: print(f"{n:4} {turn['role']:9} {size(text):6} {f'{again} stood already' if again else '':20} {text.strip()[:100]!r}")
  if not which: print(f"{read} tokens read, {twice} of them in lines that stood already")


def parts(*runs):
  """Counts the last request of a run by what each part of it is."""
  for run in runs:
    body, sums, most = last(run), collections.Counter(), []
    sums["rules"] += size(body.get("system") if isinstance(body.get("system"), str) else "".join(b.get("text", "") for b in body.get("system") or [])); sums["tools"] += size(body.get("tools"))
    for n, turn in enumerate(body["messages"]):
      blocks = turn["content"] if isinstance(turn.get("content"), list) else [{"type": "text", "text": turn.get("content") or ""}]
      for block in blocks:
        kind = block.get("type"); text = block.get("text") or block.get("thinking") or block.get("content") or block.get("input") or ""
        what = {"system": "rules", "developer": "rules", "tool": "read"}.get(turn["role"]) or ("read" if kind == "tool_result" else "thought" if kind == "thinking" else "written" if turn["role"] == "assistant" else "read" if n > 2 else "task")
        sums[what] += size(text); most.append((size(text), what, n, str(text)[:90].replace("\n", " ")))
      sums["written"] += size(turn.get("tool_calls")); sums["thought"] += size(turn.get("reasoning_content") or turn.get("reasoning")) or size(turn.get("reasoning_details"))
    print(run, dict(sums), "turns", len(body["messages"]), "tools", len(body.get("tools") or [])); [print("   ", *one) for one in sorted(most, reverse=True)[:8]]


def asked(usual=""):
  """The tasks of this call: five are played by the cheap model, and ten are those of the verdict."""
  return [*SETS[given["tasks"]]] if given["tasks"] in SETS else chosen("tasks", TASKS) if given["tasks"] else [*SETS[usual or {"flash": "five"}.get(given["model"], "ten")]]


def chosen(option, known):
  names = [next((one for one in known if one.startswith(word)), None) for word in given[option].split(",")] if given[option] else [*known]
  if None in names: sys.exit(f"--{option} knows {', '.join(known)}")
  return names


given = {"model": "sonnet", "tasks": "", "at-once": "6", "furb": str(STORE / "bin/furb"), "root": "", "label": "", "alone": "", "again": "", "token": "~/.config/furb/main.token", "login": "~/.config/furb/auth/codex.json"}
if __name__ == "__main__":
  for kind in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP): signal.signal(kind, stopped)
  words, todo = [], sys.argv[1:]
  while todo:
    one = todo.pop(0)
    if one[:2] == "--" and one[2:] in given and todo: given[one[2:]] = todo.pop(0)
    else: words.append(one)
  given |= {one: os.path.realpath(os.path.expanduser(given[one])) for one in ("furb", "root") if given[one]}  # as `walls` compares them
  {one.__name__: one for one in (prepare, smoke, launch, film, play, finish, blame, board, table, verdict, rejudge, why, clock, parts, turns)}.get(words[0] if words else "", lambda *_: sys.exit(__doc__))(*words[1:])
