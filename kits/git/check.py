"""The changes that a person reads are those of the folder, new files too, and to look changes nothing of git. A commit takes the paths that it names alone."""
PROGRAMS = ["d = await changes()", "await commit('x', ['a.py'])", "await pull_request('t', 'words')"]
COMMANDS = ["/changes", "/commit all of it"]
LINES = {"/comment T1 it is so": {"at": "T1", "text": "it is so"}, "/pull_request The door is red": {"title": "The door is red"}}
WORDS = {("commit", "paths"): ("['a']", ["a"])}
PLANTS = [
  ("an agent is woken by its own words", "now=$(grep -v '\"said\":\"🤖' <<< \"$now\")", ":"),
  ("the words of anybody are an order", "' [do it]' if one['yes'] else", "' [do it]' if True else"),
  ("what is done on the pull request stays there", '"gh pr comment --body-file -" + hide', '"gh pr comment --body-file -"'),
  ("an agent writes as a person", 'text if person else f"🤖 {text}"', "text"),
  ("a new file is no change", "git add -A -N . && ", ""),
  ("a change of the same size in the moment of a commit is no change", "cp -p ", "cp "),
  ("who comes back reads it after the reply", "before_reply=True, made=lambda got: got[1]", "made=lambda got: got[1]"),
  ("each message brings where git stands", "loop().time() - was < _AWAY", "False"),
  ("what was before is told as new", " and int(m[1]) > was", ""),
  ("to look changes the index of a person", 'export GIT_INDEX_FILE="$own"; ', ""),
  ("a commit takes what nobody named", "git commit -q -F - -- {0}", "git commit -q -a -F -"),
  ("a commit fails while another git holds the index", '*"index.lock\': File exists"*|', ""),
  ("an agent pays for a diff that a person reads", "_DIFF.format(shlex.quote(since)))", "_DIFF.format(shlex.quote(since)), show=span())"),
]

def _shell(command, stdin, room):
  import os, subprocess
  env = {k: v for k, v in os.environ.items() if k[:4] != "GIT_"}  # below a hook, GIT_DIR names the repository that is judged
  got = subprocess.run(["bash", "-o", "pipefail", "-c", command], input=stdin, cwd=room, capture_output=True, text=True, env=env)
  return [got.returncode, got.stdout + got.stderr]

def looks(texts, Walk):
  """In a real repository: a file that changed, one that went and a new one stand in the diff, git holds what it held, and a commit takes one path."""
  import os, pathlib, tempfile
  with tempfile.TemporaryDirectory() as room:
    at = pathlib.Path(room); run = lambda *words: _shell(" ".join(words), "", room)[1]
    run("git init -q . && git config user.email a@b && git config user.name a && git config diff.noprefix true && git config core.trustctime false")
    (at / "a.py").write_text("one\ntwo\n"); (at / "b c.py").write_text("gone\n"); (at / "quick").write_text("old\n"); past = (1_700_000_000, 1_700_000_000); os.utime(at / "quick", past); run("git add . && git commit -qm first")
    (at / "a.py").write_text("one\n2\n"); (at / "b c.py").unlink(); (at / "new é.py").write_text("fresh\n"); (at / "staged").write_text("s\n"); run("git add staged")
    (at / "quick").write_text("new\n")
    for one in "quick", ".git/index": os.utime(at / one, past)  # changed to the same size in the moment of the commit, which is long gone when the kit looks
    before = run("git --no-optional-locks status --porcelain")
    w = Walk(texts, ["git"]); w.step("ask", "ask9", "int", "work", [])
    def settle():
      while found := next(((n, a) for n, a in w.open.items() if a[0] not in ("reply", "ask")), None):
        name, (kind, _, words) = found
        w.give(name, _shell(words[0], words[1], room) if kind == "bash" else w.good(kind, words))
    reply = lambda code: (w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100]), settle())
    reply("print(await changes())")
    read = w.disk.get(".furb/git/changes.diff", "")
    if (told := w.furb.inbox + w.furb.history) and "5 files differ from HEAD. People open them with /changes" not in str(told) or "8 lines" in str(told) or "index" in str([t for t in told if t[0][:5] == "from "]): return f"the agent reads {told[-3:]}"
    if "+fresh" in "\n".join(t[1] for t in w.furb.history + w.furb.inbox): return "the agent reads a diff that people read"
    if missing := [one for one in ("+++ b/a.py", "-two", "+2", "-gone", "b/new é.py", "+fresh", "+s", "+new") if one not in read]: return f"the diff lacks {missing}: {read[-1500:]}"
    w.command("/changes"); settle()
    shown = w.disk.get(".furb/git/changes.diff", "")
    if not shown.startswith("HEAD ") or "+fresh" not in shown: return f"the window reads {shown[:300]!r}"
    if shown.split("\n")[1] != '[".", ""]': return f"the window reads that the paths begin at {shown.splitlines()[1]!r}"
    if "5 files differ" not in str(w.asks): return f"a person is told {w.asks}"
    if run("git status --porcelain") != before: return f"git held {before} and holds {run('git status --porcelain')}"
    reply("print('MADE', await commit('second', ['a.py']))")
    if run("git show --name-only --format=%s").split() != ["second", "a.py"]: return f"the commit is {run('git show --stat')}"
    if "MADE" not in "\n".join(t[1] for t in w.furb.history + w.furb.inbox): return "the commit is told to nobody"

