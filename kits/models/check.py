"""What makers do wrong, played: a stand-in for Claude Code and for each service, and what ask.py makes of it.

python3 -B kits/models/check.py [NAME ..]        each play below, or those that begin so. With --plant, or with no word, it breaks ask.py in one place after the other, and the play of that place has to see it
python3 -B kits/models/check.py home a="SCRIPT" b=    puts such accounts of Claude into $FURB_HOME, for a play of the whole furb. The one with the name `login` is that of this machine

A script has a line for each reply of its account, and with none left it writes say("NAME"). Its steps stand between ` | `:
  text CODE, thinks WORDS, words WORDS (beside a call), pause 2, told (how much is used), limit SECONDS [of that model alone], status 503 WORDS, refused, cut, torn"""
import base64, concurrent.futures, contextlib, fcntl, http.server, itertools, json, os, re, shutil, signal, subprocess, sys, tempfile, threading, time
sys.dont_write_bytecode = True
KIT = os.path.dirname(os.path.abspath(__file__))
from common import Door, load, save


MARK = re.compile(r', "cache_control": {[^}]*}')
def kept(old, new):
  """How much of an ask the one before it left in the cache: what both begin with, as far as a mark of the older one, or all when it has none."""
  parts = MARK.split(old)
  same = len(os.path.commonprefix(["".join(parts), MARK.sub("", new)]))
  return max([at for at in itertools.accumulate(map(len, parts[:-1])) if at <= same] or [0 if parts[1:] else same])


