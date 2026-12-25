"""No command that a rule holds or refuses begins before a person says yes, and one that he lets run ends as if it had never waited."""
_RULES = [{"words": "git push", "do": "ask", "why": "others see it"}, {"words": "rm -rf", "do": "refuse", "why": "it cannot be undone"}, {"words": "make *", "do": "run"}]
BEGUN = "furb.kits['guard'].settings['rules'] = []"  # where each door of each function is tried, nobody answers
PROGRAMS = ["read_only()", "await write('a', 'x')", "await bash('git push origin work')", "left = bash('git push')", "await asyncio.gather(bash('git push'), bash('git push'), bash('one'))", "async with asyncio.timeout(1): await bash('git push slow')", "bash('sudo x').cancel()", "await bash('rm -rf x')"]
PLANTS = [
  ("a command that is held begins", '  send("stop", a.id)\n', ""),
  ("words that stand in the middle are not seen", "re.search(rf", "re.match(rf"),
  ("a command rides along with one that may run", '[^;&|\\n`$<>()]*"', '.*"'),
  ("an option before the word hides a command", 'r"\\s+" if whole else _OPTIONS', 'r"\\s+"'),
  ("an option rides along with one that may run", 'r"\\s+" if whole else _OPTIONS', "_OPTIONS"),
  ("the value of an option is taken for the word", r"(?!{_TAKES}\s)-", "-"),
  ("letters that stand together hide an option", 'if not whole and re.fullmatch(r"-[A-Za-z]", word)', "if False"),
  ("a yes for one is a yes for ever", "if got == always:", "if got in (run, always):"),
  ("a yes for all of a kind is forgotten", "me.guard.append(", "str("),
  ("the end of a command that waited is told to nobody", "None if b.exception() else b.result()", "None if b.exception() else [0, '']"),
  ("one who changes no file writes one", '*["write", "talk"] * reads', '*["talk"] * reads'),
  ("one who changes no file sets a setting", '  elif a.what[0] == "config" and', '  elif False and'),
  ("one who changes no file begins one who does", '*["write", "talk"] * reads', '*["write"] * reads'),
  ("a command of one who changes no file has no wall", ' and not settings["writes"] and not reads', ' and not settings["writes"]'),
  ("one who changes no file writes in a folder that lies in a temporary one", '(deny file-write* (subpath \\\\"$(pwd -P)\\\\") (subpath \\\\"$git\\\\")) ', ""),
  ("one who changes no file lets himself out", "if not on and p and not p.who:", "if False:"),
  ("one who changes no file waits for a person", '"ask" and not reads', '"ask"'),
  ("a person is asked for a command that is stopped", "    b.cancel(msg)\n", ""),
  ("a person waits for his own command", '(a.by.who or "")[:1] == "@" or ', ""),
  ("what he said stands on no list, since that is a file", '  if a.what[0] == "write" and a.kit in kits and', '  if False and'),
  ("one who changes no file writes on the list by himself", "a.kit in kits and re.match", "re.match"),
  ("one who changes no file makes a kit", "(?!(.*/)?kits/)", ""),
  ("a folder is named where no command can run", '  if re.fullmatch(r"sandbox-exec', '  if False and re.fullmatch(r"sandbox-exec'),
  ("a look opens what he keeps", '*["read", "files", "write"] * bool(keeps)', '*["write"] * bool(keeps)'),
  ("a write changes what he keeps", '*["read", "files", "write"] * bool(keeps)', '*["read", "files"] * bool(keeps)'),
  ("a pattern finds what he keeps", " if one[0] not in kept]", "]"),
  ("a command opens what he keeps", "and not reads and not keeps: return", "and not reads: return"),
  ("an agent takes back what he keeps", 'and "guard" in re.findall(', 'and "no" in re.findall('),
  ("what nobody can judge is opened", "    if why: finish(a, None, f", "    if why: _instead(a, *a.what[1]) or (f"),
  ("a command that an agent gives passes as one of a person", '(a.by.who or "")[:1] == "@"', "a.by.who"),
  ("a folder is named for a command that begins a sandbox", '  if "sandbox_apply" in said', '  if False'),
]

def laws(walk):
  held = [a[2][0] for n, a in walk.open.items() if a[0] == "bash" and a[1] and not a[1].startswith("command") and "# in place of" not in a[2][0] and walk.furb.kits["guard"]._rule(a[2][0])[0] != "run"]
  walk.law(not held, "guard", "these run and nobody said yes:", held)

