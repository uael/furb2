"""Claude by a subscription or by a key of the API, both through Claude Code: its terms let a subscription leave through no other program."""
import glob, json, os, re, subprocess, sys, tempfile, threading, time, uuid
from common import HOME, Fault, classed, keyed, listed, lists, load, save, say, secret, tidy, touched

KEEPS = 300  # an hour costs 2 times the input at each write, and this 1.25 times
NAMES, EFFORTS = ("opus", "sonnet", "haiku", "fable"), ["low", "medium", "high", "xhigh", "max"]
KEY = {"name": "API key", "key": {"env": "ANTHROPIC_API_KEY"}}
FLAGS = """-p --verbose --input-format stream-json --output-format stream-json --include-partial-messages --strict-mcp-config
  --system-prompt-file system.md --system-prompt-snapshot off --disable-slash-commands --setting-sources= --tools=""".split()
# Nothing of the person's own setup, no other model and no change of the past may enter an ask.
CLEAN = dict.fromkeys("""CLAUDE_CODE_DISABLE_AUTO_MEMORY CLAUDE_CODE_DISABLE_FILE_MENTIONS CLAUDE_CODE_DISABLE_ATTACHMENTS
  CLAUDE_CODE_DISABLE_CLAUDE_MDS CLAUDE_CODE_DISABLE_ENVIRONMENT_INFO CLAUDE_CODE_DISABLE_BUNDLED_SKILLS CLAUDE_CODE_DISABLE_CURRENT_DATE
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC CLAUDE_CODE_DISABLE_NONSTREAMING_FALLBACK CLAUDE_CODE_NO_MODEL_FALLBACK
  CLAUDE_CODE_DISABLE_REFUSAL_FALLBACK DISABLE_COMPACT DISABLE_AUTO_COMPACT DISABLE_AUTOUPDATER""".split(), "1")


def signs(given):
  """The environment in which Claude Code signs in: that of the person, or the folder of the account, with no key."""
  ours = {key: value for key, value in os.environ.items() if not key.startswith(("ANTHROPIC_", "CLAUDE"))}
  return dict(ours, CLAUDE_CONFIG_DIR=os.path.expanduser(given["folder"])) if given.get("folder") else ours


def runs(account):
  """The environment of an ask: a folder of its own, and of the account its token, its key or where he signed in."""
  given, ours = account.given, dict(signs({}), **CLEAN, CLAUDE_CODE_PROMPT_CACHE_TTL="5m", CLAUDE_CONFIG_DIR=account.path)
  if "token" in given: return dict(ours, CLAUDE_CODE_OAUTH_TOKEN=secret(given["token"]))
  if "key" in given: return dict(ours, ANTHROPIC_API_KEY=secret(given["key"]))
  return dict(ours, CLAUDE_SECURESTORAGE_CONFIG_DIR=os.path.expanduser(given.get("folder", "")))


def status(given, settings):
  try: return json.loads(subprocess.run(settings["claude"] + ["auth", "status"], env=signs(given), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20).stdout)
  except (OSError, ValueError, subprocess.TimeoutExpired): return {}


def accounts(service, settings):
  """The login of this machine. A key in the environment is billed by use, so it answers unasked only where nobody is signed in."""
  return [KEY] if os.environ.get("ANTHROPIC_API_KEY") and status({}, settings).get("loggedIn") is False else [{"name": "claude"}]


