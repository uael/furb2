#!/usr/bin/env python3
"""What /import session reads: the sessions that other programs kept of this folder, and one of them as an agent of furb goes on with it. The files in sessions/ know the form of each program, and this one what comes of it.

stdin {"most": N}                               the list: {"sessions": [{program, id, path, title, last, when, size}]}, the newest first
stdin {"id": ID, "to": FOLDER, "since": TURN}   one session: its whole talk goes to FOLDER/ID, and {"parts": [[name, text]], ..} is what the agent reads. The name "@" stands for the person
It runs on the python3 of the machine, 3.9 on macOS."""
import base64, datetime, glob, importlib.util, json, os, sys

MOST = 120_000  # letters that an agent reads of a session, some 40,000 tokens
HIS = 0.7  # the part of them that his words may take before the older ones are cut
ONE = 6_000  # what one message may take: more is a paste
SHORT, LONG = 200, 600


HERE = os.path.dirname(os.path.abspath(__file__))


def readers():
  for path in sorted(glob.glob(os.path.join(HERE, "sessions", "*.py"))):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield module


def clock(at):
  try: return datetime.datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")
  except ValueError: return ""


def first(text, most): text = " ".join(str(text).split()); return text if len(text) <= most else text[:most].rstrip() + "…"
def many(n, word): return "%d %s" % (n, word if n == 1 else word + "s")
def near(path, folder): return os.path.relpath(path, folder) if folder and path.startswith(folder + os.sep) else path


def brief(turn, folder):
  """What a tool did, in a line."""
  given = turn["input"]
  said = given.get("file_path") or given.get("notebook_path") or given.get("command") or given.get("description") or given.get("pattern") or given.get("query") or given.get("url") or next((one for one in given.values() if isinstance(one, str)), "")
  return "%s %s%s" % (turn["name"], first(near(str(said), folder), 160), " [failed]" if turn["failed"] else " [no result]" if turn["output"] is None else "")


def written(name, turns, to, title, program, folder):
  """Write a talk with all that it holds, and give each turn the lines at which it stands there."""
  lines, about = ["# " + title, ""], {"him": "him", "agent": program, "note": program + " tells", "summary": "summary of what was before, by " + program, "asker": "the agent that asked"}
  for n, turn in enumerate(turns, 1):
    turn["lo"] = len(lines) + 1
    if turn["who"] == "tool":
      lines.append("- " + brief(turn, folder))
      given, gave = json.dumps(turn["input"], ensure_ascii=False, indent=1), turn["output"] or ""
      if len(given) > LONG or len(gave) > LONG:
        file = "%s-%d.txt" % (name, n)
        with open(os.path.join(to, "outputs", file), "w", encoding="utf-8", errors="replace") as out: out.write("%s\n\n%s" % ("\n".join("%s: %s" % one for one in turn["input"].items()), gave))
        lines.append("  all of it, %s letters: outputs/%s" % (format(len(given) + len(gave), ","), file))
      elif gave: lines += ["  " + line for line in gave.split("\n")]
    else: lines += ["", "## %s, %s" % (about[turn["who"]], clock(turn["at"])), "", *turn["text"].split("\n")]
    for i, (kind, data) in enumerate(turn["images"], 1):
      file = "%s-%d-%d.%s" % (name, n, i, kind.rpartition("/")[2] or "png")
      try:
        with open(os.path.join(to, "images", file), "wb") as out: out.write(base64.b64decode(data))
      except ValueError: continue
      turn.setdefault("shown", []).append(os.path.join(to, "images", file))
      lines.append("![](images/%s)" % file)
    turn["hi"] = len(lines)
  with open(os.path.join(to, name + ".md"), "w", encoding="utf-8", errors="replace") as out: out.write("\n".join(lines) + "\n")


