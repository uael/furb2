"""guard: a person can have a say in what your commands do. One that his rules hold waits for his yes, and one that they refuse tells you why."""

def read_only(on=True):
  """Change no file from here on, for one who judges or looks: write() is refused, and a command writes in $TMPDIR alone. What you begin is held the same. So begin a judge as start_agent("judge", first_programs=["await kit('guard')", "read_only()"]). Who began it ends that by talk("judge", command="/read_only no")."""
  p = asking.get()
  if not on and p and not p.who: raise Refused("you were made to change no file. Who made you can end that, or a person with /read_only no")
  me.read_only = on

# What follows is in no text that you read at your start. await read("furb://kits/guard/agent.py", span()) shows it.
COMMANDS = {"read_only": "Let the agent change no file"}
# The guard stands where a call leaves: a call that is stopped in the step that made it never began. So it holds each way to a command, also call() and the verbs of kits.
import shlex
vars(me).setdefault("guard", [])  # what a person let run for as long as this agent lives
_ONE = r"[^;&|\n`$<>()]*"  # one command, and nothing that begins another

def _fits(words, command, whole):
  """Whether a rule means a command. Its words can stand anywhere in it, but a rule that lets run means all of it, so nothing rides along."""
  found = (_ONE if whole else r"[\s\S]*?").join(r"\s+".join(map(re.escape, part.split())) for part in re.split(r"\s*\*", words))
  return bool(re.fullmatch(rf"\s*{found}\s*", command) if whole else re.search(rf"(?<![\w-]){found}(?![\w-])", command))

def _rule(command):
  """What the first rule that means a command says of it, and why."""
  return next(((r["do"], r.get("why", "")) for r in [*me.guard, *settings["rules"]] if _fits(r["words"], command, r["do"] == "run")), (settings["others"], ""))

def _like(command):
  """The rule for more of the same: the program with its first word, or this command alone when it does several things."""
  one, *more = command.split()
  if re.search(r"[;&|\n`$<>()*]", command): return command
  return " ".join([one, *more[:1]] if more and more[0].isalpha() else [one]) + " *"

@on("call")
def _look(kind, *words):
  reads = getattr(me, "read_only", False)
  a = kind in ("bash", *["write", "config", "talk"] * reads) and next((a for a in calls.values() if a.what == (kind, words) and not hasattr(a, "seen")), None)
  if not a: return
  a.seen = True
  if not a.by or a.by.who or a.before_reply: return  # what furb and its kits do for themselves, and what a person commands
  if kind != "bash": return _reads(a, *words)
  do, why = _rule(words[0])
  if do == "run" and not settings["writes"] and not reads: return
  _stopped(a)
  if do == "run": _go(a)
  elif do == "ask" and not reads: _hold(a, why)
  else: finish(a, None, f"a rule of the guard refuses this command{f', since {why}' * bool(why)}: {words[0][:300]}\nTake another way, or ask a person")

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
    _stopped(a)
    return _instead(a, words[0], {**line, "begin": held})
  if no: _stopped(a); finish(a, None, no)

def _go(a):
  """The command begins now, as another call, and what it gives is given by the one that waited for it."""
  command, *more = a.what[1]
  _instead(a, f"{_walled(command)}\n# in place of {a.id}", *more)

def _instead(a, *words):
  b = a.space.run(call, a.what[0], *words)
  b.seen, b.kit = True, a.kit
  def ended():
    got = None if b.exception() else b.result()
    if a.what[0] == "bash" and got and got[0] and (hint := _hint(got[1])): got = [got[0], f"{got[1].rstrip()}\n[{hint}]", *got[2:]]
    finish(a, got, str(b.exception()) if b.exception() else None)
  _follows(a, b, ended)

def _hint(said):
  """What helps after a wall refused something. macOS begins no sandbox inside another one, so there no folder helps."""
  if re.fullmatch(r"sandbox-exec: sandbox_apply: [^\n]*", said.strip()): return "no command can run here: furb runs inside a sandbox, and macOS begins no second one in it to hold your commands. Look with read() and files(), and say so to who asked you"
  if "sandbox_apply" in said: return "your commands run inside a sandbox, and macOS begins no second one in it, so what starts one itself cannot run here. Say so to who asked you"
  if getattr(me, "read_only", False) and "Operation not permitted" in said: return "you change no file, so a command writes in $TMPDIR alone: name a folder there, or say what should change"

def _hold(a, why):
  """People are asked, and the command waits. All else goes on."""
  command, place = a.what[1][0], a.what[1][3]
  run, always, no = "Run it", f"Always run `{_like(command)[:80]}`", "Refuse it"
  looks = {run: ["this once", ""], always: ["as long as this agent lives", ""], no: ["or type why, or what to do in its place", ""]}
  q = a.space.run(call, "ask", "@people", f"typing.Literal[{', '.join(map(repr, looks))}] | str", f"May this run in {place}?{f' {why}' * bool(why)}\n```sh\n{command[:4000]}\n```", [{"looks": looks, "best": []}])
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
  if getattr(me, "read_only", False): return f"""real() {{ (mkdir -p "$1"; cd "$1" && pwd -P) 2>/dev/null; }}; own=$(real "$TMPDIR"); git=$(real "$(git rev-parse --git-common-dir 2>/dev/null || echo .)")
wall="(version 1)(allow default)(deny file-write*)(allow file-write* (subpath \\"/dev\\")"
for one in "$(getconf DARWIN_USER_TEMP_DIR)" "$(getconf DARWIN_USER_CACHE_DIR)" "${{XDG_STATE_HOME:-$HOME/.local/state}}/furb/images"; do one=$(real "$one") && wall="$wall (subpath \\"$one\\")"; done
wall="$wall) (deny file-write* (subpath \\"$(pwd -P)\\") (subpath \\"$git\\")) (allow file-write* (subpath \\"$own\\")"
{_RUN.format(")", shlex.quote(command))}"""
  if not settings["writes"]: return command
  extra = " ".join('"$HOME"' + shlex.quote(p[1:]) if p[:2] == "~/" else shlex.quote(p) for p in settings["writes"] if p != ".")
  return f"""wall='(version 1)(allow default)(deny file-write*)(allow file-write*'
for one in . "$(git rev-parse --git-common-dir 2>/dev/null || echo .)" /tmp "${{TMPDIR:-/tmp}}" /dev {extra}; do one=$(cd "$one" 2>/dev/null && pwd -P) && wall="$wall (subpath \\"$one\\")"; done
{_RUN.format(")", shlex.quote(command))}"""

_RUN = """[ -x /usr/bin/sandbox-exec ] || {{ echo 'To hold a command to some folders furb needs macOS'; exit 1; }}
exec /usr/bin/sandbox-exec -p "$wall{}" bash -o pipefail -c {}"""
