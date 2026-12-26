"""The bounds of furb, and how each is counted. main alone moves what stands here, by the word of the owner of furb, and git takes a change of this file only by itself. Within it main weighs a size again in given.toml, by his word.
What is counted is what git holds, so a file that is moved, renamed or split is counted where it lands, and one that fits no area takes from the reserve.

bounds.py                what each area holds now, with the files that are not committed yet
bounds.py --commit       what is about to be committed, as check/hooks/pre-commit asks: a commit that adds above a bound is refused, one that takes away never
bounds.py --range A..B   each commit of a push, as GitHub asks
bounds.py --kits [DIR ..]  each kit with a repository of its own, by the same count: those beside this tree, or these. Its license is left out"""
# /// script
# requires-python = ">=3.11"
# dependencies = ["tiktoken", "python-minifier==3.4.0"]
# ///
import ast, collections, functools, pathlib, python_minifier, re, subprocess, sys, tiktoken, tomllib

TOKENS, LINES = 1_000_000, 25_000  # every file of the repository, and all code that ships, its kits too
ENGINE, KERNEL, KIT, OUTER = 4_000, 2_300, 1_000, 6_000  # tokens: crates/furb-agent/text whole and each other Python of furb-agent, both minified, what an agent reads of one kit, and the most that main may give the engine
AREAS = {  # tokens of all files with their tests, lines that ship, and whose files these are: the first pattern that fits takes a file
  "texts": (300_000, 0, r"(.*/)?(AGENTS|CLAUDE)\.md$|README\.md$|docs/|\.agents/|kits/[^/]+/skills/"),
  "proofs": (200_000, 0, r"check/|\.github/"),
  "models": (30_000, 0, r"kits/(models|claude|codex|openai)/|kits/PROVIDER\.md$"),
  "tui": (130_000, 7_500, r"crates/furb-(client|tui)/|kits/[^/]+/window\.py$"),
  "engine": (25_000, 450, r"crates/furb-agent/(text/|interpreter/|needs\.md$|check\.py$)|kits/(agents|compact|memory|skills)/|kits/README\.md$"),
  "daemon": (160_000, 9_000, r"crates/|Cargo\.|\.cargo/|rust"),
}
OWN = 10_000  # tokens of a kit in a repository of its own. One whose whole power needs more says so in its kit.toml, as size = { tokens = 12000, why = ".." }
REST = "reserve"  # what no area has: main gives of it in check/given.toml, as [daemon] tokens = 5000, lines = 300, why = "..", and the wholes stay. A size: [sizes] kernel = 2400, why = ".."
ALONE = r"check/(bounds\.py$|hooks/|given\.toml$)"
CODE, TEST, WIDE = r".*\.(rs|py|js|ts|tsx|swift|kt|c|h|sh|html|css|sql)$", r"(.*/)?(check|tests|benches|skills)/(?!agent\.py|window\.py)|(.*/)?check\.py$", 140

code = tiktoken.get_encoding("o200k_base")
def git(*words, input=None): return subprocess.run(["git", *words], input=input, capture_output=True, check=True).stdout

def tree(rev=""):
  """Each file of a commit, or of what is about to be one, by its path."""
  rows = [row.split("\t", 1) for row in git(*(["ls-tree", "-rz", rev] if rev else ["ls-files", "-sz"])).decode().split("\0") if row]
  ids = {path: next(word for word in head.split() if len(word) >= 40) for head, path in rows}
  if parts := [path for head, path in rows if head.startswith("160000")]: sys.exit(f"REFUSED: {parts} is another repository, which nothing counts")
  got, at, files = git("cat-file", "--batch", input="\n".join(ids.values()).encode()), 0, {}
  for path in ids:
    end = got.index(b"\n", at)
    size = int(got[at:end].split()[-1])
    files[path], at = got[end + 1:end + 1 + size], end + size + 2
  return files