def begin(t):
  """A new Claude Code for each ask, which resumes a conversation that stands in a folder: so another account, a copy and a kill are the same case. It begins in 0.13 s, also with 220,000 tokens, so none stands ready."""
  place, session, given = tempfile.mkdtemp(dir=os.getcwd()), str(uuid.uuid4()), t.account.given
  signed_in, env, said = not {"token", "key"} & {*given}, runs(t.account), []
  t.context = [load(t.account.path + "/context.json")] * signed_in
  for n, (words, read) in enumerate(t.turns):
    if words:
      kept = t.before(n, *t.context)
      said.append({"role": "assistant", "model": kept.get("model") or t.model or t.name, "content": kept.get("thought", []) + [{"type": "text", "text": words}]})
    said.append({"role": "user", "content": [{"type": "text", "text": one} if isinstance(one, str) else {"type": "image", "source": {"type": "base64", "media_type": "image/" + one[0], "data": one[1]}} for one in t.pieces(read)]})
  if said[0]["role"] == "assistant": said.insert(0, {"role": "user", "content": [{"type": "text", "text": "#start"}]})
  said[-1]["content"][-1]["cache_control"] = {"type": "ephemeral", "ttl": "5m"}  # our own mark, since a version of Claude Code may add a line after the last message
  if t.marked: (said[-3]["content"][-1] if t.turns[1:] else said[-1]["content"][0])["cache_control"] = said[-1]["content"][-1]["cache_control"]  # where others part from this past
  rows = [{"type": "attachment", "attachment": one} for one in t.context if one] + [{"type": one["role"], "message": one} for one in said[:-1]]
  for at, row in enumerate(rows):
    row.update(uuid=str(uuid.UUID(int=at + 1)), parentUuid=str(uuid.UUID(int=at)) if at else None, sessionId=session, isSidechain=False, userType="external", cwd="/", timestamp="2026-01-01T00:00:00.000Z")
  save(place + "/system.md", t.system or " ")
  save(place + "/past.jsonl", "".join(json.dumps(row) + "\n" for row in rows))
  save(place + "/last.jsonl", json.dumps({"type": "user", "message": said[-1], "client_composed": True}) + "\n")
  command = t.settings["claude"] + FLAGS + ["--model", t.model or t.name] + ["--effort", t.effort] * bool(t.effort) + ["--settings", '{"showThinkingSummaries": true}'] * bool(t.settings["thoughts"])
  command += ["--no-session-persistence"] * (not signed_in) + (["--resume", place + "/past.jsonl"] if rows else ["--session-id", session])
  t.over = t.wrote = False
  with open(place + "/last.jsonl") as last, open(place + "/err", "w") as err:
    try: child = subprocess.Popen(command, cwd=place, env=env, stdin=last, stdout=subprocess.PIPE, stderr=err)
    except OSError as no: raise Fault("person", "Claude Code does not begin (%s). Install it, or name it in kits.models.claude" % (no.strerror or no))
  t.stop = child.kill
  try: yield from child.stdout
  finally:
    child.kill()
    child.wait()
    if signed_in: tidy(lambda: learn(t.account, session))
  if not t.over:
    with open(place + "/err") as err: raise classed(err.read().strip()[-500:])


def learn(account, session):
  """A login tells the model the email of the person beside the newest message, and nothing turns that off. Each later ask has these words at its start, or no ask would begin as the one before."""
  for path in glob.glob(os.path.join(account.path, "projects", "*", session + ".jsonl")):
    with open(path) as file: rows = [row for row in file if '"session_context"' in row]
    os.remove(path)
    if rows: save(account.path + "/context.json", json.loads(rows[-1])["attachment"])


def hear(t, event):
  kind = event.get("type")
  if kind == "rate_limit_event": limits(t, event.get("rate_limit_info") or {})
  elif kind == "system" and event.get("subtype") == "api_retry" and event.get("error_status") != 401:  # at 401 it renews its login, and a kill then would lose that
    raise classed(str(event.get("error") or "no network"), event.get("error_status"))
  elif kind == "assistant":
    for one in event["message"].get("content") or []:
      if one["type"] in ("thinking", "redacted_thinking"): yield "thought", one
  elif kind == "result":
    if t.marked and "cache_control" in str(event.get("result")):  # Claude takes four marks, and Claude Code had set one more
      t.way.without.add("mark")
      raise Fault("again", event["result"])
    if event.get("is_error") and not t.over: raise classed(str(event.get("result") or event.get("errors") or event.get("subtype")), event.get("api_error_status"))
    if not event.get("is_error"): prices(t, event)
    if not t.over:
      t.over = True
      yield "end", None
  elif kind == "stream_event": yield from streamed(t, event["event"])


def streamed(t, event):
  kind, delta = event["type"], event.get("delta") or {}
  if kind == "message_start":
    if t.wrote: raise Fault("cut", "Claude Code began another reply")
    yield "used", dict(counted(event["message"].get("usage") or {}), model=event["message"].get("model"))
  elif kind == "content_block_start" and "thinking" in event["content_block"]["type"]: yield "thinks", ""
  elif kind == "content_block_delta" and delta.get("thinking"): yield "thinks", delta["thinking"]
  elif kind == "content_block_delta" and delta.get("type") == "text_delta":
    t.wrote = True
    yield "text", delta["text"]
  elif kind == "message_delta":
    yield "used", counted(event.get("usage") or {})
    why = delta.get("stop_reason")
    if why == "max_tokens": raise Fault("too much", "it was longer than Claude may write")
    if why not in ("end_turn", "stop_sequence"): raise Fault("refused", "a safety check of Claude (%s) stopped it, and would stop the same words again" % ((delta.get("stop_details") or {}).get("category") or "unnamed") if why == "refusal" else str(why))
    if (listed("claude").get(t.name) or {}).get("price"):  # the first reply of a model waits 2 s for its price, and no other one does
      t.over = True
      yield "end", None


def counted(usage):
  words = {"read": "cache_read_input_tokens", "written": "cache_creation_input_tokens", "new": "input_tokens", "out": "output_tokens"}
  return {word: usage[key] for word, key in words.items() if usage.get(key)}