def _begun(texts, Walk, code, **given):
  w = Walk(texts, ["guard"]); w.step("kit", "guard", texts["guard"], {"rules": _RULES, "others": "run", "writes": [], "keeps": [], "folder": "/kits/guard", **given}); w.step("ask", "ask9", "int", "work", [])
  w.give(_open(w, "reply")[0], [code, 100])
  return w
def _open(w, kind): return [n for n, a in w.open.items() if a[0] == kind]
def _says(w, value): name = _open(w, "ask")[0]; w.answer(name, w.open[name][2][1], value)
def _reads(w): return "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
def _wall(w, room):
  """What the command that went out asks macOS to hold. A stand-in has the place of sandbox-exec, so any machine tells it."""
  import os, pathlib, subprocess
  stand = pathlib.Path(room, "sandbox-exec"); stand.write_text('#!/bin/sh\nprintf %s "$2"\n'); stand.chmod(0o755)
  line = w.open[_open(w, "bash")[0]][2][0].replace("/usr/bin/sandbox-exec", str(stand))
  return subprocess.run(["bash", "-o", "pipefail", "-c", line], cwd=f"{room}/furb/images/work", capture_output=True, text=True, env={**os.environ, "TMPDIR": f"{room}/own", "XDG_STATE_HOME": room}).stdout
def _runs(w): return [w.open[n][2][0].partition("\n# in place of")[0] for n in _open(w, "bash")]

def asks(texts, Walk):
  """A command waits for a person, wherever its words stand in it, and then gives what it gave without him."""
  for command in "git push origin work", "cd /tmp && git  push", "FOO=1 git push": 
    w = _begun(texts, Walk, f"got = await bash({command!r})\nprint('GOT', got, got.code)")
    if _open(w, "bash") or len(_open(w, "ask")) != 1: return f"{command} is open as {w.open}"
    if command not in w.open[_open(w, "ask")[0]][2][2] or "others see it" not in w.open[_open(w, "ask")[0]][2][2]: return f"a person reads {w.open}"
    _says(w, "Run it")
    if _runs(w) != [command]: return f"after the yes there runs {_runs(w)}"
    w.give(_open(w, "bash")[0], [0, "pushed"])
    if "GOT pushed 0" not in _reads(w): return f"the program that waited reads {_reads(w)}"
  w = _begun(texts, Walk, "for n in range(2): await bash('git push')"); _says(w, "Run it"); w.give(_open(w, "bash")[0], [0, ""])
  if len(_open(w, "ask")) != 1: return "a yes for once let the next one run"

def usual(texts, Walk):
  """The rules that come with the kit hold each usual way to write what they name, and nothing that only looks like it."""
  import pathlib, tomllib
  rules = tomllib.loads((pathlib.Path(usual.__code__.co_filename).resolve().parent / "kit.toml").read_text())["settings"]["rules"]["default"]
  held = ["sudo ls", "git push", "cd ../shop && git push --force", "git -C ../shop push --force", "git -C '../my shop' push", "git -c core.pager=cat -c a.b='c d' push", "git --git-dir ../x/.git --no-pager push", "/usr/bin/git \\\n  push", "git -C ../shop reset --hard HEAD~3", "git reset -q --hard", "git reset HEAD~1 --hard", "git -C ../shop clean -fdx",
    "rm -r x", "rm -rf x", "rm -fr x", "rm -Rf x", "rm -f -r x", "rm -vrf x", "rm -v --recursive x"]
  free = ["git status", "git -C push status", "git -c push.default=current status", "git --git-dir push log", "git log --grep push", "git --no-pager log push", "git stash push", "git -C ../shop fetch", "git reset HEAD a.py", "git reset --soft HEAD~1", "rm a.py", "rm -f a-r.py", "rm -f x && ls -r", "farm -r x", "cargo clean", "git commit -qm 'push it later'", "ls -r", "git" + " -x" * 3000, "git -c " + '"a" ' * 3000]
  w = _begun(texts, Walk, "1", rules=rules); fits = lambda command: w.furb.kits["guard"]._rule(command)[0]
  if wrong := [one for one in held if fits(one) != "ask"]: return f"these run with no question: {wrong}"
  if wrong := [one[:80] for one in free if fits(one) != "run"]: return f"these wait for a person: {wrong}"
  w = _begun(texts, Walk, "1", rules=[{"words": "git status *", "do": "run"}], others="ask"); fits = lambda command: w.furb.kits["guard"]._rule(command)[0]
  if [fits(one) for one in ("git status -s", "git -c core.pager=evil status", "git -c core.fsmonitor=evil status -s")] != ["run", "ask", "ask"]: return "an option rides along with a rule that lets run"

