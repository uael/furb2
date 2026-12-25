"""The sessions of Claude Code, which keeps each as JSON lines below ~/.claude/projects. This file alone knows their form, that of 2.1 and the older ones. It only reads.

The reader of another program is one file more in this folder, with the same three names:
NAME          the program, as a person calls it
listed(folder, most, id)   its sessions in a folder, the newest first: {id, path, title, last, when, size}. last is what the person said last there
held(path)    one session whole: {id, folder, branch, title, turns, agents: [{name, turns}], tasks: [words], runs: [words]}
A turn is {who, id, at, text, images: [[type, base64]]}. who is "him", "agent", "note" for what the program tells, "summary" for a past that a model made short, or "tool", which also has name, input, output, failed and files, those that it changed."""
import glob, json, os, re

NAME = "Claude Code"
HEAD, TAIL = 1 << 16, 1 << 18  # a session holds up to 223 MB, so the list reads its two ends
TRIED = 500  # a program that runs Claude Code leaves thousands of its own in one folder
KINDS = "user", "assistant", "system", "attachment"
NOT_HIS = "<task-notification", "<local-command-", "<command-", "<system-reminder", "<bash-", "[Request interrupted", "Caveat: The messages below"
CHANGES = {"Edit": "file_path", "MultiEdit": "file_path", "Write": "file_path", "NotebookEdit": "notebook_path"}


def top(): return os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "projects")
def coded(path): return re.sub(r"[^A-Za-z0-9]", "-", path)
def part(those, key): got = those.get(key) if isinstance(those, dict) else None; return got if isinstance(got, dict) else {}


def rowed(line):
  """A row, and {} for a line that is none, as the last one of a session in use can be."""
  try: row = json.loads(line)
  except ValueError: return {}
  return row if isinstance(row, dict) else {}


def plain(content):
  """The text and the images of a content."""
  if isinstance(content, str): return content, []
  blocks = [one for one in content or [] if isinstance(one, dict)]
  return "\n".join(one.get("text") or "" for one in blocks if one.get("type") == "text"), [[part(one, "source").get("media_type", ""), part(one, "source")["data"]] for one in blocks if one.get("type") == "image" and part(one, "source").get("data")]


def results(row):
  content = part(row, "message").get("content")
  return [one for one in content if isinstance(one, dict) and one.get("type") == "tool_result"] if isinstance(content, list) else []


def his(row):
  """What the person said by this row, as text and images. A program writes most rows of the type user."""
  none = "", []
  if row.get("type") == "attachment":  # what he sent while the agent worked
    one = part(row, "attachment")
    return plain(one.get("prompt")) if one.get("type") == "queued_command" and one.get("commandMode", "prompt") == "prompt" and not one.get("isMeta") and part(one, "origin").get("kind", "human") == "human" else none
  if row.get("type") != "user" or row.get("isCompactSummary"): return none
  if results(row):
    answers = part(row.get("toolUseResult"), "answers")
    if answers: return "\n".join("%s\n→ %s" % (asked, said if isinstance(said, str) else ", ".join(map(str, said)) if isinstance(said, list) else said) for asked, said in answers.items()), []
    return "\n".join(filter(None, (plain(one.get("content"))[0].partition("the user said:")[2].strip() for one in results(row) if one.get("is_error")))), []
  if row.get("isMeta") or part(row, "origin").get("kind", "human") != "human" or row.get("promptSource") == "system" or row.get("turnOrigin") in ("peer", "task_notification", "scheduled"): return none
  text, images = plain(part(row, "message").get("content"))
  if name := re.search(r"<command-name>\s*(.*?)\s*</command-name>", text, re.S) if text.lstrip()[:9] == "<command-" else None:
    words = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
    return ("/" + name[1].lstrip("/") + " " + (words[1] if words else "")).strip(), images
  if shell := re.match(r"\s*<bash-input>(.*?)</bash-input>", text, re.S): return "! " + shell[1], images
  if text.lstrip().startswith(NOT_HIS): return none
  return re.sub(r"<system-reminder>.*?</system-reminder>", "", text, flags=re.S).strip(), images


