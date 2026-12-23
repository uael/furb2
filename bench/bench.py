#!/usr/bin/env -S uv run -q --no-project --python 3.14 --with tiktoken python -I
"""Plays the same real tasks in furb and in other harnesses, on one model, and says what each used and whether hidden tests pass.

  bench.py prepare                                      clone each task with what it needs, then prove its judge: the known solution passes, no change fails
  bench.py smoke <harness,..> [option]..                one tiny task in each harness, for less than a cent: it reaches the model, works alone and ends
  bench.py play <rounds> <harness,..> [option]..        play each task in each harness until it has so many runs, side by side, and add a line for each to runs.jsonl
  bench.py finish <run>..                               judge a run whose harness ended while this program was stopped
  bench.py blame <run> <defect>                         name the proven defect of furb by which a run failed, with what shows it: the table then also tells the rate without it
  bench.py board <results>                              keep what the public Harness Leaderboard counted on the tasks of flash, from a copy of its folder results
  bench.py table [option]..                             a row for each harness beside the public board, as Markdown, and on what furb loses. --label chooses among the runs of furb
  bench.py verdict [option]..                           whether furb solves as many of the tasks as Claude Code and Pi, for fewer tokens and less money
  bench.py why <run>..                                  where the tokens of a run of furb went, by cause
  bench.py parts <run>..                                what the last request of a run holds, in tokens: its rules, its tools, what the model wrote, what it read
  bench.py turns <run> [turn]..                         each turn of that request with its tokens and how many stood there already, or these turns whole

Options: --model sonnet|flash, --tasks five|ten|a,b, --at-once 6, --furb <program>, --root <the tree of that program>, --label <word>, --token <file>

flash is DeepSeek V4.1 Flash at low effort through OpenRouter: every harness asks the meter of this program, which sets the model, the effort and the
host, and counts each call in calls.jsonl. No round begins that could pass BENCH_BOUND dollars in all, those of a subscription at the price of the list among them. sonnet, which is
taken when --model names none, is Claude Sonnet at medium effort on a subscription,
which Claude Code, Pi and furb reach through the program of Claude, and whose tokens stand in what they keep.

The tasks are features of real repositories from DeepSWE, each with hidden tests. A harness gets a home, a TMPDIR and a clone of its own under /tmp.
"""
import base64, collections, concurrent.futures, contextlib, csv, gzip, io, http.client, http.server, itertools, json, math, os, pathlib, re, select, shutil, signal, socket, sqlite3, statistics, subprocess, sys, threading, time, tomllib

HOME = pathlib.Path.home()
STORE = pathlib.Path(os.environ.get("BENCH_STORE", HOME / "src/github.com/uael/tmp/furb-v2-bench/native"))
BASE, SPECS, ROOMS = STORE / "base", pathlib.Path(os.environ.get("BENCH_TASKS", STORE.parent / "deepswe/tasks")), pathlib.Path("/private/tmp/bench")
APPS, BOARD = STORE / "apps", pathlib.Path(__file__).resolve().with_name("board.json")
RUNS, CALLS = pathlib.Path(__file__).resolve().with_name("runs.jsonl"), STORE.parent / "calls.jsonl"
BOUND, LONGEST = float(os.environ.get("BENCH_BOUND", "10")), 1800
FIVE = {  # what makes each task ready, after its clone. All of them were chosen before any run
  "httpx-streaming-json-iteration": "uv venv -q --seed --python 3.13 ../httpx-venv && ../httpx-venv/bin/python -m pip install -q -r requirements.txt",
  "ts-pattern-match-each": "npm ci --include=dev --no-audit --no-fund --ignore-scripts",
  "awilix-async-container-initialization": "npm install --include=dev --no-audit --no-fund --ignore-scripts && git checkout -- package-lock.json",
  "updo-policy-alerting": "go mod download && go build ./...",
  "anko-typed-variable-bindings": "go build ./...",
}
TEN = {  # the first ten of DeepSWE, in the order of the SHA-256 of their names, that a Mac plays with git, uv, npm, pnpm and go alone and whose judge holds both ways, one for each repository
  "clack-async-autocomplete-options": "pnpm install --no-frozen-lockfile",
  "fastapi-deprecation-response-headers": """uv venv -q --seed -p 3.13 ../fastapi-venv && UV_EXCLUDE_NEWER=2026-05-20T00:00:00Z uv pip install -q -p ../fastapi-venv/bin/python -e ".[all]" pytest pytest-timeout "pytest-xdist[psutil]" pytest-cov pytest-sugar "anyio[trio]" httpx "inline-snapshot[black]" dirty-equals orjson ujson python-multipart sqlmodel flask pyjwt "pwdlib[argon2]" a2wsgi pyyaml "strawberry-graphql<1" coverage sqlalchemy starlette==1.0.0""",
  "obsidian-linter-auto-table-of-contents": "pnpm install --ignore-scripts",
  "kombu-single-active-consumer-priority": """uv venv -q --seed -p 3.13 ../kombu-venv && uv pip install -q -p ../kombu-venv/bin/python -e ".[msgpack,yaml,redis,mongodb,sqs,zookeeper,sqlalchemy,pyro,consul,confluentkafka]" -r requirements/test.txt""",
  "testem-bail-on-test-failure": "npm install --include=dev --no-audit --no-fund && npm install --no-save --no-audit --no-fund node@22",  # its yargs does not load in Node 26
  "psd-tools-blend-range-api": """uv venv -q --seed -p 3.13 ../psd-venv && uv pip install -q -p ../psd-venv/bin/python attrs typing_extensions "Pillow>=10.3.0" numpy "pytest<9" pytest-cov scipy scikit-image setuptools""",
  "etree-xml-diff-patch": "go mod download",
  "happy-dom-abort-pending-body-reads": "npm install --include=dev --ignore-scripts --no-audit --no-fund",
  "aiomonitor-task-snapshots-diff": "uv venv -q --seed -p 3.13 ../aiomonitor-venv && SETUPTOOLS_SCM_PRETEND_VERSION=0.7.1 uv pip install -q -p ../aiomonitor-venv/bin/python -e . pytest==8.3.3 pytest-asyncio==0.24.0 pytest-aiohttp==1.0.5 aioconsole==0.8.1 aiohttp==3.10.10 aiotools==1.7.0 attrs==24.2.0 setuptools",
  "task-task-graph-export": "go mod download",
}
SETS, TASKS = {"five": FIVE, "ten": TEN}, FIVE | TEN
MAKER = ("api.anthropic.com",)  # the hosts to which a model on a subscription may speak
MODELS = {"flash": ("deepseek/deepseek-v4.1-flash", "low"), "sonnet": ("claude-sonnet-5-6", "medium")}
WINDOW, LONGEST_REPLY = 1048576, 393216
HOSTS = ["deepinfra/fp8", "coreweave/fp8"]
LIST = {"flash": (0.2, 0.006, 0.6), "sonnet": (2.5, 0.1, 10)}  # dollars for a million tokens: new, from the cache, written. What is new to Claude is written to its cache
INSTALL = {  # each harness that has no program for all of a Mac, into its own folder of APPS, as its makers give it
  "oppi": "git clone -q https://github.com/huggingface/oppi oppi && cd oppi && git checkout -q 94b1db2 && cd lock && npm ci --ignore-scripts --no-audit --no-fund",
  "hermes": "git clone -q --depth 1 --branch v1.1.0 https://github.com/NousResearch/hermes-agent hermes && cd hermes && uv sync -q --frozen --python 3.14",  # its wheel is for Nix alone
  "bionic": "mkdir bionic && curl -sfL https://llmster.lmstudio.ai/download/0.1.6-1-darwin-arm64.full.tar.gz | tar xz -C bionic",
}
SMOKE = "Put the word done into the file done.txt, make a new branch and commit it there."
ONE = threading.Lock()


