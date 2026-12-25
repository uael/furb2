"""beside: the same steps in the window of furb and in other programs, side by side on one image, with the time of each step. eye.py calls it:

  uv run -q --no-project xtask/check/eye.py beside OUT.png [furb pi opencode claude codex crush herdr TREE]... [size=100x30] [STEP...]

Each program gets a home of its own and a stand-in for its model, so none reads a login, costs a token or keeps a trace. TREE is another working copy of furb: its window
stands beside the one of here, before and after a change. With no step it plays STEPS. A program that is not on this machine is told and left out.
A step is one of eye.py. Take texts that each program shows, such as the words of the answer."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz"]
# [tool.furb]  # no check: who judges the window calls it
# ///
import http.server, json, os, pathlib, re, select, shutil, subprocess, tempfile, threading, time
import eye, motion

REPLIES = [("I look at the sum first.", "echo '1 + 1 gives 0'; exit 1"), ("The function subtracts. I repair it now.", "sleep 1; echo '1 passed'"), ("""It adds now, and the test passes.

| case | before | now |
|---|---|---|
| 1 + 1 | 0 | 2 |

```python
def add(a, b):
  return a + b
```

Say when I shall look at the others.""", "")]
OURS = "\n---\n".join((f"say({text!r})\n" + (f"print(await bash({command!r}, ok=(0, 1)))" if command else "")) for text, command in REPLIES)
STEPS = ["type=repair the sum", "keys=<enter>", "until=(?s)adds now.*others", "wheel=-2", "size=60x24", "size=@", "keys=/"]

class Stand(http.server.BaseHTTPRequestHandler):
  """What answers in place of a model, in the words of Anthropic and in both of OpenAI: a few letters at a time."""
  protocol_version = "HTTP/1.0"
  def log_message(self, *_): pass
  def do_GET(self): self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(b'{"data": [{"id": "stand"}]}')
  def do_HEAD(self): self.send_response(200); self.end_headers()
  def do_POST(self):
    asked = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
    turns, tools = asked.get("messages") or asked.get("input") or [], [t.get("name") or t.get("function", {}).get("name") for t in asked.get("tools") or []]
    bash = next((t for t in tools if t and t.lower() in ("bash", "shell", "shell_command", "exec_command")), None)
    results = sum(t.get("role") == "tool" or t.get("type") == "function_call_output" for t in turns) + sum(p.get("type") == "tool_result" for t in turns if isinstance(t.get("content"), list) for p in t["content"])
    text, command = REPLIES[min(results, len(REPLIES) - 1)] if bash else ("Repair the sum", "")  # with no tool it asks for a title
    if "/land/" in self.path:
      about, before = re.findall(r"advance on (prompt\d+)", str(turns[-1:])), sum(t.get("role") == "assistant" and "OPERATOR" in str(t["content"]) for t in turns)
      text, command = REPLIES[min(before, len(REPLIES) - 1)]
      text, command = f"prompt(None, {text!r}, to=OPERATOR)\nawait bash({command!r}, ok=True)" if command else f"close({text!r})", ""
      if about[-1:] != ["prompt1"]: text = "close('Repair the sum')"
    given = json.dumps({"cmd": command} if bash == "exec_command" else {"command": command, "description": "Runs the test"})
    self.send_response(200)
    if not asked.get("stream"):
      self.send_header("content-type", "application/json"); self.end_headers()
      return self.wfile.write(json.dumps({"id": "m", "type": "message", "role": "assistant", "model": "stand", "content": [{"type": "text", "text": text}], "stop_reason": "end_turn", "usage": {"input_tokens": 9, "output_tokens": 9}, "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}], "input_tokens": 9}).encode())
    self.send_header("content-type", "text/event-stream"); self.end_headers()
    parts = [text[at:at + 8] for at in range(0, len(text), 8)]
    def tell(kind, **what): self.wfile.write((f"event: {kind}\n" * bool(kind) + "data: " + json.dumps(({"type": kind} if kind else {}) | what) + "\n\n").encode()); self.wfile.flush()
    try:
      if "/messages" in self.path:
        tell("message_start", message={"id": "m", "type": "message", "role": "assistant", "model": "stand", "content": [], "stop_reason": None, "usage": {"input_tokens": 900, "output_tokens": 1}})
        tell("content_block_start", index=0, content_block={"type": "text", "text": ""})
        for part in parts: tell("content_block_delta", index=0, delta={"type": "text_delta", "text": part}); time.sleep(0.02)
        tell("content_block_stop", index=0)
        if command:
          tell("content_block_start", index=1, content_block={"type": "tool_use", "id": f"toolu_{results}", "name": bash, "input": {}})
          tell("content_block_delta", index=1, delta={"type": "input_json_delta", "partial_json": given}); tell("content_block_stop", index=1)
        tell("message_delta", delta={"stop_reason": "tool_use" if command else "end_turn"}, usage={"output_tokens": 50}); tell("message_stop")
      elif "/responses" in self.path:
        said = {"type": "message", "id": "m", "role": "assistant", "content": [{"type": "output_text", "text": text, "annotations": []}]}
        does = {"type": "function_call", "id": f"f{results}", "call_id": f"call_{results}", "name": bash, "arguments": given}
        tell("response.created", response={"id": "r"}); tell("response.output_item.added", output_index=0, item={**said, "content": []})
        for part in parts: tell("response.output_text.delta", item_id="m", output_index=0, content_index=0, delta=part); time.sleep(0.02)
        for item in [said, does][:1 + bool(command)]: tell("response.output_item.done", output_index=0, item=item)
        tell("response.completed", response={"id": "r", "usage": {"input_tokens": 900, "output_tokens": 50, "total_tokens": 950}})
      else:
        piece = lambda delta, end=None: tell("", id="c", object="chat.completion.chunk", created=1, model="stand", choices=[{"index": 0, "delta": delta, "finish_reason": end}])
        piece({"role": "assistant", "content": ""})
        for part in parts: piece({"content": part}); time.sleep(0.02)
        if command: piece({"tool_calls": [{"index": 0, "id": f"call_{results}", "type": "function", "function": {"name": bash, "arguments": given}}]})
        piece({}, "tool_calls" if command else "stop"); tell("", id="c", object="chat.completion.chunk", created=1, model="stand", choices=[], usage={"prompt_tokens": 900, "completion_tokens": 50, "total_tokens": 950}); self.wfile.write(b"data: [DONE]\n\n")
    except OSError: pass

def claude(home, room, url):
  (home / "conf").mkdir()
  (home / "conf/.claude.json").write_text(json.dumps({"hasCompletedOnboarding": True, "theme": "dark", "lastOnboardingVersion": "9.9.9", "customApiKeyResponses": {"approved": ["stand"], "rejected": []}, "projects": {str(room): {"hasTrustDialogAccepted": True, "hasCompletedProjectOnboarding": True}}}))
  return ["claude", "--permission-mode", "acceptEdits", "--allowedTools", "Bash", "--strict-mcp-config", "--setting-sources", "project"], {"CLAUDE_CONFIG_DIR": str(home / "conf"), "ANTHROPIC_BASE_URL": url, "ANTHROPIC_API_KEY": "stand", "DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}, r"❯|> "
def pi(home, room, url):
  (home / "conf").mkdir()
  (home / "conf/models.json").write_text(json.dumps({"providers": {"stand": {"baseUrl": f"{url}/v1", "api": "openai-completions", "apiKey": "stand", "models": [{"id": "stand", "contextWindow": 200000}]}}}))
  return ["pi", "--provider", "stand", "--model", "stand", "--no-session"], {"PI_CODING_AGENT_DIR": str(home / "conf"), "PI_SKIP_VERSION_CHECK": "1", "PI_OFFLINE": "1"}, r"stand"
def opencode(home, room, url):
  (room / "opencode.json").write_text(json.dumps({"$schema": "https://opencode.ai/config.json", "autoupdate": False, "share": "disabled", "model": "stand/stand", "small_model": "stand/stand", "provider": {"stand": {"npm": "@ai-sdk/openai-compatible", "name": "stand", "options": {"baseURL": f"{url}/v1", "apiKey": "stand"}, "models": {"stand": {"name": "stand", "tool_call": True, "limit": {"context": 200000, "output": 9000}}}}}}))
  return ["opencode"], {f"XDG_{kind}_HOME": str(home / kind.lower()) for kind in ("CONFIG", "DATA", "STATE", "CACHE")}, r"· stand"
def codex(home, room, url):
  (home / "conf").mkdir()
  (home / "conf/config.toml").write_text(f"""model = "stand"