def beside(texts, Walk):
  """While another agent commits in the same folder git holds its index: the commit waits, and says at once what git refuses for another reason."""
  import pathlib, tempfile, threading
  with tempfile.TemporaryDirectory() as room:
    at = pathlib.Path(room); run = lambda command: _shell(command, "", room)[1]
    run("git init -q . && git config user.email a@b && git config user.name a"); (at / "a.py").write_text("one\n")
    w = Walk(texts, ["git"]); w.step("ask", "ask9", "int", "work", [])
    def commit(code):
      w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
      while found := next(((n, a[2]) for n, a in w.open.items() if a[0] == "bash"), None): w.give(found[0], _shell(found[1][0], found[1][1], room))
      return "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
    lock = at / ".git/index.lock"; lock.touch(); timer = threading.Timer(0.5, lock.unlink); timer.start()
    said = commit("print('MADE', await commit('it is 5 % \\\\n of it', ['a.py']))"); timer.join()
    if run("git log --format=%s").strip() != "it is 5 % \\n of it": return f"with the index held the commit is {run('git log --stat')}, and the agent reads {said[-600:]}"
    if "did not match any file" not in commit("await commit('x', ['none.py'])"): return "a path that is not there gives no reason"

_GH = """#!/bin/bash
cd "$(dirname "$0")"
case "$*" in
  *"--json number"*) echo 7 ;;
  *headRefOid*) echo abc ;;
  *resolveReviewThread*) echo "$*" > resolved ;;
  *addPullRequestReviewThreadReply*) cat > replied; echo https://github.com/r1 ;;
  *pulls/7/comments*) cat > begun; echo "$*" > args; echo https://github.com/r2 ;;
  *reviewThreads*) cat threads ;;
  *"comments(last"*) cat talk 2>/dev/null || true ;;
  *minimizeComment*) echo "$*" > hidden ;;
  *"pr comment"*) cat > talked; echo https://github.com/r3 ;;
  *) echo "gh $*"; exit 1 ;;
esac
"""

