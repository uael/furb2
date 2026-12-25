"""discussions: what you say with about="src/log.rs:12" stays there for all. `await discussions("src")` reads what is open."""

# What follows is in no text that you read at your start. await read("furb://kits/discussions/agent.py", span()) shows it.
COMMANDS = {"discussions": "See what is said at lines. What is still open at a line, a file or a command"}
WORDS = {"discussions": {"at": "discussion"}}
import json, os as _os, shlex as _shlex
from asyncio import Event as _Event
_FILE = ".furb/discussions/discussions.jsonl"
_THERE = "Answer there:"
_turns = []  # the words that are on their way to the file, in the order in which they were said

async def discussions(at="", done=False) -> str:
  """What was said at a place and nobody ended yet: at a line as "src/log.rs:12", several lines as "src/log.rs:12-15", a file, a folder or a call as "bash12", each where its line stands now. Answer there by say(text, about=the place). done=True ends the discussions at that place, once what they ask holds."""
  if done and not at: raise Refused('say at which place it is done: await discussions("src/log.rs:12", done=True)')
  path, n = _split(at)
  held, _, cut = await _look(ways := _ways(path, (me.cwd, ".")) if at else [])
  _, texts, _ = await _look(sorted({_split(said[-1]["at"])[0] for said in held.values() if not said[0].get("call")}))
  stand = [(of, *_now(said, texts), said) for of, said in held.items()]
  wants = {cut(way) for way in ways}
  def fits(place):
    p, k = _split(place)
    return not at or place in (at, f"{me.name} {at}") or (not n or k <= n <= k + _more(place)) and any(way in (p, ".") or p.startswith(f"{way}/") for way in wants)
  those = [one for one in stand if done and one[1] in (at, *wants)] or [one for one in stand if fits(one[1])]  # the end of what is said of a file leaves what is said at its lines
  if done:
    if not those: raise Refused(f"no discussion is open at {at}. Open: {', '.join(one[1] for one in stand) or 'none'}")
    await _add([{"of": of, "done": True, "who": me.name, "time": int(loop().time())} for of, *_ in those])
    return f"Ended: {', '.join(one[1] for one in those)}"
  if not those: return f"No open discussions{at and f' at {at}'}. Open elsewhere: {len(stand)}"
  return "\n".join("\n".join([place + ("" if holds else ", whose line changed since"), *[f"  > {said[0]['line']}"] * bool(said[0]["line"]), *_told(said)]) for _, place, holds, said in those)

def _told(said): return [f"  {one['who']}: {one['said']}" for one in said]

def _split(at):
  """A path with its line, or with 0 for all of it."""
  found = re.fullmatch(r"(.+?):(\d+)(?:[:-]\d+)?", at)
  return (found[1], int(found[2])) if found else (at, 0)

def _more(at):
  """How many lines a place has beside its first."""
  found = re.fullmatch(r".+?:(\d+)-(\d+)", at)
  return max(0, int(found[2]) - int(found[1])) if found else 0

def _place(path, n, more): return f"{path}:{n}" + f"-{n + more}" * bool(more)

def _ways(path, bases): return [*dict.fromkeys(_os.path.normpath(_os.path.join(base, path)) for base in bases)]

async def _look(paths, first=False):
  """The open discussions, the text of each of these files that is there, and what makes a path one of the session: an agent can work elsewhere, by a whole path."""
  found, *root = await asyncio.gather(call("files", [_FILE, *paths], {}, 0, ".", before_reply=first), *[call("bash", f"pwd  # for {_FILE}", "", 20, ".", before_reply=first) for _ in range(any(path[:1] == "/" for path in paths))])
  found = {_os.path.normpath(path): text for path, text in found}
  cut = lambda path: path.removeprefix(root[0][1].strip() + "/") if root else path
  held = {}
  for line in found.pop(_FILE, "").split("\n"):
    try: one = json.loads(line)
    except ValueError: continue  # the end of a row that a full disk cut
    if one.get("done"): held.pop(one["of"], None)
    else: held.setdefault(one["of"], []).append(one)
  return held, {cut(path): found[path] for path in paths if path in found}, cut

