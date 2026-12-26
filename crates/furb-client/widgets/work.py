"""work: what an agent did, in the talk: a stretch of it as one row, a program with its lines, what came of each call, and what the second button offers there."""

# The programs of an agent.

ROLLS, TAIL = 7, 40  # the lines of a program that show while it runs, and of what a command wrote that he opened
WHOLE = 400  # rows of an output that he opened
VERBS = {"begin": ("Began", "agent"), "end": ("Ended", "agent"), "bash": ("Ran", "command"), "read": ("Read", "file"), "write": ("Changed", "file"), "ask": ("Asked", "question"), "kit": ("Loaded", "kit"), "look": ("Used", "tool")}
SAYS = r"(?:await )?(?:say|answer)\(\s*[rf]{0,2}(\"\"\"|'''|\"|')"
SPOKEN = re.compile(rf"(?m)^{SAYS}")

def fault_in(a):
  """The fault that ended a program, as its line and its reason, or None. What was stopped is no fault."""
  if a.fault and HALTED(a.fault["why"]): return None
  if not a.fault: return None
  why = re.sub(r"\A(furb\.)?Refused: |[.:] It wrote:$", "", a.fault["why"])
  return a.fault.get("line") or next((b.line for b in reversed(a.acts) if b.error or b.exit), 0), next((because_of(b) for b in reversed(a.acts) if wrong(b) and plain(b.error).rstrip().endswith(why)), why)
def because_of(b):
  """Why a call failed, in one row: of a command its exit code, and the last line that it wrote."""
  first, *more_ = plain(b.error).strip().split("\n")
  return f"exit {b.exit}" + (f": {more_[-1]}" if more_ else "") if b.exit else (more_ or [first])[-1]
def passed(a): return any(b.kind == "reply" and b.row > a.row for b in reversed(a.talk.acts.values()))  # its agent went on, so its fault is past
HALTED = re.compile(r"(Refused: )?(it was )?stopped").match
def stopped(b): return bool(HALTED(b.error)) and not (b.kind == "ask" and show("gave ask", b))  # one that a kit took for him is over
def wrong(b): return bool(b.error) and not HALTED(b.error)
def found_none(b): return b.exit == 1 and not b.lines and bool(re.match(r"\s*(git grep|e?grep|rg|diff|cmp|test|\[)\b", str(b.words[0])))
def excused(b):
  """Whether the exit code of a command is one that its program expects: ok= names it, or a search found nothing."""
  ok = b.words[4] if b.words[4:] else [0]
  return ok is None or b.exit in (ok if isinstance(ok, list) else [ok]) or found_none(b)
def failing(b): return bool(b.exit) and not found_none(b) and (b.words[4:5] == [None] or not excused(b))  # also one that its program reads and goes on from

def gave(b, wide):
  """What came of a call, for the right end of its row: (text, look), or some of them."""
  if made_ := show(f"gave {b.kind}", b): return made_
  if b.end is None: return short(next((r for r in reversed(plain(b.out[-2000:]).split("\n")) if r.strip()), ""), wide), "dim"
  if b.error: return ("stopped", "dim") if stopped(b) else (short(because_of(b), wide), "dim" if passed(b) else "bad")
  match b.kind:
    case "bash":
      last = next((r for r in reversed(plain(str(b.value or "")[-2000:]).split("\n")) if re.search(r"\w", r)), "")
      says = short(": ".join([*[f"exit {b.exit}"] * bool(b.exit), *[last] * bool(last)]), wide)
      end_ = len(f"exit {b.exit}") if failing(b) else 0
      return [(says[:end_], "warn"), (says[end_:], "faint" if b.exit and not end_ else "dim")]
    case "read": return many(b.lines, "line"), "dim"
    case "write": return [(f"+{b.lines}", "good"), (f" −{b.gone}" * bool(b.gone), "bad")]
    case "ask": return short(told(b.value), wide), "dim"
  return "", "dim"