def replies(plays, who, body, maker):
  """The next reply of this account, each step in the words of its maker."""
  text, begun = json.dumps(body), False
  with open(plays + "/asked", "a+") as file:
    fcntl.flock(file, fcntl.LOCK_EX)
    file.seek(0)
    read = max((kept(json.dumps(one["body"]), text) for one in map(json.loads, file) if one["who"] == who), default=0) // 4
    file.write(json.dumps({"who": who, "at": time.time(), "body": body}) + "\n")
    with open(plays + "/" + who) as script: first, _, rest = script.read().partition("\n")
    with open(plays + "/" + who, "w") as script: script.write(rest)
  for step, _, words in [one.partition(" ") for one in (first or 'text say("%s")\\n' % who).split(" | ") + ["end"]]:
    if step == "pause": time.sleep(float(words))
    elif step == "cut": return
    elif step == "limit": return maker.limit(time.time() + float(words.split()[0]), " " in words)
    elif step == "status": return maker.status(int(words[:3]), words[4:])
    else:
      if not begun: maker.begins(read, len(text) // 4 - read)
      begun = True
      getattr(maker, step)(words.replace("\\n", "\n"))
      if step == "refused": return


class Claude:
  """Claude Code, as far as claude.py knows it."""
  def __init__(self, plays, *words):
    if words[1:] == ("login",):
      print("Open https://claude.ai/oauth/x \nPaste the code here:", flush=True)
      if input() != "good": sys.exit("Invalid code")
      return open(plays + "/login", "w").close()
    if words[0] == "auth": return self.tell("auth", loggedIn=os.path.exists(plays + "/login"), email="ada@example.com")
    after = lambda word: words[words.index(word) + 1]
    self.model = after("--model") if "-" in after("--model") else "claude-%s-5" % after("--model")
    with open(after("--system-prompt-file")) as file: said = [file.read()]
    if "--resume" in words:
      with open(after("--resume")) as file: said += [json.loads(row)["message"] for row in file]
    replies(plays, os.environ.get("CLAUDE_CODE_OAUTH_TOKEN") or os.environ.get("ANTHROPIC_API_KEY") or "login", said + [json.loads(sys.stdin.readline())["message"]], self)
  def tell(self, kind, **event): print(json.dumps(dict(event, type=kind)), flush=True)
  def part(self, kind, **event): self.tell("stream_event", event=dict(event, type=kind))
  def limit(self, end, alone):
    end = {"status": "rejected", "resetsAt": end}
    self.tell("rate_limit_event", rate_limit_info=dict(end, rateLimitType="seven_day_haiku" if alone else "five_hour", unifiedWindows={"five_hour": dict(end, utilization=1)}))
  def told(self, _): self.tell("rate_limit_event", rate_limit_info={"status": "allowed", "unifiedWindows": {"five_hour": {"utilization": 0.5, "resetsAt": time.time() + 99}}})
  def status(self, code, why): self.tell("system", subtype="api_retry", error=why, error_status=code) if code >= 500 else self.tell("result", is_error=True, result=why, api_error_status=code)
  def begins(self, read, new): self.part("message_start", message={"model": self.model, "usage": {"cache_read_input_tokens": read, "cache_creation_input_tokens": new, "input_tokens": 1}})
  def text(self, words): self.part("content_block_delta", delta={"type": "text_delta", "text": words})
  def thinks(self, words): self.tell("assistant", message={"content": [{"type": "thinking", "thinking": "", "signature": words}]})
  def torn(self, _): print('{"type": "stream_ev', flush=True)
  def refused(self, _): self.part("message_delta", delta={"stop_reason": "refusal"})
  def end(self, _):
    self.part("message_delta", delta={"stop_reason": "end_turn"}, usage={"output_tokens": 9})
    self.tell("result", total_cost_usd=0.01, modelUsage={"x": {"contextWindow": 200000}})


class Service(http.server.BaseHTTPRequestHandler):
  """One that speaks as OpenAI does."""
  raw = ""
  def log_message(self, *_): pass
  def gives(self, code, value):
    self.send_response(code)
    self.end_headers()
    self.wfile.write(json.dumps(value).encode())
  def do_GET(self):
    known = {"/v1/models": {"data": [{"id": "m", "context_length": 32000}]}, "/backend-api/wham/rate-limit-reset-credits": {"credits": []},
      "/backend-api/codex/models": {"models": [{"slug": "gpt-6-luna", "visibility": "list", "context_window": 1000}]}}.get(self.path.partition("?")[0])
    if "wrong" in (self.headers["Authorization"] or ""): return self.gives(401, {"error": {"message": "no such key"}})
    self.gives(200 if known else 404, known)
  def do_POST(self):
    self.body = self.rfile.read(int(self.headers["Content-Length"]))
    if self.path != "/oauth/token":
      self.body, plays, who = json.loads(self.body), self.plays, self.headers["chatgpt-account-id"]
      if who: self.__class__ = ChatGPT
      return replies(plays, who or (self.headers["Authorization"] or "Bearer a")[7:], (self.body.get("input") or self.body["messages"]) + [self.body.get("tools")], self)
    with open(self.plays + "/renewed", "a") as file: file.write("x")
    time.sleep(0.3)
    self.gives(200, {"access_token": token("a", time.time() + 9999), "refresh_token": "r2", "expires_in": 9999})
  def tell(self, **event):
    self.wfile.write(b"data: %s\n\n" % json.dumps(event).encode())
    self.wfile.flush()
  def delta(self, delta, why=None): self.tell(model=self.body["model"], choices=[{"delta": delta, "finish_reason": why}])
  def call(self, piece): self.delta({"tool_calls": [{"index": 0, "id": "c1", "function": {"arguments": piece}}]})
  def limit(self, end, _): self.gives(429, {"error": {"type": "usage_limit_reached", "message": "The usage limit has been reached", "resets_at": end}})
  def status(self, code, why): self.gives(code, {"error": {"message": why}})
  def begins(self, read, new):
    self.used = read, new
    self.send_response(200)
    self.end_headers()
  def text(self, words):
    if not self.body.get("tools"): return self.words(words)
    piece = '{"program": "' * (not self.raw) + json.dumps(words)[1:-1]
    self.raw += piece
    for at in range(0, len(piece), 3): self.call(piece[at:at + 3])  # an escape comes in two parts
  def words(self, words): self.delta({"content": words})
  def thinks(self, words): self.delta({"reasoning_details": [{"type": "reasoning.text", "index": 0, "text": words, "signature": "s"}]})
  def told(self, _): pass
  def torn(self, _): self.wfile.write(b'data: {"type": "resp\n\n')
  def refused(self, _): self.delta({}, "content_filter")
  def end(self, _):
    if self.raw: self.call('"}')
    self.delta({}, "stop")
    self.tell(usage={"prompt_tokens": sum(self.used), "prompt_tokens_details": {"cached_tokens": self.used[0]}, "completion_tokens": 9})


class ChatGPT(Service):
  def begins(self, *used):
    super().begins(*used)
    self.tell(type="response.created", response={"model": self.body["model"]})
  def text(self, words): self.tell(type="response.custom_tool_call_input.delta", delta=words)
  def words(self, words): self.tell(type="response.output_text.delta", delta=words)
  def thinks(self, words): self.tell(type="response.output_item.done", item={"type": "reasoning", "summary": [], "encrypted_content": words})
  def refused(self, _): self.tell(type="response.failed", response={"error": {"code": "cyber_policy", "message": "stopped"}})
  def end(self, _): self.tell(type="response.completed", response={"usage": {"input_tokens": sum(self.used), "input_tokens_details": {"cached_tokens": self.used[0]}, "output_tokens": 9}})


def token(who, ends): return "x.%s.x" % base64.urlsafe_b64encode(json.dumps({"exp": ends, "https://api.openai.com/auth": {"chatgpt_account_id": who}}).encode()).decode().rstrip("=")


def service(plays):
  server = Door(("127.0.0.1", 0), type("Service", (Service,), {"plays": plays}))
  threading.Thread(target=server.serve_forever, daemon=True).start()
  return "http://127.0.0.1:%d" % server.server_address[1]


def home(plays, service, scripts, url=""):
  """The settings under which these accounts answer by their scripts."""
  accounts = []
  for name, script in scripts.items():
    for file, text in ((name, script), (name + ".key", name), (name + ".json", json.dumps({"access": token(name, time.time() + 9999), "refresh": "r", "expires": (time.time() + 9999) * 1000, "account": name}))):
      with open(plays + "/" + file, "w") as out: out.write(text)
    given = {"claude": {"token": {"file": plays + "/" + name + ".key"}}, "codex": {"login": {"file": plays + "/" + name + ".json"}}}
    accounts.append(dict({"name": name, "of": service}, **given.get(service, {"url": url + "/v1", "key": {"file": plays + "/" + name + ".key"}})))
  return {"accounts": [one for one in accounts if one["name"] != "login"], "order": "list", "claude": [sys.executable, "-B", os.path.join(KIT, "check.py"), "claude", plays]}


class World:
  """A home of its own with these accounts."""
  def __init__(self, service_="claude", kit=KIT, **scripts):
    self.at, self.kit, self.of, self.replies = tempfile.mkdtemp(prefix="fm", dir="/tmp"), kit, service_, []
    self.known = "%s/home/models/accounts/%s_a.json" % (self.at, self.of)
    self.url = service(self.at) if service_ != "claude" else ""
    self.env = dict({key: value for key, value in os.environ.items() if not key.startswith(("ANTHROPIC", "CLAUDE"))}, FURB_HOME=self.at + "/home", FURB_OPENAI_URL=self.url)
    self.settings = dict(home(self.at, service_, scripts, self.url), fallback=[], credits=False, thoughts=False, keep=0, quiet=30, stall=600, ports=[])
    self.history = [["@ada", "Go"], ["turn", "0"]]
  def ask(self, agent="a", model="", code="", **settings):
    one = Reply(self, agent, model or {"claude": "haiku", "codex": "codex/gpt-6-luna"}.get(self.of, "desk/m"), code, settings)
    self.replies.append(one)
    return one
  def goes_on(self, reply, *rows): self.history += [["program reply1", reply.text], *(rows or [["reply1", "129"]]), ["turn", str(len(self.history))]]
  def asked(self, who=""):
    try:
      with open(self.at + "/asked") as file: return [one for one in map(json.loads, file) if who in ("", one["who"])]
    except OSError: return []
  def runs(self, *words, said=""):
    got = subprocess.run([sys.executable, "-B", self.kit + "/ask.py", *words], input=json.dumps({"settings": self.settings}) + "\n" + said, env=self.env, stdout=subprocess.PIPE, encoding="utf-8", timeout=60)
    return [json.loads(line) for line in got.stdout.splitlines()]
  def look(self, *words): return json.loads(subprocess.run([sys.executable, "-B", "-c", "import json, sys; sys.path.insert(0, %r); import look; print(json.dumps(look.account(*json.load(sys.stdin))))" % self.kit], input=json.dumps([self.settings, *words]), env=self.env, stdout=subprocess.PIPE, encoding="utf-8", timeout=60, check=True).stdout)
  def end(self):
    for one in self.replies:
      with contextlib.suppress(OSError): os.killpg(one.process.pid, signal.SIGKILL)  # its stand-in too, which else sleeps on
    self.shut(0o700)
    shutil.rmtree(self.at, ignore_errors=True)
  def shut(self, right=0o500):
    """A disk that takes no file more, as far as furb keeps any."""
    for folder, *_ in os.walk(self.at + "/home"): os.chmod(folder, right)


class Reply:
  def __init__(self, world, agent, model, code, settings):
    folder, self.rows = tempfile.mkdtemp(dir=world.at), []
    with open(folder + "/ask.json", "w") as file: json.dump({"agent": agent, "model": model, "system": "Write Python. " * 3000, "history": world.history, "settings": dict(world.settings, **settings), "images": world.at}, file)
    self.process = subprocess.Popen([sys.executable, "-B", *(["-c", "import sys; sys.path.insert(0, %r); %s" % (world.kit, code)] if code else [world.kit + "/ask.py"])], cwd=folder, env=world.env, stdout=subprocess.PIPE, start_new_session=True)
    threading.Thread(target=lambda: [self.rows.append(json.loads(line)) for line in self.process.stdout], daemon=True).start()
  def last(self, word): return next((row[word] for row in reversed(self.rows) if word in row), None)
  @property
  def text(self): return "".join(row.get("text", "") for row in self.rows)
  @property
  def waits(self): return " / ".join(row["waits"] for row in self.rows if row.get("waits"))
  def until(self, holds, seconds=20):
    end = time.time() + seconds
    while not holds(self):
      if time.time() > end: raise AssertionError("it never came: %s" % json.dumps(self.rows)[-900:])
      time.sleep(0.02)
    return self
  def done(self, why="", seconds=20):
    self.until(lambda one: one.last("done") is not None, seconds)
    assert self.last("done").startswith(why) and bool(why) == bool(self.last("done")), "it ended by %r" % self.last("done")
    return self


PLAYS = {}
def play(*makers):
  """A play goes through each of these makers, and its worlds end with it."""
  return lambda f: PLAYS.update({f.__name__ + "." + maker: (f, maker) for maker in makers or ("claude",)}) or f

def holds(so, *more): assert so, " ".join(map(str, more))


@play("claude", "codex", "desk")
def limit(world):
  """The next account answers the same ask, says so, and serves until the limit of the first one ends."""
  w = world(a="limit 5", b="")
  one = w.ask().done()
  holds(one.text == 'say("b")\n' and "b goes on" in one.waits and "limit" in one.waits, one.rows)
  holds(w.ask().done().text == 'say("b")\n' and len(w.asked("a")) == 1, "a was asked at its limit")
  time.sleep(5)
  holds(w.ask().done().text == 'say("a")\n', "a did not come back")


@play("claude", "codex", "desk")
def full(world):
  """All are at their limit: it says why for each and until when, goes on by itself, and one alone looks whether a limit was lifted."""
  w = world(a="limit 3600", b="limit 6")
  one = w.ask().until(lambda one: one.last("until"))
  holds("a: " in one.waits and "b: " in one.waits and one.last("until") < time.time() + 8, one.rows)
  one.done()
  holds(one.text == 'say("b")\n', one.text)
  w = world(a="limit 3600\npause 1 | limit 3600\nlimit 3600")
  first = w.ask("a").until(lambda one: one.last("until"))
  more = [w.ask(name).until(lambda one: one.last("until")) for name in "bcd"]
  save(w.known, dict(load(w.known), tried=0))  # a minute later
  time.sleep(1.5)
  holds(len(w.asked()) == 2, "asked: ", len(w.asked()))
  save(w.known, {})
  first.until(lambda _: len(w.asked()) > 1, 3)
  time.sleep(1)
  save(w.known, {})
  [one.done() for one in [first, *more]]


@play("claude", "codex", "desk")
def cut(world):
  """What broke off before its first line is asked again, and what ran is never written twice."""
  w = world(a='thinks x | cut\nstatus 503 overloaded\ntorn\ntext x = 1\\ny | cut')
  one = w.ask().done("cut", 30)
  holds(one.text == "x = 1\n" and len(w.asked()) == 4 and "No reply from a since" in one.waits, one.rows)


@play("claude", "codex", "desk")
def disk(world):
  """What comes while the disk is full comes whole and once, and a limit that no file can keep still sends the ask to the next account."""
  w = world(a="text x = 1\\n | pause 1 | told | text y = 2\\n\nlimit 3600", b="")
  one = w.ask().until(lambda one: one.text)
  w.shut()
  holds(one.done().text == "x = 1\ny = 2\n" and len(w.asked()) == 1, one.rows)
  one = w.ask().done()
  holds(one.text == 'say("b")\n' and "limit" in one.waits and len(w.asked("a")) == 2, one.rows)


@play("claude", "codex", "desk")
def down(world):
  """Of a service that answers nobody all agents name the same moment."""
  w = world(a="status 503 busy\n" * 9)
  one = w.ask("a").until(lambda one: one.last("down"))
  time.sleep(1.1)
  two = w.ask("b").until(lambda one: one.last("down"))
  holds(one.last("down") == two.last("down"), one.rows, two.rows)


@play("claude", "codex", "desk")
def hangs(world):
  one = world(a="pause 60").ask(quiet=1, stall=2).done()
  holds("No word from a" in one.waits and one.text, one.rows)


@play("claude", "codex", "desk")
def refused(world):
  """What a safety check stops, or what is too long, comes back with its reason, and a fallback model takes the one reply that was stopped."""
  w = world(a="status 400 prompt is too long: context_length_exceeded\nrefused\nrefused")
  w.ask().done("too long")
  w.ask().done("refused")
  other = {"claude": "sonnet", "codex": "codex/x"}.get(w.of, "desk/n")
  holds(w.ask(fallback=[other]).done().text, "no fallback")


@play("claude", "codex", "desk")
def signed_out(world):
  """It waits with what to do, and goes on once he signed in."""
  w = world(a="status 401 invalid bearer token\nstatus 401 invalid bearer token")
  one = w.ask().until(lambda one: one.last("waits"))
  holds(re.match("/login %s a[.] a: ." % w.of, one.waits), one.rows)
  save(w.known, {"signed": time.time()})
  one.done()


@play()
def fallback(world):
  """Another model goes on at a limit, and the one before comes back by itself."""
  w = world(a="limit 6 of haiku")
  one = w.ask(fallback=["sonnet"]).done()
  holds("sonnet" in one.last("used")["model"] and "goes on with sonnet" in one.waits, one.rows)
  time.sleep(6)
  holds("haiku" in w.ask(fallback=["sonnet"]).done().last("used")["model"], "haiku did not come back")


@play("desk")
def maker(world):
  """So does the model of another maker."""
  w = world(a="")
  more = home(w.at, "claude", {"c": "limit 9"})
  w.settings.update(accounts=w.settings["accounts"] + more["accounts"], claude=more["claude"])
  one = w.ask(model="haiku", fallback=["desk/m"]).done()
  holds("a goes on with desk/m" in one.waits, one.rows)


@play("claude", "codex", "desk")
def made_up(world):
  """Results come from the world alone, a fence is no program, and a loop ends."""
  w = world(a="text I run it, then you'll see why.\\n\\n```python\\nx = 1\\n#bash12\\nfile.txt\\n\ntext ```\\nx = 1\\n```\\nWords\ntext " + "print('again and again')\\n" * 80)
  holds(w.ask().done().text.startswith("# I run it, then you'll see why.\nx = 1\n# furb ended") and "file" not in w.replies[-1].text, w.replies[-1].text)
  holds(w.ask().done().text == "x = 1\n", w.replies[-1].text)
  w.ask().done("cut")


@play("claude", "codex", "desk")
def cache(world):
  """Each reply reads all that stood before from the cache, with its thoughts and with an image."""
  w = world(a="\n".join("thinks t%d | text x = \"é%d\"\\n" % (n, n) for n in range(6)))
  with open(w.at + "/one.png", "wb") as file: file.write(b"\x89PNG" + b"x" * 99)
  for n in range(6):
    one = w.ask().done()
    used = one.last("used")
    holds(one.text == 'x = "é%d"\n' % n, one.text)
    holds(w.of != "claude" or 280 < used["lasts"] <= 300, "nobody is told when the cache ends:", used)
    holds(not n or used["read"] >= 0.95 * (used["read"] + used["written"] + used["new"]), n, used)
    w.goes_on(one, ["read7", "[image one.png]"] if n == 2 else ["reply1", "129"], ["@ada", "On"])
  asked = json.dumps(w.asked()[-1]["body"])
  holds("t0" in asked and "t4" in asked and base64.b64encode(b"\x89PNG" + b"x" * 99).decode() in asked, "a thought or the image is missing")


@play("claude", "codex", "desk")
def together(world):
  """Of forks, and of new agents, that find nothing in the cache one writes what they share, and the others read it, also after a cut. A mark too many is taken back."""
  w = world(a="")
  w.goes_on(w.ask().done(), ["ask1", "Look"])
  ends = lambda: shutil.rmtree(w.at + "/home/models/said")
  marks = lambda one: json.dumps(one["body"]).count("cache_control")
  if w.of == "claude":
    ends()
    with open(w.at + "/a", "w") as file: file.write("status 400 A maximum of 4 blocks with cache_control may be provided. Found 5")
    holds(not w.ask().until(lambda _: len(w.asked()) == 3).waits and [marks(one) for one in w.asked()] == [1, 2, 1], [marks(one) for one in w.asked()])
    w.replies[-1].done()
  begins, model = [["program first", "look()\n"], ["first", "A rule. " * 3000]], "desk/anthropic/m" if w.of == "desk" else ""
  wrote = lambda one: sum(one.done().last("used")[word] for word in ("written", "new"))
  for shared in w.history[:-1], begins:
    ends()
    before = len(w.asked())
    with open(w.at + "/a", "w") as file: file.write("pause 1 | text x\\n")
    for name in "bcd":
      w.history = [*shared, ["ask2", name], ["turn", "9"]]
      w.ask(name, model)
    each = sorted(map(wrote, w.replies[-3:]))
    first, *more = w.asked()[before:]
    holds(len(more) == 2 and min(one["at"] for one in more) > first["at"] + 0.9 and each[1] < 300, "each wrote what they share:", each)
  w.history = [*begins, ["@ada", "Go"], ["program reply7", "x = 1\n"], ["past", "It went well"], ["turn", "10"]]
  holds(wrote(w.ask("e", model)) < 300, "after a cut an agent writes what each one begins with")


@play()
def keeps(world):
  """The past of an agent at rest is read once more before its maker lets go, and never beside its next reply."""
  w, short = world(a=""), "import claude; claude.KEEPS = 52; import ask; ask.main()"
  w.ask(code=short, keep=2).done()
  time.sleep(8)
  holds(len(w.asked()) == 3, "read again so often:", len(w.asked()) - 1)
  first = w.ask(code=short, keep=1).done().last("used")["kept"]
  holds(first, "the next reply does not say what that cost")
  time.sleep(4)
  second = w.ask(code=short, keep=5).done().last("used")["kept"]
  holds(0 < second < first, "what one reply told is told again by the next:", first, second)
  w.ask().done()
  time.sleep(3)
  holds(len(w.asked()) == 7, "a keeper went on beside the next reply")


@play()
def unused(world):
  """The account whose rest is lost first answers, and one that its maker shut is never asked again."""
  w = world(a="", b="", c="status 403 Your organization has been disabled")
  for name, resets in ("a", 99), ("b", 50), ("c", 9): save("%s/home/models/accounts/claude_%s.json" % (w.at, name), {"resets": time.time() + resets})
  holds([w.ask(order="reset").done().text for _ in "12"] == ['say("b")\n'] * 2 and len(w.asked("c")) == 1, w.asked())


@play()
def first(world):
  """One command puts an account first and tries it at once, and a free reset is used up before its day."""
  w = world(a="limit 3600", b="")
  w.ask().done()
  holds(w.look("b")["set"]["accounts"][0]["name"] == "b" and w.look("a")["set"]["order"] == "list", "b is not the first")
  holds(w.ask().done().text == 'say("a")\n', "the limit of a is not forgotten")
  for name, resets in ("a", 9e5), ("b", 5e5): save("%s/home/models/accounts/claude_%s.json" % (w.at, name), {"resets": time.time() + resets})
  for free, who in ("none", "b"), (time.strftime("%Y-%m-%d", time.localtime(time.time() + 1e5)), "a"), ("2020-01-01", "b"):
    w.look("a", free)
    w.history[0] = ["@ada", free]  # a past of its own, since one stays with the account that has it in its cache
    holds(w.ask(order="reset").done().text == 'say("%s")\n' % who, free, "gives", w.replies[-1].text)


@play()
def machine(world):
  """With no account named the sign-in of this machine answers, and a key of the environment only where there is none."""
  for scripts, who in ({"login": "", "a": ""}, "login"), ({"a": ""}, "a"):
    w = world(**scripts)
    w.env["ANTHROPIC_API_KEY"] = "a"
    w.settings["accounts"] = []
    w.ask().done()
    holds(w.asked()[-1]["who"] == who, w.asked())


@play("desk")
def local(world):
  """A model of this machine is found by itself."""
  w = world(a="")
  holds(w.ask(model="local/m", accounts=[], ports=[int(w.url.rpartition(":")[2])]).done().text == 'say("a")\n')


@play("codex")
def renews(world):
  """A sign-in that ended is renewed by one process alone."""
  w = world(a="")
  with open(w.at + "/a.json", "w") as file: json.dump({"access": token("a", 1), "refresh": "r", "expires": 1000, "account": "a"}, file)
  for one in [w.ask(name) for name in "abc"]: one.done()
  with open(w.at + "/renewed") as file: holds(file.read() == "x", "renewed more than once")


@play("desk")
def without(world):
  """A model that takes no effort, image or tool is asked at once without it, and words are the program when no call comes."""
  w = world(a="status 400 reasoning_effort is not supported\nstatus 400 tool use is not supported\nwords y = 2\\n")
  one = w.ask(model="desk/m/high").done()
  holds(one.text == "y = 2\n" and not one.waits and len(w.asked()) == 3, one.rows)


@play("claude", "desk")
def at_once(world):
  w = world(a="pause 1 | text x\\n\n" * 2)
  w.settings["accounts"][0]["at_once"] = 1
  for one in [w.ask(name) for name in "ab"]: one.done()
  first, second = w.asked()
  holds(second["at"] - first["at"] > 0.9, "two at once")


@play("claude", "codex", "desk")
def models(world):
  w = world(a="limit 3600", b="")
  w.ask().done()
  os.makedirs(w.at + "/codex")
  with open(w.at + "/codex/config.toml", "w") as file: file.write('model = "gpt-6-luna"\nmodel_reasoning_effort = "low"\n[profiles.x]\nmodel = "another"\n')
  w.env["CODEX_HOME"] = w.at + "/codex"
  save(w.at + "/home/models/lists/claude.json", {"of-a-newer-furb": {}})
  said = w.runs("models")[-1]
  holds("models" in said and "of-a-newer-furb" not in said["models"], "a name that this furb cannot ask is in the way of all others:", said)
  holds(w.of != "codex" or said["first"] == "codex/gpt-6-luna/low", "the model that he had set in Codex is not the first:", said["first"])
  rows = {one["name"]: one for one in said["accounts"]}
  small = {"claude": "haiku", "codex": "codex/gpt-6-luna"}.get(w.of)
  holds(rows["a"]["until"] and "limit" in rows["a"]["why"] and not rows["b"]["why"] and said["models"][small or "desk/m"]["by"] == "b" and said["names"].get("cheap") == small, said)


@play("desk")
def login(world):
  """A key goes into a file of its own, and never into a line. One that is refused changes nothing."""
  w = world(a="")
  said = w.runs("login", "desk", "a", said="sk-wrong\n")
  holds("no such key" in said[-1]["done"] and not any("set" in one for one in said), said)
  said = w.runs("login", "desk", "a", said="sk-secret\n")
  holds(said[-1]["done"] == "" and any("set" in one for one in said) and "sk-secret" not in json.dumps(said), said)
  said = w.runs("login", "openrouter", said="123456\n")
  holds(sum("asks" in one for one in said) == 2, "nobody says that the digits of a mail are no address:", said)


# Each breaks one place, and the play of that name has to see it.
FAULTS = [
  ("limit", "common.py", 'full=dict(known.get("full")', 'x=dict(known.get("full")'),
  ("full", "common.py", 'if mine: known["tried"] = time.time()', "pass"),
  ("cut", "ask.py", "if program.text or no.kind in FINAL:", "if no.kind in FINAL:"),
  ("disk", "common.py", "tidy(lambda: save(path, known) or held.clear())", "save(path, known)"),
  ("disk", "common.py", "      held.update(known)\n", ""),
  ("disk", "ask.py", "tidy(lambda: save(t.places[-1],", "(lambda *_: None)(save(t.places[-1],"),
  ("down", "ask.py", 'known["since"] if time.time() - known.get("last", 0) < 900 else t.since', "t.since"),
  ("hangs", "ask.py", "if told or quiet >= stall: raise", "if False: raise"),
  ("made_up", "ask.py", "found = MADE_UP.match(line)", "found = None"),
  ("cache", "ask.py", 'if kept.get("beside") == self.beside(n, *more) else {}', 'if False else {}'),
  ("together", "ask.py", "return fcntl.flock(self.first, fcntl.LOCK_EX | fcntl.LOCK_NB)", "return None"),
  ("together", "claude.py", "  if t.marked: (said", "  if False: (said"),
  ("together", "openai.py", "heard[0][0], *", "*"),
  ("together", "ask.py", "    if at: yield text[:at]", "    at = 0"),
  ("together", "ask.py", """or name == "first" and next""", """or False and next"""),
  ("together", "claude.py", """if t.marked and "cache_control" in""", """if False and "cache_control" in"""),
  ("keeps", "ask.py", 'if over.is_set() or load(agent).get("ask") != START: return', "pass"),
  ("keeps", "ask.py", "left and left - 1", "left"),
  ("keeps", "ask.py", "t.kept = 0  #", "pass  #"),
  ("models", "ask.py", "and chatgpt.first() or", "and"),
  ("models", "ask.py", "if named(full)[0] != service: continue", "pass"),
  ("login", "common.py", "if said[0] != \"/\": say(", "if False: say("),
  ("first", "look.py", '"full": {}, ', ""),
  ("first", "common.py", "self.known().get(\"resets\") or 0, *self.free()", "self.known().get(\"resets\") or 0"),
  ("first", "common.py", " if end > time.time()]", "]"),
  ("renews", "chatgpt.py", "with locked(os.path.splitext(path)[0]):", "if True:"),
  ("without", "openai.py", "return t.way.without.add(what)", "break"),
  ("at_once", "common.py", "fcntl.LOCK_EX | fcntl.LOCK_NB", "fcntl.LOCK_SH | fcntl.LOCK_NB")]


def judged(name, kit=KIT):
  f, maker = PLAYS[name]
  worlds = []
  try: f(lambda **scripts: worlds.append(World(maker, kit, **scripts)) or worlds[-1])
  except Exception as no: return "%s: %s" % (type(no).__name__, str(no)[:900])
  finally: [one.end() for one in worlds]


def planted(name, file, old, new):
  kit = tempfile.mkdtemp(prefix="fm", dir="/tmp") + "/models"
  shutil.copytree(KIT, kit)
  with open(kit + "/" + file) as source: text = source.read()
  with open(kit + "/" + file, "w") as out: out.write(text.replace(old, new))
  try:
    compile(text.replace(old, new), file, "exec")  # every law sees what does not even begin, so it proves none
    return "that place is gone: " + old if text.count(old) != 1 else None if any(judged(one, kit) for one in PLAYS if one.startswith(name + ".")) else "nobody saw it: " + old
  except SyntaxError as no: return "%s: %s" % (no, new)
  finally: shutil.rmtree(os.path.dirname(kit))


def main(*asked):
  names = [one for one in PLAYS if not asked or one.startswith(asked)]
  faults = FAULTS if not asked or "--plant" in asked else []
  with concurrent.futures.ThreadPoolExecutor(6) as pool: got = [*zip(names, pool.map(judged, names)), *zip(("fault " + one[0] for one in faults), pool.map(lambda one: planted(*one), faults))]
  for name, why in got: print("RED %s: %s" % (name, why) if why else "green " + name)
  sys.exit(any(why for _, why in got))


if __name__ == "__main__":
  if sys.argv[1:2] == ["claude"]: Claude(*sys.argv[2:])
  elif sys.argv[1:2] == ["home"]:
    at = os.path.join(os.environ["FURB_HOME"], "plays")
    os.makedirs(at, exist_ok=True)
    given = home(at, "claude", dict(one.replace("\\n", "\n").split("=", 1) for one in sys.argv[2:]))
    path = os.environ["FURB_HOME"] + "/furb.toml"
    with open(path) as file: rows = file.read().splitlines()
    kits = "".join(rows[n] + "\non = true\n" for n, row in enumerate(rows[1:]) if row == "on = true" and "scripted" not in rows[n])  # a kit that the play turned on stays on
    with open(path, "w") as file: file.write('model = "haiku"\n[kits.models]\n' + "".join("%s = %s\n" % (key, json.dumps(value).replace('": ', '" = ')) for key, value in given.items()) + kits)
  else: main(*sys.argv[1:])
