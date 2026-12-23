#!/usr/bin/env -S uv run -q --no-project --python 3.14 --with tiktoken python -I
"""Plays the same real tasks in furb and in other harnesses, on one model, and says what each used and whether hidden tests pass.

  bench.py prepare                                      clone each task with what it needs, then prove its judge: the known solution passes, no change fails
  bench.py play <rounds> <harness,..> [option]..        play each task in each harness, side by side, and add a line for each run to runs.jsonl
  bench.py table [option]..                             the table of what stands in runs.jsonl, as Markdown
  bench.py parts <run>..                                what the last request of a run holds, in tokens: its rules, its tools, what the model wrote, what it read

Options: --model flash|sonnet, --tasks a,b, --at-once 6, --furb <program>, --root <the tree of that program>, --label <word>, --token <file>

flash is DeepSeek V4.1 Flash at low effort through OpenRouter: every harness asks the meter of this program, which sets the model, the effort and the
host, counts each call in calls.jsonl, and refuses more than BENCH_BOUND dollars in all. sonnet is Claude Sonnet at medium effort on a subscription,
which Claude Code, Pi and furb reach through the program of Claude, and whose tokens stand in what they keep.

The tasks are features of real repositories from DeepSWE, each with hidden tests. A harness gets a home, a TMPDIR and a clone of its own under /tmp.
"""
import collections, concurrent.futures, gzip, hashlib, http.client, http.server, itertools, json, math, os, pathlib, re, shutil, signal, statistics, subprocess, sys, threading, time, tomllib

HOME = pathlib.Path.home()
STORE = pathlib.Path(os.environ.get("BENCH_STORE", HOME / "src/github.com/uael/tmp/furb-v2-bench/native"))
BASE, SPECS, ROOMS = STORE / "base", pathlib.Path(os.environ.get("BENCH_TASKS", STORE.parent / "deepswe/tasks")), pathlib.Path("/private/tmp/bench")
RUNS, CALLS = STORE / "runs.jsonl", STORE.parent / "calls.jsonl"
BOUND, LONGEST = float(os.environ.get("BENCH_BOUND", "10")), 1800
TASKS = {  # what makes each one ready, after its clone. All of them were chosen before any run
  "httpx-streaming-json-iteration": "uv venv -q --seed --python 3.13 ../httpx-venv && ../httpx-venv/bin/python -m pip install -q -r requirements.txt",
  "ts-pattern-match-each": "npm ci --include=dev --no-audit --no-fund --ignore-scripts",
  "awilix-async-container-initialization": "npm install --include=dev --no-audit --no-fund --ignore-scripts && git checkout -- package-lock.json",
  "updo-policy-alerting": "go mod download && go build ./...",
  "anko-typed-variable-bindings": "go build ./...",
}
MODELS = {"flash": ("deepseek/deepseek-v4.1-flash", "low"), "sonnet": ("claude-sonnet-5-6", "medium")}
WINDOW, LONGEST_REPLY = 1048576, 393216
HOSTS = ["deepinfra/fp8", "coreweave/fp8"]
LIST = {"flash": (0.2, 0.006, 0.6), "sonnet": (2, 0.1, 10)}  # dollars for a million tokens: new, from the cache, written
ONE = threading.Lock()


def sh(*words, **more): return subprocess.run([str(word) for word in words], capture_output=True, text=True, **more)