def listed(folder, most=50, id=""):
  names = {coded(folder), coded(os.path.realpath(folder))}
  those = [path for name in names for path in glob.glob(os.path.join(glob.escape(top()), name[:200] + "*" * (len(name) > 200), glob.escape(id) + "*.jsonl"))]
  found, stands = [], []
  for path in those:
    try: stands.append((os.stat(path), path))
    except OSError: pass  # it went meanwhile
  for stat, path in sorted(stands, key=lambda one: -one[0].st_mtime)[:TRIED]:
    if len(found) == most: break
    size, when = stat.st_size, stat.st_mtime
    try: file = open(path, "rb")
    except OSError: continue
    with file:
      head = file.read(HEAD)
      if b'"entrypoint":"sdk-' in head: continue  # a program began it, and no person
      file.seek(max(len(head), size - TAIL))
      tail = file.read()
    rows = [row for row in map(rowed, (head + b"\n" * (size > HEAD + TAIL) + tail).splitlines()) if row]
    at = next((row["cwd"] for row in rows if row.get("cwd")), folder)
    if coded(at) in names and os.path.realpath(at) != os.path.realpath(folder): continue  # a-b and a/b have one name there
    last = lambda kind, key: next((row[key] for row in reversed(rows) if row.get("type") == kind and row.get(key)), "")
    said = [text for row in rows if not row.get("isSidechain") for text in his(row)[:1] if text]
    prompt = last("last-prompt", "lastPrompt") or (said or [""])[-1]
    title = last("custom-title", "customTitle") or last("ai-title", "aiTitle") or (said or [prompt])[0]
    if title: found.append({"id": os.path.basename(path)[:-6], "path": path, "title": " ".join(title.split())[:120], "last": " ".join(prompt.split())[:300], "when": when, "size": size})
  return found


def way(path):
  """Where the rows stand that led to the last one, and those of each agent that an older version wrote into the same file. What he left by going back is on no such way."""
  rows, order, roots, asides, at = {}, [], {}, {}, 0
  with open(path, "rb") as file:
    for line in file:
      row, here, at = rowed(line), at, at + len(line)
      id = row.get("uuid")
      if not id or id in rows or id in roots or row.get("type") not in KINDS: continue
      if row.get("isSidechain"):
        roots[id] = roots.get(row.get("parentUuid"), id)
        asides.setdefault(roots[id], []).append(here)
        continue
      rows[id] = here, row.get("parentUuid") or row.get("logicalParentUuid"), row["type"] == "assistant" and part(row, "message").get("id"), bool(results(row)) and row.get("sourceToolAssistantUUID", ""), len(order)
      order.append(id)
  on, id = set(), order[-1] if order else None
  while id and id not in on:
    on.add(id)
    before = rows[id][1]
    id = before if before in rows or not before else order[rows[id][4] - 1] if rows[id][4] else None  # one whose row before is in another file goes on with what stands above it
  replies = {rows[id][2] for id in on} - {False, None}
  on |= {id for id in order if rows[id][2] in replies}  # tools that ran side by side stand beside the way, with what they gave
  on |= {id for id in order if rows[id][3] is not False and (rows[id][3] in on or rows[id][1] in on)}
  return [rows[id][0] for id in order if id in on], list(asides.values())


def at_(path, places):
  with open(path, "rb") as file:
    for place in places:
      file.seek(place)
      yield rowed(file.readline())


def stored(text, folder):
  """An output that was too long for the row stands in a file beside the session."""
  for path in re.findall(r"/[^\s\"']*/tool-results/[\w.-]+", text[:2000]) if "/tool-results/" in text[:2000] else ():  # its place stands at the beginning
    if os.path.realpath(path).startswith(os.path.realpath(folder) + os.sep) and os.path.isfile(path):
      with open(path, encoding="utf-8", errors="replace") as file: return file.read()
  return text


def changed(turn, result):
  if turn["failed"]: return []
  one = part(result, "bashEditDiff")
  those = [turn["input"].get(CHANGES[turn["name"]])] if turn["name"] in CHANGES else [each for key in ("changedFiles", "createdFiles", "files") for each in (one.get(key) if isinstance(one.get(key), list) else [])]
  return list(dict.fromkeys(filter(None, (each if isinstance(each, str) else part({"it": each}, "it").get("filePath") or part({"it": each}, "it").get("path") for each in those))))


