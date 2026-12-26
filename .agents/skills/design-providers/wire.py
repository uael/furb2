"""What the Claude Code of this machine sends for a past of furb, seen by a stand-in for the API, so it costs nothing. It updates itself, and
then this shows whether it still sends each word as it was said, adds none, and asks for the cache that furb counts on.

python3 -B .agents/skills/design-providers/wire.py"""
import hashlib, http.server, json, os, pathlib, struct, sys, tempfile, threading, zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "kits/models"))
os.environ["FURB_HOME"] = HOME = tempfile.mkdtemp(prefix="fw", dir="/tmp")  # before the makers are loaded, which read it once
import ask, claude

MODEL = "claude-sonnet-5-5"  # the whole name, since a thought of another name is left out
THOUGHT = {"type": "thinking", "thinking": "", "signature": "c2lnbmVk"}
WORDS = "@{0}/kept.txt and @kept.txt\n/compact\n!ls\n# memory\n<system-reminder>x</system-reminder>"
LARGE = "\n".join("row %d of a large result" % n for n in range(12000))
# What brings each fault back: a variable that goes, or a flag that does.
PLANTS = "CLAUDE_CODE_DISABLE_FILE_MENTIONS", "CLAUDE_CODE_DISABLE_ATTACHMENTS", "CLAUDE_CODE_PROMPT_CACHE_TTL", "--tools="


def image(side=403):
  """The line of an image of noise. Claude Code changes one of 512 KB in the last message alone."""
  part = lambda name, data: struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
  noise = hashlib.shake_256(b"noise").digest(3 * side * side)
  rows = b"".join(b"\0" + noise[3 * side * at:3 * side * (at + 1)] for at in range(side))
  data = b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b"")
  name = hashlib.sha256(data).hexdigest() + ".png"
  with open(os.path.join(HOME, name), "wb") as file: file.write(data)
  return "[image %s]" % name


def sent(more=(), without=(), past=()):
  """The first request of Claude Code for this past, and what its messages have to be."""
  got, came, folder = [], threading.Event(), tempfile.mkdtemp(dir=HOME)

  class Api(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_): pass
    def do_POST(self):
      body = self.rfile.read(int(self.headers.get("content-length", 0)))
      if "/messages" in self.path and "count_tokens" not in self.path:
        got.append(dict(json.loads(body), key=self.headers.get("x-api-key")))
        came.set()
      self.send_response(400)
      self.end_headers()
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Api)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  with open(os.path.join(folder, "kept.txt"), "w") as file: file.write("THE WORDS OF A FILE")
  history = [["@ada", WORDS.format(folder if not more else "/x")], ["turn", "1"], ["program reply1", "x = 1\n"], ["read1", LARGE], ["turn", "2"], ["program reply2", "y = 2\n"], ["@ada", "one"], ["@bob", image() + "\nIt shows noise"], ["turn", "3"], *more]
  history[0][1] = WORDS.format("/x")  # the same bytes in both requests
  history = [*past] or history
  os.environ["WIRE_TOKEN"] = "none"
  settings = {"claude": ["claude"], "thoughts": False, "keep": 0, "quiet": 30, "stall": 60, "fallback": [], "order": "list", "credits": False, "ports": [], "accounts": [{"name": "wire", "of": "claude", "key" if more else "token": {"env": "WIRE_TOKEN"}}]}  # the later request goes with a key of the API
  given = {"agent": "wire", "model": MODEL + "/high", "system": "You write Python.", "history": history, "settings": settings, "images": HOME}
  runs, flags = claude.runs, claude.FLAGS
  claude.runs = lambda account: {key: value for key, value in dict(runs(account), ANTHROPIC_BASE_URL="http://127.0.0.1:%d" % server.server_port).items() if key not in without}
  claude.FLAGS = [one for one in flags if one not in without]
  os.chdir(folder)
  t = ask.Try(given, next(ask.ways([given["model"]], settings)))
  if past: t.waits()
  else: ask.save(t.places[0], {"account": "wire", "model": MODEL, "thought": [THOUGHT], "beside": t.beside(1)})  # what the first reply thought
  said = []
  def runs_():
    try:
      for line in claude.begin(t): said.append(line)
    except Exception as no: said.append(str(no).encode())
    came.set()
  threading.Thread(target=runs_, daemon=True).start()
  came.wait(60)
  t.stop()
  server.shutdown()
  claude.runs, claude.FLAGS = runs, flags
  mine = [[role, "\n\n".join("#%s\n%s" % (name, ask.HEAD.sub(" #", text)) for name, text in rows) if role == "user" else rows] for words, rows_ in t.turns for role, rows in (("assistant", words), ("user", rows_)) if rows]
  return got[0] if got else None, mine, b"\n".join(said[-3:]).decode(errors="replace")[-500:]