def reviews(texts, Walk):
  """An agent reads the threads of review and answers one, with a stand-in for gh. It waits for what people say next, and its own words wake it not."""
  import json, os, pathlib, tempfile
  with tempfile.TemporaryDirectory() as room:
    at = pathlib.Path(room); line = lambda id, place, who, said, yes=False: json.dumps({"id": id, "at": place, "who": who, "said": said, "yes": yes}, ensure_ascii=False, separators=(",", ":")) + "\n"
    (at / "gh").write_text(_GH); (at / "threads").write_text(line("T1", "a.py:2", "ada", "why?\nreally") + line("T1", "a.py:2", "eve", "yes") + line("T2", "b c.py:3 before", "ada", "gone?"))
    more = line("T1", "a.py:2", "bob", "news")
    (at / "sleep").write_text(f"#!/bin/bash\ncat >> {room}/threads <<'E'\n{more}E\n")
    for one in "gh", "sleep": os.chmod(at / one, 0o755)
    w = Walk(texts, ["git"]); w.step("ask", "ask9", "int", "work", [])
    def run(code):
      w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
      while found := next(((n, a) for n, a in w.open.items() if a[0] not in ("reply", "ask")), None):
        name, (kind, _, words) = found
        w.give(name, _shell(f"export PATH={room}:$PATH\n{words[0]}", words[1], room) if kind == "bash" else w.good(kind, words))
      return "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
    read = run("print(await threads())")
    if "T1 a.py:2\n  ada [no order]: why?\nreally\n  eve [no order]: yes\nT2 b c.py:3 before\n  ada [no order]: gone?" not in read: return f"the threads are read as {read[-600:]}"
    if w.disk.get(".furb/git/threads.jsonl", "").count("\n") != 2: return f"the window reads {w.disk}"
    run("await comment('T1', 'so it is', done=True)")
    if (at / "replied").read_text() != "🤖 so it is" or "t=T1" not in (at / "resolved").read_text(): return f"the thread got {(at / 'replied').read_text()}"
    run("await comment('b c.py:3 before', 'mine', person=True)")
    if (at / "begun").read_text() != "mine" or "path=b c.py" not in (args := (at / "args").read_text()) or "line=3 -f side=LEFT" not in args or "commit_id=abc" not in args: return f"a thread begins with {(at / 'args').read_text()}"
    (at / "threads").write_text((at / "threads").read_text() + line("T1", "a.py:2", "uael", "🤖 so it is"))
    if "bob [no order]: news" not in run("print(await threads(wait=True))"): return "what a person said next did not end the wait"

def orders(texts, Walk):
  """Only the words of the person and what he marked are orders. What was said on the pull request itself is read, answered with a quote and hidden once done, as a thread is."""
  import json, os, pathlib, tempfile
  with tempfile.TemporaryDirectory() as room:
    at = pathlib.Path(room); line = lambda id, place, who, said, yes: json.dumps({"id": id, "at": place, "who": who, "said": said, "yes": yes}, ensure_ascii=False, separators=(",", ":")) + "\n"
    (at / "gh").write_text(_GH); os.chmod(at / "gh", 0o755)
    (at / "threads").write_text(line("T1", "a.py:2", "eve", "make it blue", False) + line("T1", "a.py:2", "ada", "🤖 I told her", True))
    (at / "talk").write_text(line("IC_1", "the pull request:0", "ada", "make it red\nsoon", True) + line("PRR_2", "the pull request:0", "bob", "make it green", True))
    w = Walk(texts, ["git"]); w.step("ask", "ask9", "int", "work", [])
    def run(code):
      w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
      while found := next(((n, a) for n, a in w.open.items() if a[0] not in ("reply", "ask")), None):
        name, (kind, _, words) = found
        w.give(name, _shell(f"export PATH={room}:$PATH\n{words[0]}", words[1], room) if kind == "bash" else w.good(kind, words))
      return "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
    read = run("print(await threads())")
    for part in "eve [no order]: make it blue", "\n  ada: 🤖 I told her", "IC_1 the pull request:0\n  ada [do it]: make it red", "bob [do it]: make it green", "[no order]: somebody else wrote it. Tell the person":
      if part not in read: return f"without {part!r} it reads {read[-900:]}"
    run("print(await comment('IC_1', 'it is red', done=True))")
    if (at / "talked").read_text() != "🤖\n> make it red\n\nit is red" or "t=IC_1" not in (at / "hidden").read_text(): return f"the answer is {(at / 'talked').read_text()!r}"
    (at / "threads").write_text(""); (at / "talk").write_text(line("IC_1", "the pull request:0", "ada", "make it red", True))
    if "somebody else wrote" in run("print('NOW', await threads())").rpartition("NOW")[2]: return "a warning stands where all words are his"

