"""doctor: for a person whose furb does not work as it should: say("/doctor", about="/") opens the list of what is wrong, with one press for each repair."""

# What follows is in no text that you read at your start.
COMMANDS = {"mend_setting": ""}
WORDS = {"mend_setting": {"key": "", "file": "file"}}
import tomllib

def _path(line):
  """The names that lead to a table or to a value, as its line writes them, in quotes or not."""
  at, path = tomllib.loads(line), []
  while isinstance(at, dict) and at: name, at = next(iter(at.items())); path.append(name); at = at[0] if isinstance(at, list) and at else at
  return path

def _parts(text):
  """Each table and each value of a file as (its names, its first line, its last), as a person wrote them."""
  rows, table, n = text.split("\n"), [], 0
  while n < len(rows):
    line = rows[n].strip()
    if not line or line[0] == "#": n += 1; continue
    if line[0] == "[": table = _path(rows[n]); yield table, n, n; n += 1; continue
    for last in range(n, len(rows)):
      try: tomllib.loads("\n".join(rows[n:last + 1])); break
      except tomllib.TOMLDecodeError: continue
    name = re.match(r"""\s*(?:"(?:[^"\\]|\\.)*"|'[^']*'|[^"'=])+=""", rows[n])
    yield [*table, *_path(name[0] + " 0")], n, last
    n = last + 1

def _own(path): return path[2:] if path[:1] == ["project"] else path  # the part of a file for one folder

def _without(at, key, top=True):
  """What a file says with all that stands at a key taken away."""
  if not isinstance(at, dict): return at
  got = {name: _without(one, key[1:] if [name] == key[:1] else [], False) if name != "project" or not top else {folder: left for folder, part in one.items() if (left := _without(part, key, False)) != {}} for name, one in at.items() if [name] != key}
  return {name: one for name, one in got.items() if one != {}}

async def mend_setting(key, file):
  """Make a setting that furb does not know into a comment, so that nothing of the file is lost, as mend_setting("kits.skins", "~/.config/furb/furb.toml"). A part, such as a kit that is gone, takes all of its settings along."""
  text = await read(file)
  want = key.split(".")
  try: was, those = tomllib.loads(text), [(first, last) for path, first, last in _parts(text) if _own(path)[:len(want)] == want]
  except tomllib.TOMLDecodeError as no: raise Refused(f"{file} cannot be read at all: {no}. Mend that line first") from None
  if not those: raise Refused(f"{key} stands nowhere in {file}")
  lines = {n for first, last in those for n in range(first, last + 1)}
  new = "\n".join("# " + row if n in lines and row.strip() else row for n, row in enumerate(text.split("\n")))
  try: now = tomllib.loads(new)
  except tomllib.TOMLDecodeError: now = None
  if now is None or _without(now, []) != _without(was, want): raise Refused(f"{key} stands in {file}:{those[0][0] + 1} together with other settings, so take it out by hand")
  await write(text.replace(text, new))
  await reload()
  return f"{key} is a comment in {file} now, at line {', '.join(str(first + 1) for first, _ in those)}"
