"""A made-up session of Claude Code in the form that 2.1 writes, for the checks of this kit: each row has the fields that a real one has. No word of it is of anybody."""
import datetime, json, os, re, uuid


class Talk:
  """The rows of one session. Each hangs on the last one, unless it is said on which."""
  def __init__(self, folder, id="3f2a0000-0000-4000-8000-000000000001", entrypoint="cli", began=1766570400):
    self.folder, self.id, self.entrypoint, self.at, self.rows, self.last, self.n = folder, id, entrypoint, began, [{"type": "mode", "mode": "normal", "sessionId": id}], None, 0

  def row(self, kind, parent="", **more):
    self.n += 1; self.at += 60
    one = {"parentUuid": self.last if parent == "" else parent, "isSidechain": False, "type": kind, "uuid": str(uuid.UUID(int=self.n)), "timestamp": datetime.datetime.fromtimestamp(self.at, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
      "userType": "external", "entrypoint": self.entrypoint, "cwd": self.folder, "sessionId": self.id, "version": "2.1.35", "gitBranch": "main", **more}
    self.rows.append(one)
    self.last = one["uuid"]
    return one["uuid"]

  def him(self, text, **more): return self.row("user", **{"message": {"role": "user", "content": text}, "promptSource": "typed", "origin": {"kind": "human"}, **more})
  def program(self, text, **more): return self.row("user", **{"message": {"role": "user", "content": text}, **more})
  def assistant(self, *blocks, message="", **more): return self.row("assistant", message={"id": message or "msg_%d" % self.n, "role": "assistant", "type": "message", "model": "claude", "content": [*blocks]}, **more)
  def says(self, text, **more): return self.assistant({"type": "text", "text": text}, **more)

  def begins(self, name, input, message="", **more):
    """A tool that begins, by the id of its call and that of its row."""
    id = "toolu_%d" % self.n
    return id, self.assistant({"type": "tool_use", "id": id, "name": name, "input": input}, message=message, **more)

  def ends(self, call, output, result=None, error=False, **more):
    id, row = call
    return self.row("user", **{"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": id, "content": output, "is_error": error}]}, "toolUseResult": result if result is not None else {"stdout": output}, "sourceToolAssistantUUID": row, **more})

  def uses(self, name, input, output="ok", result=None, error=False): return self.ends(self.begins(name, input), output, result, error)

  def told(self, kind, **said): self.rows.append({"type": kind, **said, "sessionId": self.id})

  def cut(self, summary):
    """A compaction: its boundary has no parent, and names the row before it in a field of its own."""
    self.row("system", None, subtype="compact_boundary", logicalParentUuid=self.last, content="Conversation compacted", level="info", compactMetadata={"trigger": "auto", "preTokens": 170000})
    self.program(summary, isCompactSummary=True, isVisibleInTranscriptOnly=True)

  def write(self, top):
    """Write it below the folder of Claude Code, for its path."""
    path = os.path.join(top, "projects", re.sub("[^A-Za-z0-9]", "-", self.folder), self.id + ".jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as out: out.write("".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in self.rows))
    return path


def ledger(folder, fact="The invoices are numbered from 7301 on.", **more):
  """An hour of work on a small program, with a fact in its middle and a task left open."""
  t = Talk(folder, **more)
  t.him("Write a program that adds up my invoices.")
  t.uses("Write", {"file_path": folder + "/sum.py", "content": "print(sum(range(3)))\n"}, result={"type": "create", "filePath": folder + "/sum.py"})
  t.says("It stands in sum.py and adds up the lines of a file.")
  t.him("Good. " + fact)
  t.says("Noted. I check the numbers of a file against that.")
  t.him("Now read the file of March.")
  t.uses("Bash", {"command": "python3 sum.py march.csv", "description": "Adds up March"}, "Traceback: march.csv has no header", error=True)
  t.uses("TodoWrite", {"todos": [{"content": "Add up a file", "status": "completed"}, {"content": "Read a file with no header", "status": "in_progress"}]})
  t.says("March has no header, so its first line was taken for one. I have not repaired that yet.")
  t.told("ai-title", aiTitle="Add up the invoices")
  t.told("last-prompt", lastPrompt="Now read the file of March.", leafUuid=t.last)
  return t