def near(task, home, tmp):
  """The environment of a task: the same for each harness and for the judge."""
  paths = [BASE / "httpx-venv/bin"] * (task[:5] == "httpx") + [BASE / "go/bin", "/opt/homebrew/bin", HOME / ".local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"]
  return {"PATH": ":".join(map(str, paths)), "HOME": str(home), "TMPDIR": str(tmp), "LANG": "en_US.UTF-8", "USER": os.environ["USER"], "LOGNAME": os.environ["USER"], "SHELL": "/bin/bash", "TERM": "dumb",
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
      text = re.sub(r"(?<![\w.}/])/(app|logs|tests)(?=[/\s\"';:)]|$)", rf"{at}/\1", text, flags=re.M).replace("/opt/jest-ctrf", str(BASE / f"ctrf-{task}"))
    path.write_text(text, errors="surrogateescape")
  (at / "logs/artifacts/model.patch").write_bytes(patch)
  env = near(task, at / "home", at / "tmp") | {"APP_DIR": str(at / "app"), "TESTS_DIR": str(at / "tests"), "VERIFIER_DIR": str(at / "logs/verifier"), "ARTIFACTS_DIR": str(at / "logs/artifacts")}
  if task[:5] == "httpx": env["PYTHONPATH"] = str(at / "app")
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
git config core.hooksPath /dev/null; {TASKS[task]}; touch .git/ready""", env=near(task, HOME, "/tmp"))
      if done.returncode: raise RuntimeError(f"{task}: {done.stderr[-800:]}")
    ctrf = BASE / f"ctrf-{task}"
    if "jest-ctrf" in (SPECS / task / "environment/Dockerfile").read_text() and not (ctrf / "node_modules").exists():
      ctrf.mkdir(parents=True, exist_ok=True); sh("npm", "install", "--no-audit", "--no-fund", *re.findall(r"jest-[\w-]+@[\d.]+", (SPECS / task / "environment/Dockerfile").read_text().split("npm install --no-audit")[-1])[:2], cwd=ctrf, check=True)
    right = judge(task, (SPECS / task / "solution/solution.patch").read_bytes(), ROOMS / "judge" / f"{task}-right")
    wrong = judge(task, b"", ROOMS / "judge" / f"{task}-wrong")
    return task, right, wrong
  BASE.mkdir(parents=True, exist_ok=True)
  for tool in ("github.com/ctrf-io/go-ctrf-json-reporter/cmd/go-ctrf-json-reporter@v0.1.0", "golang.org/x/tools/cmd/goyacc@v0.42.0"):
    if not (BASE / "go/bin" / tool.split("@")[0].split("/")[-1]).exists(): sh("go", "install", tool, env=near("", HOME, "/tmp"), check=True)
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
def spent(): return sum(row.get("usd") or 0 for row in lines(CALLS))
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


def pi(run):
  if run.model == "sonnet": return ["pi", "-p", "--no-extensions", "-e", str(HOME / ".pi/agent/git/github.com/uael/pi-claude-session"), "--model", f"claude-session/{run.name}", "--thinking", run.effort, "--", run.text], {"CLAUDE_CODE_OAUTH_TOKEN": run.token, "PI_SKIP_VERSION_CHECK": "1"}
  put(run.home / ".pi/agent/models.json", {"providers": {"bench": {"baseUrl": run.url + "/v1", "api": "openai-completions", "apiKey": "bench", "models": [{"id": run.name, "reasoning": True, "input": ["text", "image"], "contextWindow": WINDOW, "maxTokens": LONGEST_REPLY, "compat": {"supportsDeveloperRole": False, "supportsReasoningEffort": True}}]}}})
  return ["pi", "-p", "--model", f"bench/{run.name}", "--thinking", run.effort, "--", run.text], {"PI_SKIP_VERSION_CHECK": "1"}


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


def furb(run):
  env = {"FURB_HOME": str(run.home / "furb"), "FURB_ROOT": given["root"], "FURB_INTERPRETER": str(HOME / ".cache/furb-v2/interpreter")}
  if run.model == "flash": put(run.home / "furb/furb.toml", f'model = "bench/{run.name}/{run.effort}"\n[[kits.openai.services]]\nname = "bench"\nurl = "{run.url}/v1"\nwindow = {WINDOW}\n')
  else:
    own = [row.replace("~/", f"{HOME}/") for row in (HOME / "src/github.com/uael/tmp/furb-accounts/furb.toml").read_text().splitlines() if not row.startswith("model")]
    put(run.home / "furb/furb.toml", "\n".join([f'model = "sonnet/{run.effort}"', *own, ""])); env["XDG_STATE_HOME"] = os.environ.get("XDG_STATE_HOME") or str(HOME / ".local/state")
  return [given["furb"], "run", run.text], env


HARNESSES = {one.__name__: one for one in (furb, claude, pi, fx, opencode, goose)}


class Run:
  def __init__(self, harness, task, model, port):
    with ONE:
      number = next(n for n in itertools.count(1) if not (STORE / "runs" / f"{harness}-{task.split('-')[0]}-{model[0]}{n}").exists())
      self.id = f"{harness}-{task.split('-')[0]}-{model[0]}{number}"; self.kept = STORE / "runs" / self.id; self.kept.mkdir(parents=True)
    self.harness, self.task, self.model = harness, task, model; self.name, self.effort = MODELS[model]
    self.room = ROOMS / self.id; shutil.rmtree(self.room, ignore_errors=True); self.home = self.room / "home"
    for part in ("home", "tmp"): (self.room / part).mkdir(parents=True)
    self.url, self.text = f"http://127.0.0.1:{port}/t/{self.id}", (SPECS / task / "instruction.md").read_text().strip()
    self.token = pathlib.Path(given["token"]).expanduser().read_text().strip() if model == "sonnet" else ""

  def play(self):
    clone(self.task, self.room / "app"); words, more = HARNESSES[self.harness](self)
    env = near(self.task, self.home, self.room / "tmp") | more
    if self.task[:5] == "httpx": env["PYTHONPATH"] = str(self.room / "app")
    row = {"run": self.id, "t": round(time.time()), "harness": self.harness, "task": self.task, "model": self.model, "label": given["label"], "version": given["versions"][self.harness]}; began = time.time()
    with open(self.kept / "said.txt", "wb") as said:
      child = subprocess.Popen(words, cwd=self.room / "app", env=env, stdin=subprocess.DEVNULL, stdout=said, stderr=subprocess.STDOUT, start_new_session=True)
      try: row["code"] = child.wait(LONGEST)
      except subprocess.TimeoutExpired: row["code"] = "timeout"
    row["s"] = round(time.time() - began, 1); Meter.ended.add(self.id)
    try: os.killpg(child.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError): pass
    sh("python3", "-I", HOME / ".agents/skills/machine/ended.py", self.room, "--kill"); child.wait()
    base = tomllib.loads((SPECS / self.task / "task.toml").read_text())["metadata"]["base_commit_hash"]
    patch = subprocess.run(["git", "diff", "--binary", base, "HEAD"], cwd=self.room / "app", capture_output=True).stdout; (self.kept / "model.patch").write_bytes(patch)
    row["open_edits"] = len(sh("git", "status", "--porcelain", cwd=self.room / "app").stdout.splitlines())
    row |= used(self); note(STORE / "unjudged.jsonl", row)
    row |= {k: v for k, v in judge(self.task, patch, ROOMS / "judge" / self.id).items() if k in ("reward", "f2p_passed", "f2p_total", "p2p_passed", "p2p_total")}
    note(RUNS, row); shutil.copy(ROOMS / "judge" / self.id / "said.txt", self.kept / "judge.txt")
    for part in (self.room / "app", self.room / "tmp", ROOMS / "judge" / self.id): shutil.rmtree(part, ignore_errors=True)
    return row


def used(run):
  """The calls of a run with their tokens, at the price of the list."""
  if run.model == "flash": rows = [(c.get("input") or 0, c.get("cached") or 0, c.get("output") or 0) for c in lines(CALLS) if c["trial"] == run.id and c.get("status") == 200]
  else:
    seen = {}
    for path in run.home.rglob("*"):
      own = run.harness == "furb" and path.name == "out" and ".reply" in str(path)
      if not own and not (path.suffix == ".jsonl" and "/projects/" in str(path)): continue
      for line in open(path, errors="replace"):
        if '"usage"' not in line and '"done"' not in line: continue
        try: row = json.loads(line)
        except ValueError: continue
        done, said = own and row.get("done"), row.get("message") if row.get("type") == "assistant" else None
        if done: seen[str(path)] = ((done.get("new") or 0) + (done.get("written") or 0) + (done.get("read") or 0), done.get("read") or 0, done.get("out") or 0)
        elif said and said.get("usage") and said.get("model") != "<synthetic>":
          u = said["usage"]; read = u.get("cache_read_input_tokens") or 0
          seen[said["id"]] = ((u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + read, read, u.get("output_tokens") or 0)
    rows = [*seen.values()]
  whole, read, out = (sum(row[n] for row in rows) for n in range(3))
  return {"calls": len(rows), "input": whole, "cached": read, "output": out, "usd": price(run.model, whole, read, out), "first_input": rows[0][0] if rows else 0, "most_input": max((row[0] for row in rows), default=0)}


def play(rounds, harnesses):
  names, tasks = harnesses.split(","), chosen("tasks", TASKS); ask = lambda *words: (sh(*words).stdout or "").strip().splitlines()[-1:] or ["?"]
  given["versions"] = {"claude": ask("claude", "--version")[0], "pi": ask("pi", "--version")[0], "opencode": ask(HOME / ".opencode/bin/opencode", "--version")[0], "fx": ask(STORE / "bin/fx", "--version")[0], "goose": ask(STORE / "bin/goose", "--version")[0], "furb": pathlib.Path(given["root"]).name}
  if given["model"] == "flash": Meter.key = json.loads((HOME / ".config/furb/auth/openrouter.json").read_text())["key"]
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Meter); threading.Thread(target=server.serve_forever, daemon=True).start()
  todo = [(name, task) for _ in range(int(rounds)) for task in tasks for name in names]
  def one(pair):
    try: row = Run(*pair, given["model"], server.server_port).play()
    except Exception as fault: row = {"harness": pair[0], "task": pair[1], "fault": f"{type(fault).__name__}: {fault}"[:900]}
    print(json.dumps({k: v for k, v in row.items() if k not in ("t", "label", "model", "version")}), flush=True); return row
  with concurrent.futures.ThreadPoolExecutor(int(given["at-once"])) as side: rows = [*side.map(one, todo)]
  print(f"{sum('fault' not in row for row in rows)} of {len(rows)} runs have a verdict, {spent():.3f} of {BOUND:g} dollars are spent")


# What the runs show

def table():
  rows = [row for row in lines(RUNS) if row["model"] == given["model"] and (not given["label"] or row["label"] == given["label"])]
  names = [name for name in HARNESSES if any(row["harness"] == name for row in rows)]
  ratio = lambda name, key: (lambda v: f"{math.exp(statistics.mean(v)):.2f}" if v else "-")([math.log(statistics.mean(own) / statistics.mean(base)) for task in TASKS for own, base in [[[key(r) for r in rows if (r["harness"], r["task"]) == (n, task)] for n in (name, "furb")]] if own and base and min(*own, *base) > 0])
  new = lambda r: r["input"] - r["cached"]
  print(f"| {given['model']} | solved | hidden tests | input | not cached | written | dollars | seconds | calls | against furb: input, not cached, written, dollars, seconds |\n|---|---|---|---|---|---|---|---|---|---|")
  for name in names:
    mine = [row for row in rows if row["harness"] == name]; mean = lambda key: statistics.mean(key(row) for row in mine)
    print(f"| {name} | {sum(row['reward'] for row in mine)} of {len(mine)} | {mean(lambda r: r['f2p_passed'] / r['f2p_total']):.0%} | {mean(lambda r: r['input']) / 1000:,.0f}k | {mean(new) / 1000:,.1f}k | {mean(lambda r: r['output']) / 1000:,.1f}k | {mean(lambda r: r['usd']):.4f} | {mean(lambda r: r['s']):,.0f} | {mean(lambda r: r['calls']):.0f} | {', '.join(ratio(name, key) for key in (lambda r: r['input'], new, lambda r: r['output'], lambda r: r['usd'], lambda r: r['s']))} |")
  print()
  for task in TASKS:
    print(f"| {task} | " + " | ".join(f"{name}: " + ", ".join(f"{'+' if r['reward'] else '-'}{r['input'] / 1000:,.0f}k/{r['calls']}" for r in rows if (r["harness"], r["task"]) == (name, task)) for name in names) + " |")


def parts(*runs):
  """Counts the last request of a run by what each part of it is, in o200k tokens, which are not those of the model but the same for all."""
  import tiktoken
  size = lambda value: len(tiktoken.get_encoding("o200k_base").encode(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False), disallowed_special=())) if value else 0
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


def chosen(option, known):
  names = [next((one for one in known if one.startswith(word)), None) for word in given[option].split(",")] if given[option] else [*known]
  if None in names: sys.exit(f"--{option} knows {', '.join(known)}")
  return names


given = {"model": "flash", "tasks": "", "at-once": "6", "furb": str(STORE / "bin/furb"), "root": "", "label": "", "token": "~/.config/furb/main.token"}
if __name__ == "__main__":
  words, todo = [], sys.argv[1:]
  while todo:
    one = todo.pop(0)
    if one[:2] == "--" and one[2:] in given and todo: given[one[2:]] = todo.pop(0)
    else: words.append(one)
  {"prepare": prepare, "play": play, "table": table, "parts": parts}.get(words[0] if words else "", lambda *_: sys.exit(__doc__))(*words[1:])
