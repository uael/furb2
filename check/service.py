"""The service of Claude, as the stories of the way `wire` meet it: it stands where Claude Code stands, answers what a play intends, and
counts what is read from the cache, written into it and paid in full by the rules of Anthropic. So a story says what a person does, what
the service answers and what time goes by, and is red once furb pays twice for a past that the service still held.

  service first second        the accounts that there are, in his order. `service full first 2 h` and `service free first` change one
  answers INTENTION           the next answer: run COMMAND, read PATH 1-40, change PATH: OLD -> NEW, make PATH: TEXT, skill NAME [off], says TEXT,
                              asks him QUESTION: A, B, asks NAME QUESTION, begins NAME: BRIEF, copies NAME: BRIEF, returns TEXT, shorter TEXT, nothing.
                              ` + ` makes several together, ` then ` one after the other. `cut` or `slow 40 s` before one breaks it off or holds it
                              open, `busy` and `refuses` stand alone
  passes 20 min               the clock moves for furb, its programs and this service, and nobody waits
  grows                       since the last look each request began with all of the one before it, and the service read that again
  anew 2 because rest, account   so many wrote their past again, for these reasons: account, rest, shorter, system, model, changed, lost,
                              or late, when what should keep it warm came after its end
  spends read 95 of 100       what was read, as a share. `spends at most 90000` counts the input by its price, with 1 for a plain token, and `spends 1 request` the asks of each kind

service.py FOLDER <words of Claude Code> is the stand-in itself, with a line in FOLDER/asked for each request."""
import contextlib, fcntl, hashlib, json, os, pathlib, re, struct, subprocess, sys, time

# https://platform.claude.com/docs/en/build-with-claude/prompt-caching holds each of these.
LIFE = {"5m": 300, "1h": 3600}  # from the start of the request that wrote or read it last
BACK = 20                       # so many blocks a mark looks back for what an earlier request wrote at one of its own marks
MARKS = 4                       # one more is refused
LEAST = {"haiku-4": 4096, "opus-4-7": 2048, "opus-4-6": 4096, "sonnet-4": 1024, "sonnet-5-": 512, "sonnet-5": 1024}  # tokens before a mark counts, else 512
WRITES = {"5m": 1.25, "1h": 2}
READS = {"fable-5-": 0.025, "opus-5-5": 0.05, "opus-5-6": 0.05, "sonnet-5-5": 0.05, "sonnet-5-6": 0.05}  # else 0.1
NOW = {"opus": "claude-opus-5-6", "sonnet": "claude-sonnet-5-6", "haiku": "claude-haiku-4-5", "fable": "claude-fable-5-2"}
MARK = {"type": "ephemeral"}


def of(table, model, other): return next((value for name, value in table.items() if name in model), other)
def digest(*of_): return hashlib.sha256(json.dumps(of_, sort_keys=True).encode()).hexdigest()[:16]


