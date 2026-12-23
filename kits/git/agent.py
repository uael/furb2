"""git: `await changes()` shows people what you changed, and their notes at its lines come to you. Also commit(message, paths) and pull_request(title, text)."""

# What follows is in no text that you read at your start. await read("furb:kits/git/agent.py", span()) shows it.
import shlex
_FOLDER = ".furb/git"
_PATH = f"{_FOLDER}/changes.diff"  # as in window.py

# An index of its own, so a new file is seen and nothing of git changes.
_DIFF = """top=$(git rev-parse --git-dir) || exit; own=$(mktemp); trap 'rm -f "$own" "$own.lock"' EXIT
cp "$(git rev-parse --git-path index)" "$own" 2>/dev/null || rm -f "$own"
export GIT_INDEX_FILE="$own"; git add -A -N . && git -c core.quotePath=off -c diff.noprefix=false -c diff.mnemonicPrefix=false diff --no-ext-diff --no-color {} -- ."""

async def _shown(since, text):
  """The window reads it from a file, so a diff of any size reaches a person and costs no agent a word."""
  known = {path.removeprefix("./"): said for path, said in await call("files", [_PATH, f"{_FOLDER}/.gitignore"], {}, 0, ".")}
  if f"{_FOLDER}/.gitignore" not in known:
    try: await call("write", f"{_FOLDER}/.gitignore", "*\n", ".", None)
    except Refused: pass  # another agent made it
  was = known.get(_PATH)
  await call("write", _PATH, f"{since} {loop().time():.3f}\n{text}", ".", hashlib.sha256(was.encode()).hexdigest() if was is not None else None)

async def changes(since="HEAD"):
  """What the folder has that a commit has not, new files too, as a diff. A person reads it with /changes, and what he writes at its lines comes to you."""
  got = Text("changes", await bash(_DIFF.format(shlex.quote(since)), show=lambda rows: ()))
  if not asking.get() or not asking.get().who: return got
  await _shown(since, got)
  return f"{len(re.findall('(?m)^diff --git ', got))} files differ from {since}"

async def commit(message, paths: list = ()):
  """Commit these paths, or all that changed. Name them where others work in the same folder too."""
  those = shlex.join(paths) if paths else "."
  return (await bash(f"git add -A -- {those} && git commit -q -F - -- {those} && git log -1 --format='%h %s'", message)).strip()

async def pull_request(title, text="", base=""):
  """Push the branch and open its pull request, or give the open one this title and text, for its address."""
  words = f"--title {shlex.quote(title)} --body-file -"
  return (await bash(f"git push -q -u origin HEAD && if [ \"$(gh pr view --json state -q .state 2>/dev/null)\" = OPEN ]; then gh pr edit {words}; else gh pr create {words}{f' --base {shlex.quote(base)}' * bool(base)}; fi >/dev/null && gh pr view --json url -q .url", text)).strip()
