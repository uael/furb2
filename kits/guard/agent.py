"""guard: a person can have a say in what your commands do. One that his rules hold waits for his yes, and one that they refuse tells you why."""

# What follows is in no text that you read at your start. await read("furb:kits/guard/agent.py", span()) shows it.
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
  a = kind == "bash" and next((a for a in calls.values() if a.what == (kind, words) and not hasattr(a, "seen")), None)
  if not a: return
  a.seen = True
  if not a.by or a.by.who or a.before_reply: return  # what furb and its kits do for themselves, and what a person commands
  do, why = _rule(words[0])
  if do == "run" and not settings["writes"]: return
  del calls[a.id]
  send("stop", a.id)
  if do == "run": _go(a)
  elif do == "ask": _hold(a, why)
  else: finish(a, None, f"a rule of the guard refuses this command{f', since {why}' * bool(why)}: {words[0][:300]}\nTake another way, or ask a person")

def _go(a):
  """The command begins now, as another call, and what it gives is given by the one that waited for it."""
  command, *more = a.what[1]
  b = a.space.run(call, "bash", f"{_walled(command)}\n# in place of {a.id}", *more)
  b.seen, b.kit = True, a.kit
  _follows(a, b, lambda: finish(a, *((None, str(b.exception())) if b.exception() else (b.result(),))))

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
  """The command as macOS runs it when it may write in the folder of the work, the repository of that, the folders for what is temporary and those of the setting alone."""
  if not settings["writes"]: return command
  extra = " ".join('"$HOME"' + shlex.quote(p[1:]) if p[:2] == "~/" else shlex.quote(p) for p in settings["writes"] if p != ".")
  return f"""wall='(version 1)(allow default)(deny file-write*)(allow file-write*'
for one in . "$(git rev-parse --git-common-dir 2>/dev/null || echo .)" /tmp "${{TMPDIR:-/tmp}}" /dev {extra}; do one=$(cd "$one" 2>/dev/null && pwd -P) && wall="$wall (subpath \\"$one\\")"; done
[ -x /usr/bin/sandbox-exec ] || {{ echo 'The setting kits.guard.writes needs macOS'; exit 1; }}
exec /usr/bin/sandbox-exec -p "$wall)" bash -o pipefail -c {shlex.quote(command)}"""