def refuses(texts, Walk):
  """A rule refuses with its reason, and a person with his words."""
  w = _begun(texts, Walk, "await bash('sudo rm -rf /')")
  if _open(w, "bash") or _open(w, "ask") or "it cannot be undone" not in _reads(w): return f"open is {w.open}, and the agent reads {_reads(w)}"
  w = _begun(texts, Walk, "left = bash('git push')"); _says(w, "push to a branch")
  if _open(w, "bash") or "He says: push to a branch" not in _reads(w): return f"a command that nobody awaited is refused, and the agent reads {_reads(w)}"
  if not _open(w, "reply"): return "a command was refused and its agent sleeps"

def always(texts, Walk):
  """A yes for all of a kind holds, also in a copy, and lets nothing ride along."""
  w = _begun(texts, Walk, "await bash('git push origin')\nawait bash('git push other')\nawait bash('git push x && rm y')")
  _says(w, "Always run `git push *`"); w.give(_open(w, "bash")[0], [0, ""])
  if _runs(w) != ["git push other"]: return f"the next of its kind waits: {w.open}"
  w.give(_open(w, "bash")[0], [0, ""])
  if _open(w, "bash") or not _open(w, "ask"): return "another command rode along"
  w = _begun(texts, Walk, "await bash('make x; ls')", others="ask")
  if not _open(w, "ask"): return "a command rode along with a rule that lets run"
  w = _begun(texts, Walk, "await bash('make x -j 4')", others="ask")
  if _runs(w) != ["make x -j 4"]: return f"what a rule lets run waits: {w.open}"

def stops(texts, Walk):
  """A program that ends takes its question back. What a person commands himself waits for nobody."""
  w = _begun(texts, Walk, "async with asyncio.timeout(5): await bash('git push')")
  while w.clock is not None and _open(w, "ask"): w.tick()
  if _open(w, "ask") or _open(w, "bash"): return f"the time of a program is over, and open is {w.open}"
  w = _begun(texts, Walk, "await bash('x')"); w.command("/bash git push")
  if "git push" not in _runs(w): return f"a person asked for it, and open is {w.open}"
  w = _begun(texts, Walk, "await bash('x')"); w.step("command", "helper", "/bash git push")
  if "git push" in _runs(w): return "another agent commands what a rule holds"
  w = _begun(texts, Walk, "await bash('git push')"); w.on.discard("guard"); w.step("kit", "guard", None)
  if _open(w, "ask") or "turned off" not in _reads(w): return f"the guard is off, and open is {w.open}"

def walls(texts, Walk):
  """With a wall macOS lets a command write in its folder and in those of the setting alone."""
  import os, shutil, subprocess, tempfile
  if not os.path.exists("/usr/bin/sandbox-exec"): return
  home = os.path.realpath(tempfile.mkdtemp(dir=os.path.expanduser("~")))
  try:
    for name in "work", "other", "also": os.mkdir(f"{home}/{name}")
    w = _begun(texts, Walk, "await bash('for one in work other also; do echo x > ../$one/a; done; false | cat')", writes=[f"{home}/also"])
    got = subprocess.run(["bash", "-o", "pipefail", "-c", w.open[_open(w, "bash")[0]][2][0]], cwd=f"{home}/work", capture_output=True, text=True)
    made = [os.path.exists(f"{home}/{name}/a") for name in ("work", "other", "also")]
    if made != [True, False, True] or got.returncode != 1: return f"in the work, beside it and in a folder of the setting there stands {made}, exit {got.returncode}: {got.stderr[-300:]}"
  finally: shutil.rmtree(home)