def sh(*words, **more): return subprocess.run([str(word) for word in words], capture_output=True, text=True, **more)


def near(task, home, tmp, app=None):
  """The environment of a task: the same for each harness and for the judge."""
  venv = BASE / (task.split("-")[0] + "-venv")
  paths = [venv / "bin"] * venv.exists() + [f"{app}/node_modules/.bin"] * (app is not None and (app / "node_modules/node").exists()) + [BASE / "go/bin", BASE / "npm/bin", "/opt/homebrew/bin", HOME / ".local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"]
  return {**({"PYTHONPATH": f"{app}/src:{app}"} if app and venv.exists() else {}), "PATH": ":".join(map(str, paths)), "HOME": str(home), "TMPDIR": str(tmp), "LANG": "en_US.UTF-8", "USER": os.environ["USER"], "LOGNAME": os.environ["USER"], "SHELL": "/bin/bash",
    "GOPATH": str(BASE / "go"), "GOCACHE": str(BASE / "gocache"), "GOFLAGS": "-modcacherw", "npm_config_update_notifier": "false", "GIT_AUTHOR_NAME": "dev", "GIT_AUTHOR_EMAIL": "dev@example.com", "GIT_COMMITTER_NAME": "dev", "GIT_COMMITTER_EMAIL": "dev@example.com"}


def clone(task, to):
  to.parent.mkdir(parents=True, exist_ok=True)
  sh("cp", "-cR", BASE / task, to, check=True)


# The judge

def judge(task, patch, at):
  """What the hidden tests say of a patch, by the judge of the task itself, whose paths alone are moved."""
  shutil.rmtree(at, ignore_errors=True); clone(task, at / "app")
  for part in ("home", "tmp", "logs/verifier", "logs/artifacts"): (at / part).mkdir(parents=True)
  shutil.copytree(SPECS / task / "tests", at / "tests")
  for path in (at / "tests").iterdir():
    text = path.read_text(errors="surrogateescape")
    if path.name in ("test.sh", "test.patch", "config.json"):
      text = re.sub(r"(?<![\w.}/])/(app|logs|tests)(?=[/\s\"';:)]|$)", rf"{at}/\1", text, flags=re.M); text = re.sub(r"/opt/(jest-)?ctrf\b", str(BASE / f"ctrf-{task}"), text)
    path.write_text(text, errors="surrogateescape")
  (at / "logs/artifacts/model.patch").write_bytes(patch)
  env = near(task, at / "home", at / "tmp", at / "app") | {"APP_DIR": str(at / "app"), "TESTS_DIR": str(at / "tests"), "VERIFIER_DIR": str(at / "logs/verifier"), "ARTIFACTS_DIR": str(at / "logs/artifacts")}
  try: said = subprocess.run(["nice", "bash", str(at / "tests/test.sh")], cwd=at / "app", env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=1200).stdout
  except subprocess.TimeoutExpired as slow: said = (slow.stdout or b"") + b"\nthe judge took more than 1200 s"
  (at / "said.txt").write_bytes(said)
  got = at / "logs/verifier/reward.json"
  if not got.exists(): raise RuntimeError(f"the judge of {task} gave no verdict: {said[-600:].decode(errors='replace')}")
  return json.loads(got.read_text())