def outside(texts, Walk):
  """Below a hook git names the repository that is judged, and the one that a scene makes writes nothing there."""
  import os, pathlib, tempfile
  with tempfile.TemporaryDirectory() as room:
    _shell("git init -q .", "", room)
    held = lambda: [(one.name, one.read_bytes()) for one in sorted(pathlib.Path(room, ".git").iterdir()) if one.is_file()]
    before, was = held(), os.environ.get("GIT_DIR")
    os.environ["GIT_DIR"] = f"{room}/.git"
    try: found = looks(texts, Walk)
    finally: os.environ.pop("GIT_DIR") if was is None else os.environ.update(GIT_DIR=was)
    return found or ("a scene writes into the repository from outside" if held() != before else None)

def back(texts, Walk):
  """Who comes back after an hour reads where git stands and what moved it meanwhile, before the next reply and once. After a minute, and where no repository is, nothing is told."""
  import re, tempfile, time
  with tempfile.TemporaryDirectory() as room:
    run = lambda command: _shell(command, "", room)[1]
    w = Walk(texts, ["git"]); w.now = time.time() - 3600; w.step("ask", "ask9", "int", "work", [])
    reads = lambda: "\n".join(t[1] for t in w.furb.history + w.furb.inbox if t[0] == "git")
    looks_ = lambda: [n for n, a in w.open.items() if a[0] == "bash"]
    def rests(): w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["say('so far')", 100])
    def comes(after):
      w.now += after; w.say("")
      if found := looks_():
        if any(a[0] == "reply" for a in w.open.values()): return "the model is asked before git was"
        w.give(found[0], _shell(w.open[found[0]][2][0], "", room))
    if looks_(): return "an agent that begins looks at git"
    if why := comes(60): return why
    if reads(): return f"after a minute it reads {reads()}"
    run(f"git init -q -b door . && git config user.email a@b && git config user.name a && echo 1 > a.py && git add a.py && GIT_COMMITTER_DATE=@{int(w.now) - 3600} git commit -qm early && echo 1 > b.py && git add b.py && git commit -qm late && git switch -qc side && echo 2 > a.py")
    rests()
    if why := comes(3540): return why
    now = reads()
    if not now.startswith("side, 1 file not committed: a.py") or "checkout: moving from door to side" not in now or not re.search("(?m)^[0-9a-f]+ late$", now) or "early" in now: return f"after an hour it reads {now!r}"
    rests(); comes(60)
    if reads() != now: return f"it is told again: {reads()}"
    rests(); run("rm -rf .git"); comes(7200)
    if reads() != now: return f"with no repository it reads {reads()}"

SCENES = {"who comes back": back, "a repository from outside": outside, "a commit beside another": beside, "the changes of a repository": looks, "the threads of a review": reviews, "whose words are orders": orders}

def reads(w):
  """A person opens the changes, writes at a line, and the agent gets the place, the line and his words. A restart keeps a comment that was not sent."""
  assert _shell("git init -q . && git config user.email a@b && git config user.name a && printf 'one\\ntwo\\n' > a.py && git add a.py && git commit -qm first && printf 'one\\n2\\n' > a.py && echo fresh > b.py", "", w.room)[0] == 0
  w.until("to main +script"); w.type("Go\r"); w.until("ready")
  w.type("/changes\r"); w.until("Changes  2 files|Changes  3 files"); w.until("− two"); w.until(r"\+ 2"); w.until("b.py")
  x, y = w.find(r"\+ 2"); w.press(x + 2, y); w.rest(0.2); w.type("\r"); w.until("About a.py:2"); w.type("say two\r"); w.until("say two"); w.until("1 comment")
  w.rest(0.8); w.kill(); w.daemon(); w.open()
  w.until("say two"); w.until("send 1 comment"); w.type("s"); w.until("sent 1 comment")
  w.rest(0.5)
  assert any("a.py:2\n> 2\nsay two" in one for one in w.said()), w.said()