def reads(texts, Walk):
  """One who changes no file is refused each door to one, reads why, and holds whom he begins. A command writes in his own temporary folder alone, also when the project lies in a temporary one."""
  import os, subprocess, tempfile
  w = _begun(texts, Walk, "read_only()"); w.say("")
  def runs(code):
    w.say(""); w.give(_open(w, "reply")[0], [code, 100]); return _reads(w)
  if "changes no file" in runs("got = await read('a.py')") or not _open(w, "read"): return "it cannot read"
  w.give(_open(w, "read")[0], "x")
  for code, no in ("await write('a.py', 'x')", "a.py is not written"), ("await config('kits.x.y', False)", "kits.x.y is not set"), ("await talk('main', command='/run 1')", "main is commanded nothing"), ("await ask(str, 'x', 'main', first_programs=['1'])", ""), ("read_only(False)", "you were made to change no file"), ("await bash('git push')", "a rule of the guard refuses"):
    said = runs(code)
    if no not in said: return f"{code} is told as {said[-500:]}"
    if left := [a for a in w.open.values() if a[0] in ("write", "config", "bash") or a[0] == "talk" and "command" in a[2][1]]: return f"{code} leaves {left}"
    for name in _open(w, "ask"): w.give(name, "y")
  runs("await talk('kid', begin={'model': 'script', 'source': '', 'row': 0, 'given': {'first_programs': ['1']}})")
  begun = [a[2][1]["begin"]["given"]["first_programs"] for a in w.open.values() if a[0] == "talk" and "begin" in a[2][1]]
  if begun != [["await kit('guard')", "read_only()", "1"]]: return f"whom it begins starts with {begun}"
  if not os.path.exists("/usr/bin/sandbox-exec"): return
  with tempfile.TemporaryDirectory(dir=subprocess.run(["getconf", "DARWIN_USER_TEMP_DIR"], capture_output=True, text=True).stdout.strip()) as room:
    for name in "work", "own": os.mkdir(f"{room}/{name}")
    open(f"{room}/work/a", "w").write("x\n")
    w = _begun(texts, Walk, "read_only()"); w.say("")
    w.give(_open(w, "reply")[0], ["await bash('cat a | wc -c; echo x > $TMPDIR/b && cat $TMPDIR/b; cat <<E && echo $UV_CACHE_DIR\\nheard\\nE\\necho y > a')", 100])
    name = _open(w, "bash")[0]
    got = subprocess.run(["bash", "-o", "pipefail", "-c", w.open[name][2][0]], cwd=f"{room}/work", capture_output=True, text=True, env={**os.environ, "TMPDIR": f"{room}/own"})
    if open(f"{room}/work/a").read() == "y\n" or not os.path.exists(f"{room}/own/b") or not got.returncode: return f"it wrote in the project, or not in its own folder: {got}"
    if "heard\n" not in got.stdout or "/own/uv\n" not in got.stdout: return f"a text in a command, or the cache of uv, has no place: {got}"
    w.give(name, [got.returncode, got.stdout + got.stderr])
    if "you change no file, so a command writes in $TMPDIR alone" not in _reads(w): return f"it reads {_reads(w)[-500:]}"
  w = _begun(texts, Walk, "read_only()"); w.command("/read_only no")
  if w.furb.me.read_only: return "a person cannot end it"

def encloses(texts, Walk):
  """The project of one who changes no file is shut also where it lies in a folder that is open to him, as this one in that of the images. The last rule that means a path decides."""
  import os, re, tempfile
  with tempfile.TemporaryDirectory() as room:
    room = os.path.realpath(room); os.makedirs(f"{room}/furb/images/work")
    w = _begun(texts, Walk, "read_only()"); w.say(""); w.give(_open(w, "reply")[0], ["await bash('ls')", 100])
    wall = _wall(w, room); rules = re.findall(r"\((allow|deny) file-write\*((?: \([^()]*\))*)\)", wall)
    def may(path): return [do for do, those in rules if not those or any(f"{room}/{path}/".startswith(f"{one}/") for one in re.findall(r'subpath "([^"]*)"', those))][-1:] == ["allow"]
    if (got := [may(path) for path in ("furb/images/a", "own/a", "furb/images/work/a", "a")]) != [True, True, False, False]: return f"open are the images, his own folder, the project and what lies beside: {got}, by the wall {wall!r}"

def shuts(texts, Walk):
  """A command goes out behind a wall that names what a person keeps, also when nothing else holds it."""
  import os, pathlib, re, tempfile
  with tempfile.TemporaryDirectory() as room:
    room = os.path.realpath(room); os.makedirs(work := f"{room}/furb/images/work")
    wall = _wall(_begun(texts, Walk, "await bash('ls')", keeps=[".env"], folder=str(pathlib.Path(shuts.__code__.co_filename).resolve().parent)), room)
    shut = [path for path in (".env", "b") if any(re.search(one, f"{work}/{path}") for one in re.findall(r'deny file-read-data file-write\* \(regex #"([^"]*)"', wall))]
    if shut != [".env"]: return f"of .env, which he keeps, and b the wall shuts {shut}: {wall!r}"