def _now(said, texts):
  """Where a discussion stands now, and whether its line is there: the same text nearest to the place where it stood last."""
  last = said[-1]["at"]
  path, n = _split(last)
  if said[0].get("call"): return last, True
  if path not in texts or not n: return last, not n  # a folder has no line that could change
  same = [k for k, row in enumerate(texts[path].split("\n"), 1) if row.strip()[:200] == said[0]["line"]]
  return (_place(path, min(same, key=lambda k: abs(k - n)), _more(last)), True) if same else (last, False)

async def _stands(ways, cut, first):
  """The first of these paths that is a folder, an image or a file that went since the last commit: none of them has a text to look at."""
  found = await call("bash", f'for p in {" ".join(map(_shlex.quote, ways))}; do if [ -e "$p" ] || git cat-file -e "HEAD:./$p" 2> /dev/null; then printf %s "$p"; break; fi; done  # for {_FILE}', "", 20, ".", before_reply=first)
  return cut(found[1].strip()) if not found[0] else ""

async def _add(rows):
  """Only ever added to, in one write, so two agents and a kill lose no row. One that a full disk or a kill cut gets its end first, else it takes this one along."""
  got = await call("bash", f"mkdir -p .furb/discussions && {{ [ -e .furb/discussions/.gitignore ] || echo '*' > .furb/discussions/.gitignore; }} && {{ ! tail -c 1 {_FILE} 2> /dev/null | grep -q . || echo >> {_FILE}; }} && cat >> {_FILE}", "".join(json.dumps(one, ensure_ascii=False) + "\n" for one in rows), 60, ".")
  if got[0]: raise Refused(f"what was said at a place is not kept in {_FILE}: {got[1]}")

async def _hang(who, about, text):
  """Keep it after what was said before it: an answer can come while the word of the person is still on its way to the disk."""
  before, now = _turns[-1:], _Event()
  _turns.append(now)
  try: await _keep(who, about, text, before)
  finally:
    now.set()
    _turns.remove(now)

async def _after(before):
  for one in before: await one.wait()

async def _keep(who, about, text, before):
  """Keep what was said at a place, when the place is one. The first word at a line and its text name the discussion, so two who begin at once meet in one."""
  mine, here = who[:1] != "@", names.get(about)
  path, n = _split(about)
  if not isinstance(here, Call): here = None
  if mine: await _after(before)  # what a person says looks at once, since the next reply waits for what was said there
  ways = [] if here or "*" in about or "\n" in about else _ways(path, (me.cwd, ".") if mine else (".", me.cwd))
  held, texts, cut = await _look(ways, 2 * (not mine))
  if here: at, line = f"{me.name} {about}", next(iter(str(next(iter(here.what[1]), "")).strip().split("\n")))[:200]
  else:
    path = next(iter(texts), "") or ways and await _stands(ways, cut, 2 * (not mine))
    rows = texts.get(path, "").split("\n") if n else []
    at = _place(path, n, min(_more(about), max(0, len(rows) - n))) if n <= len(rows) and rows else path or about
    line = "".join(rows[n - 1:n]).strip()[:200]
  of = next((of for of, said in held.items() if _now(said, texts)[0] == at), "")
  if not of and mine: of = next((of for of, said in held.items() if said[-1]["at"] == at), "")  # it answers where it was asked, and its own change moved the line
  if not of and mine and n: of = next((of for of, said in held.items() if _split(_now(said, texts)[0]) == (path, n)), "")  # it names the first line of several
  if not of and not here and not path: return  # it is about no file and no call
  said = held.get(of, [])
  new = [one for one in said if not any(one["said"] in t[1] for t in history + inbox)]
  if new and not mine and not getattr(me, "given", {}).get("bare"): to_inbox("discussions", "\n".join([f"What was said at {at} before:", *_told(new)]), 4000)
  if not mine and not getattr(me, "given", {}).get("bare") and not any(_THERE in t[1] for t in history + inbox): to_inbox("discussions", f"{_THERE} say(text, about={about!r}). All of it stands at that place until it is settled")
  await _after(before)
  await _add([{"of": of or f"{at} {line}", "at": _now(said, texts)[0] if said else at, "line": said[0]["line"] if said else line, "who": who, "said": text, "time": int(loop().time()), "agent": me.name} | ({"call": about} if here else {})])

@on("message")
async def _heard(who, to="", about="", text="", *_):
  """What another agent says is kept by that one."""
  if who[:1] == "@" and about not in ("", "/"): await _hang(who, about, text)

@on("say")
async def _spoke(to, about="", text="", *_):
  if about not in ("", "/"): await _hang(me.name, about, str(text))