def lying(at="."):
  """Each file that git holds or would take, as it lies in a folder."""
  names = git("-C", at, "ls-files", "-coz", "--exclude-standard").decode().split("\0")
  return {path: file.read_bytes() for path in names if path and (file := pathlib.Path(at, path)).is_file()}

def ships(path, text):
  """The lines that ship: neither blank nor of a test. Comments count, and a line of more than 140 characters counts as often as it would fill 140."""
  if not re.match(CODE, path) or re.match(TEST, path): return 0
  total, test = 0, None
  for row in text.splitlines():
    pad = row[:len(row) - len(row.lstrip())]
    if test is None and path.endswith(".rs") and row.strip().startswith("#[cfg(test)]"): test = pad
    elif test is not None:
      if pad == test and re.search(r"^\s*\}|;\s*$", row): test = None
    elif row.strip(): total += -(-len(row) // WIDE)
  return total

def face(text):
  """What an agent reads of a kit: its docstring, and the head and the docstring of each def that has one."""
  def heads(node):
    for one in node.body:
      if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and one.name[0] != "_" and (says := ast.get_docstring(one)):
        one.body, one.decorator_list = [ast.Expr(ast.Constant(says)), *(heads(one) if isinstance(one, ast.ClassDef) else ())], []
        yield one
  try: whole = ast.parse(text)
  except SyntaxError: return text
  return ast.unparse(ast.Module([ast.Expr(ast.Constant(ast.get_docstring(whole) or "")), *heads(whole)], []))

@functools.cache
def small(text):
  """Python as a model reads the engine: minified, with each name and docstring."""
  try: return python_minifier.minify(text, remove_literal_statements=False, rename_globals=False, hoist_literals=False).strip()
  except SyntaxError: return text

@functools.cache
def measured(path, raw):
  """Its tokens, its lines that ship, the tokens that an agent reads of it, and its tokens when it is minified."""
  tokens = lambda text: len(code.encode_ordinary(text))
  try: text = raw.decode()
  except UnicodeDecodeError:
    size = 0 if re.search(r"\.(png|webp|jpe?g|gif|woff2)$", path) else len(raw) // 4  # nobody reads an image as text, and what decodes counts whatever its name says
    return size, 0, 0, size
  return tokens(text), ships(path, text), tokens(face(text)) if re.match(r"kits/[^/]+/agent\.py$", path) else 0, tokens(small(text)) if re.match(r"crates/furb-agent/.*\.py$", path) else tokens(text)

def held(files):
  """What each bound counts, file by file."""
  all_ = collections.defaultdict(dict)
  for path, raw in files.items():
    tokens, lines, read, least = measured(path, raw)
    if path.endswith(".min.py") and raw.decode().strip() == small(files.get(path[:-7] + ".py", b"").decode()): lines = least = 0  # made from the file beside it, which counts
    area = next((name for name, (*_, those) in AREAS.items() if re.match(those, path)), REST)
    all_["all, tokens"][path] = all_[f"{area}, tokens"][path] = tokens
    if lines: all_["all, lines"][path] = all_[f"{area if area in AREAS and AREAS[area][1] else REST}, lines"][path] = lines
    if read: all_[f"kit {path.split('/')[1]}, tokens that an agent reads"][path] = read
    if re.match(r"crates/furb-agent/text/(?!AGENTS\.md$)", path): all_["engine whole, tokens"][path] = least
    elif re.match(r"crates/furb-agent/.*\.py$", path) and not re.match(TEST, path): all_["kernel whole, tokens"][path] = least
  return all_

def bounds(files):
  given = tomllib.loads(files.get("check/given.toml", b"").decode())
  size = {"engine": ENGINE, "kernel": KERNEL, "kit": KIT} | (moved := given.pop("sizes", {}))
  if moved and not moved.get("why") or size["engine"] > OUTER: sys.exit(f"REFUSED: [sizes] of check/given.toml says why, and the engine has at most {OUTER:,} tokens")
  most = collections.defaultdict(lambda: size["kit"], {"all, tokens": TOKENS, "all, lines": LINES, "engine whole, tokens": size["engine"], "kernel whole, tokens": size["kernel"]})
  if strange := given.keys() - AREAS.keys(): sys.exit(f"REFUSED: check/given.toml names {strange}, and the areas are {[*AREAS]}")
  for at, (kind, whole) in enumerate((("tokens", TOKENS), ("lines", LINES))):
    for area, numbers in AREAS.items():
      if numbers[at] or kind in given.get(area, {}): most[f"{area}, {kind}"] = numbers[at] + given.get(area, {}).get(kind, 0)
    most[f"{REST}, {kind}"] = whole - sum(most[f"{area}, {kind}"] for area in AREAS if f"{area}, {kind}" in most)
  return most

def kits(folders):
  """Tells what each of these kits holds, and gives what is wrong."""
  if not folders: yield "no folder furb-NAME with a kit.toml stands beside this tree, so nothing was counted"
  for at in map(pathlib.Path, folders):
    name, files = at.resolve().name.removeprefix("furb-"), {path: raw for path, raw in lying(at).items() if path != "LICENSE"}
    if "kit.toml" not in files: yield f"{at} holds no kit"; continue
    own, (tokens, _, read, _) = tomllib.loads(files["kit.toml"].decode()).get("size", {}), map(sum, zip(*(measured(f"kits/{name}/{path}", raw) for path, raw in files.items())))
    most = own.get("tokens", OWN)
    print(f"{tokens:>9,} of {most:>7,}  {name}, tokens. An agent reads {read:,}" + f". {own.get('why')}" * bool(own))
    if own and not own.get("why"): yield f"{name}: size in its kit.toml says no why"
    if tokens > most: yield f"{name}: {tokens:,} of {most:,} tokens. Find a simpler idea, or say in its kit.toml which power needs more: size = {{ tokens = {-(-tokens // 500) * 500}, why = \"..\" }}"
    if read > KIT: yield f"{name}: an agent reads {read:,} of {KIT:,} tokens"

def judged(now, before):
  """Why this change is refused: each bound that it goes above, with the files that grew."""
  new, old, most, was = held(now), held(before), bounds(now), bounds(before)
  for name, parts in new.items():
    total = sum(parts.values())
    if total > most[name] and (total > sum(old[name].values()) or most[name] < was[name]):
      grew = sorted(((n - old[name].get(path, 0), path) for path, n in parts.items()), reverse=True)[:5]
      yield f"{name}: {total:,} of {most[name]:,}. It grew by " + ", ".join(f"{n} in {path}" for n, path in grew if n > 0) + ". Find a simpler idea, or tell main which power does not fit and what it costs"
  touched = {path for path in {*now, *before} if now.get(path) != before.get(path)}
  alone = {path for path in touched if re.match(ALONE, path)}
  if alone and touched - alone: yield f"{', '.join(sorted(alone))} may change only by itself, and here comes {', '.join(sorted(touched - alone)[:5])} too"

if __name__ == "__main__":
  match sys.argv[1:]:
    case ["--commit"]:
      now, before = tree(), tree("HEAD")
      faults = [*judged(now, before)]
    case ["--range", span]: faults = [f"{one[:9]} {why}" for one in git("rev-list", "--reverse", span).decode().split() for why in judged(tree(one), tree(f"{one}^"))]
    case ["--kits", *those]: faults = [*kits(those or sorted(one.parent for one in pathlib.Path(__file__).resolve().parents[2].glob("furb-*/kit.toml")))]
    case _:
      files = lying()
      most, faults = bounds(files), []
      for name, parts in sorted(held(files).items()):
        total = sum(parts.values())
        print(f"{total:>9,} of {most[name]:>7,}  {name}" + "  ABOVE" * (total > most[name]))
        faults += [name] * (total > most[name])
  if faults: sys.exit("REFUSED: " + "\nREFUSED: ".join(faults))