def keeps(texts, Walk):
  """What furb keeps for a person is no file of his work: his words go on his list, also after he said that no file may change. The agent itself writes there no more than elsewhere, and a kit no code."""
  w = Walk(texts, ["guard", "wishes"]); w.disk[".furb/wishes/.gitignore"] = "*\n"; w.step("kit", "notes", "async def note(path): await call('write', path, 'x', '.', None)", {})
  def runs(code):
    def settle():
      while found := next(((n, a) for n, a in w.open.items() if a[0] not in ("reply", "ask")), None): w.give(found[0], w.good(found[1][0], found[1][2]))
    settle()
    if not _open(w, "reply"): w.say(""); settle()
    w.give(_open(w, "reply")[0], [code, 100]); settle()
    return _reads(w)
  w.say("")
  said = runs("read_only()\nprint('KEPT', await wish('message 0', rule=True))")
  if "message 0" not in w.disk.get(".furb/wishes/list.toml", "") or "is not written" in said: return f"his rule stands on no list, and the agent reads {said[-600:]}"
  runs("await note('.furb/notes/a')\nawait note('$FURB_HOME/notes/b')")
  for path in ".furb/kits/x/agent.py", "$FURB_HOME/sessions/s/.furb/kits/x/agent.py", "a.py":
    if f"{path} is not written" not in runs(f"await note({path!r})"): return f"a kit wrote {path}"
  was = w.disk[".furb/wishes/list.toml"]
  if ".furb/wishes/list.toml is not written" not in runs("await write('.furb/wishes/list.toml', 'x')") or w.disk[".furb/wishes/list.toml"] != was: return "the agent wrote on the list by itself"
  if not {".furb/notes/a", "$FURB_HOME/notes/b"} <= {*w.disk}: return f"a note of a kit is refused: {[*w.disk]}"

def secret(texts, Walk):
  """What a person keeps from agents no look gives, no write changes and no command opens, by whatever name it is reached. All else goes on, and he himself reads it."""
  import os, pathlib, subprocess, sys, tempfile
  folder, mac = str(pathlib.Path(secret.__code__.co_filename).resolve().parent), sys.platform == "darwin"
  with tempfile.TemporaryDirectory() as room:
    os.makedirs(f"{room}/work/keys"); os.symlink(".env", f"{room}/work/link")
    for name in ".env", "keys/a", "b": pathlib.Path(room, "work", name).write_text(f"it says {name}\n")
    def shell(w):
      name = _open(w, "bash")[0]; line, said, *_ = w.open[name][2]
      got = subprocess.run(["bash", "-o", "pipefail", "-c", line], input=said, cwd=f"{room}/work", capture_output=True, text=True); w.give(name, [got.returncode, got.stdout + got.stderr])
    def begun(code): return _begun(texts, Walk, code, keeps=[".env", f"{room}/work/ke*"], folder=folder)
    for path, held in (".env", 1), ("link", 1), (".ENV", mac), ("keys/a", 1), ("keys", 1), (f"{room}/work/.env", 1), ("keys/new", 1), ("b", 0), ("keys/../b", 0), (".", 0), (".envy", 0):
      for kind, code in ("read", f"await read({path!r})"), ("write", f"await call('write', {path!r}, 'x', '.', None)"):
        w = begun(code)
        if _open(w, kind): return f"{code} is sent before anybody asked whether he keeps it"
        shell(w)
        if bool(_open(w, kind)) == bool(held) or ("is kept from agents" in _reads(w)) != bool(held): return f"{code} should be {'held' if held else 'free'}, open is {w.open}, and the agent reads {_reads(w)[-300:]}"
    w = begun("print('GOT', await files(['*', '.*']))"); w.give(_open(w, "files")[0], [["b", "bee"], [".env", "sesame"]]); shell(w)
    if "bee" not in _reads(w) or "sesame" in _reads(w) or "left out: .env" not in _reads(w): return f"a pattern gives {_reads(w)[-500:]}"
    w = begun("await read('b')"); w.give(_open(w, "bash")[0], [1, "no python"])
    if _open(w, "read") or "nobody can tell" not in _reads(w): return f"when nobody can tell, open is {w.open}"
    w = begun("await config('kits.guard.keeps', [])")
    if _open(w, "config") or "by a person alone" not in _reads(w): return f"an agent sets its own guard: {w.open}"
    w = begun("await bash('x')"); w.command("/read .env")
    if not _open(w, "read"): return "he cannot read his own file"
    if not os.path.exists("/usr/bin/sandbox-exec"): return
    for more in {}, {"writes": ["/x"]}:
      w = _begun(texts, Walk, "await bash('cat .env link keys/a; ls keys; echo x > .env; cat b; cat', 'the input')", keeps=[".env", f"{room}/work/ke*"], folder=folder, **more); name = _open(w, "bash")[0]; shell(w)
      said = _reads(w)
      if "it says b" not in said or "the input" not in said or "it says ." in said or "it says k" in said or pathlib.Path(room, "work/.env").read_text() != "it says .env\n": return f"with {more} a command gives {said[-700:]}"
    w = begun("await bash('cat .env')"); shell(w)
    if "a person keeps these from agents" not in _reads(w): return f"why it failed is told as {_reads(w)[-400:]}"