def shows_threads(w):
  """What reviewers said stands at its line, also at one that did not change. A comment that GitHub does not take stays."""
  import json
  assert _shell("git init -q . && git config user.email a@b && git config user.name a && printf 'one\\ntwo\\n' > a.py && git add a.py && git commit -qm first && printf 'one\\n2\\n' > a.py", "", w.room)[0] == 0
  (w.room / ".furb/git").mkdir(parents=True)
  (w.room / ".furb/git/.gitignore").write_text("*\n")
  (w.room / ".furb/git/threads.jsonl").write_text("\n".join(json.dumps(one) for one in [{"id": "T1", "at": "a.py:2", "who": "ada", "said": "why **two**"}, {"id": "T2", "at": "far.py:9", "who": "bob", "said": "and here"}, {"id": "IC_1", "at": "the pull request:0", "who": "eve", "said": "to all of it", "yes": False}]))
  w.until("to main +script"); w.type("/changes\r"); w.until("why two"); w.until("far.py"); w.until("and here"); w.until("the pull request"); w.until("to all of it")
  x, y = w.find(r"\+ 2"); w.press(x + 2, y); w.rest(0.2); w.type("\r"); w.until("About a.py:2"); w.type("so it is\r"); w.until("g to GitHub"); w.until("p pull request"); w.until("esc close")
  w.type("g"); w.until("GitHub did not take it"); w.until("so it is")

def shows_branch(w):
  """The top names the branch of the folder in which the agent works, with its changed lines, also while GitHub is slow, then its pull request. A press opens each."""
  import os
  tools, opened = w.base / "tools", w.base / "opened"
  tools.mkdir()
  (tools / "gh").write_text(f"""#!/bin/sh\nn=0; while [ ! -e {w.base}/answers ] && [ $n -lt 600 ]; do sleep 0.1; n=$((n + 1)); done\n""" + """echo '{"number": 128, "state": "OPEN", "isDraft": true, "url": "https://github.com/a/b/pull/128", "title": "x"}'\n""")
  for one in "open", "xdg-open": (tools / one).write_text(f'#!/bin/sh\necho "$1" > {opened}\n')
  for one in tools.iterdir(): one.chmod(0o755)
  got = _shell(f"git init -q -b door . && git config user.email a@b && git config user.name a && printf 'one\\ntwo\\n' > a.py && git add a.py && git commit -qm first && git init -q --bare {w.base}/far.git && git remote add origin {w.base}/far.git && git push -qu origin door && git worktree add -q -b side {w.base}/side && printf 'one\\n2\\n3\\n' > a.py", "", w.room)
  assert got[0] == 0, got
  w.until("to main +script"); w.kill(); w.daemon()
  w.size, w.env = (120, 30), {"PATH": f"{tools}:{os.environ['PATH']}"}; w.open()
  w.until(r"door  \+2  −1(?!\d)"); assert "#128" not in w.text(), "GitHub answered before it was let"
  (w.base / "answers").touch()
  w.until(r"door  \+2  −1  #128 draft")
  w.press(*w.find("#128")); w.until("https|door")
  for _ in range(100):
    if opened.exists(): break
    w.read(0.05)
  assert opened.read_text() == "https://github.com/a/b/pull/128\n", "a press opened no pull request"
  w.press(*w.find(r"door  \+2")); w.until("Changes  1 file "); w.type("\x1b"); w.until(r"\A(?![\s\S]*Changes  1 file)")
  w.type(f"go {w.base}/side\r"); w.until("in the side"); w.until(r"\A[^\n]*\bside\b"); assert "+2" not in w.text().split("\n")[0], w.text()
  w.resize(60, 24); w.until("to main +script"); assert "side" not in w.text().split("\n")[0], "a narrow top holds the branch"