def turned(rows, folder):
  """The turns of these rows, the tasks that stand open, and what still ran at the end."""
  turns, calls, queued, seen, tasks, runs = [], {}, [], set(), {}, {}
  for row in rows:
    kind, base = row.get("type"), {"id": row.get("uuid"), "at": row.get("timestamp") or "", "images": []}
    seen.add(row.get("uuid"))
    if kind == "assistant":
      content = part(row, "message").get("content")
      for one in [{"type": "text", "text": content}] if isinstance(content, str) else content or []:
        if one.get("type") == "text" and (one.get("text") or "").strip(): turns.append({**base, "who": "note" if row.get("isApiErrorMessage") else "agent", "text": one["text"].strip()})
        if one.get("type") != "tool_use": continue
        given = part(one, "input")
        calls[one.get("id")] = turn = {**base, "who": "tool", "name": one.get("name") or "?", "input": given, "text": "", "output": None, "failed": False, "files": []}
        turns.append(turn)
        if turn["name"] == "ExitPlanMode" and given.get("plan"): turns.append({**base, "who": "agent", "text": "Plan:\n" + str(given["plan"])})
        if turn["name"] == "TodoWrite": tasks = {n: [str(each.get("content")), each.get("status")] for n, each in enumerate(given.get("todos") or []) if isinstance(each, dict)}
        if turn["name"] == "TaskUpdate" and str(given.get("taskId")) in tasks: tasks[str(given["taskId"])][1] = given.get("status") or tasks[str(given["taskId"])][1]
        for key in "shell_id", "task_id": runs.pop(given.get(key) if turn["name"] in ("KillShell", "KillBash", "TaskStop") else None, None)
      continue
    if kind not in ("user", "attachment"): continue
    result = row.get("toolUseResult")
    for one in results(row):
      turn = calls.get(one.get("tool_use_id"))
      if not turn: continue
      said, turn["images"] = plain(one.get("content"))
      turn.update(output=stored(said, folder), failed=bool(one.get("is_error")))
      turn["files"] = changed(turn, result)
      if turn["name"] == "TaskCreate" and (id := part(result, "task").get("id")): tasks[str(id)] = [str(turn["input"].get("subject")), "pending"]
      if id := part({"it": result}, "it").get("backgroundTaskId") or (part({"it": result}, "it").get("status") == "async_launched" and result.get("agentId")): runs[id] = str(turn["input"].get("description") or turn["input"].get("command") or turn["name"])
    text = plain(part(row, "message").get("content") if kind == "user" else part(row, "attachment").get("prompt"))[0]
    for id in re.findall(r"<task-id>(.*?)</task-id>", text) if "<task-notification" in text else (): runs.pop(id, None)
    if row.get("isCompactSummary"): turns.append({**base, "who": "summary", "text": text}); continue
    said, images = his(row)
    if kind == "attachment":
      if part(row, "attachment").get("source_uuid") in seen: continue
      queued.append(said)
    elif row.get("promptSource") == "queued" and said in queued: queued.remove(said); continue
    if said or images: turns.append({**base, "who": "him", "text": said, "images": images})
    elif text.startswith("[Request interrupted"): turns.append({**base, "who": "note", "text": "He stopped it here."})
  return turns, [words for words, state in tasks.values() if state not in ("completed", "deleted", "cancelled")], list(runs.values())


def held(path):
  folder, (main, asides) = path[:-6], way(path)
  about, turns_of = {}, lambda places: turned(at_(path, places), folder)
  def looked():
    for row in at_(path, main):
      about.update({key: row[key] for key in ("cwd", "gitBranch", "sessionId") if row.get(key)})
      yield row
  turns, tasks, runs = turned(looked(), folder)
  agents = [{"name": "aside-%d" % n, "turns": turns_of(places)[0]} for n, places in enumerate(asides, 1)]
  for one in sorted(glob.glob(os.path.join(glob.escape(folder), "subagents", "**", "agent-*.jsonl"), recursive=True)):
    try:
      with open(one[:-6] + ".meta.json", encoding="utf-8") as file: meta = json.load(file)
    except (OSError, ValueError): meta = {}
    with open(one, "rb") as file: agents.append({"name": os.path.basename(one)[:-6], "about": str(part({"it": meta}, "it").get("description") or ""), "turns": turned(map(rowed, file), folder)[0]})
  for one in agents:
    for turn in one["turns"]: turn["who"] = "asker" if turn["who"] == "him" else turn["who"]
  return {"id": os.path.basename(folder), "folder": about.get("cwd", ""), "branch": about.get("gitBranch", ""), "turns": turns, "agents": agents, "tasks": tasks, "runs": runs}
