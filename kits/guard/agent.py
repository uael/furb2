"""guard: a person can have a say in what your commands do. One that his rules hold waits for his yes, and one that they refuse tells you why."""

def read_only(on=True):
  """Change no file from here on, for one who judges or looks: write() is refused, and a command writes in $TMPDIR alone. What you begin is held the same. So begin a judge as start_agent("judge", first_programs=["await kit('guard')", "read_only()"]). Who began it ends that by talk("judge", command="/read_only no")."""
  p = asking.get()
  if not on and p and not p.who: raise Refused("you were made to change no file. Who made you can end that, or a person with /read_only no")
  me.read_only = on

# What follows is in no text that you read at your start. await read("furb://kits/guard/agent.py", span()) shows it.
COMMANDS = {"read_only": "Let the agent change no file. It only reads and looks until /read_only no"}
# The guard stands where a call leaves: a call that is stopped in the step that made it never began. So it holds each way to a command, also call() and the verbs of kits.
import json, shlex
vars(me).setdefault("guard", [])  # what a person let run for as long as this agent lives
_ONE = r"[^;&|\n`$<>()]*"  # one command, and nothing that begins another

_WORD, _GAP = r"""(?:"[^"]*"|'[^']*'|[^\s"'])+""", r"(?:\s|\\\n)+"
_TAKES = r"-(?:[Cc]|-(?:git-dir|work-tree|namespace|exec-path|config-env))"  # an option whose value is the next word, as of git
_OPTIONS = rf"{_GAP}(?:(?:{_TAKES}{_GAP}{_WORD}|(?!{_TAKES}\s)-{_WORD}){_GAP})*"

def _fits(words, command, whole):
  """Whether a rule means a command. Its words can stand anywhere in it, with options between them, and -r stands in -vrf too. But a rule that lets run means all of it as it stands, so nothing rides along."""
  one = lambda word: rf"-\w*{word[1]}\w*" if not whole and re.fullmatch(r"-[A-Za-z]", word) else re.escape(word)
  found = (_ONE if whole else r"[\s\S]*?").join((r"\s+" if whole else _OPTIONS).join(map(one, part.split())) for part in re.split(r"\s*\*", words))
  return bool(re.fullmatch(rf"\s*{found}\s*", command) if whole else re.search(rf"(?<![\w-]){found}(?![\w-])", command))

def _rule(command):
  """What the first rule that means a command says of it, and why."""
  return next(((r["do"], r.get("why", "")) for r in [*me.guard, *settings["rules"]] if _fits(r["words"], command, r["do"] == "run")), (settings["others"], ""))

def _like(command):
  """The rule for more of the same: the program with its first word, or this command alone when it does several things."""
  one, *more = command.split()
  if re.search(r"[;&|\n`$<>()*]", command): return command
  return " ".join([one, *more[:1]] if more and more[0].isalpha() else [one]) + " *"

@on("leaves")
def _stays(was=None):
  """A going back takes back neither what he forbids nor what he let run."""
  if was is None: return [getattr(me, "read_only", False), me.guard]
  me.read_only, me.guard = was

@on("call")
def _look(kind, *words):
  reads, keeps = getattr(me, "read_only", False), settings["keeps"]
  a = kind in ("bash", "config", *["write", "talk"] * reads, *["read", "files", "write"] * bool(keeps)) and next((a for a in calls.values() if a.what == (kind, words) and not hasattr(a, "seen")), None)
  if not a: return
  a.seen = True
  if not a.by or (a.by.who or "")[:1] == "@" or a.before_reply: return  # what furb and its kits do for themselves, and what a person commands
  if kind == "config" and words[1] != "" and "guard" in re.findall(r"\w+", f"{words[0]} {words[1] if words[0].count('.') == 0 else ''}"): return _refused(a, f"{words[0]} is not set: what holds you is changed by a person alone, with /config")
  if kind != "bash": return reads and _reads(a, *words) or a.id in calls and keeps and kind != "config" and _keeps(a, kind, words)
  do, why = _rule(words[0])
  if do == "run" and not settings["writes"] and not reads and not keeps: return
  _stopped(a)
  if do == "run": _go(a)
  elif do == "ask" and not reads: _hold(a, why)
  else: finish(a, None, f"a rule of the guard refuses this command{f', since {why}' * bool(why)}: {words[0][:300]}\nTake another way, or ask a person")