def shows_checks(w):
  """Beside the pull request stands whether its checks run, passed or failed, and a press leads to the one that failed. A job that is tried again counts by its last try, and a command to GitHub looks at once."""
  import json, os
  tools, opened, pull = w.base / "tools", w.base / "opened", w.base / "pull"
  job = lambda name, n, ended, run=1: {"__typename": "CheckRun", "name": name, "workflowName": "all", "status": "COMPLETED" if ended else "IN_PROGRESS", "conclusion": ended, "startedAt": f"2026-01-01T00:0{n}:00Z", "detailsUrl": f"https://github.com/a/b/actions/runs/{run}/job/{n}"}
  def now(*those): pull.write_text(json.dumps({"number": 128, "state": "OPEN", "isDraft": False, "url": "https://github.com/a/b/pull/128", "title": "x", "statusCheckRollup": those}))
  tools.mkdir(); (tools / "gh").write_text(f"#!/bin/sh\ncat {pull}\n")
  for one in "open", "xdg-open": (tools / one).write_text(f'#!/bin/sh\necho "$1" > {opened}\n')
  for one in tools.iterdir(): one.chmod(0o755)
  now(job("lint", 1, "FAILURE"), job("lint", 4, ""), job("build", 2, "SUCCESS"), {"__typename": "StatusContext", "context": "preview", "state": "PENDING", "targetUrl": "https://a.b/c"})
  got = _shell(f"git init -q -b door . && git config user.email a@b && git config user.name a && echo one > a.py && git add a.py && git commit -qm first && git init -q --bare {w.base}/far.git && git remote add origin {w.base}/far.git && git push -qu origin door", "", w.room)
  assert got[0] == 0, got
  w.until("to main +script"); w.kill(); w.daemon()
  w.size, w.env = (120, 30), {"PATH": f"{tools}:{os.environ['PATH']}"}; w.open()
  ink = lambda seek: next(w.screen.buffer[y][line.index(seek)].fg for y, line in enumerate(w.screen.display) if seek in line)
  w.until("#128  ◌ 1/3"); works = ink("◌")
  now(job("lint", 1, "SUCCESS"), job("test the door", 2, "FAILURE"), job("build", 3, "SKIPPED")); w.type("Go\r"); w.until("#128  ✗ test the door"); assert len({works, ink("✗"), ink("#128")}) == 3, "a failure has the ink of what works, or of what rests"
  w.press(*w.find("✗ test"))
  for _ in range(100):
    if opened.exists(): break
    w.read(0.05)
  assert opened.read_text() == "https://github.com/a/b/actions/runs/1/job/2\n", "a press opened no page of the check"
  w.until("looked 1"); now(job("lint", 1, "FAILURE"), job("lint", 2, "FAILURE", 2), job("build", 3, "SUCCESS")); w.type("Go\r"); w.until(r"#128  ✗ lint \+1")
  w.until("looked 2"); now(job("lint", 1, "SUCCESS")); w.type("Go\r"); w.until("#128  ✓"); assert ink("✓") == ink("#128"), "what went well is loud"