def prices(t, event):
  """Claude Code says at the end alone how much the model reads and what the reply cost. All parts of a price of Claude hang together, so one number tells them, and the next reply knows it while it runs."""
  model, used, reads = t.used.get("model") or "", t.used, [one.get("contextWindow") or 0 for one in (event.get("modelUsage") or {}).values()]
  cached = 0.025 if re.search(r"(fable|mythos)-5-[1-9]", model) else 0.05 if re.search(r"(opus|sonnet)-5-[5-9]", model) else 0.1
  tokens = used.get("new", 0) + cached * used.get("read", 0) + 1.25 * used.get("written", 0) + 5 * used.get("out", 0)
  one = {"model": model, "reads": max(reads, default=0) or None, "efforts": EFFORTS, "price": [part * (event.get("total_cost_usd") or 0) * 1e6 / tokens for part in (1, 5, cached, 1.25)] if tokens else None}
  lists("claude", dict(listed("claude"), **{t.name: one}))


def limits(t, info):
  """Keep what Claude tells of the limits, and say when they stop the account."""
  windows, called = info.get("unifiedWindows") or {}, {"five_hour": "5 h", "seven_day": "week"}
  with t.account.changes() as known:
    known["billed"] = bool(info.get("isUsingOverage"))
    if windows: known.update(limits={called.get(kind, kind.replace("_", " ")): [one.get("utilization") or 0, one.get("resetsAt") or 0] for kind, one in windows.items()}, resets=max(one.get("resetsAt") or 0 for one in windows.values()))
  if t.wrote or info.get("status") != "rejected" and (t.settings["credits"] or not info.get("isUsingOverage")): return
  end, kind = max(((one.get("resetsAt") or 0, kind) for kind, one in windows.items() if one.get("status") == "rejected"), default=(0, info.get("rateLimitType") or ""))
  end = max(end, info.get("resetsAt") or 0) or time.time() + 300
  which = next((said for start, said in {"five_hour": "5-hour ", "seven_day": "weekly "}.items() if kind.startswith(start)), "")
  raise Fault("limit", "at its %slimit until %s" % (which, time.strftime("%a %H:%M", time.localtime(end))), end, "model" if re.search("opus|sonnet|haiku|fable", info.get("rateLimitType") or "") else "all")


def refuses(t, status, body, headers): return classed(body, status)


def models(account, settings):
  given, who = account.given, ""
  if "token" in given or "key" in given: who = secret(given.get("token") or given["key"]) and "billed by use" * ("key" in given)
  else:
    said = status(given, settings)
    if not said.get("loggedIn"): raise Fault("person", "nobody is signed in to Claude there. /login claude %s" % account.name)
    who = ", ".join(said[key] for key in ("email", "orgName") if said.get(key))
  with account.changes() as known: known["who"] = who
  return {**{name: {"efforts": EFFORTS} for name in NAMES}, **listed("claude")}


def tends(t):
  if not {"token", "key"} & {*t.account.given} and "who" not in t.account.known(): models(t.account, t.settings)


def login(name, account, settings):
  """Through Claude Code, which opens the page, or by a key of the API."""
  given = {key: value for key, value in account.given.items() if key not in ("token", "key")}
  if name == KEY["name"]: return keyed(given, "console.anthropic.com/settings/keys")
  if name != "claude": given.setdefault("folder", "~/.claude-" + re.sub(r"\W+", "-", name).lower())
  if given.get("folder"): os.makedirs(os.path.expanduser(given["folder"]), mode=0o700, exist_ok=True)
  # The page is opened where he sits, and not on this machine.
  child, said, told = subprocess.Popen(settings["claude"] + ["auth", "login"], env=dict(signs(given), BROWSER="true"), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT), "", False

  def types():
    for line in sys.stdin:
      child.stdin.write(line.encode())
      child.stdin.flush()
    child.terminate()  # he gave it up
  threading.Thread(target=types, daemon=True).start()
  timer = threading.Timer(900, child.kill)
  timer.daemon = True
  timer.start()
  for some in iter(lambda: os.read(child.stdout.fileno(), 65536), b""):  # its question for a code ends no line
    said += re.sub(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]", "", some.decode(errors="replace"))
    page = re.search(r"(https://\S+)\s", said)
    if page and not told:
      told = True
      say(open=page[1], says="Sign in to Claude on this page")
      say(asks="When the browser stands on another machine: the code that the page shows")
  rows = [row.strip() for row in said.splitlines() if row.strip()]
  if child.wait() or not status(given, settings).get("loggedIn"): raise Fault("person", rows[-1] if rows else "Claude Code says that nobody is signed in")
  return given


def first():
  """The model and the effort that a person had set in Claude Code."""
  kept = load(os.path.join(os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude"), "settings.json"))
  name = re.sub(r"\[\w+\]$", "", str(kept.get("model") or "opus"))
  return "%s/%s" % (name if re.fullmatch(r"claude-[\w.-]+|haiku|sonnet|opus|fable", name) else "opus", kept.get("effortLevel") if kept.get("effortLevel") in EFFORTS else "high")
