"""The rule files of a folder, and which known files changed."""
import hashlib, os, re, time

def read(path):
  try:
    with open(os.path.expanduser(path), encoding="utf-8", errors="replace") as file: return file.read()
  except OSError: return ""

def whole(path, seen):
  """A rule file with what it imports as @path. Each text comes once."""
  text = read(path).strip()
  if not text or text in seen: return ""
  seen.add(text)
  names = re.findall(r"(?m)(?:^|\s)@([\w~./-]*\w)", re.sub(r"(?s)```.*?```|`[^`\n]*`", "", text))
  more = [whole(one if one[0] in "~/" else os.path.join(os.path.dirname(path), one), seen) for one in names]
  return "\n\n".join(filter(None, [text if re.sub(r"@\S+|\s", "", text) else "", *more]))

def now(cwd, wrote, names, rules, files):
  """What is new to an agent that has these digests: {path: [text, whether it has read or written that]} of the rules here, in wrote and of before, {path: text} of its files, then the rules below, and where home and the session stand."""
  full, place = lambda path: os.path.abspath(os.path.expanduser(path)), lambda path: os.path.realpath(os.path.expanduser(path))
  digest = lambda text: hashlib.sha256(text.encode()).hexdigest()
  here, seen, below, end = full(cwd), set(), [], time.time() + 3
  above = [here]
  while above[0] != os.path.dirname(above[0]): above.insert(0, os.path.dirname(above[0]))
  at, had = {}, {}  # each file once, whatever names it has
  for path in ["~/.agents/AGENTS.md", "~/.claude/CLAUDE.md", "~/.codex/AGENTS.md", *(os.path.join(one, name) for one in above for name in names), *wrote, *rules]: at.setdefault(place(path), full(path))
  for path in files: had.setdefault(place(path), []).append(path)
  texts, known = {path: whole(path, seen) for path in at.values()}, {full(path): one for path, one in rules.items()}
  new = {path: [text, digest(read(path)) in [files[name] for name in had.get(place(path), [])]] for path, text in texts.items() if digest(text) != known.get(path, digest(""))}
  now = {those[-1]: (read(one), {files[name] for name in those}) for one, those in had.items() if one not in at and os.path.isfile(one)}
  for one, folders, found in os.walk(here):
    rest = os.path.relpath(one, here)
    deep = 0 if rest == "." else rest.count("/") + 1
    if deep: below += [os.path.join(one, name) for name in names if name in found]
    folders[:] = sorted(name for name in folders if name[0] != "." and name not in ("node_modules", "target", "vendor", "dist", "build")) if deep < 4 and time.time() < end else []
  return new, {path: text for path, (text, those) in now.items() if digest(text) not in those}, [path for path in below if place(path) not in at][:80], os.path.expanduser("~"), os.getcwd()