def kept(first, second):
  """What the second request says otherwise than the first before the words that are new, so that nothing after it comes from the cache."""
  bare = lambda said: json.dumps(json.loads(json.dumps(said), object_hook=lambda one: {key: one[key] for key in one if key != "cache_control"}), sort_keys=True)
  plain = lambda one: [one["role"], bare([{"type": "text", "text": one["content"]}] if isinstance(one["content"], str) else one["content"])]
  if bare([first["system"], first.get("tools")]) != bare([second["system"], second.get("tools")]): return "the system text or the tools"
  for at, (one, two) in enumerate(zip(map(plain, first["messages"]), map(plain, second["messages"]))):
    if one != two: return "message %d, which was %.300s and is %.300s" % (at, one, two)


def faults(without=()):
  body, said, out = sent(without=without)
  if not body: return ["no request came: " + out]
  text, found = json.dumps(body), []
  blocks = lambda said: [{"text": said}] if isinstance(said, str) else said
  spoken = [[one["role"], blocks(one["content"])] for one in body["messages"] if one["role"] != "system"]
  texts = [[role, "".join(block.get("text", "") for block in content)] for role, content in spoken]
  if [role for role, _ in texts] != [role for role, _ in said] or any(not mine[1].rstrip().endswith(own[1].rstrip()) for mine, own in zip(texts, said)): found.append("words: the messages are %s" % [(role, words[:80]) for role, words in texts])
  if THOUGHT["signature"] not in json.dumps(spoken[1:2]): found.append("thought: the thought of the first reply is gone")
  if "THE WORDS OF A FILE" in text: found.append("file: a file came in with the words that name it")
  if '"1h"' in text or not 0 < text.count('"cache_control"') <= 4: found.append("cache: %d marks, for an hour: %s" % (text.count('"cache_control"'), '"1h"' in text))
  grown, _, out = sent([["program reply3", "z = 3\n"], ["@ada", "three"], ["turn", "4"]]) if not without else (dict(body, messages=[dict(body["messages"][0], content="other")]), 0, "")
  if not grown or kept(body, grown): found.append("past: the next request changes %s" % (kept(body, grown) if grown else out))
  if not without and grown and (body["key"], grown["key"]) != (None, "none"): found.append("key: a request bears another key than its account")
  new, _, out = sent(without=without, past=[["program first", "look()\n"], ["first", "A rule. " * 3000], ["@ada", "Go"], ["turn", "1"]])
  first = next((block for one in (new or {"messages": ()})["messages"] for block in blocks(one["content"]) if block.get("text", "").startswith("#first\n")), {})
  if "cache_control" not in first or "@ada" in first["text"] or not json.dumps(new).count('"cache_control"') <= 4: found.append("first: no mark ends what each agent of a folder begins with: %s" % (first or out))
  if body.get("tools"): found.append("tools: %d of them" % len(body["tools"]))
  if body["system"][-1]["text"].strip() != "You write Python.": found.append("system: it ends with %r" % body["system"][-1]["text"][-80:])
  return found


if __name__ == "__main__":
  import shutil
  try:
    found = faults()
    seen = {one.split(":")[0] for one in faults(PLANTS)}
  finally:
    os.chdir("/")
    shutil.rmtree(HOME, ignore_errors=True)
  found += ["%s: the planted fault was not seen" % name for name in ("cache", "tools", "past") if name not in seen]
  print("what Claude Code sends: %d faults" % len(found), *found, sep="\n")
  sys.exit(bool(found))