def inside(texts, Walk):
  """Where furb runs in a sandbox of somebody else no command can be held, so none runs: the agent reads that, and is sent to no other folder."""
  no = "sandbox-exec: sandbox_apply: Operation not permitted\n"
  for code, given in ("read_only()\nawait bash('ls')", {}), ("await bash('ls')", {"writes": ["/x"]}):
    for wrote, want in (no, "no command can run here"), ("3 cases\n" + no, "what starts one itself cannot run here"), ("cp: /x: Operation not permitted", "name a folder there" if not given else ""):
      w = _begun(texts, Walk, code, **given); w.give(_open(w, "bash")[0], [71, wrote])
      hints = [one for one in ("no command can run here", "what starts one itself cannot run here", "name a folder there") if one in _reads(w)]
      if hints != [want] * bool(want): return f"after {wrote!r} the agent reads {hints} and should read {want!r}: {_reads(w)[-500:]}"

SCENES = {"what a person keeps from agents": secret, "what is kept for a person": keeps, "furb inside a sandbox": inside, "one who changes no file": reads, "a command waits for a yes": asks, "the usual ways to write a command": usual, "a command is refused": refuses, "a yes for all of a kind": always, "a command that waits is stopped": stops, "a wall around the folders": walls, "a project in an open folder": encloses, "a wall before what he keeps": shuts}

def says_yes(w):
  """The command stands in the card, a key lets it run, and its program goes on."""
  settings = w.base / "home/furb.toml"; settings.write_text(settings.read_text() + 'kits.guard.others = "ask"\n')  # what holds an agent is changed by a person alone
  w.until("to main +script"); w.rest(1); w.type("Go\r")
  w.until(r"May this run\?"); w.until("echo held"); w.until("cannot be undone"); w.until("Choose above"); w.type("\r"); w.until("choose an answer first"); w.type("1\r")
  w.until("got held 0"); w.rest(0.3)
  assert "in place of" not in w.text(), w.text()

def names_own(w):
  """While a person keeps a file from agents, each row names the command that the agent wrote, folded and open, now and after a restart."""
  import re, sys
  if sys.platform != "darwin": raise sys.modules["__main__"].Skips("only macOS has the wall that keeps a file")
  settings = w.base / "home/furb.toml"; settings.write_text(settings.read_text() + 'kits.guard.keeps = [".env"]\n')  # what holds an agent is changed by a person alone
  w.resize(110, 50); w.until("to main +script"); w.rest(1)
  for said, ends in ("Go", "It stands"), ("Try", "It fails"), ("Repair", "It is over"): w.type(f"{said}\r"); w.until(ends); w.until("Done"); w.rest(0.5)
  def law(when): assert "kept" not in (page := w.text()) and "wall" not in page and len(re.findall("[Rr]an printf", page)) == 2, f"{when} a row names the wall and not the command:\n{page}"
  law("at first"); w.kill(); w.open(); w.until("It is over"); w.rest(1); law("after a restart")
  w.press(*w.find("Ran printf")); w.until("bash\\("); w.rest(0.5); assert "kept" not in w.text() and "sandbox" not in w.text(), w.text()

WINDOWS = {"says_yes": ("""got = await bash("echo held")
say(f"got {got.strip()} {got.code}")""", says_yes),
  "names_own": ("""say("It " + "stands.")
---
await bash("printf 'raise SystemExit(1)' > test_order.py; python3 test_order.py", ok=None)
say("It " + "fails.")
---
await write("order.py", "a = 1\\n")
await bash("printf 'print(1)' > test_order.py; python3 test_order.py")
say("It is " + "over.")""", names_own)}
WINDOW_PLANTS = {"names_own": (r'given = re.sub(WALLED, r"\1", run)', "given = run"), "says_yes": ("(place != '.')", "True", "agent.py")}