def did(turns, folder):
  """What the tools between two messages did, in one line."""
  tools = [one for one in turns if one["who"] == "tool"]
  files = list(dict.fromkeys(near(path, folder) for one in tools for path in one["files"]))
  ran = [one for one in tools if one["name"] == "Bash"]
  asked = [first(one["input"].get("description") or one["input"].get("prompt") or "", 80) for one in tools if one["name"] in ("Agent", "Task")]
  rest = len(tools) - len(ran) - len(asked) - sum(bool(one["files"]) for one in tools if one["name"] != "Bash")
  said = ["changed " + ", ".join(files[:12]) + " and %d more" % (len(files) - 12) * (len(files) > 12)] * bool(files)
  if ran: said.append("ran %s, the last: %s" % (many(len(ran), "command"), "; ".join("`%s`%s" % (first(one["input"].get("command", ""), 100), " (failed)" * one["failed"]) for one in ran[-3:])))
  if asked: said.append("asked an agent: " + "; ".join(asked[:6]))
  if rest > 0: said.append(many(rest, "other look"))
  return ". ".join(one[0].upper() + one[1:] for one in said)


def items(turns, folder):
  """His messages one by one, and all that came between two of them as one."""
  out = []
  for turn in turns:
    if turn["who"] in ("him", "summary"): out.append({"who": turn["who"], "text": "\n".join([turn["text"], *("[image: %s]" % path for path in turn.get("shown", []))]).strip(), "lo": turn["lo"], "hi": turn["hi"]})
    else:
      if not out or out[-1]["who"] != "agent": out.append({"who": "agent", "turns": [], "lo": turn["lo"]})
      out[-1]["turns"].append(turn)
      out[-1]["hi"] = turn["hi"]
  for one in out:
    if one["who"] != "agent": continue
    said = [turn["text"] for turn in one["turns"] if turn["who"] != "tool"]
    one["last"], one["work"] = said[-1] if said else "", did(one["turns"], folder)
    one["said"] = "\n\n".join(said)
    one["text"] = "\n\n".join(filter(None, [one["said"], "[%s. talk.md:%d-%d]" % (one["work"], one["lo"], one["hi"]) if one["work"] else ""]))
  return out


def cut(one, most):
  """A text with its two ends, and where the rest stands."""
  text = one["text"]
  if len(text) <= most: return text
  tail = most // 4 if most >= 1500 else 0
  return "%s\n[%s letters more: talk.md:%d-%d]%s" % (text[:most - tail], format(len(text) - most, ","), one["lo"], one["hi"], "\n" + text[-tail:] if tail else "")