def prepare():
  def ready(task):
    app, meta = BASE / task, tomllib.loads((SPECS / task / "task.toml").read_text())["metadata"]
    if not (app / ".git/ready").exists():
      done = sh("bash", "-ec", f"""rm -rf {app}; mkdir -p {app}; cd {app}
git init -q -b main; git fetch -q --depth 1 {meta["repository_url"]} {meta["base_commit_hash"]}; git checkout -q -B main FETCH_HEAD; rm -f .git/FETCH_HEAD
git config core.hooksPath /dev/null; {TASKS[task]}; git ls-files -o --exclude-standard >> .git/info/exclude; git checkout -q -- .; touch .git/ready""", env=near(task, HOME, "/tmp"))
      if done.returncode: raise RuntimeError(f"{task}: {done.stderr[-800:]}")
    ctrf = BASE / f"ctrf-{task}"
    if "/opt/" in (image := (SPECS / task / "environment/Dockerfile").read_text()) and not (ctrf / "node_modules").exists():
      ctrf.mkdir(parents=True, exist_ok=True); sh("npm", "install", "--no-audit", "--no-fund", *dict.fromkeys(re.findall(r"\b(?:jest|mocha)-[\w-]+@[\d.]+", image)), cwd=ctrf, check=True)
    right = judge(task, (SPECS / task / "solution/solution.patch").read_bytes(), ROOMS / "judge" / f"{task}-right")
    wrong = judge(task, b"", ROOMS / "judge" / f"{task}-wrong")
    return task, right, wrong
  BASE.mkdir(parents=True, exist_ok=True)
  for tool in ("github.com/ctrf-io/go-ctrf-json-reporter/cmd/go-ctrf-json-reporter@v0.1.0", "golang.org/x/tools/cmd/goyacc@v0.42.0"):
    if not (BASE / "go/bin" / tool.split("@")[0].split("/")[-1]).exists(): sh("go", "install", tool, env=near("", HOME, "/tmp"), check=True)
  APPS.mkdir(parents=True, exist_ok=True)
  for name, words in INSTALL.items():
    if not (APPS / name).exists(): sh("bash", "-ec", words, cwd=APPS, check=True)
  if not (BASE / "npm/bin/junit-to-ctrf").exists(): sh("npm", "install", "-g", "--prefix", BASE / "npm", "junit-to-ctrf@0.0.14", check=True)
  with concurrent.futures.ThreadPoolExecutor(3) as side: found = [*side.map(ready, chosen("tasks", TASKS))]
  for task, right, wrong in found:
    fits = right["reward"] == 1 and wrong["reward"] == 0
    print("holds" if fits else "BROKEN", task, "solution", [right[k] for k in ("f2p_passed", "f2p_total", "p2p_passed", "p2p_total")], "no change", [wrong[k] for k in ("f2p_passed", "f2p_total", "p2p_passed", "p2p_total")])
  sys.exit(any(right["reward"] != 1 or wrong["reward"] for _, right, wrong in found))


# The meter

class Meter(http.server.BaseHTTPRequestHandler):
  """Stands between each harness and OpenRouter. It holds the key, asks the same model of each harness and counts what each call used."""
  protocol_version, flying, ended, key = "HTTP/1.1", 0, set(), ""

  def log_message(self, *_): pass

  def plain(self, status, value):
    text = json.dumps(value).encode()
    self.send_response(status); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(text))); self.end_headers(); self.wfile.write(text)

  def do_GET(self):
    name = MODELS["flash"][0]
    self.plain(200, {"object": "list", "data": [{"id": name, "object": "model", "name": name, "context_length": WINDOW, "supported_parameters": ["reasoning", "tools", "max_tokens"], "architecture": {"input_modalities": ["text", "image"], "output_modalities": ["text"]}, "top_provider": {"context_length": WINDOW, "max_completion_tokens": LONGEST_REPLY}}]})

  def do_POST(self):
    raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
    _, run, *rest = self.path.split("?")[0].strip("/").split("/"); rest = "/".join(rest)
    row = {"trial": run, "t": round(time.time(), 2), "path": rest}
    if run in Meter.ended: return self.plain(410, {"error": {"message": "this run has ended", "code": 410}})
    if rest not in ("v1/chat/completions", "rc/v1/chat/completions", "v1/messages"): return self.plain(404, {"error": {"message": f"no {rest} here", "code": 404}})
    with ONE:
      if spent() + Meter.flying * 0.05 >= BOUND: return self.plain(402, {"error": {"message": "the bound of dollars of the bench is reached", "code": 402}})
      Meter.flying += 1
    try: self.ask(json.loads(raw), row, rest)
    finally:
      with ONE: Meter.flying -= 1

  def ask(self, body, row, rest):
    kept = STORE / "bodies" / row["trial"]; kept.mkdir(parents=True, exist_ok=True)
    for name in ["first"] * (not (kept / "first.json.gz").exists()) + ["last"]: (kept / f"{name}.json.gz").write_bytes(gzip.compress(json.dumps(body).encode(), 3))
    name, effort = MODELS["flash"]; claude = rest == "v1/messages"
    row["asked"] = {"messages": len(body.get("messages") or []), "tools": len(body.get("tools") or []), "effort": body.get("reasoning_effort") or body.get("reasoning") or body.get("output_config") or body.get("thinking")}
    for part in ("reasoning_effort", "stream_options", "models", "route", "plugins", "transforms", "context_management", "betas"): body.pop(part, None)
    body.update(model=name, provider={"order": HOSTS, "allow_fallbacks": False})
    body.update({"thinking": {"type": "adaptive"}, "output_config": {"effort": effort}} if claude else {"reasoning": {"effort": effort}, "usage": {"include": True}})
    began, used, sent, head = time.time(), {}, False, None
    up = http.client.HTTPSConnection("openrouter.ai", timeout=600)
    try:
      up.request("POST", "/api/v1/" + ("messages" if claude else "chat/completions"), json.dumps(body), {"Authorization": "Bearer " + Meter.key, "Content-Type": "application/json", "anthropic-version": "2023-06-01", "X-Title": "furb bench"})
      answer = up.getresponse(); row["status"], kind = answer.status, answer.getheader("Content-Type") or "application/json"
      if answer.status != 200 or not body.get("stream"):
        data = answer.read(); got = json.loads(data) if data.strip().startswith(b"{") else {}; used = got.get("usage") or {}
        if got.get("error") or answer.status != 200: row["error"] = data[:400].decode(errors="replace")
        self.send_response(answer.status); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(data)))
        for one in ("Retry-After", "X-RateLimit-Reset"):
          if answer.getheader(one): self.send_header(one, answer.getheader(one))
        self.end_headers(); sent = True; self.wfile.write(data)
      else:
        self.send_response(200); self.send_header("Content-Type", kind); self.send_header("Connection", "close"); self.end_headers(); sent = self.close_connection = True
        for line in answer:
          if line.startswith(b"data:") and line[5:].strip() not in (b"", b"[DONE]"):
            event = json.loads(line[5:]); head = head or time.time(); row["id"] = row.get("id") or event.get("id") or (event.get("message") or {}).get("id")
            used = {**used, **((event.get("message") or {}).get("usage") or {}), **(event.get("usage") or {})}
            if event.get("error"): row["error"] = json.dumps(event["error"])[:400]
            for choice in event.get("choices") or []:
              row["finish"] = choice.get("finish_reason") or row.get("finish"); delta = choice.get("delta") or {}
              if rest[:3] == "rc/" and delta.keys() & {"reasoning", "reasoning_details"}:  # fx sends each fragment of a thought back, unless it comes as one text
                delta.pop("reasoning_details", None); text = delta.pop("reasoning", None)
                if text: delta["reasoning_content"] = text
            if rest[:3] == "rc/": line = b"data: " + json.dumps(event).encode() + b"\n"
          self.wfile.write(line)
          if line == b"\n": self.wfile.flush()
    except (BrokenPipeError, ConnectionResetError): row["left"] = True
    except Exception as fault:
      row["error"] = f"{type(fault).__name__}: {fault}"[:400]; row.setdefault("status", 599)
      if not sent: self.plain(502, {"error": {"message": "the meter could not reach OpenRouter", "code": 502}})
    finally: up.close()
    took = time.time() - began
    if not (used.get("prompt_tokens") or used.get("output_tokens")) and row.get("id"): used = billed(row["id"])
    read = (used.get("prompt_tokens_details") or {}).get("cached_tokens") or used.get("cache_read_input_tokens") or 0
    whole = used.get("prompt_tokens") or (used.get("input_tokens") or 0) + read + (used.get("cache_creation_input_tokens") or 0)
    out = used.get("completion_tokens") or used.get("output_tokens") or 0
    note(CALLS, {**row, "s": round(took, 2), "first_s": head and round(head - began, 2), "input": whole, "cached": read, "output": out, "thought": (used.get("completion_tokens_details") or {}).get("reasoning_tokens"), "usd": used.get("cost") or price("flash", whole, read, out), "list_usd": price("flash", whole, read, out)})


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