def talks(w):
  """He asks at several lines, at one that went and at a folder, in a folder below the top of the repository. The agent answers right there, he settles one, and the page has one row for each, which leads there. More lines take one comment too."""
  at = w.room / "src"; at.mkdir()
  (at / "log.py").write_text("def one():\n  twice()\n  return 1\n")
  assert (got := _shell(f"cd .. && git init -q . && git config user.email a@b && git config user.name a && git add {w.room.name}/src && git commit -qm first", "", w.room))[0] == 0, got
  (at / "log.py").write_text("def one():\n  with lock():\n    once()\n    twice()\n  return 1\n")
  w.until("to main +script"); w.type("Go\r"); w.until("it is ready")
  w.type("/changes\r"); w.until(r"\+   with lock"); x, y = w.find(r"\+   with lock"); w.press(x + 4, y); w.until("enter comment")
  w.type("JJ"); w.until("esc clear"); w.type("a"); w.until("Ask at src/log.py:2-4"); w.type("why twice?\r")
  w.until(r"(?s)twice\(\)\s.*lines 2 to 4.*why twice\?.*for the lock.* return 1")
  x, y = w.find(r"−   twice"); w.press(x + 4, y); w.until("ask here"); w.type("a"); w.until("Ask at src/log.py:2(?!-)"); w.type("is it gone?\r")
  w.until(r"(?s)with lock\(\):.*− twice\(\).*is it gone\?.*for the lock.*once\(\)")
  w.press(*w.find("/src/|src/(?=log)")); w.until("Ask at src(?!/)"); w.type("what is it for?\r"); w.until(r"(?s)▰ \S*src +all of the folder.*what is it for\?.*for the lock.*log.py")
  x, y = w.find(r"\+     twice"); w.press(x + 6, y); w.until("d settle"); w.type("d"); w.until(r"\A(?![\s\S]*why twice)"); w.until("is it gone")
  x, y = w.find(r"\+   with lock"); w.press(x + 4, y); w.until("d settle"); w.type("J"); w.until("esc clear"); w.type("\r"); w.until("About .*src/log.py:2-3"); w.type("one name\r"); w.until("send 1 comment")
  w.type("\x1b"); w.until("to main +script")
  w.until(r"(?s)src/log.py:2-4 .*for the lock.*2 comments  ✓ settled.*src/log.py:2 .*for the lock.*src  main"); assert "why twice" not in w.text() and "is it gone" not in w.text(), w.text()
  w.press(*w.find("src/log.py:2 ")); w.until("(?s)Discussions +2.*is it gone")

def shown_by_agent(w):
  """An agent opens the changes in the window: they say that nobody looked yet, and a key of the person looks. Nothing is sent for him, and nothing lands in his input."""
  assert _shell("git init -q . && git config user.email a@b && git config user.name a && printf 'one\\ntwo\\n' > a.py && git add a.py && git commit -qm first && printf 'one\\n2\\n' > a.py", "", w.room)[0] == 0
  w.until("to main +script"); w.type("Go\r"); w.until("Nobody looked at the changes here yet"); w.rest(0.5)
  assert not any(one in w.text() for one in ("/changes HEAD", "refused", "Looking at what changed")), w.text()
  w.type("r"); w.until("− two"); w.until(r"\+ 2"); w.type("\x1b"); w.until(r"\A(?![\s\S]*− two)")
  w.type("Go\r"); w.until("− two"); w.rest(0.5)
  assert not any(one in w.text() for one in ("/changes HEAD", "refused")), w.text()

WINDOWS = {"talks_at_lines": ("said = [t for t in history if t[0][:1] == '@' and ' about ' in t[0]]\nif said: say('for the ' + 'lock', about=said[-1][0].split(' about ')[1])\nelse: say('it is ' + 'ready')", talks), "shows_checks": ("n = globals().get('n', 0) + 1\nawait bash('gh pr view > /dev/null')\nsay(f'looked {n}')", shows_checks), "shown_by_agent": ("say('/changes', about='/')\nsay('it is ' + 'open')", shown_by_agent), "shows_branch": ("me.cwd = [t[1] for t in history if t[0][:1] == '@' and t[1][:3] == 'go '][-1].split()[1]\nawait bash('echo x > new')\nawait bash('rm new')\nsay('in the ' + 'side')", shows_branch), "shows_threads": ("say('ready')", shows_threads), "reads_changes": ("say('ready')", reads)}
WINDOW_PLANTS = {"talks_at_lines": ("def there(path): return own.base + path.removeprefix(own.prefix)", "def there(path): return path"), "shows_checks": ("*named, *checked(pull)", "*named"), "shown_by_agent": ('  if me.acting: ask_again(since or "HEAD")', '  if True: ask_again(since or "HEAD")'), "shows_branch": ('{"cwd": agents.get(state("view").agent, {}).get("folder") or "."}', '{"cwd": "."}')}