def fitted(those, most):
  """What an agent reads of a session, as [who, text]: his words first, then what was said, from the end back. When something of it is cut, the newest summary stands whole at its place."""
  talk = [one for one in those if one["who"] != "summary"]
  if sum(len(one["text"]) for one in talk) <= most and all(len(one["text"]) <= ONE for one in talk if one["who"] == "him"): return [[one["who"], one["text"]] for one in talk]
  summary = next((one for one in reversed(those) if one["who"] == "summary"), None)
  if summary: summary["shown"] = cut(summary, 30_000); most -= len(summary["shown"])
  mine, said = [one for one in talk if one["who"] == "him"], [one for one in talk if one["who"] == "agent"]
  for one in mine: one["shown"] = cut(one, ONE)
  total = sum(len(one["shown"]) for one in mine)
  for less in 1_500, 500, SHORT:
    for one in mine[:-3]:
      if total <= most * HIS: break
      total -= len(one["shown"]); one["shown"] = cut(one, less); total += len(one["shown"])
  left = most - total
  few = min(SHORT, max(0, left // 2 // max(1, len(said)) - 40))
  for one in said: one["shown"] = "%s [talk.md:%d-%d]" % (first(one["last"] or one["work"], few) if few > 30 else "", one["lo"], one["hi"]); left -= len(one["shown"])
  for one in reversed(said):
    whole = [one["text"], "[before this: talk.md:%d-%d]\n%s" % (one["lo"], one["hi"], one["text"][-ONE:])]
    fits = next((text for text in whole if len(text) - len(one["shown"]) <= left), None)
    if fits is None: break
    left -= len(fits) - len(one["shown"]); one["shown"] = fits
    if fits is not whole[0] and left < ONE: break
  return [[one["who"], one["shown"].strip()] for one in those if one is summary or one["who"] != "summary"]


def taken(reader, one, to, since, most=MOST):
  held, program = reader.held(one["path"]), reader.NAME
  turns, folder, to = held["turns"], held["folder"], os.path.join(to, one["id"])
  if not any(turn["who"] == "him" for turn in turns): return {"why": "Nobody said anything in this session"}
  os.umask(0o077)  # a talk can hold a key
  for name in "outputs", "images": os.makedirs(os.path.join(to, name), exist_ok=True)
  written("talk", turns, to, one["title"], program, folder)
  for each in held["agents"]: written(each["name"], each["turns"], to, each.get("about") or each["name"], program, folder)
  at = next((n for n in range(len(turns), 0, -1) if turns[n - 1]["id"] == since), 0) if since else 0
  new = turns[at:]
  if not new: return {"why": "Nothing new was said in it since you took it over"}
  files = {}
  for turn in turns:
    for path in turn["files"] if turn["who"] == "tool" else (): files[near(path, folder)] = files.get(near(path, folder), 0) + 1
  talk, began, ended = os.path.join(to, "talk.md"), clock(new[0]["at"]), clock(new[-1]["at"])
  head = ("This session went on in %s after you took it over: what is new, from %s to %s." if at else "You take over a session of %s, from %s to %s, and go on with its work as if it had been yours.") % (program, began, ended)
  parts = [["from " + program, "\n".join(filter(None, [
    "%s Its title: %s" % (head, one["title"]), "It worked in %s%s." % (folder, " on the branch " + held["branch"] if held["branch"] else ""),
    "What a person said there comes in his name, and what %s said and did in its own. Its tools, such as Edit and Bash, are not yours: do the same with your own verbs. Files and branches can have changed since, so look before you build on them." % program,
    "All of it, with each output, stands in %s. A place such as talk.md:12-40 names lines there: await read(%r, span(12, 40)), or grep(\"word\", 2)." % (to, talk),
    "What each agent did that it asked: " + ", ".join("%s.md%s" % (each["name"], " (%s)" % first(each["about"], 60) if each.get("about") else "") for each in held["agents"][:40]) if held["agents"] else ""]))]]
  parts += [["@" if who == "him" else program + (", its summary of what was before" if who == "summary" else ""), text] for who, text in fitted(items(new, folder), most)]
  last = next(turn for turn in reversed(turns) if turn["who"] in ("him", "agent"))
  cut_off = [brief(turn, folder) for turn in turns[-20:] if turn["who"] == "tool" and turn["output"] is None]
  parts.append(["from " + program, "\n".join(filter(None, ["Here that session ends, and you go on.",
    "Files that it changed: " + ", ".join(list(files)[:60]) + (" and %d more" % (len(files) - 60) if len(files) > 60 else "") if files else "It changed no file.",
    "Tasks that it left open:\n" + "\n".join("- " + first(words, 300) for words in held["tasks"][:40]) if held["tasks"] else "",
    "It had these at work in the background, and nothing told their end: " + "; ".join(first(words, 160) for words in held["runs"][:20]) if held["runs"] else "",
    "It was cut in the middle of: " + "; ".join(cut_off) if cut_off else "",
    "His last message has no answer there." if last["who"] == "him" else ""]))])
  said = next((turn["text"] for turn in reversed(turns) if turn["who"] == "agent"), "")
  return {"parts": parts, "program": program, "id": one["id"], "title": one["title"], "last": turns[-1]["id"], "talk": talk, "began": began, "ended": ended, "again": bool(at), "said": said,
    "his": sum(turn["who"] == "him" for turn in new), "files": len(files), "open": len(held["tasks"]), "waits": last["who"] == "him"}


def main(asks):
  id, here = asks.get("id", ""), os.path.realpath(".")
  found = [(reader, one) for reader in readers() for one in reader.listed(here, asks.get("most", 50), id)]
  if not id: return {"sessions": sorted([{**one, "program": reader.NAME} for reader, one in found], key=lambda one: -one["when"])}
  if len(found) != 1: return {"why": "%s session of this folder begins with %s" % ("More than one" if found else "No", id)}
  return taken(*found[0], os.path.realpath(os.path.expandvars(asks["to"])), asks.get("since", ""))


if __name__ == "__main__":
  try: got = main(json.load(sys.stdin))
  except (OSError, ValueError) as no: got = {"why": "%s: %s" % (type(no).__name__, no)}
  print(json.dumps(got))