def price(model, whole, read, out): return round(((whole - read) * LIST[model][0] + read * LIST[model][1] + out * LIST[model][2]) / 1e6, 7)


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
  """The dollars of the bench since it began: what OpenRouter billed for each call, and the list price of each run on a subscription."""
  return sum(row.get("usd") or 0 for row in lines(CALLS)) + sum(row.get("usd") or 0 for row in lines(RUNS) if row["model"] == "sonnet")
def note(path, row):
  with ONE, open(path, "a") as file: file.write(json.dumps(row) + "\n")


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
  if run.model == "sonnet": return ["pi", "-p", "--no-extensions", "-e", str(HOME / ".pi/agent/git/github.com/uael/pi-claude-session"), "--model", f"claude-session/{run.name}", "--thinking", run.effort, "--", run.text], {"CLAUDE_CODE_OAUTH_TOKEN": run.token, "PI_SKIP_VERSION_CHECK": "1"}
  put(run.home / ".pi/agent/models.json", {"providers": {"bench": {"baseUrl": run.url + "/v1", "api": "openai-completions", "apiKey": "bench", "models": [{"id": run.name, "reasoning": True, "input": ["text", "image"], "contextWindow": WINDOW, "maxTokens": LONGEST_REPLY, "compat": {"supportsDeveloperRole": False, "supportsReasoningEffort": True}}]}}})
  return [program, "-p", "--model", f"bench/{run.name}", "--thinking", run.effort, "--", run.text], {"PI_SKIP_VERSION_CHECK": "1"}


def oppi(run): return pi(run, str(APPS / "oppi/bin/oppi"))


def opencode(run):
  put(run.home / ".config/opencode/opencode.json", {"providers": {"huggingface": {"name": "bench", "package": "@opencode/ai/providers/openai-compatible", "env": ["BENCH_KEY"], "settings": {"baseURL": run.url + "/v1"}, "models": {run.name: {"settings": {"reasoningEffort": run.effort}, "limit": {"context": WINDOW, "output": LONGEST_REPLY}, "capabilities": {"input": ["text", "image"]}}}}},
    "permissions": [{"action": "experimental_image_generate", "resource": "*", "effect": "deny"}], "websearch": False})
  return [str(HOME / ".opencode/bin/opencode"), "run", "--standalone", f"--model=huggingface/{run.name}", "--auto", "--", run.text], {"BENCH_KEY": "bench"}


def fx(run):
  put(run.home / ".fx/settings.json", {"provider": "bench", "providers": {"bench": {"protocol": "openai-chat-completions", "base_url": run.url + "/rc/v1", "auth": {"type": "bearer", "env": "BENCH_KEY"}, "model_metadata": {run.name: {"context_window": WINDOW, "supports_tool_use": True, "supports_vision": True}}}}, "models": {"bench": run.name}, "effort": run.effort})
  return [str(STORE / "bin/fx"), "ask", "--yolo", "--json", "--", run.text], {"BENCH_KEY": "bench", "FX_PROVIDER": "bench", "FX_MODEL": run.name, "FX_AUTO_UPGRADE": "0", "FX_SOUND": "0"}


def goose(run):
  put(run.home / ".config/goose/custom_providers/bench.json", {"name": "bench", "engine": "openai", "display_name": "bench", "api_key_env": "BENCH_KEY", "base_url": run.url + "/v1", "models": [{"name": run.name, "supports_vision": True}], "dynamic_models": False, "requires_auth": True})
  return [str(STORE / "bin/goose"), "run", f"--text={run.text}"], {"BENCH_KEY": "bench", "GOOSE_PROVIDER": "bench", "GOOSE_MODEL": run.name, "GOOSE_MODE": "auto", "GOOSE_DISABLE_KEYRING": "1", "GOOSE_CONTEXT_LIMIT": str(WINDOW), "GOOSE_MAX_TOKENS": str(LONGEST_REPLY), "GOOSE_THINKING_EFFORT": run.effort, "GOOSE_TELEMETRY_OFF": "1"}


def hermes(run):
  put(run.home / ".hermes/config.yaml", {"model": {"default": run.name, "provider": "custom", "base_url": run.url + "/v1", "api_key": "bench", "context_length": WINDOW, "supports_vision": True}, "agent": {"disabled_toolsets": ["web", "browser"]}})
  start = '"$0" gateway run --quiet --idle-exit --sessions-only & for ((n = 0; n < 300; n++)); do grep -qs "Press Ctrl" "$HERMES_HOME/logs/gateway.log" && break; sleep 1; done; exec "$0" "$@"'  # its chat waits 90 s for its gateway, and no longer
  return ["bash", "-c", start, str(APPS / "hermes/.venv/bin/hermes"), "--yolo", "chat", "-Q", "--model", run.name, "--provider", "custom", "--reasoning", run.effort, "-q", run.text], {"HERMES_HOME": str(run.home / ".hermes")}