model_provider = "stand"
approval_policy = "never"
sandbox_mode = "danger-full-access"
check_for_update_on_startup = false
[model_providers.stand]
name = "stand"
base_url = "{url}/v1"
wire_api = "responses"
[projects."{room}"]
trust_level = "trusted"
""")
  return ["codex"], {"CODEX_HOME": str(home / "conf")}, r"stand"
def crush(home, room, url):
  (room / ".crush").mkdir(); (room / ".crush/init").touch()  # else it first asks to write an AGENTS.md
  (room / "crush.json").write_text(json.dumps({"options": {"disable_metrics": True, "disable_provider_auto_update": True}, "permissions": {"allowed_tools": ["bash"]}, "providers": {"stand": {"type": "openai-compat", "base_url": f"{url}/v1", "api_key": "stand", "models": [{"id": "stand", "name": "stand", "context_window": 200000, "default_max_tokens": 9000}]}}, "models": {size: {"provider": "stand", "model": "stand"} for size in ("large", "small")}}))
  return ["crush"], {f"XDG_{kind}_HOME": str(home / kind.lower()) for kind in ("CONFIG", "DATA", "STATE", "CACHE")}, r"stand"
def herdr(home, room, url):
  """It draws the terminals of agents and no agent, so pi stands in its first pane."""
  words, env, ready = pi(home, room, url)
  (shell := home / "agent").write_text("#!/bin/sh\n" + "".join(f"export {name}={value}\n" for name, value in {**env, "PATH": f"'{os.environ['PATH']}'"}.items()) + f"cd {room}; exec {' '.join(words)}\n"); shell.chmod(0o755)
  (home / "herdr.toml").write_text(f'onboarding = false\n[terminal]\ndefault_shell = "{shell}"\nshell_mode = "non_login"\n[update]\nversion_check = false\nmanifest_check = false\n')
  return ["herdr"], {"HERDR_CONFIG_PATH": str(home / "herdr.toml"), "HERDR_SOCKET_PATH": str(home / "socket"), "XDG_CONFIG_HOME": str(home / "conf"), "XDG_STATE_HOME": str(home / "state")}, ready
def furb_land(home, room, url):
  """The harness that furb replaces. It asks for its reply as plain text, so its stand-in writes programs of its words. Its first model is that of the program claude, so its PATH has none."""
  (home / "conf").mkdir()
  (home / "conf/config.json").write_text(json.dumps({"providers": {"stand": {"protocol": "chat", "url": f"{url}/land/v1", "key": "stand", "models": {"stand": {"window": 200000, "output": 9000}}}}}))
  return [shutil.which("furb-land")], {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "FURB_CONFIG_DIR": str(home / "conf"), "FURB_HOME": str(home / "furb")}, r"Write below to start"
RIVALS = {"claude": claude, "pi": pi, "opencode": opencode, "codex": codex, "crush": crush, "herdr": herdr, "furb-land": furb_land}

def paint_small():
  import paint; paint.small = True
def terminal():
  """A window of xtask/check/window.py that runs any program, and answers what such a one asks its terminal."""
  window = eye.windows()
  import pyte
  class Screen(pyte.Screen):
    """One that knows also how crush scrolls."""
    def rolls(self, step, many):
      top, bottom = self.margins or (0, self.lines - 1)
      at, self.cursor.y = self.cursor.y, bottom if step == "index" else top
      for _ in range(many or 1): getattr(self, step)()
      self.cursor.y = at
    def rolls_up(self, many=1, *_): self.rolls("index", many)
    def rolls_down(self, many=1, *_): self.rolls("reverse_index", many)
  class Stream(pyte.ByteStream):
    csi = {**pyte.ByteStream.csi, "S": "rolls_up", "T": "rolls_down"}; events = pyte.ByteStream.events | {"rolls_up", "rolls_down"}
  class Other(window.Window):
    many = 0
    def __init__(self, words, room, env, size): self.words, self.room, self.own, self.size, self.base = words, room, env, size, room.parent; self.open()
    def open(self):
      import pty
      wide, high = self.size
      self.screen = Screen(wide, high); self.stream, self.modes = Stream(self.screen), b""
      self.pid, self.fd = pty.fork()
      if not self.pid:
        os.chdir(self.room)
        os.execvpe(self.words[0], self.words, self.env())
      os.set_blocking(self.fd, False); window.OPEN[self.fd] = self; self.resize(wide, high)
    def env(self): return {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC", "OPENAI", "CODEX", "HERDR", "PI_", "FURB", "REX"))} | {"TERM": "xterm-256color", "COLORTERM": "truecolor", "HOME": str(self.base / "home"), **self.own}
    def frames(self): return self.many
    def images(self):
      try: return super().images()
      except KeyError: return {}  # furb-land places an image and names no size
    def read(self, wait):
      if not select.select([self.fd], [], [], wait)[0]: return False
      try: got = os.read(self.fd, 1 << 16)
      except OSError: got = b""
      if not got: window.OPEN.pop(self.fd, None); time.sleep(wait); return False
      self.many += 1; self.raw += got; self.modes += got[:0] if b"\x1b[?2048h" in self.modes else got
      say = lambda text: os.write(self.fd, text.encode())
      if b"\x1b[c" in got or b"\x1b[0c" in got: say("\x1b[?62;22c")
      if b"\x1b[?u" in got: say("\x1b[?0u")
      for n in re.findall(rb"\x1b\[\?(\d+)\$p", got): say(f"\x1b[?{n.decode()};{2 if n in (b'2026', b'2027', b'2031', b'2048', b'1004', b'2004') else 0}$y")
      if b"\x1b[6n" in got: say(f"\x1b[{self.screen.cursor.y + 1};{self.screen.cursor.x + 1}R")
      if b"\x1b[14t" in got: say(f"\x1b[4;{self.size[1] * 18};{self.size[0] * 9}t")
      if b"\x1b[16t" in got: say("\x1b[6;18;9t")
      import paint
      for code, color in ((b"10", paint.INK[False]), (b"11", self.paper)):
        if b"\x1b]" + code + b";?" in got: say(f"\x1b]{code.decode()};rgb:" + "/".join(color[i:i + 2] * 2 for i in (1, 3, 5)) + "\x1b\\")
      if self.film: self.film.take(got)
      else: self.stream.feed(motion.clean(got))
      return True
    def over(self):
      try: self.kill()
      except (OSError, KeyError): pass
      if self.words == ["herdr"]: subprocess.run(["herdr", "server", "stop"], env=self.env(), capture_output=True)  # what it began outlives its window
      subprocess.run(["pkill", "-KILL", "-f", str(self.base)])  # as the daemon that codex leaves
      shutil.rmtree(self.base, ignore_errors=True)
  return Other

def played(name, steps, size):
  """The steps in one program: (its name, [rows and pointer after each step], [seconds of each], what failed)."""
  if name in RIVALS:
    if not shutil.which(name): return name, [], [], "it is not on this machine"
    base = pathlib.Path(tempfile.mkdtemp(prefix="beside-", dir="/tmp")).resolve()
    (base / "home").mkdir(); (base / "room").mkdir()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stand)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    words, env, ready = RIVALS[name](base / "home", base / "room", f"http://127.0.0.1:{server.server_port}")
    Other = terminal(); began = time.monotonic(); w = Other(words, base / "room", env, size)
  else:
    if name != "furb": os.environ["FURB_ROOT"] = str(pathlib.Path(name).expanduser().resolve()); eye.ROOT = pathlib.Path(os.environ["FURB_ROOT"])
    began, ready = time.monotonic(), "to main +script"; w = eye.staged((OURS, False), size, outside=False)
  hand, shots, took, failed = eye.Hand(w), [], [], ""
  hand.most = 40
  try:
    w.until(ready, 40); hand.rest(0.3, 2); shots.append((hand.rows(), hand.caret())); took.append((time.monotonic() - began, 0))
    for step in steps:
      at, film = time.monotonic(), motion.Film(w)
      try: hand.play([step.replace("@", f"{size[0]}x{size[1]}") if step == "size=@" else step])
      finally: frames, keys = film.cut(); w.film = None
      shots.append((hand.rows(), hand.caret())); took.append((time.monotonic() - at, sum(n for _, n, _ in motion.flashes(frames, keys))))
  except (AssertionError, ValueError, OSError) as why: failed = str(why)[:1500]; shots.append((hand.rows(), hand.caret()))
  finally: w.over()
  return name, shots, took, failed

def main(out, words):
  import flows, paint
  size = next((tuple(map(int, w[5:].split("x"))) for w in words[:words.index(next((w for w in words if re.match(r"\w+=", w) and not w.startswith("size=")), "")) if any(re.match(r"(?!size)\w+=", w) for w in words) else None] if w.startswith("size=")), (100, 30))
  names = [w for w in words if not re.match(r"\w+=", w)] or ["furb", *RIVALS]
  steps = words[next((n for n, w in enumerate(words) if re.match(r"(?!size)\w+=", w)), len(words)):] or STEPS
  eye.windows()
  with flows.processes(2) as pool: got = [*pool.map(played, names, [steps] * len(names), [size] * len(names))]
  rows = []
  for n, step in enumerate(["the start", *steps]):
    rows.append([paint.captioned(paint.view(shots[n][0], False, paint.em(9), caret=shots[n][1]), f"{pathlib.Path(name).name}: {step} {took[n][0]:.1f} s" if n < len(took) else f"{pathlib.Path(name).name}: {step} FAILED", (150, 220, 150) if n < len(took) else (255, 90, 90)) if n < len(shots) else paint.Image.new("RGB", (size[0] * 6, 20), (60, 60, 66)) for name, shots, took, _ in got if shots])
  print(f"{'':34}" + "".join(f"{pathlib.Path(name).name:>18}" for name, *_ in got))
  for n, step in enumerate(["the start", *steps]): print(f"{step[:34]:34}" + "".join(f"{took[n][0]:7.2f} s {took[n][1]:4} fl." if n < len(took) else f"{'-':>18}" for _, _, took, _ in got))
  print("seconds of each step until the screen rests, and cells that changed and came back")
  if rows[0]: print(*paint.pages(None, out, rows), sep="\n")
  for name, _, _, failed in got:
    if failed: print(f"{name}: {failed}")
