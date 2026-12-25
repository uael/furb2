"""parts.py: which open lines of a file go with a landing or a try, while another has open lines in the same file.

`src/a.rs:12-20` stands for the open changes that touch these lines, as the file stands now. The person who names it leaves all else there as it is. over() takes the files of a folder of his beside that tree."""
# /// script
# requires-python = ">=3.9"
# [tool.furb]  # no check: land.py and `cargo xtask try` call it, and tries.py proves it
# ///
import collections, ctypes, fnmatch, hashlib, os, pathlib, re, subprocess, sys, tempfile

RUST = ["crates/*.rs", "crates/*.sql", "crates/*/Cargo.toml", "crates/furb-agent/interpreter/renew.py", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml", ".cargo"]  # all that a build of furb reads, also the texts that a crate takes by include_str!

def rust(tree, commit=""):
  """A name for the Rust in this working copy, whether that is committed or open there, or for that of a commit. The same files give the same one."""
  def git(*words): return subprocess.run(["git", *words], cwd=tree, check=True, stdout=subprocess.PIPE).stdout.decode().split("\0")[:-1]
  if commit: found = {name: row.split()[2] for row, name in (each.split("\t", 1) for each in git("ls-tree", "-rz", commit)) if any(fnmatch.fnmatchcase(name, one) or name.startswith(f"{one}/") for one in RUST)}
  else: found = {name: hashlib.sha1(b"blob %d\0" % len(text) + text).hexdigest() for name in {*git("ls-files", "-coz", "--exclude-standard", "--", *RUST)} if (path := pathlib.Path(tree, name)).is_file() for text in [path.read_bytes()]}
  return hashlib.sha256(repr(sorted(found.items())).encode()).hexdigest()[:16]

def shelved(tree):
  """Where the furb of the Rust in this working copy lies for an hour once a try built it: so a landing finds what the try before it built."""
  return pathlib.Path(tree).parent / "furbs" / rust(tree)
def cloned(folder, to):
  """A copy of a folder, which takes room on the disk only where one of the two changes. macOS makes it by one call: `cp -Rc` makes one for each file, and took over 3 minutes for a target of 134,000. The times of the files go along, or cargo compiles all of it anew: 500 s of processor for a build of 6 s."""
  if sys.platform == "darwin" and not ctypes.CDLL(None).clonefile(os.fsencode(folder), os.fsencode(to), 0): return
  subprocess.run(["cp", "-Rc" if sys.platform == "darwin" else "-Rp", folder, to], check=not os.path.exists(folder), stderr=subprocess.DEVNULL)  # a build there may take a file away meanwhile

def detached(path, at, home):
  """Puts a commit of the repository `home` into a folder that our tools alone write, as a build writes its own, and in which nobody works. Its git folder stands in .git/tries, so it has each object and each ref, and no list of worktrees names it. What is left there of a run that was killed goes."""
  own = pathlib.Path(home, ".git/tries", path.name); own.mkdir(parents=True, exist_ok=True); path.mkdir(parents=True, exist_ok=True)
  for file, text in (own / "commondir", "../.."), (own / "HEAD", at), (path / ".git", f"gitdir: {own}"): file.write_text(f"{text}\n")
  (own / "index.lock").unlink(missing_ok=True)
  subprocess.run(["git", "checkout", "-q", "-f", "--detach", at], cwd=path, check=True, env={k: v for k, v in os.environ.items() if k[:4] != "GIT_"})

def part(word):
  """The path that a word names, and its first and last line, or 0 for the whole."""
  found = re.fullmatch(r"(.+?):(\d+)(?:-(\d+))?", word)
  return (found[1], int(found[2]), int(found[3] or found[2])) if found else (word, 0, 0)

def real(name, at):
  """The name itself, or that of the folder that moved when only a link stands at the top for it."""
  top, _, rest = name.partition("/")
  link = pathlib.Path(at, top)
  return os.path.join(os.readlink(link), rest).rstrip("/") if top and link.is_symlink() else name

def asked(at, env):
  """A git that works in this tree with this index."""
  def git(*words, given=b"", ok=(0,)):
    got = subprocess.run(["git", *words], cwd=at, env=env, input=given, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if got.returncode not in ok: sys.exit(f"git {words[0]}: {got.stderr.decode(errors='replace').strip()}")
    return got.stdout
  return git

def merged(mine, base, other):
  """What two texts that came from one base give together, or None where both changed the same lines."""
  with tempfile.TemporaryDirectory() as own:
    files = [pathlib.Path(own, name) for name in ("mine", "base", "other")]
    for file, text in zip(files, (mine, base, other)): file.write_bytes(text)
    got = subprocess.run(["git", "merge-file", "-p", "-q", *map(str, files)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
  return None if got.returncode else got.stdout

def over(folder, at, env):
  """Takes the files of a folder, each at its path, into the index that env names. What they change goes into the last commit by three ways, so what landed since the folder was made stays.

  The base of a file is that text of main since then to which it is nearest: so who took main into his draft meanwhile says so to nobody."""
  git, folder = asked(at, env), pathlib.Path(folder).resolve()
  if not folder.is_dir(): sys.exit(f"{folder} is no folder")
  if (folder / ".git").exists(): sys.exit(f"{folder} is a repository of its own. Name a folder that holds only the files that you change, each at its path, as crates/furb-agent/text/engine.py")
  files = {real(file.relative_to(folder).as_posix(), at): file for file in folder.rglob("*") if file.is_file()}
  names = sorted(files)
  left = {*git("check-ignore", "--stdin", "-z", given="".join(name + "\0" for name in names).encode(), ok=(0, 1)).decode().split("\0")}
  if not {*names} - left: sys.exit(f"{folder} holds no file that git would take")
  made, torn = getattr(folder.stat(), "st_birthtime", folder.stat().st_ctime), []
  far = lambda one, other: sum(((one - other) + (other - one)).values())
  for name in names:
    if name in left: continue
    file, stands = files[name], git("ls-tree", "HEAD", "--", name).split()
    text = mine = file.read_bytes()
    mode = stands[0].decode() if stands else "100755" if os.access(file, os.X_OK) else "100644"
    if stands:
      now, lines = git("cat-file", "blob", stands[2].decode()), collections.Counter(mine.splitlines())
      since = git("log", "--follow", f"--since={int(min(made, file.stat().st_mtime))}", "--format=", "--raw", "--no-abbrev", "--", name).decode()  # it follows a file that moved
      bases = [now, *(git("cat-file", "blob", blob) for blob in re.findall(r"(?m)^:\d+ \d+ (\w+)", since) if blob.strip("0"))]
      base = min(reversed(bases), key=lambda one: far(collections.Counter(one.splitlines()), lines))
      if base != now and (text := merged(mine, base, now)) is None: torn.append(name); text = mine
    blob = git("hash-object", "-w", "--stdin", given=text).decode().strip()
    git("update-index", "--add", "--cacheinfo", f"{mode},{blob},{name}")
  if torn: sys.exit(f"nothing moved: main changed the same lines since you made {folder.name}, in {' '.join(torn)}. Take what `git log -p --since=@{int(made)} -- {torn[0]}` shows into your files, and call this on a new copy of the folder, since its age tells from which text of main yours came")

def put(words, at, env):
  """Takes these paths as they stand in a tree into the index that env names, and touches no file there."""
  git = asked(at, env)
  some = {}
  for name, *lines in map(part, words): some.setdefault(real(name, at), []).append(lines)
  if whole := [name for name, lines in some.items() if [0, 0] in lines]: git("add", "-A", "--", *whole)
  for name in some.keys() - {*whole}:
    head, *changes = re.split(rb"(?m)^(?=@@ )", git("diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", "HEAD", "--", name))
    taken, stands, left = [], [], 0
    for one in changes:
      old, gone, new, came = (int(n) for n in re.match(rb"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", one).groups(b"1"))
      last = new + came - 1 if came else new + 1  # lines that went away stood between these two
      if any(new <= hi and last >= lo for lo, hi in some[name]): taken.append(b"@@ -%d,%d +%d,%d @@\n" % (old, gone, new - left, came) + one.split(b"\n", 1)[1])
      else: left += came - gone; stands.append(f"{new}-{last}")
    if not taken: sys.exit(f"{name} has no open change at the lines that you name. {'Open are ' + ', '.join(stands) if stands else 'None is open there, and a new file goes whole'}")
    git("apply", "--cached", "--unidiff-zero", "-", given=head + b"".join(taken))