def bionic(run):
  at = run.home / ".lmstudio"; put(run.home / ".lmstudio-home-pointer", str(at)); chosen = {"type": "externalApi", "model": "bench"}
  put(at / ".internal/settings.json", {"updates": {"automaticDownloadsEnabled": False}, "developer": {"betaDangerouslyEnableAgentControlAPI": True}, "agent": {"rootModelSpecifier": chosen, "webSearchEnabled": False, "explorationSubagentEnabled": True}})
  put(at / "apps/bionic/external-api-models.json", {"CONSENT": True, "models": {"bench": {"enabled": True, "apiStyle": "chatCompletions", "baseUrl": run.url + "/v1", "apiKey": "bench", "model": run.name, "maxContextLength": WINDOW, "maxOutputTokens": LONGEST_REPLY, "vision": True, "reasoningLevels": {run.effort: run.effort}}}})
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
  put(run.home / ".config/furb/config.json", {"providers": {"bench": {"protocol": "chat", "url": run.url + "/v1", "key": "bench", "models": {run.name: {"window": WINDOW, "output": LONGEST_REPLY, "reasoning": True, "images": True, "efforts": ["low", "medium", "high"]}}}}})
  return [str(STORE / "bin/furb-land"), "prompt", "--model", f"bench:{run.name}/{run.effort}", run.text], {"FURB_CONFIG_DIR": str(run.home / ".config/furb"), "FURB_HOME": str(run.home / ".furb")}


def furb(run):
  env = {"FURB_HOME": str(run.home / "furb"), "FURB_ROOT": given["root"], "FURB_INTERPRETER": str(HOME / ".cache/furb-v2/interpreter")}
  if run.model == "flash": put(run.home / "furb/furb.toml", f'model = "bench/{run.name}/{run.effort}"\n[[kits.openai.services]]\nname = "bench"\nurl = "{run.url}/v1"\nwindow = {WINDOW}\n')
  else: put(run.room / "token", run.token); put(run.home / "furb/furb.toml", f'model = "sonnet/{run.effort}"\n[[kits.claude.accounts]]\nname = "main"\ntoken = {{ file = "{run.room}/token" }}\n')
  return [given["furb"], "run", run.text], env


HARNESSES = {one.__name__.replace("_", "-"): one for one in (furb, furb_land, claude, pi, oppi, fx, opencode, goose, hermes, bionic)}
VERSION = {  # what says the version of each. furb is the name of its tree
  "furb-land": [STORE / "bin/furb-land", "--version"], "claude": ["claude", "--version"], "pi": ["pi", "--version"], "oppi": ["git", "-C", APPS / "oppi", "log", "-1", "--format=0.1.0 of %h on Pi 1.2.0"], "fx": [STORE / "bin/fx", "--version"],
  "opencode": [HOME / ".opencode/bin/opencode", "--version"], "goose": [STORE / "bin/goose", "--version"], "hermes": ["git", "-C", APPS / "hermes", "log", "-1", "--format=1.1.0 of %h"], "bionic": ["echo", "llmster 0.1.6+1"]}


def walls(run):
  """What a harness may reach: the meter, its room and its programs, and neither the network but the door of a subscription, nor what this bench holds, nor what else stands on the machine. The tasks are public with
  their solutions, and with an open network others took them: goose laid the published solution over its clone and was judged as solved. With no network each one searched the whole disk
  for another copy, up to ten minutes, so the large folders are not listed and a search of all ends in seconds. Nothing is written in the home of the person, whatever HOME says."""
  under = lambda kind, *paths: " ".join(f'({kind} "{path}")' for path in paths)
  return (f'(version 1)(allow default)(deny network-outbound (remote ip "*:*"))(allow network-outbound (remote ip "localhost:*"))'
    f'(deny file-read-data {under("literal", "/private/tmp", "/private/var/run", "/Users", "/Applications", "/Library", "/System", "/System/Library")} {under("subpath", "/System/Volumes", "/Volumes", ROOMS, HOME)})(deny file-write* {under("subpath", ROOMS, HOME)})'
    f'(allow file-read-data {under("subpath", *[HOME / part for part in (".local", ".opencode", ".pi/agent/bin", ".pi/agent/install", ".pi/agent/git/github.com/uael/pi-claude-session", ".cache/uv", ".cache/furb-v2")])} {under("literal", pathlib.Path(__file__).resolve())})'
    f'(allow file-read-data file-write* {under("subpath", run.room, *[STORE / part for part in ("base", "apps", "bin", "v2")])})')


