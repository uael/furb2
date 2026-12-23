"""rename.py TREE [--write] [--left] | --branch [TREE [MAIN]]: give a whole tree of furb its new words, at any moment and on any branch.

A branch that began before main had the new words takes them with `python3 check/rename.py --branch`, then merges main as ever. Run it as often
as you like: where the new words stand it changes only the words that are old everywhere. Take this program from main, not an older copy.

Without --write it only says what it would do. It ends with a fault while one old word stands that no rule takes or keeps, and names its line.
A file is read as code, strings and prose. A rule takes a word where its pattern finds it, the first rule wins, and all changes come at once,
so `tell` can become `say` while `say` becomes `to_inbox`. STRICT words are old wherever they stand. Others are plain English too, so
they are old only in the forms of a name: called where the file has no function of that name, quoted alone, or read from furb. After --write, `sh interpreter/build.sh --lock` builds the interpreter, whose lock names its files."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb]  # no check: a person or a program calls it
# ///
import collections, contextlib, io, pathlib, re, subprocess, sys, tokenize

RUST = re.compile(r"""(?P<p>//[^\n]*|/\*.*?\*/)|(?P<s>\bb?r(?P<h>\#*)".*?"(?P=h)|\bb?"(?:\\.|[^"\\])*"|"(?:\\.|[^"\\])*")|(?P<k>'(?:\\[^\n]+?|[^\\'\n])'|'\w+)|(?P<c>[^\W\d]\w*)""", re.S)
SHELL = re.compile(r"""(?P<p>(?:(?<=\s)|^)\#[^\n]*)|(?P<s>"(?:\\.|[^"\\])*"|'[^']*')|(?P<c>[^\W\d]\w*)""", re.M | re.S)

def python(text):
  starts = [0]
  for line in text.splitlines(True): starts.append(starts[-1] + len(line))
  fresh, inner, begun = True, 0, 0  # what stands in an f-string is of the string, as every Python before 3.12 reads it
  for t in tokenize.generate_tokens(io.StringIO(text).readline):
    lo, hi = (starts[row - 1] + col for row, col in (t.start, t.end))
    how = tokenize.tok_name[t.type]
    if how.endswith("STRING_START"): begun, inner = begun if inner else lo, inner + 1
    elif how.endswith("STRING_END"):
      inner -= 1
      if not inner: yield "s", begun, hi
    elif inner: continue
    elif t.type == tokenize.NAME: yield "c", lo, hi
    elif t.type == tokenize.COMMENT: yield "p", lo, hi
    elif t.type == tokenize.STRING: yield "p" if fresh and t.string.lstrip("rbuRBU")[:3] == '"""' else "s", lo, hi
    if t.type not in (tokenize.COMMENT, tokenize.NL): fresh = t.type in (tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT)

def kinds(path, text):
  """For each character: c for code, s for a string, p for prose."""
  end, out = pathlib.PurePath(path).suffix, bytearray(b" " * len(text))
  if end == ".py": found = python(text)
  elif end in (".rs", ".c", ".sh", ".toml"): found = ((m.lastgroup if m.lastgroup != "h" else "s", *m.span()) for m in (RUST if end in (".rs", ".c") else SHELL).finditer(text))
  else: found = [("p", 0, len(text))]
  for kind, lo, hi in found: out[lo:hi] = kind.encode() * (hi - lo)
  return out.decode()

def whole(word):
  """A word where it stands alone or as a part of a name, in any case."""
  return rf"(?:(?<![A-Za-z])|(?<=\\n))(?i:{word})(?![a-z])|(?<=[a-z]){word.capitalize()}(?![a-z])"

STRICT = {"mind": "agent", "minds": "agents", "chain": "agent", "chains": "agents", "prompt": "ask", "prompts": "asks", "act": "call", "acts": "calls", "fact": "entry", "facts": "entries",
  "guest": "interpreter", "guests": "interpreters", "heap": "sandbox", "heaps": "sandboxes", "keeper": "supervisor", "craft": "first_programs", "shape": "answer_type", "shapes": "answer_types", "doctrine": "instructions",
  "heir": "hearer", "born": "created", "unborn": "take_back", "birth": "creation", "image": "snapshot", "images": "snapshots"}
CALLS = "tell say close answer done hear free holds turn cut shrink trial part".split()
QUOTED = "tell say close answer hear shrink trial part turns news".split()

PY, MIND, WINDOW = r"\.py$", r"text/engine|kits/\w+/mind\.py", r"^window/|kits/\w+/window\.py|check/(window|commands)\.py"
CALLED = r"(?:(?<![.\w])|(?<=\\n))%s(?=\((?!self\b))"  # a method of its own that a check has is another thing
QUOTED_AS = r"(?:[=!]=|case|in) [\"'](?P<w>%s)[\"']|(?<=[\"'])%s(?=\\?[\"'](?!\s*:))"  # a key of a dict is no kind
# where, in what, which text, what comes instead: None keeps it, and a text after = is taken as it stands
RULES = [
  ("check/breaks", "s", r"\"(?P<w>guest/kernel\.py|/mind\.py)\"", None),  # the paths of an older build
  ("check/breaks", "s", r"(?<=row = \{)id\[6:\]", "=id.removeprefix('ask')"),
  ("check/orders", "s", r"(?<=\")/clos(?=\")", "=/answ"),
  ("claude/|limits", "", r"Prompt is too long", None),  # what Claude Code says
  ("openrouter/try", "c", r"\bmine\b", None),
  ("check/window", "s", r"(?<=def )widget(?=\(box\))", "=framed"),
  ("/tests/", "s", r"(?<=\[\")close(?=\()", "answer"),
  (r"session\.rs", "c", r"(?<=let )asked(?= = self\.log)", "sent"),
  ("check/breaks", "cs", r"\bshape(?=\(\))|\bshape(?= = lambda: \(s\.rows)", "=tables_of"),
  ("kits/chains/mind", "p", r"minds beside yours", "=others beside you"),
  ("kits/chains/mind", "p", r"craft holds programs that it runs before anybody asks it: chains with one craft read it from one cache", "=first_programs run before anybody asks it: agents with the same ones read them from one cache"),
  ("text/engine", "p", r"once no word of its prompt runs", "=once no program of its ask runs"),
  ("text/engine", "p", r"craft holds its first replies, by you,", "=first_programs run first, by you,"),
  ("text/engine", "s", r"a function from turns to those", "=a function from history to what"),
  ("text/engine", "s", r"parts of the turns that it is given", "=parts of the history that it is given"),
  ("skills/design/", "p", r"(?<=\| was )`[^`\n]+`", None),  # the table of the words keeps the old ones
  ("skills/design/", "p", r"alone, `heir`[^,]+, `craft` as\n[^,]+, `trial` as [^`]+`mine`", None),
  # plain English that only looks like an old word
  ("", "ps", r"\b(?:can|must) (?P<w>act)\b(?!\()", None),
  ("", "ps", r"\b(?:[Ii]t|right|file, and|nothing|who|which|person|config) (?P<w>acts)\b", None),
  ("SKILL", "p", r"Facts taken|Each fact has|home of one fact|are two facts", None),
  ("SKILL", "p", r"`let`\s+chains|His words: \"chains", None),
  ("interpreter|guest", "p", r"deep chain of frees", None),
  ("SKILL|AGENTS", "p", r"terminal and images|on images of", None),
  ("", "ps", r"\bthe (?P<w>shape) of a file|(?<=Look at the\n  )shape(?= first)|(?<=Look at the )shape(?= first)", None),
  (r"\.rs$", "c", r"(?<=\.)chain(?=\()|(?<=cmp::)chain", None),
  ("", "", r"(?i:prompt_cache|system[-_ ]prompt|prompt_tokens|prompt_details|UserPromptSubmit)", None),
  ("kits/memory", "p", r"a star minds the case", None),
  ("", "p", r"\b(?:of that|of the|those of the) (?P<w>craft)\b", None),
  ("kernel.py", "p", r"has the shape that", "=has the type that"),
  ("text/engine", "cs", r"\bshape(?= = lambda|\(p, t\))", "described"),
  ("SKILL", "p", r"\bdoctrine holds\b", "=instructions hold"),
  ("SKILL", "p", r"\bdoctrine (?:now asks|teaches)\b", "=instructions teach"),
  ("skills/(rust|rust-io|sqlite)/", "p", r"(?i:\bshape\b)", None),
  ("skills/design/", "p", r"\bA (?P<w>shape) carries", None),
  ("skills/design/", "p", r"It knew no shape", "=It knew no type"),
  ("furb-agent/tests/", "p", r"public door", "=public contract"),
  ("skills/design/", "p", r"(?<=\| )door(?= and session)", "protocol"),
  ("text/engine|kits/", "p", r"(?<![\"'])\bshape\b(?![\"'])", "answer_type"),
  ("", "p", r"(?<![\"'])\bshape\b(?![\"'])", "type"),
  ("", "s", r"(?<=another )shape\b", "type"),
  ("check/teach", "s", r"Rename the function say of", "=Rename the function to_inbox of"),
  ("check/teach", "s", r"The event \"say\" keeps its\nname, and so does each other function that is called say\.", "=Each other function\nkeeps its name."),
  ("check/teach", "s", r"\^def say\(' kits/claude/claude\.py", "=^def say(' text/engine.py"),
  ("check/teach", "s", r"\bsay(?=\\\\\()", "to_inbox"),
  ("check/teach", "s", r"\bClose(?= with )", "answer"),
  # a program of an agent was called a word
  ("skills/design/", "p", r"(?i:(?<=past )word|word(?=s that wait survive)|(?<=what a )word(?= does)|(?<=its )word(?= runs| is exactly)|(?<=where )word(?=s run)|(?<=holds )word(?=s, act)|(?<=runs no )word(?= and)|(?<=cuts no )word|(?<=that a )word(?= or a person asked)|\bword(?= that times| has no compiled)|(?<=running )word(?=s too))", "program"),
  ("engine|kernel", "p", r"\bword(?= of it may)|(?<=and a )word(?= that runs)|(?<=the )word(?=s of the mind run)", "program"),
  # the core says agent of what it runs, so the verb of the kit has another name
  ("", "csp", r"(?<=kits/)chains\b|(?<=kits\.)chains\b|(?<=[`\"'])chains(?=[`\"'])|(?<=\"\"\")chains(?=:)", "agents"),
  (PY + r"|\.md$|\.toml$", "csp", r"(?:(?<![.\w])|(?<=\\n))chain(?=\()|(?<=[`\"'/])chain(?=[`\"' ])", "start_agent"),
  # what an agent calls
  ("check/shows", "s", r"\bhear\b", "receive"),
  ("window/window.py|window/parts.py|window/kernel.py", "c", r"(?:(?<![.\w])|(?<=\\n))tell(?=\()", "emit"),
  ("check/teach", "c", r"\bholds\b", None),
  ("claude/try", "s", r"\bsay(?=\(text=piece\))", None),
  ("check/(guest|settings|kills)|claude/claude|claude/accounts|claude/try|openrouter/", "c", r"\b(?:tell|say|close|answer|cut|done|holds|word)\b", None),
  ("", "sp", r"prompt close stop tell forget", "=ask answer stop say forget"),
  ("", "sp", r"in end close hear;", "=in end answer receive;"),
  (PY + r"|\.md$|\.toml$", "csp", CALLED % "tell" + r"|(?<=furb\.)tell(?=\()", "say"),
  (PY + r"|\.md$|\.toml$", "csp", r"(?:(?<![.\w])|(?<=\\n))say(?=\((?!self\b))|(?<=furb\.)say(?=\()|(?<=\.)say\\\\(?=\()", "to_inbox"),
  (PY + r"|\.md$|\.toml$", "csp", CALLED % "close", "answer"),
  ("", "sp", r"(?<=\[)close(?= with)", "answer"),
  (r"text/engine|check/(orders|replies|commands|breaks)|kits/\w+/check", "csp", r"(?:(?<![.\w])|(?<=\\n))answer(?=\(a, )|(?<=furb\.)answer(?=\()", "run_reply"),
  (MIND + r"|check/orders|kits/\w+/check", "csp", r"(?:(?<![.\w])|(?<=\\n))done(?=\((?!self\b))(?!\(event)|(?<=furb\.)done(?=\()", "finish"),
  (PY + r"|\.md$", "csp", CALLED % "hear" + r"|(?<=furb\.)hear(?=\()|(?<=[\"'])hear(?=[\"'])", "receive"),
  ("", "csp", r"(?<=furb\.)free(?=\(\))|(?<=def )free(?=\(\))|(?<=`)free(?=\(\)`)", "cancel_deadlocked"),
  ("check/breaks", "s", r"(?<=if )holds(?=\()", "in_history"),
  ("acp/try", "c", r"\bholds\b", None),
  ("check/orders", "s", r"(?<=int, ')part(?=')", None),
  (MIND + r"|kits/\w+/check", "csp", CALLED % "holds" + r"|(?<=furb\.)holds(?=\()", "in_history"),
  (PY, "csp", r"(?<!\w)mine(?=\.(?:get|set|reset)\()|(?<=ContextVar\(\")mine|^mine(?=, word| = contextvars)|(?<=furb\.)mine\b", "asking"),
  (PY, "csp", r"(?<!\w)word(?=\.(?:get|set|reset)\()|(?<=ContextVar\(\")word|(?<=^mine, )word|(?<=furb\.)word\b", "program"),
  ("", "p", r"(?<=`)turn(?=\(\)`)", "ask_model"),
  (PY, "csp", r"(?<=def )turn(?=\(\))|(?<=furb\.)turn(?=\(\))", "ask_model"),
  (MIND + "|check/|kits/", "csp", r"(?:(?<![.\w])|(?<=\\n))cut(?=\((?!program|w\b|s\b))|(?<=furb\.)cut(?=\()", "shorten"),
  ("kits/|check/|SKILL|AGENTS", "csp", r"(?<!\w)shrink(?=\()|(?<=me\.)shrink|(?<=[\"'])shrink(?=[\"'])", "compact"),
  ("", "csp", r"(?:(?<![.\w])|(?<=\\n))trial(?=\()|(?<=[\"'])trial(?=[\"'])", "test_on_past"),
  ("kits/|text/", "csp", r"(?:(?<![.\w])|(?<=\\n))mind(?=\((?:name|label|source))", "create_agent"),
  (MIND + "|check/orders", "csp", r"(?:(?<![.\w])|(?<=\\n))first(?==(?:True|False|first))|(?<=first=)first|(?<=\b[ax]\.)first|(?<=, )first(?=, (?:loop\(\)|asyncio\.get_running))", "before_reply"),
  ("kits/|check/", "csp", r"(?:(?<![.\w])|(?<=\\n))first(?==(?:True|False))", "before_reply"),
  ("text/engine", "p", r"while a first act runs", "=while one with before_reply runs"),
  # what the engine keeps
  ("text/engine", "c", r"(?:(?<![.\w])|(?<=\\n))asked\b", "sent"),
  ("", "csp", r"(?<=furb\.)news\b", "inbox"),
  (PY, "cs", r"(?<=\.)news\b", "unread"),
  (PY, "cs", r"(?<!\w)news\b(?! is told)(?! \{)", "inbox"),
  ("session.rs", "c", r"(?i:\bturns\b)", None),
  ("text/engine", "p", r"(?:from|of) (?P<w>turns)\b", "history"),
  (r"\.(py|rs)$", "c", r"(?i:turns)", "history"),
  ("", "sp", r"`turns`|lambda turns|\bturns(?=[\[)\]'\"])|(?<=in )turns\b(?=[)\]])", "history*turns"),
  (PY, "s", r"(?<=for t in )turns\b|(?<=furb\.)turns\b", "history"),
  # events and calls, quoted
  ("", "s", r"furb\(\"(?P<w>say)\"", None),
  ("", "cs", r"\"say\"(?= in to\b)|(?<=\.get\()\"say\"", None),
  ("main.rs|usage.py|talk.rs", "s", r"(?<!')\bsay\b", None),
  ("", "csp", QUOTED_AS % ("say", "say") + r"|(?<=The event \")say", "message"),
  ("", "csp", QUOTED_AS % ("tell", "tell") + r"|(?<=[\"']/)tell(?= )", "say"),
  ("", "csp", QUOTED_AS % ("answer", "answer"), "answered"),
  ("", "csp", QUOTED_AS % ("close", "close"), "answer"),
  # the window
  ("", "csp", r"\bparts(?=\.py)", "widgets"),
  (WINDOW, "csp", r"(?<=@)part(?=\()|(?<=def )part(?=\()|(?<=[\"'])part(?=[\"'])|(?<=scrolls, )part\b", "widget"),
  ("window/", "p", r"part of the draft|last part|part of what|any part", None),
  ("draw.rs", "p", r"part of a line|part that st", None),
  (r"window/|window\.rs|draw.rs|kits/\w+/window\.py|check/window.py", "ps", r"(?i:\bpart(?=s?\b))", "widget"),
  ("AGENTS|SKILL|doctrine", "p", r"\bpart(?=s? of the window\b)|(?<=text of the )part(?= to its)|(?<=each new )part\b|(?<=window\.py )part\b|(?<=A )part(?= runs in Rust| can hold keys)|(?<=A new )part\b|(?<=tree of )part(?=s)|(?<=heap of its own: its )part(?=s)", "widget"),
  # Rust
  (r"\.rs$|SKILL", "cp", r"\bAnswer(?=<)|(?<=, )Answer\b(?=[,}])|(?<=\{)Answer(?=, )", "Outcome"),
  ("act.rs", "c", r"\bClose\b", "Answer"),
  (r"\.rs$", "c", r"\bClose\b|(?<=fn )close\b|(?<=self\.)close(?=\(act)", "answer"),
  (r"\.rs$", "c", r"\bTell\b", "say"),
  (r"\.rs$", "c", r"\btells\b", "says"),
  (r"\.rs$|SKILL", "cp", r"(?<=log\.)took\b|(?<=Log::)took\b|(?<=events::)took\b|(?<=fn )took(?=\((?:&mut self, step|db))", "record"),
  (r"\.rs$|SKILL", "cp", r"(?<=log\.)cut\b|(?<=Log::)cut\b|(?<=events::)cut\b|(?<=fn )cut(?=\((?:&mut self, step: &|db))", "record_undone"),
  (r"session.rs", "c", r"(?<=fn )cut\b|(?<=self\.)cut\b", "undo"),
  (r"furb-log/|talk\.rs", "csp", r"(?:(?<![.\w])|(?<=\\n))cut\b(?=[:,]? ?(?:Option|row|None|Some|text|said|from|\}|\) values|, coalesce))|(?<=line\.)cut\b|(?<=fact\.)cut\b|(?<= )cut(?= is null)", "undone"),
  (PY, "s", r"(?<=said, )cut(?= from)|(?<=kind, )cut(?= from)|\bcut(?= is (?:not )?null)", "undone"),
  ("window/window.py", "cs", r"(?<=said, )cut(?==None)|(?<=if )cut(?=:)|(?<=short\()cut(?=\.strip)", "undone"),
  (r"\.rs$", "c", r"(?<=fn )asked(?=\((?:&self, mind|db))|(?<=minds::)asked|(?<=log\.)asked|(?<=life\.)asked|\basked(?=: Vec)|Life \{.*?\b(?P<w>asked)\b", "sent"),
  (r"\.rs$", "p", r"(?<=Log::)asked", "sent"),
  (r"\.rs$", "c", r"\b(?i:hear)\b", "receive"),
  (r"\.rs$", "c", r"\bbirth\b", "create"),
  # the door
  ("", "csp", r"\bdoor(?=\.rs)", "socket"),
  ("furb-agent/", "cs", r"(?i:doors?)", "export*"),
  (r"\.rs$|kills|breaks|settings|check/window|AGENTS|SKILL", "s", r"(?i:\bdoor\b)", "socket"),
  (r"\.rs$", "cp", r"(?i:\bdoor\b)", "socket"),
  (r"check/", "c", r"\bdoor\b", "link"),
  ("window/window.py", "c", r"\bdoors\b", "brought"),
  ("check/guest", "c", r"\bdoors\b", "exports"),
  ("check/(settings|breaks|kills)|window/window", "p", r"\b(?:the|One line of the) (?P<w>door)\b", "socket"),
  ("kernel.py", "p", r"one door in, one door out", "=one way in, one way out"),
  ("AGENTS", "p", r"(?<=its )door(?= and its files)", "socket"),
  ("SKILL", "p", r"(?<=11\. The )door|(?<=The )door(?= carries| runs no word)|(?<=at the )door|(?<=people, the )door", "socket"),
]
FILES = {"parts": "widgets", "door": "socket", "doors": "exports", "acts": "calls", "facts": "entries", "minds": "agents"}
VOWEL = re.compile(r"[aeiou]", re.I)

def dressed(old, new, code):
  """The new word in the case of the old one."""
  if new[0] == "=": return new[1:]
  if new.endswith("*turns"): return re.sub("turns", "history", old)
  if new.endswith("*"): new = new[:-1] + "s" * old.lower().endswith("s")
  if old.isupper() and len(old) > 1: return new.upper()
  if old[0].isupper(): return "".join(part.capitalize() for part in new.split("_")) if code else new[0].upper() + new[1:]
  return new

def changed(path, text, new_tree=False):
  """The text with its new words, how often each rule took one, and what no rule takes. A tree that has the new words keeps `say` and each
  other word that is new there and was old before, so it takes only what is old wherever it stands: a second run changes nothing."""
  kind, taken, spans, uses = kinds(path, text), bytearray(len(text)), [], collections.Counter()
  strict = [("", "", whole(old), new) for old, new in STRICT.items()]
  for n, (where, those, pattern, new) in enumerate(RULES + strict):
    if where and not re.search(where, path) or new_tree and new and n < len(RULES): continue
    for m in re.finditer(pattern, text, re.M):
      lo, hi = m.span("w" if "w" in m.re.groupindex and m["w"] else 0)
      if those and kind[lo] not in those or any(taken[lo:hi]): continue
      taken[lo:hi] = b"x" * (hi - lo); uses[n] += 1
      if new: spans.append((lo, hi, dressed(text[lo:hi], new, kind[lo] == "c" or path.endswith(".rs") and new == "Outcome")))
  left, own, forms = [], {m[1] or m[2] for m in re.finditer(r"^\s*(?:async )?def (\w+)|^\s*(\w+) = lambda", text, re.M)}, [*map(whole, STRICT)]
  if not new_tree:
    called = [CALLED % word for word in CALLS if word not in own and path.endswith((".py", ".md", ".toml"))]
    forms += [*called, *(rf"(?<=furb\.){word}\b" for word in CALLS + QUOTED), *(QUOTED_AS % (word, word) for word in QUOTED)]
  for form in forms:
    left += [at for m in re.finditer(form, text) if not taken[(at := m.start("w") if "w" in m.re.groupindex and m["w"] else m.start())] and kind[at] != " "]
  out, at = [], 0
  for lo, hi, new in sorted(spans):
    before = text[at:lo]
    if a := re.search(r"(?<!\w)([Aa])n?((?:[ `*\[_]|\n\s*(?://[/!]?|\#)?)+)$", before):
      if kind[at + a.start()] != "c" or "_" in a[2]: before = before[:a.start()] + a[1] + "n" * bool(VOWEL.match(new)) + a[2]
    out += [before, new]; at = hi
  return "".join(out) + text[at:], uses, [(text.count("\n", 0, at) + 1, text[max(0, at - 40):at + 40].replace("\n", " ")) for at in sorted({*left})]

def moved(path):
  """Where a file stands under the new words."""
  parts = [re.sub("|".join(whole(old) for old in STRICT), lambda m: STRICT[m[0].lower()], part) for part in path.replace("kits/chains/", "kits/agents/").split("/")]
  stem, dot, end = parts[-1].partition(".")
  return "/".join([*parts[:-1], (FILES.get(stem, stem) if path.startswith(("crates/", "window/")) else stem) + dot + end])

def git(root, *words, ok=False):
  ran = subprocess.run(["git", "-C", root, *words], capture_output=True, text=True)
  if ran.returncode and not ok: sys.exit(f"git {' '.join(words)}: {ran.stdout}{ran.stderr}")
  return ran.stdout.strip() if not ran.returncode else None

def rename(root, write, told):
  """Every text is worked out before the first is written, so a fault on the way leaves the tree as it was."""
  root, faults, uses, words, texts = pathlib.Path(root), [], collections.Counter(), 0, []
  paths = git(root, "ls-files").splitlines()
  old, new = "text/doctrine.md" in paths, "text/instructions.md" in paths
  if old == new: sys.exit(f"{root} is no tree of furb, or two trees in one: text/doctrine.md and text/instructions.md {'both stand' if old else 'are gone'}")
  for path in paths:
    if path == "check/rename.py" or path.endswith((".png", "Cargo.lock")) or not (root / path).is_file(): continue
    text = (root / path).read_text("utf-8")
    now, used, left = changed(path, text, new)
    uses += used; words += sum(used.values()); faults += [f"{path}:{row}: {there}" for row, there in left]
    texts.append((path, moved(path), text, now))
  if write:
    for path, to, text, now in texts:
      if now != text: (root / path).write_text(now, "utf-8")
      if to != path: (root / to).parent.mkdir(parents=True, exist_ok=True); (root / path).rename(root / to)
    for path, *_ in texts:
      with contextlib.suppress(OSError): (root / path).parent.rmdir()  # what a file left behind, when nothing else stands there
  if told and old: print(*(f"no use: {rule}" for n, rule in enumerate(RULES) if not uses[n]), sep="\n")
  changes = sum(text != now or path != to for path, to, text, now in texts)
  print(*(faults if told else faults[:40]), f"{'the new words stand here already: ' * new}{changes} of {len(texts)} files change, {words} words met, {len(faults)} old words that no rule takes", sep="\n")
  return faults

def branch(root, main):
  """Give the branch that stands in root the new words, so that it merges main with no conflict of words. The commit that renamed main is the
  words of the commit before it and nothing else. So the branch takes the one before, then its own words change by the same program, and the
  result has both as parents: git then compares only what each side did beyond the words."""
  if git(root, "rev-parse", "-q", "--verify", "MERGE_HEAD", ok=True): sys.exit("a merge is open here: end it with git merge --abort, then run this again")
  if git(root, "status", "--porcelain", "-uno"): sys.exit("commit what stands in the tree first, then run this again")
  made = git(root, "log", "-1", "--format=%H", "--diff-filter=A", main, "--", "text/instructions.md")
  if not made: sys.exit(f"{main} has no new words yet")
  if git(root, "merge-base", "--is-ancestor", made, "HEAD", ok=True) is None:
    if git(root, "merge", "--no-edit", made + "^", ok=True) is None:
      sys.exit(f"{git(root, 'status', '--short')}\nthe main of before the new words does not merge by itself: solve it in the old words, commit, and run this again")
    faults = rename(root, True, True)
    git(root, "add", "-u"); git(root, "add", *{to for path in git(root, "ls-tree", "-r", "--name-only", "HEAD").splitlines() if (to := moved(path)) != path and (pathlib.Path(root) / to).is_file()})
    tree = git(root, "write-tree")
    git(root, "reset", "-q", "--soft", git(root, "commit-tree", tree, "-p", "HEAD", "-p", made, "-m", "feat: Take the new words"))
    print("the branch has the new words. Repair each line above, run its checks, then: git merge", main)
    return faults
  return rename(root, True, True)

if __name__ == "__main__":
  words = [word for word in sys.argv[1:] if word[:2] != "--"]
  root = words[0] if words else "."
  if "--branch" in sys.argv: sys.exit(bool(branch(root, words[1] if len(words) > 1 else "main")))
  if "--write" in sys.argv and [row for row in git(root, "status", "--porcelain", "-uno").splitlines() if "check/rename.py" not in row]: sys.exit("commit what stands in the tree first, so that git can take this back")
  sys.exit(bool(rename(root, "--write" in sys.argv, "--left" in sys.argv)))