def weighs(block):
  """Its tokens, near enough: a third of its bytes, and an image by its size."""
  if block["type"] == "image":
    wide, high = struct.unpack(">II", __import__("base64").b64decode(block["source"]["data"][:64])[16:24])
    return min(4784, wide * high // 750)
  return int(block["signature"].split()[3]) if block["type"] == "thinking" else len(block["text"].encode()) // 3 + 1


@contextlib.contextmanager
def held(folder, name):
  """What stands there, to change while nobody else looks."""
  with open(folder / "lock", "a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    path = folder / name
    value = json.loads(path.read_text()) if path.exists() else {}
    yield value
    (part := folder / f"{name}.part").write_text(json.dumps(value))
    part.rename(path)  # furb ends what keeps the cache warm at any moment, also at this one


class Claude:
  """Claude Code with the service behind it."""
  def __init__(self, folder, words):
    self.folder, after = folder, lambda word: words[words.index(word) + 1] if word in words else ""
    self.who, self.model, self.effort = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", "nobody"), NOW.get(after("--model"), after("--model")), after("--effort")
    rows = [json.loads(row) for row in open(after("--resume"))] if "--resume" in words else []
    said = [row.get("message") or {"role": "user", "content": [{"type": "text", "text": json.dumps(row["attachment"])}]} for row in [*rows, json.loads(sys.stdin.readline())]]
    # Claude Code says who it is before the system text, marks both, and marks the last block. A line with its version stands before that, and real agents that begin otherwise share their start all the same.
    parts = [("system", {"type": "text", "text": text}, MARK) for text in ("You are a Claude agent, built on Anthropic's Claude Agent SDK.", open(after("--system-prompt-file")).read())]
    parts += [(one["role"], {key: value for key, value in block.items() if key != "cache_control"}, block.get("cache_control")) for one in said for block in one["content"]]
    parts[-1] = *parts[-1][:2], parts[-1][2] or MARK
    asks = pathlib.Path("../ask.json")
    self.asked = {"at": time.time(), "agent": json.loads(asks.read_text()).get("agent") if asks.exists() else "", "who": self.who, "model": self.model, "effort": self.effort, "dropped": 0}
    if sum(bool(mark) for *_, mark in parts) > MARKS: return self.no("refused", 400, "API Error: 400 A maximum of 4 blocks with cache_control may be provided. Found 5.")
    self.counts(parts)
    self.replies()

  def counts(self, parts):
    """What of it comes from the cache, by the marks of this request and of those before it."""
    now, total, chain, marks, bare, heads = self.asked["at"], [], [digest(self.who, self.model)], {}, [], []
    for role, block, mark in parts:
      if role != "system" and len(bare) == 2: chain[-1] = digest(chain[-1], self.effort)  # another effort leaves the system text in the cache, and none of the messages
      if block["type"] == "thinking" and block["signature"].split()[:3] != [self.who, self.model, chain[-1]]:  # https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/prefix-checks
        self.asked["dropped"] += 1
        continue
      chain.append(digest(chain[-1], role, block))
      bare.append(digest(role, block))
      heads.append(f"{role} {block.get('text', block['type'])[:70]!r}")
      total.append((total or [0])[-1] + weighs(block))
      if mark and total[-1] >= of(LEAST, self.model, 512): marks[len(total) - 1] = mark.get("ttl", "5m")
    self.chain = chain.pop(0) and chain
    with held(self.folder, "cache") as cache:
      alive = lambda at: (one := cache.get(chain[at])) and one["ready"] <= now < one["until"]  # it can be read once the reply of who writes it began
      hit = next((at for mark in sorted(marks, reverse=True) for at in range(mark, max(-1, mark - BACK), -1) if alive(at)), -1)
      read, last = total[hit] if hit >= 0 else 0, max(marks, default=-1)
      upto = total[last] if marks else 0
    self.puts = {chain[at]: now + LIFE[marks.get(at, "5m")] for at in [*marks, *([hit] if hit >= 0 else [])]}
    self.asked.update(read=read, written=max(0, upto - read), plain=total[-1] - max(upto, read), total=total[-1], weight=round(read * of(READS, self.model, 0.1) + max(0, upto - read) * WRITES[marks.get(last, "5m")] + total[-1] - max(upto, read)), bare=bare, heads=heads, until=now + LIFE[marks.get(last, "5m")])

  def begins(self, kind, **more):
    """The reply begins in a moment, and what this request marks can be read from there on. It is told only once that is settled, since `passes` then moves the clock by minutes at once."""
    at = time.time() + 0.2
    with held(self.folder, "cache") as cache:
      for one, until in self.puts.items(): cache[one] = {"ready": min(cache.get(one, {}).get("ready", 1e12), at), "until": max(cache.get(one, {}).get("until", 0), until)}
    self.note(kind, **more)
    time.sleep(0.2)
    self.part("message_start", message={"model": self.model, "usage": {"cache_read_input_tokens": self.asked["read"], "cache_creation_input_tokens": self.asked["written"], "input_tokens": self.asked["plain"]}})

  def tell(self, kind, **event): print(json.dumps(dict(event, type=kind)), flush=True)
  def part(self, kind, **event): self.tell("stream_event", event=dict(event, type=kind))
  def note(self, kind, **more):
    with open(self.folder / "asked", "a") as file: file.write(json.dumps(dict(self.asked, kind=kind, **more)) + "\n")
  def no(self, kind, code, why):
    self.note(kind)
    self.tell("result", is_error=True, result=why, api_error_status=code)

  def replies(self):
    with held(self.folder, "accounts") as accounts: until = accounts.get(self.who, 0)
    if until > time.time():
      self.note("full", read=0, written=0, plain=0, weight=0)
      end = {"status": "rejected", "resetsAt": until}
      return self.tell("rate_limit_event", rate_limit_info=dict(end, rateLimitType="five_hour", unifiedWindows={"five_hour": dict(end, utilization=1)}))
    whole = digest(self.chain[-1])
    with held(self.folder, "answered") as answered: again = whole in answered
    took = "" if again else next((text for one in sorted(self.folder.glob("answer[0-9]*")) if (text := self.takes(one))), "")
    fault, slow, text = json.loads(took or '["", 0, "pass\\n"]')
    if fault == "busy": return self.note("busy", read=0, written=0, plain=0, weight=0) or self.tell("system", subtype="api_retry", error="overloaded", error_status=529)
    self.begins("kept" if again else "reply", more=not took and not again)
    if fault == "refuses": return self.part("message_delta", delta={"stop_reason": "refusal"})
    self.tell("assistant", message={"content": [{"type": "thinking", "thinking": "", "signature": f"{self.who} {self.model} {self.chain[-1]} 300"}]})
    begun, lines = time.time(), text.splitlines(True)
    if fault == "cut": lines[-1] = lines[-1][:len(lines[-1]) // 2]
    for n, line in enumerate(lines):
      self.part("content_block_delta", delta={"type": "text_delta", "text": line})
      while not n and time.time() < begun + slow: time.sleep(0.05)
    if fault == "cut": return
    with held(self.folder, "answered") as answered: answered[whole] = 1
    self.part("message_delta", delta={"stop_reason": "end_turn"}, usage={"output_tokens": 300 + len(text) // 3})
    self.tell("result", total_cost_usd=0.01, modelUsage={"x": {"contextWindow": 1000000}})
    self.tell("rate_limit_event", rate_limit_info={"status": "allowed", "rateLimitType": "five_hour", "resetsAt": time.time() + 3600})  # a line behind the end, which ends or begins nothing

  def takes(self, one):
    """What stands in this answer, for the one that takes it first."""
    with contextlib.suppress(FileNotFoundError):
      one.rename(mine := self.folder / f"took{os.getpid()}")
      return mine.read_text()


def writes(intention):
  """What a model of furb writes for it. Another harness has its own, and nothing else here knows whose it is."""
  if " then " in intention: return "".join(map(writes, intention.split(" then ")))
  if " + " in intention:
    those = [writes(one).strip() for one in intention.split(" + ")]
    side = "await asyncio.gather(%s)" % ", ".join(re.sub(r"^print\((.*)\)$", r"\1", one).removeprefix("await ") for one in those)
    return f"print({side})\n" if those[0].startswith("print(") else side + "\n"
  (what, _, rest), said = intention.partition(" "), lambda text: json.dumps(text.replace("\\n", "\n"), ensure_ascii=False)
  name, _, words = rest.partition(": ")
  match what:
    case "run": return f"await bash({said(rest)}, show=span())\n"
    case "read":
      path, _, lines = rest.partition(" ")
      return f"await read({said(path)}, span({lines.replace('-', ', ')}))\n"
    case "change": return f"await write((await read({said(name)})).replace({', '.join(map(said, words.split(' -> ')))}))\n"
    case "make": return f"await write({said(name)}, {said(words)})\n"
    case "skill": return f"await skill({said(rest.removesuffix(' off'))}, on={not rest.endswith(' off')})\n"
    case "says": return f"say({said(rest)})\n"
    case "asks":
      whom, _, rest = rest.partition(" ")
      if whom != "him": return f"print(await ask(str, {said(rest)}, {said(whom)}))\n"
      question, _, options = rest.partition(": ")
      return f"print(await choose({said(question)}, {{{', '.join(f'{said(one)}: [60, {said(one)}]' for one in options.split(', '))}}}))\n"
    case "begins": return f"print(await ask(str, {said(words)}, await start_agent({said(name)})))\n"
    case "copies": return f"print(await ask(str, {said(words)}, await fork({said(name)})))\n"
    case "returns": return f"answer({said(rest)}, [*asks][-1])\n"
    case "shorter": return f"answer({said('keep:' + chr(10) + rest)}, [*asks][-1])\n"
    case "nothing": return "pass\n"
  raise SystemExit(f"no model intends this: {intention}")


class Service:
  """What a play says to it, and what it says to a play: each step gives why it is red, or nothing."""
  writes = staticmethod(writes)
  def __init__(self, world):
    self.world, self.folder, self.said, self.seen, self.looked, self.skipped = world, world.at / "s", 0, 0, False, 0
    self.folder.mkdir()
    (self.folder / "skipped").write_bytes(struct.pack("d", 0))
    clock = self.folder / ("clock.dylib" if sys.platform == "darwin" else "clock.so")
    subprocess.run(["cc", "-O1", "-shared", "-fPIC", "-o", clock, pathlib.Path(__file__).with_name("clock.c")], check=True)
    world.env.update(loads := {"SKIPPED": str(self.folder / "skipped"), "DYLD_INSERT_LIBRARIES" if sys.platform == "darwin" else "LD_PRELOAD": str(clock)})
    (world.at / "python3").write_text("#!/bin/sh\n" + "".join(f"export {name}='{value}'\n" for name, value in loads.items()) + f"exec '{sys.executable}' \"$@\"\n")  # that of a Mac takes no library
    (world.at / "python3").chmod(0o755)
    (world.at / "u/.profile").write_text(f"PATH='{world.env['PATH']}'\n")  # else the login shell puts the folders of the system before it
    self.command = [sys.executable, "-B", os.path.abspath(__file__), str(self.folder)]

  def service(self, words):
    what, *rest = words.split()
    if what in ("full", "free"):
      with held(self.folder, "accounts") as accounts: accounts[rest[0]] = time.time() + self.skipped + self.seconds(" ".join(rest[1:])) if what == "full" else 0
      return
    for name in (what, *rest): (self.folder / f"{name}.token").write_text(name)
    self.knows(what, *rest)

  def knows(self, *names):
    (self.world.home / "furb.toml").write_text(f'model = "opus/high"\n[kits.models]\nclaude = {json.dumps(self.command)}\n' + "".join(f'[[kits.models.accounts]]\nname = "{name}"\nof = "claude"\ntoken = {{ file = "{self.folder}/{name}.token" }}\n' for name in names))

  def answers(self, words):
    if self.looked: self.seen, self.looked = len(self.asked()), False
    slow, fault = re.match(r"slow (\d+ \w+) ", words), re.match(r"(cut) |(busy|refuses)$", words)
    text = words[len(slow[0]):] if slow else words[4:] if fault and fault[1] else words
    self.said += 1
    part = self.folder / "part"
    part.write_text(json.dumps([fault[0].strip() if fault else "", self.seconds(slow[1]) if slow else 0, "pass\n" if fault and fault[2] else self.writes(text)]))
    part.rename(self.folder / f"answer{self.said:03}")

  def seconds(self, words): return int(words.split()[0]) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[words.split()[1][0]]

  def passes(self, words):
    """From one moment to the next at which furb has to act: shortly before the service lets go of what it holds for an agent, furb has real time to ask again, however full the machine is. The daemon wakes by a look at its socket."""
    left, tried = self.seconds(words), set()
    subprocess.run(["sleep", "1.5"])  # what kept the ask before this one warm looks once a second whether a newer one came. A program of its own is as late as that one on a full machine
    while left > 0:
      now, ends = time.time() + self.skipped, self.ends()
      at = min((until - 25 for until in ends.values() if until - 25 > now and until not in tried), default=now + 300)
      by = min(left, max(1, at - now))
      left, self.skipped = left - by, self.skipped + by
      with open(self.folder / "skipped", "r+b") as file: file.write(struct.pack("d", self.skipped))
      due = {agent: end for agent, end in ends.items() if at <= end - 25 <= now + by}
      tried, until = tried | {*due.values()}, time.time() + (15 if due else 0.4)
      while time.time() < until and (not due or any(self.ends().get(agent) == end for agent, end in due.items())):
        self.world.serves()
        time.sleep(0.2)

  def ends(self):
    """When the service lets go of what each agent asked last."""
    return {one["agent"]: one["until"] for one in self.asked() if one["kind"] in ("reply", "kept")}

  def asked(self): return [json.loads(row) for row in open(self.folder / "asked")] if (self.folder / "asked").exists() else []

  def looks(self):
    """Each reply since the last look with why it was not read again, and what differs."""
    self.looked, before, those = True, {}, []
    for n, one in enumerate(self.asked()):
      was = before.get(one["agent"])
      if "bare" not in one or one["kind"] in ("full", "busy"): continue
      if n >= self.seen and one["kind"] == "reply": those.append((one, *self.why(was, one)))
      if n >= self.seen and one["kind"] == "kept" and one["read"] < 0.98 * one["total"]: those.append((one, "late", ""))
      before[one["agent"]] = one if one["kind"] == "reply" or not was else dict(was, until=one["until"]) if one["kind"] == "kept" else was
    return those

  def why(self, was, one):
    if not was: return "first", ""
    if one["read"] >= 0.98 * was["total"] - was["plain"]: return "", ""
    if was["who"] != one["who"]: was, one = ({**it, **{key: [value for value, head in zip(it[key], it["heads"]) if head != "assistant 'thinking'"] for key in ("bare", "heads")}} for it in (was, one))  # what one account thought, the service drops for another
    at = next((n for n, (a, b) in enumerate(zip(was["bare"], one["bare"])) if a != b), len(was["bare"]))
    differs = f"block {at} of {len(was['bare'])} was {was['heads'][at]} and is {(one['heads'][at:] or ['gone'])[0]}" if at < len(was["bare"]) else ""
    if was["model"] != one["model"] or was["effort"] != one["effort"]: return "model", ""
    if differs: return "system" if at < 2 else "shorter" if one["total"] < 0.8 * was["total"] else "changed", differs
    return "account" if was["who"] != one["who"] else "rest" if one["at"] >= was["until"] else "lost", ""

  def told(self, those): return "\n".join(f"{one['who']:>8} {one['total']:>7} read {one['read']:>7} written {one['written']:>7} plain {one['plain']:>5} {why or 'grows'} {differs}{' MORE' * one['more']}" for one, why, differs in those)
  def grows(self, _): return self.anew("0 because")
  def anew(self, words):
    count, _, reasons = words.partition(" because")
    those = self.looks()
    got = [why for _, why, _ in those if why not in ("", "first")]
    want = [one.strip() for one in reasons.split(",") if one.strip()] * (int(count) if "," not in reasons else 1)
    if not those: return "no request came since the last look"
    if got != want: return f"{len(got)} requests wrote their past again, because {', '.join(got) or 'of nothing'}:\n{self.told(those)}"
  def spends(self, words):
    came = self.asked()[self.seen:]
    if "request" in words: return None if len(came) == int(words.split()[0]) else f"{len(came)} requests came: {', '.join(one['kind'] for one in came)}"
    those, numbers = self.looks(), [int(one) for one in re.findall(r"\d+", words)]
    read, sent, weight = (sum(one[key] for one, *_ in those) for key in ("read", "total", "weight"))
    if words.startswith("read") and read * numbers[1] < numbers[0] * sent or words.startswith("at most") and weight > numbers[0]: return f"{read} of {sent} tokens were read, by weight {weight}:\n{self.told(those)}"


if __name__ == "__main__":
  if sys.argv[2:4] == ["auth", "status"]: print(json.dumps({"loggedIn": False}))
  else: Claude(pathlib.Path(sys.argv[1]), sys.argv[2:])