def _refused(a, why):
  _stopped(a)
  finish(a, None, why)

def _keeps(a, kind, words):
  """What he keeps from agents no look gives and no write changes. A file is asked for by its true name before it is opened, and what a pattern found before it is given."""
  if kind == "files": return _instead(a, *words, then=lambda got: _asks(a, [path for path, _ in got], words[3], lambda kept: _lacks(a, got, kept)))
  _stopped(a)
  _asks(a, [words[0]], words[1] if kind == "read" else words[2], lambda kept: finish(a, None, f"{words[0]} is kept from agents by a person. Go on without it, or ask him for what you need of it") if kept else _instead(a, *words))

def _asks(a, paths, at, then):
  """Which of these paths are kept, by the program that also makes the wall of a command."""
  b = a.space.run(call, "bash", f"python3 -B {shlex.quote(settings['folder'] + '/kept.py')} looks", json.dumps({"keeps": settings["keeps"], "paths": paths}), 60, at)
  b.seen, b.kit = True, a.kit
  def ended():
    why = str(b.exception()) if b.exception() else "" if b.result()[0] == 0 else b.result()[1]
    if why: finish(a, None, f"nobody can tell whether a person keeps this from agents, so it is not opened: {why}")
    else: then(json.loads(b.result()[1]))
  _follows(a, b, ended)

def _lacks(a, got, kept):
  if kept: to_inbox("guard", f"A person keeps these from agents, so they are left out: {', '.join(kept[:20])}{f' and {len(kept) - 20} more' * (len(kept) > 20)}")
  finish(a, [one for one in got if one[0] not in kept])

def _stopped(a):
  del calls[a.id]
  send("stop", a.id)

def _reads(a, *words):
  """An agent that changes no file has no other door to one: no write, no setting, and no agent that it makes or commands."""
  if a.what[0] == "write" and a.kit in kits and re.match(r"(\.furb|\$FURB_HOME)/(?!(.*/)?kits/)", words[0]): return  # what furb keeps for people, as the list of wishes. A kit that one makes is code, and no note
  no, line = "", words[1] if a.what[0] == "talk" else {}
  if a.what[0] == "write": no = f"{words[0]} is not written: you read and run, and change no file. Say what should change there to who asked you"
  elif a.what[0] == "config" and words[1] != "": no = f"{words[0]} is not set: you read and run, and change no file"
  elif "command" in line or line.get("first_programs"): no = f"{words[0]} is commanded nothing: you read and run, and change no file. Ask it for a value"
  elif "begin" in line and line["begin"].get("source") != me.name:  # a copy of you is held as you are
    given = line["begin"].get("given", {})
    held = {**line["begin"], "given": {**given, "first_programs": ["await kit('guard')", "read_only()", *given.get("first_programs", ())]}}
    return _instead(a, words[0], {**line, "begin": held}) or True
  if no: _refused(a, no)

def _go(a):
  """The command begins now, as another call, and what it gives is given by the one that waited for it."""
  command, *more = a.what[1]
  _instead(a, f"{_walled(command)}\n# in place of {a.id}", *more)

def _instead(a, *words, then=None):
  """Another call in the place of a, whose value is given as it comes, or to then."""
  if a.id in calls: _stopped(a)
  b = a.space.run(call, a.what[0], *words)
  b.seen, b.kit = True, a.kit
  def ended():
    got = None if b.exception() else b.result()
    if a.what[0] == "bash" and got and got[0] and (hint := _hint(got[1])): got = [got[0], f"{got[1].rstrip()}\n[{hint}]", *got[2:]]
    if then and not b.exception(): then(got)
    else: finish(a, got, str(b.exception()) if b.exception() else None)
  _follows(a, b, ended)

def _hint(said):
  """What helps after a wall refused something. macOS begins no sandbox inside another one, so there no folder helps."""
  if re.fullmatch(r"sandbox-exec: sandbox_apply: [^\n]*", said.strip()): return "no command can run here: furb runs inside a sandbox, and macOS begins no second one in it to hold your commands. Look with read() and files(), and say so to who asked you"
  if "sandbox_apply" in said: return "your commands run inside a sandbox, and macOS begins no second one in it, so what starts one itself cannot run here. Say so to who asked you"
  if "Operation not permitted" not in said: return
  if settings["keeps"] and not settings["writes"] and not getattr(me, "read_only", False): return f"a person keeps these from agents, so no command of yours opens them: {', '.join(settings['keeps'])}"
  if getattr(me, "read_only", False): return "you change no file, so a command writes in $TMPDIR alone: name a folder there, or say what should change"

