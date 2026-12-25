"""The rule files of a folder, and which files are no more as an agent knows them."""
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

def now(cwd, wrote, names, known):
  """{path: text} of the rules here and in wrote, and of each known file, where the text is new, and the paths of the rules below."""
  home, here, seen, below, end = os.path.expanduser("~"), os.path.abspath(os.path.expanduser(cwd)), set(), [], time.time() + 3
  above = [here]
  while above[0] != os.path.dirname(above[0]): above.insert(0, os.path.dirname(above[0]))
  paths = ["~/.agents/AGENTS.md", "~/.claude/CLAUDE.md", "~/.codex/AGENTS.md"] + [os.path.join(one, name).replace(home + "/", "~/", 1) for one in above for name in names] + wrote
  rules = {path: whole(path, seen) for path in paths}
  for at, folders, files in os.walk(here):
    rest = os.path.relpath(at, here)
    deep = 0 if rest == "." else rest.count("/") + 1
    if deep: below += [os.path.normpath(os.path.join(cwd, rest, name)) for name in names if name in files]
    folders[:] = sorted(one for one in folders if one[0] != "." and one not in ("node_modules", "target", "vendor", "dist", "build")) if deep < 4 and time.time() < end else []
  full = lambda path: os.path.abspath(os.path.expanduser(path))
  texts = {path: read(path) for path in known if full(path) not in map(full, rules) and os.path.isfile(full(path))}
  new = {path: text for path, text in {**rules, **texts}.items() if (text or path in texts) and hashlib.sha256(text.encode()).hexdigest() != known.get(path)}
  return new, [path for path in below if path not in wrote][:80]