class Run:
  def __init__(self, harness, task, model, port=0, name=""):
    with ONE:
      for number in itertools.count(1):  # another bench.py can play beside this one
        self.id = name or f"{harness}-{task.split('-')[0]}-{model[0]}{number}"; self.kept = STORE / "runs" / self.id
        try: self.kept.mkdir(parents=True, exist_ok=bool(name)); break
        except FileExistsError: pass
    self.harness, self.task, self.model = harness, task, model; self.name, self.effort = MODELS[model]
    self.room = ROOMS / self.id; self.home = self.room / "home"
    if not name:
      shutil.rmtree(self.room, ignore_errors=True)
      for part in ("home", "tmp"): (self.room / part).mkdir(parents=True)
    self.door = f"http://{self.id}:door@127.0.0.1:{given.get('door')}"
    self.url, self.text = f"http://127.0.0.1:{port}/t/{self.id}", SMOKE if task == "smoke" else (SPECS / task / "instruction.md").read_text().strip()
    self.token = pathlib.Path(given["token"]).expanduser().read_text().strip() if model == "sonnet" else ""

  def play(self):
    clone(self.task, self.room / "app"); words, more = HARNESSES[self.harness](self)
    env = near(self.task, self.home, self.room / "tmp", self.room / "app") | more
    if self.model == "sonnet": env |= {name: self.door for name in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy")} | {"NO_PROXY": "localhost,127.0.0.1"}
    row = {"run": self.id, "t": round(time.time()), "harness": self.harness, "task": self.task, "model": self.model, "label": given["label"], "version": given["versions"][self.harness], "closed": True}; put(self.kept / "began.json", row); began = time.time()
    with open(self.kept / "said.txt", "wb") as said:
      child = subprocess.Popen(["sandbox-exec", "-p", walls(self), *words], cwd=self.room / "app", env=env, stdin=subprocess.DEVNULL, stdout=said, stderr=subprocess.STDOUT, start_new_session=True)
      try: row["code"] = child.wait(LONGEST)
      except subprocess.TimeoutExpired: row["code"] = "timeout"
    row["s"] = round(time.time() - began, 1); Meter.ended.add(self.id)
    try: os.killpg(child.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError): pass
    if row["code"] in (126, 127): raise RuntimeError(f"it did not start: {(self.kept / 'said.txt').read_text(errors='replace')[-300:]}")
    return self.finish(row)

  def finish(self, row):
    """Counts and judges what the harness left, keeps its log and removes its room."""
    row.setdefault("s", round((self.kept / "said.txt").stat().st_mtime - row["t"], 1))
    sh("python3", "-I", HOME / ".agents/skills/machine/ended.py", self.room, "--kill")
    if self.task == "smoke": row |= used(self, row["t"]) | {"done": "done" in sh("git", "log", "--all", "-p", "--format=", "--", "done.txt", cwd=self.room / "app").stdout}; row["done"] and shutil.rmtree(self.room, ignore_errors=True); return row  # the room of one that failed stays, with its logs
    base = tomllib.loads((SPECS / self.task / "task.toml").read_text())["metadata"]["base_commit_hash"]
    patch = subprocess.run(["git", "diff", "--binary", base, "HEAD"], cwd=self.room / "app", capture_output=True).stdout; (self.kept / "model.patch").write_bytes(patch)
    row["open_edits"] = len(sh("git", "status", "--porcelain", cwd=self.room / "app").stdout.splitlines())
    for n, path in enumerate(self.logs()): shutil.copy(path, self.kept / f"log{n or ''}")
    row |= used(self, row["t"]); why = self.broken(row); row |= {"broken": why} if why else {}; note(STORE / "unjudged.jsonl", row)
    row |= {k: v for k, v in judge(self.task, patch, ROOMS / "judge" / self.id).items() if k in ("reward", "f2p_passed", "f2p_total", "p2p_passed", "p2p_total")}
    note(RUNS, row); shutil.copy(ROOMS / "judge" / self.id / "said.txt", self.kept / "judge.txt")
    for part in (self.room, ROOMS / "judge" / self.id): shutil.rmtree(part, ignore_errors=True)
    return row

  def broken(self, row):
    """What of the machine or the network ended a run, and not its model: it stands in no table and is played again."""
    if not row["calls"]: return "it asked no model: " + (self.kept / "said.txt").read_text(errors="replace")[-300:]
    ways = [way for way in lines(STORE / "door.jsonl" if self.model == "sonnet" else CALLS) if way["trial"] == self.id and way["t"] > row["t"] - 1]
    if ways and (last := ways[-1]).get("error"): return f"its last call failed: {last['error']}"

  def logs(self): return sorted(path for path in self.home.rglob("log" if self.harness == "furb" else "*.jsonl") if path.is_file() and (self.harness == "furb" or "/projects/" in str(path)))


def blame(run, defect):
  """Names the proven defect of furb by which a run failed, with the case or the landing that shows it."""
  rows = lines(RUNS); failed = [row for row in rows if row["run"] == run and row["harness"] == "furb" and not row["reward"]]
  if not failed: sys.exit(f"no failed run of furb is named {run}")
  failed[-1]["defect"] = defect; put(RUNS, "".join(json.dumps(row) + "\n" for row in rows))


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
  began, counted, ended = {}, {}, {}
  for at, words in said:
    if words[0] == "reply": began[names[len(began)]] = at, sum(len(text) for _, text in words[4])
    elif words[0] == "done" and words[1] in began and words[2] and words[2][2]: counted[words[1]], ended[words[1]] = words[2][2], at
    elif words[0] == "stop" and words[2] in began and words[2] not in counted: ended[words[2]] = at
  speed, past, rows = sum(one["out"] for one in counted.values()) / max(1, sum(ended[name] - began[name][0] for name in counted)), 0, []
  for name in began:
    if name in counted: one = counted[name]; past = sum(one.get(k) or 0 for k in ("read", "written", "new")); rows.append((past, one.get("read") or 0, one["out"]))
    elif name in ended: new = round(began[name][1] / 3.2); rows.append((past + new, past, round(speed * (ended[name] - began[name][0])))); past += new
  return rows


def used(run, since=0):
  """The calls of a run with their tokens, at the price of the list. A run that was taken away gave its name to the next, so what came before this one began is not its own."""
  if run.model == "flash": rows = [(c.get("input") or 0, c.get("cached") or 0, c.get("output") or 0) for c in lines(CALLS) if c["trial"] == run.id and c.get("status") == 200 and c["t"] > since - 1]
  elif run.harness == "furb": rows = [row for log in run.logs() for row in replies(log)]
  else:
    seen = {}
    for path in run.logs():
      for line in open(path, errors="replace"):
        if '"usage"' not in line: continue
        try: said = json.loads(line).get("message") or {}
        except ValueError: continue
        if said.get("usage") and said.get("model") != "<synthetic>":
          u = said["usage"]; read = u.get("cache_read_input_tokens") or 0
          seen[said["id"]] = ((u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + read, read, u.get("output_tokens") or 0, (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0)
    rows = [*seen.values()]
  whole, read, out = (sum(row[n] for row in rows) for n in range(3))
  hour = sum(row[3] for row in rows if row[3:]) * 1.5e-6  # Claude Code keeps its cache for an hour, whose write costs 4 dollars a million on Sonnet, not 2.5
  return {"calls": len(rows), "input": whole, "cached": read, "output": out, "usd": round(price(run.model, whole, read, out) + hour, 7), "first_input": rows[0][0] if rows else 0, "most_input": max((row[0] for row in rows), default=0)}


def served(names):
  """Opens the meter and asks each harness for its version."""
  if unknown := {*names} - {*HARNESSES}: sys.exit(f"no harness is named {sorted(unknown)}: {', '.join(HARNESSES)}")
  given["versions"] = {"furb": pathlib.Path(given["root"]).name} | {name: ((sh(*VERSION[name]).stdout or "").strip().splitlines()[-1:] or ["?"])[0].strip() for name in names if name != "furb"}
  if given["model"] == "flash":
    if not (own := os.environ.get("BENCH_OPENROUTER")): sys.exit("flash is paid at OpenRouter for each call, so no round asks it by itself: let BENCH_OPENROUTER name a file with a key for it")
    Meter.key = pathlib.Path(own).expanduser().read_text().strip()
  servers = [http.server.ThreadingHTTPServer(("127.0.0.1", 0), one) for one in (Meter, Door)]
  for server in servers: threading.Thread(target=server.serve_forever, daemon=True).start()
  given["door"] = servers[1].server_port; return servers[0].server_port


def dearest(names):
  """What runs of these harnesses cost at most: each as the dearest of its harness on this model until now, and one that never ran as the dearest of all."""
  seen = [(row["harness"], row["usd"]) for row in lines(RUNS) if row["model"] == given["model"] and row.get("usd")]; most = max((usd for _, usd in seen), default=1)
  return sum(max((usd for one, usd in seen if one == name), default=most) for name in names)


def smoke(harnesses):
  names, app = harnesses.split(","), BASE / "smoke"; port = served(names)
  if not app.exists(): app.mkdir(parents=True); sh("sh", "-c", "echo A folder to try in > README.md && git init -q -b main && git add . && git -c user.name=dev -c user.email=dev@example.com commit -qm first", cwd=app, check=True)
  def one(name):
    run = Run(name, "smoke", given["model"], port); row = run.play(); said = (run.kept / "said.txt").read_text(errors="replace")
    print(f"{'works' if row['done'] else 'FAILS'} {name} {row['version']}: code {row['code']}, {row['s']} s, {row['calls']} calls, {row['input']} tokens in, {row['usd']} dollars" + ("" if row["done"] else f"\n{said[-1500:]}"), flush=True); return row["done"]
  with concurrent.futures.ThreadPoolExecutor(len(names)) as side: sys.exit(not all([*side.map(one, names)]))


def play(rounds, harnesses):
  names, tasks = harnesses.split(","), asked(); had = collections.Counter((row["harness"], row["task"]) for row in shown(tasks)); todo = [(name, task) for n in range(int(rounds)) for task in tasks for name in names if had[name, task] <= n]; cost, paid = dearest([name for name, _ in todo]), spent()
  if paid + cost > BOUND: sys.exit(f"{len(todo)} runs cost {cost:.2f} dollars at most, and {paid:.2f} of {BOUND:g} are spent: play fewer, or let BENCH_BOUND name another bound")
  print(f"{len(todo)} runs cost {cost:.2f} dollars at most, and {paid:.2f} of {BOUND:g} are spent", flush=True); port = served(names)
  def one(pair):
    try:
      for _ in range(2):
        if not (row := Run(*pair, given["model"], port).play()).get("broken"): break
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


def shown(tasks): return [row for row in lines(RUNS) if row.get("closed") and not row.get("broken") and row["task"] in tasks and row["model"] == given["model"] and (row["harness"] != "furb" or not given["label"] or row["label"] == given["label"])]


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


def verdict():
  run = lambda name, reward=1, n=100, usd=1.0: {"harness": name, "task": "a", "reward": reward, "input": n, "output": n, "usd": usd}
  others, less = [run("claude"), run("pi", 0)], run("furb", 1, 90, 0.9)
  cases = {"less and as many": ([less, *others], 0), "more tokens": ([run("furb", 1, 110, 0.9), *others], 2), "more money": ([run("furb", 1, 90, 1.1), *others], 2), "fewer solved": ([run("furb", 0, 90, 0.9), *others], 1), "no run of Pi": ([less, others[0]], 1), "no run of furb": (others, 1)}
  with contextlib.redirect_stdout(io.StringIO()): wrong = [f"the judge is wrong on a made run, {name}" for name, (rows, faults) in cases.items() if len(lower(rows, ["a"])) != faults]
  print(f"{len(cases)} made runs are judged right, so the control is seen" if not wrong else "the control is not seen")
  tasks = asked("ten"); wrong += lower(shown(tasks), tasks)
  print(*[f"FAULT {one}" for one in wrong] or ["furb solves as many of the tasks as Claude Code and Pi, for fewer tokens and less money"], sep="\n"); sys.exit(bool(wrong))


def why(*runs):
  """The tokens of a run of furb by cause: a part of the past is paid again by each reply after it."""
  cost, count, calls = collections.Counter(), collections.Counter(), r"\b(?:bash|read|write|ask|files)\("
  for log in [path for run in runs for path in sorted((STORE / "runs" / run).glob("log*"))]:
    with opened(log) as db: said = [(row, kind, json.loads(words or db.execute("select said from long where digest = ?", [long]).fetchone()[0])) for row, kind, words, long in db.execute("select row, kind, said, long from log order by row")]
    past, asked, start = [], {}, None
    for row, kind, words in said:
      if kind == "reply": asked[f"reply{row}"] = past = [*past[:words[3]], *map(tuple, words[4])]
      if kind != "done" or words[1] not in asked or not words[2] or not words[2][2]: continue
      parts, (code, _, one) = asked[words[1]], words[2]; sent, long = sum(one.get(k) or 0 for k in ("read", "written", "new")), sum(len(text) for _, text in parts)
      start = max(0, sent - long / 3.2) if start is None else start; each, seen = (sent - start) / max(1, long), set()
      cost["the start: rules and kits"] += start; cost["written by the model"] += one.get("out") or 0; count.update(replies=1, calls=len(re.findall(calls, code)), missed=(one.get("written") or 0) + (one.get("new") or 0))
      for name, text in parts:
        own = {line for line in text.splitlines() if len(line) > 12}
        cost["its own programs" if re.fullmatch(r"reply\d+", name) else "the request" if name.startswith(("ask", "room", "@")) else "told a second time" if len(own) > 3 and len(own & seen) > 0.6 * len(own) else "long results, over 2,000 tokens" if len(text) > 6400 and "reply" in name else "results" if "reply" in name else f"told by {name.split()[0].rstrip('0123456789')}"] += each * len(text); seen |= own
  for cause, n in cost.most_common(): print(f"{n / cost.total():6.1%} {n:12,.0f}  {cause}")
  print(dict(count))


def table():
  """A row for each harness, also for one that was never played, then on what furb loses to each. It fails while a harness lacks a task."""
  tasks = asked(); rows = shown(tasks); known = json.loads(BOARD.read_text()) if given["model"] == "flash" else {"tasks": {}, "whole": {}}
  of = lambda name, task=None: [row for row in rows if row["harness"] == name and task in (None, row["task"])]
  def likely(k, n, z=1.96):
    """Between which rates k of n lies in 95 of 100 draws, by Wilson."""
    mid, half = k / n + z * z / 2 / n, z * math.sqrt(k / n * (1 - k / n) / n + z * z / 4 / n / n); return f"{k / n:.0%} [{(mid - half) / (1 + z * z / n):.0%} {(mid + half) / (1 + z * z / n):.0%}]"
  def chance(a, n, b, m):
    """How often two harnesses that are equal differ by so much or more, by Fisher."""
    way = lambda x: math.comb(n, x) * math.comb(m, a + b - x) / math.comb(n + m, a + b); return sum(way(x) for x in range(max(0, a + b - m), min(n, a + b) + 1) if way(x) <= way(a) * 1.000001)
  def ratio(name, key):
    both = [(statistics.mean(map(key, of("furb", task))), statistics.mean(map(key, of(name, task)))) for task in tasks if of(name, task) and of("furb", task)]
    return math.exp(statistics.mean(math.log(a / b) for a, b in both)) if both else math.nan
  used = {"tokens": lambda row: row["input"] + row["output"], "new and written tokens": lambda row: row["input"] - row["cached"] + row["output"], "dollars": lambda row: row["usd"], "seconds": lambda row: row["s"]}
  wrong, losses = [], []
  print(f"| {given['model']} | solved | rate, and where it lies | the board on these tasks | the whole board | {' | '.join(task.split('-')[0] for task in tasks)} | tokens | new and written | dollars | seconds | calls |\n|{'---|' * (len(tasks) + 10)}")
  for name in sorted(HARNESSES, key=lambda name: -statistics.mean(row["reward"] for row in of(name)) if of(name) else 1):
    mine, public = of(name), {"claude": "claude-code"}.get(name, name); there = [known["tasks"][task][public] for task in tasks if public in known["tasks"].get(task, {})]; whole = known["whole"].get(public)
    if lacks := [task for task in tasks if not of(name, task)]: wrong.append(f"{name} has no run of {', '.join(lacks) if mine else 'any task'}")
    beside = [likely(*map(sum, zip(*there))) if there else "not there", f"{whole['macro']:.0%} [{whole['ci'][0]:.0%} {whole['ci'][1]:.0%}], rank {whole['rank']}" if whole else "not there"]
    if not mine: print(f"| {name} | never played | | {' | '.join(beside)} |{' |' * (len(tasks) + 5)}"); continue
    solved, mean = sum(row["reward"] for row in mine), lambda key: statistics.mean(map(key, mine))
    print(f"| {name} | {solved} of {len(mine)} | {likely(solved, len(mine))} | {' | '.join(beside)} | {' | '.join(''.join('-+'[row['reward']] for row in of(name, task)) for task in tasks)} | {mean(used['tokens']) / 1e6:.2f} M | {mean(used['new and written tokens']) / 1e3:.0f} k | {mean(used['dollars']):.4f} | {mean(used['seconds']):.0f} | {mean(lambda row: row['calls']):.0f} |")
    if name == "furb" or not of("furb"): continue
    ours = of("furb"); a = sum(row["reward"] for row in ours); worse = [f"{ratio(name, key):.2f} times its {what}" for what, key in used.items() if ratio(name, key) > 1.05]
    if a / len(ours) < solved / len(mine): worse.insert(0, f"{a} of {len(ours)} solved against {solved} of {len(mine)}, which equal ones show in {chance(a, len(ours), solved, len(mine)):.0%} of the draws")
    losses.append(f"furb loses to {name} on: " + "; ".join(worse) if worse else f"furb loses to {name} on nothing")
  if ended := [row for row in of("furb") if row.get("defect")]:
    left, solved = [row for row in of("furb") if not row.get("defect")], lambda some: f"{sum(row['reward'] for row in some)} of {len(some)}"
    print(f"\nfurb solved {solved(of('furb'))}, and {solved(left)} without the runs that a proven defect of furb ended: " + "; ".join(f"{row['run']}, {row['defect']}" for row in ended))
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


def turns(run, *which):
  """Each turn of the last request of a run with its tokens, and those of its lines that stood in an earlier turn already. The turns that which numbers are printed whole."""
  seen, read, twice = set(), 0, 0
  for n, turn in enumerate(json.loads(gzip.decompress((STORE / "bodies" / run / "last.json.gz").read_bytes()))["messages"]):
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
    body, sums, most = json.loads(gzip.decompress((STORE / "bodies" / run / "last.json.gz").read_bytes())), collections.Counter(), []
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
  return [*SETS[given["tasks"]]] if given["tasks"] in SETS else chosen("tasks", TASKS) if given["tasks"] else [*SETS[usual or {"flash": "five", "sonnet": "ten"}[given["model"]]]]


def chosen(option, known):
  names = [next((one for one in known if one.startswith(word)), None) for word in given[option].split(",")] if given[option] else [*known]
  if None in names: sys.exit(f"--{option} knows {', '.join(known)}")
  return names


given = {"model": "sonnet", "tasks": "", "at-once": "6", "furb": str(STORE / "bin/furb"), "root": "", "label": "", "token": "~/.config/furb/main.token"}
if __name__ == "__main__":
  words, todo = [], sys.argv[1:]
  while todo:
    one = todo.pop(0)
    if one[:2] == "--" and one[2:] in given and todo: given[one[2:]] = todo.pop(0)
    else: words.append(one)
  {one.__name__: one for one in (prepare, smoke, launch, play, finish, blame, board, table, verdict, why, parts, turns)}.get(words[0] if words else "", lambda *_: sys.exit(__doc__))(*words[1:])