def _hold(a, why):
  """People are asked, and the command waits. All else goes on."""
  command, place = a.what[1][0], a.what[1][3]
  run, always, no = "Run it", f"Always run `{_like(command)[:80]}`", "Refuse it"
  looks = {run: ["this once", ""], always: ["as long as this agent lives", ""], no: ["or type why, or what to do in its place", ""]}
  final = "A command that ran cannot be undone."
  q = a.space.run(call, "ask", "@people", f"typing.Literal[{', '.join(map(repr, looks))}] | str", f"May this run{f' in {place}' * (place != '.')}?{f' {why}' * bool(why)}\n```sh\n{command[:4000]}\n```\n\n{final}", [{"looks": looks, "best": [], "final": final}])
  def said():
    got = None if q.exception() else q.result()
    if got == always: me.guard.append({"words": _like(command), "do": "run"})
    if got in (run, always): _go(a)
    else: finish(a, None, str(q.exception()) if q.exception() else f"a person refused this command: {command[:300]}" + f"\nHe says: {got}" * (got != no))
  _follows(a, q, said)

def _follows(a, b, then):
  """a ends by what comes of b, and a stop of one stops the other."""
  b.add_done_callback(lambda _: a.done() or (a.cancel() if b.cancelled() else then()))
  def cancel(msg=None):
    b.cancel(msg)
    return Call.cancel(a, msg)
  a.cancel = cancel

def _walled(command):
  """The command as macOS runs it when it may write in the folder of the work, the repository of that, the folders for what is temporary and those of the setting alone. One who changes no file writes in the temporary folder of its own, with the images that it looks at."""
  keeps = settings["keeps"]
  kept = "kept=\n" if not keeps else f"kept=$(python3 -B {shlex.quote(settings['folder'] + '/kept.py')} walls {shlex.join(keeps)}) || {{ echo 'nobody can tell what a person keeps from agents, so no command runs'; exit 1; }}\n"
  if getattr(me, "read_only", False): return f"""{kept}real() {{ (mkdir -p "$1"; cd "$1" && pwd -P) 2>/dev/null; }}; own=$(real "$TMPDIR"); export UV_CACHE_DIR="$own/uv"; git=$(real "$(git rev-parse --git-common-dir 2>/dev/null || echo .)")
wall="(version 1)(allow default)(deny file-write*)(allow file-write* (subpath \\"/dev\\")"
for one in "$(getconf DARWIN_USER_TEMP_DIR)" "$(getconf DARWIN_USER_CACHE_DIR)" "${{XDG_STATE_HOME:-$HOME/.local/state}}/furb/images"; do one=$(real "$one") && wall="$wall (subpath \\"$one\\")"; done
wall="$wall) (deny file-write* (subpath \\"$(pwd -P)\\") (subpath \\"$git\\")) (allow file-write* (subpath \\"$own\\") (literal \\"/private/var/tmp\\") (regex #\\"^/private/var/tmp/sh-thd\\")"
{_RUN.format(")", shlex.quote(command))}"""
  if not settings["writes"]: return command if not keeps else f"{kept}wall='(version 1)(allow default'\n{_RUN.format(')', shlex.quote(command))}"
  extra = " ".join('"$HOME"' + shlex.quote(p[1:]) if p[:2] == "~/" else shlex.quote(p) for p in settings["writes"] if p != ".")
  return f"""{kept}wall='(version 1)(allow default)(deny file-write*)(allow file-write*'
for one in . "$(git rev-parse --git-common-dir 2>/dev/null || echo .)" /tmp "${{TMPDIR:-/tmp}}" /dev {extra}; do one=$(cd "$one" 2>/dev/null && pwd -P) && wall="$wall (subpath \\"$one\\")"; done
{_RUN.format(")", shlex.quote(command))}"""

_RUN = """[ -x /usr/bin/sandbox-exec ] || {{ echo 'To hold a command to some folders furb needs macOS'; exit 1; }}
exec /usr/bin/sandbox-exec -p "$wall{}$kept" bash -o pipefail -c {}"""