@functools.lru_cache(100)
def differs(old, new):
  """Two versions of a file as the rows of a diff, with two lines around each change."""
  a, b, made_ = old.split("\n"), new.split("\n"), []
  for group in aligned(a, b).get_grouped_opcodes(2):
    made_ += [f"@@ line {group[0][3] + 1}"] * bool(made_ or group[0][3])
    for op, i, j, k, l in group: made_ += [" " + r for r in a[i:j]] if op == "equal" else ["-" + r for r in a[i:j]] + ["+" + r for r in b[k:l]]
  return made_
def diff_of(b):
  """What a write changed: its row holds the text before and after."""
  words_ = whole_of(b.row, b.cut, b.words, lambda r: r["words"])
  now_, was = (str(w) if isinstance(w, str) else "" for w in ([*words_, "", "", ""][1], [*words_, "", "", "", ""][3]))
  return differs(was, now_) if len(now_) + len(was) < 400_000 else []

def detail(b):
  """What stands below the row of a call that he opened, or that runs beside others: all that it gave."""
  if made_ := show(f"call {b.kind}", b): return made_
  if wrong(b): return text((plain(b.error), "bad"), most=TAIL)
  if b.kind == "write": return column(*[text(r[:1] == "@" and (r, "faint") or r[1:], lead=(f"{r[:1]} ", "aside"), fill={"+": "plus", "-": "minus"}.get(r[:1], ""), role="code") for r in diff_of(b)[:400]])
  if b.kind == "ask": return column(markdown(str(b.words[2])), *[text((told(b.value), "bold"), lead=icon("gave"))] * (b.end is not None and not b.error))
  said = told((b.end and whole_of(b.last, b.left, b.value, lambda r: r["value"])) or "") or b.out  # one that was stopped has no other
  rows = plain(said).rstrip().split("\n")
  if rows == [""]: return text(("it wrote nothing" if b.end and not stopped(b) else "nothing came of it yet" if b.end is None else "it was stopped", "faint"))
  if sight.seek and (hit := next((n for n, r in enumerate(rows) if sight.seek.lower() in r.lower()), None)) is not None: rows = rows[:max(hit + TAIL // 2, TAIL)]  # around what he seeks
  most = WHOLE if folds.get(f"{b.by}|{b.name}") or folds.get(f"{b.by}|{b.line}") else TAIL
  return column(*[text((f"… {len(rows) - most} lines above", "faint"))] * (len(rows) > most), *[text(r, role="code") for r in rows[-most:]])
def sort_of(b): return VERBS.get(b.words[0]["do"] if b.kind == "furb" else b.kind, (b.kind, "call"))
VALUE = r"""(?:\$\((?:[^()]|\((?:[^()]|\([^()]*+\))*+\))*+(?:\)|\Z)|"(?:[^"\\]|\\.)*+"|'[^']*+'|[^\s;&|()"'])*+"""
LEADS = re.compile(rf"\s*(?:#[^\n]*(?:\n|\Z)|(?:cd|export|set) {VALUE}(?: *(?:&&|;|\n)|\s*\Z)|(?P<name>\w+)=(?P<value>{VALUE})(?:\s*(?:&&|;|\n)|\s+|\Z)|(?P<loop>while|until|for)\b[^\n;]*[;\n]\s*do\b)\s*")  # one that somebody cut short can end in the middle of a value
def bared(command):
  """What a command does, without how it got there: the folder, the names that it sets, and the loop around it."""
  at, looped = 0, False
  while m := LEADS.match(command, at):
    at, looped = m.end(), looped or bool(m["loop"])
    if looped and (does := re.match(r"\$\((?!\()(.+?)(\))?\Z", m["value"] or "", re.S)): return bared(does[1]) if does[2] or " " in does[1] else "a loop"  # which keeps what its work gave
  return command[at:] or command
JOINS = re.compile(r"\s*(?:&&|\|\||;|\n)\s*")
def programs_of(command):
  """The programs that a command of several parts runs, each once, as mkdir, printf, git init."""
  made_ = []
  for part_ in JOINS.split(re.sub(r"\"(?:[^\"\\]|\\.)*\"|'[^']*'", "_", command[:4000])):
    name, *rest_ = [w for w in part_.split() if "=" not in w] or [""]
    name = name.rpartition("/")[2]
    if name in ("git", "cargo", "npm", "pnpm", "uv", "go", "docker", "gh"): name = " ".join([name, *[w for w in rest_ if re.fullmatch(r"[a-z][a-z-]*", w)][:1]])
    if re.fullmatch(r"\w[\w. -]*", name) and name not in ("cd", "do", "done", "then", "else", "fi", "exit", "true"): made_.append(name)
  return [*dict.fromkeys(made_)]
def worded(b, most=90):
  """A call in the words of a row."""
  verb, thing = sort_of(b)
  if b.kind == "furb": return f"{verb} the {thing} {short(b.words[0].get('name') or b.words[0].get('in') or 'itself', most)}"
  first = str(b.words[0]) if b.words else ""
  if b.kind == "bash":  # what a command does, and not how it got there
    first = bared(plain(first))
    first = re.sub(r"^\S*python3?(?: -\w+)* ['\"]?\S*/kits/([\w-]+)/\w+\.py['\"]?", r"\1", first)
    if script := re.match(r"(?s)((?:\S+/)?(?:python3?|node|bash|sh)\b[^\n]*?)(<<|-c\b)", first): first = f"{script[1].strip()} script"
    elif len(first) > most and (names_ := programs_of(first))[1:]: first = ", ".join(names_)
  if b.kind == "look": return f"{verb} {b.words[0]}: {short(untemp(next((w for w in (b.words[2:3] or [[]])[0] or [] if isinstance(w, str) and w), str(b.words[1]))), most)}"
  if b.kind == "ask": return f"{verb} {short(unmarked(str(b.words[2])), most)}" if first[:1] == "@" else f"{verb} {first}  {short(unmarked(str(b.words[2])), most)}"
  return f"{verb} {short(untemp(first), most) if b.kind == 'bash' else tailed(inside(untemp(first)), most)}"
def lit_words(b, most=90):
  """The same with its file in the ink of files, and one that it changed bold, as pieces."""
  if b.kind not in ("read", "write"): return [(worded(b, most), "dim")]
  path = tailed(inside(untemp(str(b.words[0]))), most)
  return [(f"{sort_of(b)[0]} ", "dim"), *named(path, "folder" if path[-1:] == "/" else "file", lit=b.kind == "write", sign=False)]
def lines_changed(those):
  """How many lines came and went by these writes."""
  more, less = sum(b.lines or 0 for b in those), sum(b.gone or 0 for b in those)
  return [(f" +{more}" * bool(more), "good"), (f" −{less}" * bool(less), "bad")]
def summed(those, most=90):
  """What some calls did, in one line, as pieces: each sort with its number, the files that changed by their names, and one alone by its words."""
  if len(those) == 1: return lit_words(those[0], most)
  sorts, made_ = {}, []
  for b in those: sorts.setdefault(sort_of(b), []).append(b)
  for (verb, thing), some in sorts.items():
    of_ = {str(b.words[0]): b for b in some} if thing == "file" else dict(enumerate(some))
    if some[0].kind == "write" and len(of_) < 4: words_ = [(f"{verb} ", "dim"), *[piece for n, path in enumerate(of_) for piece in [(", ", "dim")] * bool(n) + named(path.rpartition("/")[2], lit=True, sign=False) + lines_changed([b for b in some if str(b.words[0]) == path])]]
    else: words_ = lit_words(some[0], 40) if len(of_) == 1 else [(f"{verb} {many(len(of_), thing)}", "dim")]
    made_ += [(", " + words_[0][0][:1].lower() + words_[0][0][1:], *words_[0][1:]), *words_[1:]] if made_ else words_
  return made_
def wasted(a):
  """The lines that did not run, since one above them raised or was stopped."""
  bad = (fault_in(a) or [0])[0] or a.halted and next((b.line for b in reversed(a.acts) if stopped(b)), 0)
  if not bad: return set()
  try: top_ = next((node for node in ast.parse(a.code).body if node.lineno <= bad <= node.end_lineno), None)
  except SyntaxError: return set()
  return range(top_.end_lineno + 1, a.code.count("\n") + 2) if top_ else set()

@functools.lru_cache(200)
def said_lines(code):
  """The lines of a program that say words, and those that only wait: the page shows what comes of them, so no row needs them."""
  try: body = ast.parse(code).body
  except SyntaxError: return frozenset(), False
  calls_ = lambda node: {getattr(c.func, "id", getattr(c.func, "attr", "")) for c in ast.walk(node) if isinstance(c, ast.Call)}
  says = [node for node in body if isinstance(node, ast.Expr) and calls_(node) & {"say", "answer"} and isinstance(call := getattr(node.value, "value", node.value), ast.Call) and getattr(call.func, "id", "") in ("say", "answer")]
  quiet = all(node in says or isinstance(node, (ast.Pass, ast.Expr, ast.Assign)) and (any(isinstance(x, ast.Await) for x in ast.walk(node)) and calls_(node) <= {"sleep", "wait", "wait_for", "gather"} or calls_(node) and calls_(node) <= {"print", "done", "answer", "len", "str"} or isinstance(node, ast.Pass)) for node in body)
  return frozenset(n for node in says for n in range(node.lineno, node.end_lineno + 1)), quiet
@draws("empty")
def empty(below, a):
  """Whether what ended did nothing that a person can see: a program that only said words, or only waited, or a control of his whose own row tells it."""
  if a.kind == "run": return bool(re.fullmatch(r"(if '' in held: )?(stop|pause|resume)\(.*\)", a.code.strip())) and not a.fault
  return not any(map(shown, a.acts)) and not a.fault and (not a.code or said_lines(a.code)[1] or stopped(a)) and not wrong(a)

@draws("programs")
def ran(below, those):
  """Programs that ended with no words between them: one row, and a press opens it."""
  if len(those) == 1 or unwritten(those[-1]): those[-1].times = len(those); return show("program", those[-1])
  key_ = f"run {those[0].key}"
  calls_ = [b for a in those for b in a.acts if shown(b)]
  open_ = folds.get(key_)
  bad = fault_in(those[-1]) or next((b for b in calls_ if b.exit and not excused(b)), None)
  took = max(a.end or a.at for a in those) - those[0].at
  sign = "  " if open_ else icon("failed", "dim") if bad else icon("folded")
  head = text(*(summed(calls_) or [(f"Computed {len(those)} times", "dim")]), lead=sign, right=[("  stopped" * any(stopped(b) for b in calls_), "dim"), (f"  {seconds(took)}" if took >= 1 else "", "faint"), *[icon(" open")] * bool(open_)], cut=True, on=f"open {key_}")
  return column("", box(head, edge="none", pad=2), *[show("program", a) for a in those] if open_ else [])

@press("open", tip="click to open or fold it")
def opens_it(name):
  """Open or close a run of programs, a program, one of its lines or a call, and keep its row under the pointer."""
  own, _, in_ = name.removeprefix("run ").partition("|")
  if in_.isdigit(): folds.setdefault(name, alone(view.talk.acts[own])); folds[f"{own}|"] = True  # a program opened itself while it ran, and with a line of it opened it stays so
  holds(next((key_of(row_) for row_ in page() if any(s.key == own for s in (row_ if isinstance(row_, list) else [row_]))), own), name)
def alone(a):
  """Whether a program did one thing and ended, so that its line stands open with no press."""
  those = [b for b in a.acts if shown(b)]
  return len(those) == 1 and those[0].end is not None
def asked_of(those):
  """Whom some questions ask, and what holds each of them up."""
  def one_(who):
    s = next((s for s in stands.values() if s["name"] == who), {"does": ""})
    holds_ = {"asks": "asks", "waits": "waits for", "halted": "is stuck:", "paused": "is"}.get(s["does"])
    return who.replace("@people", "you") + (f", which {holds_} {doing(s)}" if holds_ and doing(s) else "")
  return ", ".join(dict.fromkeys(one_(str(b.words[0])) for b in those))
def because(a):
  """What made the model be asked for this program, and what was still open then."""
  acts_ = [b for b in a.talk.acts.values() if b.row < a.row]
  since_ = max((b.row for b in acts_ if b.kind == "reply"), default=0)
  came = [f"“{short(unmarked(s.text), 40)}” from {'you' if s.who == me.who else s.who}" for s in a.talk.log if isinstance(s, Said) and s.sort == "talk" and not s.own and since_ < s.row < a.row]
  ends_ = [b for b in acts_ if shown(b) and since_ < b.last]
  if ends_: came.append(f"the end of {many(len(ends_), 'call') if ends_[1:] else worded(ends_[0], 40)}")
  came += ["what the last one printed"] * any(b.printed and b.kind in ("reply", "run") and since_ <= b.row for b in acts_)
  came = came or [f"what {'the kit ' * (s.who in me.kits)}{s.who} told it" for s in a.talk.log if isinstance(s, Said) and s.sort == "told" and since_ < s.row < a.row]
  still_ = [worded(b, 40) for b in acts_ if shown(b) and (b.end is None or b.last > a.row)]
  some = lambda those_: ", ".join(those_[:3]) + f" and {len(those_) - 3} more" * (len(those_) > 3)
  return text(*[("asked for ", "faint"), (some(came), "dim")] if came else (), ("   still open: " if came else "still open: ", "faint") if still_ else "", (some(still_), "dim"), lead="  ") if came or still_ else None
@draws("program")
def program(below, a):
  """A program: one row once it ended, that a press opens, and while it runs its lines with what came of each. A model that failed so many times before it wrote a word is one row."""
  if a.error and not a.code: return column("", text((f"{(a.words or ['the model'])[0]} did not answer{f' {a.times} times' * (a.times > 1)}: {plain(a.error)}" if not stopped(a) else "stopped before it wrote", "dim" if stopped(a) else "bad"), *[("  another model", "accent", "view model")] * (not stopped(a)), lead=icon("stopped" if stopped(a) else "failed"), most=6, left=2))
  if a.end is None and a.wrote is None: return show("writes", a)
  if not a.code: return None
  those, bad = [b for b in a.acts if shown(b)], fault_in(a)
  runs_ = [b for b in those if b.end is None]
  if not those and not bad and said_lines(a.code)[1]: return None
  open_ = folds.get(f"{a.key}|", bool(runs_))
  took = max([a.end or me.now, *[b.end or me.now for b in those]]) - min([a.wrote or a.at, *[b.at for b in those]]) - max([b.stood for b in those], default=0)
  odd = [b for b in those if failing(b)]
  failed = bad or odd and not runs_
  if runs_:
    again(1 - me.now % 1)
    asks_ = [b for b in runs_ if b.kind == "ask"]
    commands_, done = [b for b in runs_ if b.kind != "ask"], len(those) - len(runs_)
    what = [*([("Paused", "warn")] if is_held(a.name) else shine("Running" if commands_ else "Waiting")), (f" {many(len(commands_), 'command')}" if commands_ else f" for {asked_of(asks_)}", ""), (f", {done} done" * bool(done), "dim"), (f", asking {asked_of(asks_)}" if asks_ and commands_ else "", "")]
  else: what = [*summed(those, me.width - 40), *([(f"{', failed' if those else 'Failed'} at line {bad[0]}", "dim")] if bad else [])] or [("Printed " + short(a.printed.strip().split("\n")[-1], 90) if a.printed.strip() else "Computed", "dim")]
  if odd and not bad and not runs_ and those[1:]:  # what went wrong stands first
    rest_ = summed([b for b in those if b is not odd[-1]], 40)
    what = [*lit_words(odd[-1], 60), (", " + rest_[0][0][:1].lower() + rest_[0][0][1:], *rest_[0][1:]), *rest_[1:]]
  culprit = next((b for b in those if bad and wrong(b) and because_of(b) == bad[1]), None)
  if culprit and len(those) == 1: bad = None  # the row of the call says it
  result = ("", "dim") if open_ else ("stopped", "dim") if those and stopped(those[-1]) else gave(those[0], me.width // 3) if len(those) == 1 and not bad else (", ".join(dict.fromkeys(f"exit {b.exit}" for b in odd)), "warn") if odd else ("", "")
  right = [("  ", ""), result, (f"  {seconds(took)}" if took >= 1 and not runs_ else "", "dim"), *(controls(a.name, runs_) if runs_ else []), *[icon(" open")] * bool(open_)]
  sign = icon("paused") if runs_ and is_held(a.name) else icon("failed", "dim" if not bad or passed(a) else None) if failed else icon("stopped") if those and stopped(those[-1]) else "  " if open_ else icon("folded")
  head = text(*what, lead=sign, right=right, cut=True, on=f"open {a.key}|")
  if not open_: return column("", box(column(head, text((f"{worded(culprit, me.width // 2)}: {bad[1]}" if culprit else bad[1], "dim" if passed(a) else "bad"), lead="  ", cut=True) if bad else None), edge="none", pad=2))
  return column("", plate(column(head, because(a) if folds.get(f"{a.key}|") else None, *lines_of(a, those, runs_, bad, folds.get(f"{a.key}|") or not runs_))))
def is_held(name): return name in view.talk.state.get("held", [])
def controls(name, runs_=()):
  """The two presses at the row of what runs. A pause holds the program, and each command of it that runs stands still."""
  if me.may != "command": return []
  way = "resume" if is_held(name) else "pause"
  return [("  ", ""), (way, "faint", " ".join([way, name, *[b.name for b in runs_ if b.kind == "bash"]])), *stopping(f"stop {name}")]
press("stop", tip="click to stop it")(lambda name: run("stop({name})", name=name))
press("pause", tip="click to hold it until you resume it")(lambda names: run("; ".join(f"pause({name!r})" for name in names.split())))
press("resume", tip="click to let it go on")(lambda names: run("; ".join(f"resume({name!r})" for name in names.split() if is_held(name))))

def lines_of(a, those, runs_, bad, whole):
  """The lines of a program, each with what came of its call at its right, and below it what he opened or what runs."""
  code_ = whole_code(a)
  rows, made_, skips = by_line(python(code_)), [], wasted(a)
  at = collections.defaultdict(list)
  for b in those: at[min(b.line or len(rows), len(rows))].append(b)
  said, _ = said_lines(code_)
  quiet_ = {n for n in said if n not in at and n - 1 in said}
  shows_ = [n for n in range(1, len(rows) + 1) if rows[n - 1] and (whole or n not in quiet_)]
  if not whole and len(shows_) > ROLLS:  # those around the last one that runs
    here_ = max(k for k, n in enumerate(shows_) if n <= max(b.line or len(rows) for b in runs_))
    lo = max(0, min(here_ - ROLLS + 2, len(shows_) - ROLLS))
    shows_ = shows_[lo:lo + ROLLS]
  wide, before = me.width - 2 * edge() - 12, 0
  gap = lambda n, m: text((f"… {many(m - n - 1, 'line')}", "faint"), lead=("     ", "aside"), on=f"open {a.key}|")
  for n in shows_:
    if n > before + 1 and not whole and any(rows[before:n - 1]): made_.append(gap(before, n))
    before, some = n, at[n]
    busy, one_ = [b for b in some if b.end is None], some[-1] if some else None
    name = f"{a.key}|{n}"
    opened = folds.get(name, alone(a))
    sign = ("?", "warn") if busy and all(b.kind == "ask" for b in busy) else ("‖", "warn") if busy and all(is_held(b.name) for b in busy) else (spin(), "accent turns") if busy else ("✗", "bad") if bad and bad[0] == n or any(map(wrong, some)) else (f"{n:>3}"[-3:], "faint")
    gives = (f"{len(busy)} running", "dim") if len(busy) > 1 else (f"{len(some)} done", "dim") if some[1:] and not busy else ("", "") if busy and not opened and lately(busy[0]) else gave(busy[0] if busy else one_, wide // 3) if some else ("", "")
    time_ = max(b.lasted for b in some) if some else 0
    expects = usual(busy[0]) if len(busy) == 1 else ""
    own, *under = show("line", a, n, rows[n - 1]) or [rows[n - 1]]
    made_.append(text(*[[s, "faint"] for s, *_ in own] if n in skips else own, lead=[(f"{sign[0]:>3}  ", f"{sign[1]} aside")], role="code", cut=not (whole and opened),
      right=[("  ", ""), gives, (f"  {expects}" * bool(expects), "faint"), (f"  {seconds(int(time_) if busy else time_)}" if time_ >= 1 else "", "dim")] if some else None, fill="live" if busy else "", on=f"open {name}" if some else ""))
    if bad and bad[0] == n and not any(b.error for b in some): made_.append(text((bad[1], "bad"), lead=("  └  ", "faint aside"), most=6))
    if len(some) > 1 and (busy or opened): made_ += [row_of(a, b, wide) for b in some if whole or b.end is None]
    elif some and opened: made_.append(came_of(one_))
    elif busy: made_ += lately(one_)
    made_ += under
  if before < len(rows) and not whole and any(rows[before:]): made_.append(gap(before, len(rows) + 1))
  return made_
def lately(b):
  """The last three rows that a command wrote which still runs."""
  rows = [r for r in plain(b.out[-3000:]).split("\n") if r.strip()][-3:] if b.kind == "bash" and b.end is None else []
  return [text((r, "dim"), lead=("     " if k else "  └  ", "faint aside"), role="code", cut=True) for k, r in enumerate(rows)]
def came_of(b): return row(text(("  └  ", "faint aside"), w=5), box(detail(b), edge="none", grow=True))
def row_of(a, b, wide):
  """One of several calls that one line made."""
  name = f"{a.key}|{b.name}"
  head = text(*python(f"{b.kind}({short(str(b.words[0] if b.kind != 'ask' else b.words[2]), 200)!r})"), lead=[("  └ ", "faint aside"), ((spin() if b.kind != "ask" else "?") + " ", "warn aside" if b.kind == "ask" else "accent turns aside") if b.end is None else ("  ", "")], right=[("  ", ""), gave(b, wide // 3), (f"  {seconds(int(b.lasted))}" if b.lasted >= 1 else "", "dim")], role="code", cut=True, on=f"open {name}")
  return column(head, row(text("", w=7), box(detail(b), edge="none", grow=True))) if folds.get(name) else head
def usual(b):
  """How long the same command took before, once it takes longer, and how long it may take."""
  took = b.runs.get("usual")
  if not took or b.lasted < 5 or b.lasted < 2 * took: return ""
  return f"usually {seconds(took)}" + (f", may take {seconds(b.runs['limit'])}".replace(" 00s", "") if b.runs.get("limit") else "")

@functools.lru_cache(20)
def spoken(code_):
  """A program as it comes: the code before the words that it says now, these words, and whether they are whole."""
  code_ = SAID.sub("", code_)
  if not (m := NOW.search(code_)): return code_, "", False
  rest = code_[m.end():]
  end = re.search(r"(?<!\\)" + re.escape(m[1]), rest)
  said = re.sub(r"\\(.)", lambda e: {"n": "\n", "t": "  "}.get(e[1], e[1]), rest[:end.start()] if end else rest.removesuffix("\\"))
  return code_[:m.start()], said if end else re.sub(r"\S+$", "", said), bool(end)
NOW = re.compile(r"(?m)^[ \t]*say\((?:text=)?[rf]{0,2}(\"{3}|'{3}|\"|')")
SAID = re.compile(r"\A\s*(?:#[^\n]*\n\s*)*\Z")  # nothing but remarks is no code yet
@draws("writes")
def writes(below, a):
  """A program while its agent writes it: that the agent thinks, then its lines as they come, and the words themselves where it says some."""
  again(1 - me.now % 1)
  code_, stuck = a.code, (a.runs or {}).get("stuck")
  for s in [s for s in a.talk.log if isinstance(s, Said) and s.by == a.name]:  # the page has them
    if m := re.compile(rf"(?s)(?:\A|\n){SAYS}.*?(?<!\\)\1[^\n]*(?:\n|\Z)").search(code_): code_ = code_[:m.start()] + "\n" * code_[m.start():m.end()].count("\n") + code_[m.end():]
  before, said, whole = spoken(code_)
  head = lambda word_: text(*[("Paused", "warn")] if is_held(a.name) else shine(word_), lead="  ", right=[(f"  {seconds(int(a.lasted))}", "dim"), *controls(a.name)] if a.lasted >= 1 else None, cut=True)
  if not before.strip() and not said.strip():
    if a.acts and not code_.strip() and a.lasted < 1: return None
    waits_ = stuck and [text((short(stuck["why"]), "warn"), (f"  tries again {'in ' + seconds(stuck['until'] - me.now)}" if stuck.get("until") else "", "dim"), lead="  ", right=[(f"  {seconds(int(a.lasted))}", "dim"), *stopping(f"stop {a.name}")], cut=True)]
    return column("", box(column(*waits_ or [head("Thinking")]), edge="none", left=2, inset=2))
  rows = [(n, r) for n, r in enumerate(by_line(python.__wrapped__(before)) if len(before) < 20000 else [], 1) if r and "".join(p[0] for p in r).strip()]
  at = {b.line: b for b in a.acts if shown(b)}
  shown_ = []
  for n, r in rows[-ROLLS:]:
    b, name = at.get(n), f"{a.key}|{n}"
    shown_.append(text(*r, lead=(f"{n:>3}  ", "faint aside"), cut=True, role="code", right=[("  ", ""), gave(b, me.width // 4)] if b and not lately(b) else None, fill="live" if b and b.end is None else "", on=f"open {name}" if b else ""))
    if b: shown_ += [came_of(b)] if folds.get(name) else lately(b)
  return column("", plate(column(head("Writing code"), *([text((f"… {many(rows[-ROLLS][0] - 1, 'line')}", "faint"), lead=("     ", "aside"))] if len(rows) > ROLLS else []), *shown_)) if rows else None, box(markdown(said), edge="none", left=2, inset=2) if said.strip() else None)

@draws("command")
def commanded(below, a):
  """What a person ran in the session: his line as he wrote it, and what came of it."""
  if a.who == "furb": return column("", text((short(a.printed, 400), "dim"), lead=icon("came"), left=2, inset=2)) if a.printed.strip() else None  # where a copy begins
  line, mine, bad = typed_as(a.code), a.who in ("", me.who), fault_in(a)
  body = [text((line, "bold"))] if line[:1] == "/" else [text(*(row_ or [""]), role="code") for row_ in by_line(python(line))]
  busy = [b for b in a.acts if shown(b) and (b.end is None or b.kind == "ask")]  # his answer to it stays there
  right = [(clock(a.at), "faint")] if a.end is not None else [*shine("Running"), (f" {seconds(int(a.lasted))}" if a.lasted >= 1 else "", "faint"), *controls(a.name, busy)] if a.lasted >= 0.3 else again(0.3) or None
  head = text(("you" if mine else a.who, "bold you" if mine else "bold"), right=right, cut=True) if not mine else None
  if body and not head: body[0][1]["right"] = pieces(right or [])
  said, more_ = beyond(plain(a.printed).strip(), a.key)
  if bad: out_ = text((bad[1], "bad"), lead=icon("failed"), left=2, inset=2)
  else: out_ = box(column(markdown(said) if a.end is not None else text(said, role="code"), more_), edge="none", left=2, inset=2) if said else None
  return column("", plate(column(head, *body), "fill", edge="bar", style="you" if mine else "dim"), *[row_of(a, b, me.width - 2 * edge() - 12) for b in busy], *[""] * bool(out_), out_)
