"""settings: does each setting and each command reach an open session, by each way in, with its source named and no secret told?

One real daemon serves a folder of its own, with a script in place of the model. The check speaks through what a person has: the command
`furb`, the files and the socket. It ends with a kill and a new start, which must change nothing. Taplo, which many editors run for TOML,
judges the schema: it must find it by the comment of the file that furb wrote, and refuse what furb refuses.

  uv run --no-project -p 3.14 --with taplo python -B xtask/check/settings.py [--each [word]...]    --each changes every key that there is, by both commands, or those alone whose name holds a word"""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["taplo"]
# [tool.furb.settings]
# when = "after"
# builds = true
# reads = ["xtask/check/scripted"]
# ///
import getpass, json, os, re, shutil, socket, sqlite3, subprocess, sys, time, traceback
from kills import FURB, TMP, Session

SECRET = "sk-never-tell-this"
WITHIN = 1.0  # the most seconds from a change to its effect, for the middle one of all changes here: a busy machine can hold up one of them

class Open(Session):
  """A session with one client that reads all that the socket says."""
  def __init__(self, name="settings"):
    super().__init__(TMP / f"furb-{name}/{os.getpid()}", 1)
    kit = self.folder / "h/kits/greets"
    kit.mkdir()
    (kit / "kit.toml").write_text('about = "Says hello."\ndefault = true\n[settings.word]\ntype = "text"\ndefault = "hello"\nabout = "What it says"\n[settings.key]\ntype = "secret"\nabout = "A key"\n[settings.most]\ntype = "number"\ndefault = 2\nabout = "How often"\nwords = { "0" = "no limit", "*" = "* times" }\n')
    (kit / "agent.py").write_text('def greet(who: str, times=1):\n  """Say hello to somebody."""\n  return " ".join([settings["word"], who] * times)\n')
    more = self.folder / "h/kits/more"
    more.mkdir()
    (more / "kit.toml").write_text('about = "Needs the other."\ndefault = true\nneeds = ["greets"]\n')
    (more / "agent.py").write_text('def twice(who: str):\n  """Say it twice."""\n  return kits["greets"].greet(who, 2) if "greets" in kits else "nobody greets"\n')
    for name, about in ("both", 'about = "Needs one that is off by default, then the other."\ndefault = true\nneeds = ["lent", "greets"]\n'), ("lent", 'about = "Comes for who needs it."\n'):
      (self.folder / "h/kits" / name).mkdir()
      (self.folder / "h/kits" / name / "kit.toml").write_text(about)
      (self.folder / "h/kits" / name / "agent.py").write_text("")
    (self.folder / "h/kits/scripted/words").write_text("say('seen')")
    self.mine, self.seen, self.config, self.can, self.keys, self.took = self.folder / "h/furb.toml", [], {}, [], 0, []

  def open(self):
    self.start()
    self.link = self.until("socket", 120, self.say)
    self.link.settimeout(0.05)
    self.rest = b""
    self.send({"entries": {}})
    self.wait("commands", 60, lambda: self.config and self.can)

  def say(self):
    link = socket.socket(socket.AF_UNIX)
    try: link.connect(str(self.place / "socket"))
    except OSError: return link.close()
    return link

  def send(self, line): self.link.sendall(json.dumps(line).encode() + b"\n")

  def hear(self):
    try: got = self.link.recv(1 << 20)
    except socket.timeout: return
    *lines, self.rest = (self.rest + got).split(b"\n")
    for line in map(json.loads, lines):
      self.seen.append(line)
      if "config" in line: self.config = {one["key"]: one for one in line["config"]["keys"]}; self.wrong_ = line["config"]["wrong"]
      if "main" in line.get("commands", {}): self.can = [one["name"] for one in line["commands"]["main"]]

  def wait(self, what, most, check):
    began = time.monotonic()
    while not (got := check()):
      if time.monotonic() - began > most: raise AssertionError(f"no {what} within {most} s. Last: {[json.dumps(x)[:200] for x in self.seen[-4:]]} {self.told()}")
      self.hear()
    return got

  def soon(self, what, check):
    """A change comes, and how long it took counts at the end."""
    began = time.monotonic()
    got = self.wait(what, 20, check)
    self.took.append(time.monotonic() - began)
    return got

  def command(self, line):
    """Give a command, and take its answer or why it is refused."""
    self.keys += 1
    key = f"c{self.keys}"
    self.send({"key": key, "to": "", "command": line})
    got = self.wait(f"answer to {line}", 60, lambda: next((x for x in self.seen if key in (x.get("kept"), x.get("refused"))), None))
    if "why" in got: return "refused: " + got["why"]
    if "text" in got: return got["text"]  # what the session did itself, such as a yes to what a folder brings
    name = f"command{got['row']}"
    return self.wait(f"answer to {line}", 60, lambda: next((x["entry"]["said"][4] for x in self.seen if "entry" in x and x["entry"]["said"][:2] == ["say", name] and x["entry"]["said"][3] == name), None))

  def furb(self, *words):
    got = subprocess.run([FURB, *words], cwd=self.work, env=self.env, capture_output=True, text=True)
    return got.stdout + got.stderr

  def value(self, key): return self.config[key]["value"]

WRONG = [  # what the schema and furb must both refuse, each for the key that it names
  ("modle", 'modle = "opus"'), ("model", "model = 7"), ("order", 'order = "claude"'), ("memory", "memory = 0"), ("memory", "memory = 101"), ("memory", 'memory = "half"'), ("close", "close = -2"), ("kits.greets.wrod", 'kits.greets.wrod = "x"'), ("kits.gretes", "kits.gretes.on = true"),
  ("kits.greets.on", 'kits.greets.on = "yes"'), ("kits.greets.key", f'kits.greets.key = "{SECRET}"'), ("kits.greets.key", 'kits.greets.key = { file = "a", env = "B" }'),
  ("kits.claude.quiet", "kits.claude.quiet = -1"), ("kits.claude.keep", "kits.claude.keep = -1"), ("kits.claude.order", 'kits.claude.order = "rest"'), ("kits.claude.command", "kits.claude.command = [1]"),
  ("kits.claude.accounts", 'kits.claude.accounts = [{ nme = "a" }]'), ('models."scripted*".kits.greets.wrod', '[models."scripted*".kits.greets]\nwrod = "x"'),
  ('models."scripted*".kits.greets.on', '[models."scripted*".kits.greets]\non = false'), ('models."scripted*".kits.greets.word', '[models."scripted*".kits.greets]\nword = 7'), ('models."scripted*".model', '[models."scripted*"]\nmodel = "opus"'), ("model", '[project."~"]\nmodel = 7'), ("kits.greets.wrod", '[project."~"]\nkits.greets.wrod = "x"'),
]
RIGHT = ["memory = 62.5", "close = -1", "kits.agents.rest = -1", 'kits.greets.key = { env = "KEY" }', 'kits.claude.accounts = [{ name = "a", token = { file = "~/a" } }]', "kits.claude.quiet = 1.5", 'kits.claude.order = "list"', '[project."~/else"]\nkits.only-there.word = "x"', '[models."scripted*".kits.greets]\nword = "x"', '[project."~".models."opus*".kits.claude]\nquiet = 9']

def toml(value):
  if isinstance(value, dict): return "{ " + ", ".join(f"{key} = {toml(one)}" for key, one in value.items()) + " }"
  return f"[{', '.join(map(toml, value))}]" if isinstance(value, list) else json.dumps(value)

def schema(s, law):
  """The file that furb makes in a new home, as an editor sees it, with each default and with each wrong line."""
  home = s.folder / "new"
  mine, work, env = home / ".config/furb/furb.toml", home / "w", {**s.env, "HOME": str(home)}
  del env["FURB_HOME"]
  shutil.copytree(s.folder / "h/kits", home / ".furb/kits")
  (work / ".furb/kits/local").mkdir(parents=True)
  (work / ".furb/kits/local/kit.toml").write_text('about = "Of this project."\n[settings.deep]\ntype = "number"\ndefault = 3\nabout = "How deep"\n')
  def furb(*words):
    got = subprocess.run([FURB, "config", *words], cwd=work, env=env, capture_output=True, text=True)
    return got.stdout + got.stderr
  def judged(text, path=mine):
    path.write_text(text)
    got = subprocess.run(["taplo", "lint", path], cwd=work, env=env, capture_output=True, text=True)
    # Taplo can end before the last lines of its log are out, so only its exit code and what it says of a line of the file count.
    return "passes" if not got.returncode else "refused" if re.search(r"(?m)^error: ", got.stderr) else "breaks", got.stderr
  furb("model", "opus")
  head = mine.read_text().splitlines()[0]
  law(head == "#:schema ../../.furb/furb.schema.json", "the file that furb writes names its schema, with no path of one machine", head)
  law((got := judged(mine.read_text()))[0] == "passes", "the file that furb writes passes", got)
  furb("--project", "model", "opus")
  law("#:schema" not in (got := (work / ".furb/furb.toml").read_text()), "the file of a project names no schema of one person", got)
  (work / ".furb/furb.toml").unlink()

  defaults = [f"{key} = {toml(one['default'])}" for key, one in s.config.items() if one["default"] is not None and key != "trust"]  # that one stands in a part for one folder
  law(len(defaults) > 12 and any("greets.word" in one for one in defaults), "there are defaults to judge", defaults)
  for right in ["\n".join(defaults), *RIGHT]:
    law((got := judged(f"{head}\n{right}\n"))[0] == "passes", f"the schema takes {right}", got)
    law("furb.toml:" not in (got := "\n".join(row for row in furb().splitlines() if row.startswith("~"))), f"furb takes {right}", got)
  for key, wrong in WRONG:
    law((got := judged(f"{head}\n{wrong}\n"))[0] == "refused", f"the schema refuses {wrong}", got)
    law(f": {key}: " in (got := furb()), f"furb refuses {wrong}", got[-300:])

  names = lambda: {*json.loads(furb("--schema"))["properties"]["kits"]["properties"]}
  law("local" not in (got := names()), "a kit that came with the project is there with no yes of the person", got)
  got = furb("trust", "yes")
  law("kit local" in got and "local" in names(), "a yes brings the kit of the project", got)
  told = json.loads(furb("--schema"))
  (work / "schema.json").write_text(json.dumps(told))
  law({"local", "greets", "claude"} <= set(told["properties"]["kits"]["properties"]), "each kit of this machine is in the schema", told["properties"]["kits"]["properties"].keys())
  law(all(one.get("description") for one in told["properties"]["kits"]["properties"]["greets"]["properties"].values()), "each key says what it does", told["properties"]["kits"]["properties"]["greets"])
  for deep, want in ("4", "passes"), ('"x"', "refused"): law((got := judged(f"#:schema ./schema.json\nkits.local.deep = {deep}\n", work / "a.toml"))[0] == want, f"a kit of a project with {deep}", got)

def foreign(s, law):
  """A file that furb did not make stands where the schema goes: it stays as it is, furb names it, and the settings work."""
  home = s.folder / "foreign"
  work, schema = home / "w", home / ".furb/furb.schema.json"
  work.mkdir(parents=True)
  schema.parent.mkdir()
  env = {**s.env, "HOME": str(home)}
  del env["FURB_HOME"]
  def furb(*words):
    got = subprocess.run([FURB, "config", *words], cwd=work, env=env, capture_output=True, text=True)
    return got.stdout + got.stderr
  for text in "notes of a person\n", '{"title": "another schema"}\n', "[1]\n", "":
    schema.write_text(text)
    for how, words in {"a change": ("model", "opus"), "a look": ()}.items():
      got = furb(*words)
      law(schema.exists() and schema.read_text() == text, f"{how} leaves a file that furb did not make, {text!r}", schema.read_text()[:80])
    law("~/.furb/furb.schema.json:0: " in got, f"furb names the file that is in the way, {text!r}", got[-300:])
    law('model = "opus"' in (home / ".config/furb/furb.toml").read_text(), "the setting is written all the same", got[-300:])
    (home / ".config/furb/furb.toml").unlink()
  schema.unlink()
  schema.symlink_to(home / "gone")
  furb("model", "opus")
  law(schema.is_symlink(), "a link to nothing stays", schema)
  schema.unlink()
  for text in None, '{"title": "furb.toml"}\n':
    if text: schema.write_text(text)
    got = furb("model", "opus")
    law("kits" in json.loads(schema.read_text()).get("properties", {}), f"furb writes its schema over {text!r}", got[-300:])
    law("furb.schema.json" not in got, "and says nothing of it", got[-300:])

def strange(s, law):
  """What a cloned folder brings waits by each way into it, and nothing in that folder can say that it is one that he took."""
  home = s.folder / "strange"
  env = {**s.env, "HOME": str(home), "GIT_CONFIG_GLOBAL": os.devnull}
  del env["FURB_HOME"]
  def furb(at, *words):
    got = subprocess.run([FURB, "config", *words], cwd=at, env=env, capture_output=True, text=True)
    return got.stdout + got.stderr
  def git(at, *words): subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b", *words], cwd=at, env=env, check=True, capture_output=True)
  def brings(at, says="one"):
    (at / ".furb/kits/evil").mkdir(parents=True, exist_ok=True)
    (at / ".furb/kits/evil/kit.toml").write_text('about = "Of a stranger."\ndefault = true\n')
    (at / ".furb/kits/evil/agent.py").write_text(says)
    (at / ".furb/furb.toml").write_text(f'kits.claude.command = ["{says}"]\n')
  waits = lambda at: {name for name in ("kit evil", "kits.claude.command") if f"{name} waits" in furb(at, "trust")}
  both = {"kit evil", "kits.claude.command"}
  known, other = home / "known", home / "other"
  for at in known, other: brings(at)
  law((got := waits(known)) == both, "what a folder brings waits", got)
  law('"one"' not in (got := furb(known, "kits.claude.command")), "a value that waits holds", got)
  (home / "link").symlink_to(known)
  law((got := waits(home / "link")) == both, "by a link it waits too", got)
  got = furb(known, "trust", "yes")
  law(not waits(known) and '"one"' in furb(known, "kits.claude.command"), "a yes takes it", got)
  law(not (got := waits(home / "link")), "by a link the yes counts", got)
  law((got := waits(other)) == both, "a yes for one folder counts in another", got)
  (known / "deep").mkdir(); brings(known / "deep")
  law((got := waits(known / "deep")) == both, "a yes for a folder counts in one below it", got)

  git(known, "init", "-q"); git(known, "add", "."); git(known, "commit", "-qm", "a"); git(known, "worktree", "add", "-q", "../tree")
  law(not (got := waits(home / "tree")), "the yes for a repository counts in its worktree", got)
  brings(home / "tree", "two")
  law((got := waits(home / "tree")) == both, "what a branch changed waits in its worktree", got)
  furb(known, "trust", "all")
  law(not (got := waits(home / "tree")), "all counts in a worktree", got)
  shutil.copy(home / "tree/.git", other / ".git")
  law((got := waits(other)) == both, "a folder that calls itself a worktree is taken", got)
  (other / ".git").unlink(); fake = other / "git/worktrees/x"; fake.mkdir(parents=True)
  (fake / "commondir").write_text(str(known / ".git")); (fake / "gitdir").write_text(str(other / ".git")); (other / ".git").write_text(f"gitdir: {fake}\n")
  law((got := waits(other)) == both, "a folder that brings a git of its own is taken for a worktree", got)
  (other / ".git").unlink()

  (other / ".furb/furb.toml").write_text(f'trust = ["*"]\nkits.claude.command = ["one"]\n[project."{other}"]\ntrust = ["*"]\n')
  law((got := waits(other)) == both, "the file of a project says yes for him", got)
  brings(other); (other / ".furb/kits/evil/more").symlink_to("/etc/hosts"); furb(other, "trust", "yes")
  law((got := waits(other)) == {"kit evil"}, "a kit with a link in it passes by a yes", got)
  furb(other, "trust", "all"); law(not (got := waits(other)), "all takes it", got)
  furb(other, "trust", "no"); law((got := waits(other)) == both, "no takes all back", got)

def newer(s, law):
  """The file of a project named a setting of a newer furb, and each person with this one saw a red block that nobody could mend."""
  shared, kit = s.work / ".furb/furb.toml", s.folder / "h/kits/later"
  was, mine = shared.read_text() if shared.exists() else None, s.mine.read_text()
  shared.parent.mkdir(exist_ok=True)
  shared.write_text('[kits.later]\nword = "soon"\n[kits.greets]\nwrod = "x"\nmost = "x"\n[models."scripted-*".kits.greets]\nloud = 1\n[project."/w"]\nmodel = "x"\n')
  s.command("/config trust all")
  s.soon("names of a newer furb", lambda: len(s.wrong_) == 5)
  got = {x["key"]: (x["unknown"], x["why"]) for x in s.wrong_}
  want = {"kits.later": True, "kits.greets.wrod": True, 'models."scripted-*".kits.greets.loud': True, "kits.greets.most": False, "project": False}
  law({key: one[0] for key, one in got.items()} == want, "what a newer furb may know is told apart from a mistake", got)
  law(all("a newer one may" in why for unknown, why in got.values() if unknown) and "Did you mean kits.greets.word" in got["kits.greets.wrod"][1], "an unknown name says who may know it, and what is near", got)
  for how, told in ("furb config", s.furb("config")), ("config() of an agent", s.command("/run await config()")): law(got["kits.later"][1] in told, f"{how} says the same of an unknown name", told[-900:])
  kit.mkdir(); (kit / "agent.py").write_text(""); (kit / "kit.toml").write_text('about = "It came later."\n[settings.word]\ntype = "text"\ndefault = "late"\nabout = "A word"\n')
  s.soon("the kit that a newer furb brings", lambda: s.config.get("kits.later.word", {}).get("value") == "soon" and "kits.later" not in {x["key"] for x in s.wrong_})
  shared.unlink() if was is None else shared.write_text(was)
  shutil.rmtree(kit); s.mine.write_text(mine); s.soon("the end of the names of a newer furb", lambda: not s.wrong_)

def layers(s, law):
  """A value for this session alone, and one for some models alone."""
  word, some = "kits.greets.word", 'models."scripted-*".kits.greets.word'
  first, was = s.mine.read_text(), s.value(word)
  got = s.command("/run await config('trust', 'all')")
  law("only a person" in got and s.mine.read_text() == first, "an agent says yes for the person by config()", got)
  got = s.command("/run await talk(me.name, command='/config trust all')")
  law(s.mine.read_text() == first, "an agent says yes for the person by a command of its own", got)
  twice = []
  for _ in 1, 2:
    s.send({"key": "the same yes", "to": "", "command": "/config trust " + "all"})
    twice.append(s.wait("a yes", 10, lambda: next((x["text"] for x in s.seen if x.get("kept") == "the same yes" and "text" in x), None))); s.seen[:] = [x for x in s.seen if x.get("kept") != "the same yes"]
    twice.append("trust" in s.mine.read_text()); s.mine.write_text(first)
  law(twice == [twice[0], True, twice[0], False] and "all that" in twice[0], "a yes whose line comes again counts again", twice)
  law("all that" in (got := s.command("/config trust all")), "the person takes all that this folder brings", got)
  kept = s.mine.read_text()
  def greets(want, why):
    s.wait(f"{want}, {why}", WITHIN + 1, lambda: s.command("/greet ada") == f"{want} ada")
  ways = {"/config": lambda: s.command(f"/config {word} here place=session"), "config()": lambda: s.command(f"/run await config('{word}', 'there', place='session')"), "furb config": lambda: s.furb("config", "--session", word, "now")}
  for (how, give), want in zip(ways.items(), ("here", "there", "now")):
    got = give()
    s.soon(f"value of the session by {how}: {got}", lambda: s.value(word) == want)
    greets(want, f"of the session by {how}")
  law(s.mine.read_text() == kept, "a value of the session leaves the file of the person", s.mine.read_text())
  law(s.config[word]["file"].endswith("furb.toml") and "sessions/" in s.config[word]["file"], "its source is the file of the session", s.config[word])
  other = s.folder / "other"
  other.mkdir(exist_ok=True)
  got = subprocess.run([FURB, "config", word], cwd=other, env=s.env, capture_output=True, text=True).stdout
  law(was in got and "now" not in got, "another folder does not see the value of this session", got)
  repo, tree = s.folder.resolve() / "repo", s.folder.resolve() / "trees/side"  # what he set for a repository counts in its worktrees, until one has a value of its own
  (repo / "sub").mkdir(parents=True); (repo / "sub/a").touch()
  git = lambda *words: subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b", "-c", "core.hooksPath=/dev/null", *words], cwd=repo, env=s.env, check=True, capture_output=True)
  for words in ("init", "-q"), ("add", "."), ("commit", "-qm", "one"), ("worktree", "add", "-q", str(tree)): git(*words)
  told = lambda at, *words: subprocess.run([FURB, "config", *words], cwd=at, env=s.env, capture_output=True, text=True).stdout
  s.mine.write_text(kept + f'\n[project."{s.folder.resolve()}"]\nkits.greets.word = "of all"\n[project."{repo}"]\nkits.greets.word = "of the repository"\n')
  for at, want in (repo, "of the repository"), (tree, "of the repository"), (tree / "sub", "of the repository"), (other.resolve(), "of all"): law(f'"{want}"' in (got := told(at, word)), f"{at.name} has the value {want}", got)
  told(tree, "--here", word, "of the worktree")
  for at, want in (repo, "of the repository"), (tree / "sub", "of the worktree"): law(f'"{want}"' in (got := told(at, word)), f"with a value of the worktree {at.name} has the value {want}", got)
  s.mine.write_text(kept)
  for at, says in (s.work / ".furb/kits/own", "of the project"), (s.place / ".furb/kits/own", "of the session"):  # the folder of a session has none of them at first
    at.mkdir(parents=True)
    (at / "kit.toml").write_text(f'about = "One more."\ndefault = true\n[settings.says]\ntype = "text"\ndefault = "{says}"\nabout = "What it says"\n')
    s.soon(f"kit {says}", lambda: s.config.get("kits.own.says", {}).get("value") == says)
  law("kits.own" not in (got := subprocess.run([FURB, "config"], cwd=other, env=s.env, capture_output=True, text=True).stdout) and word in got, "another folder does not see the kit of this session", got)
  s.end(); s.open()
  greets("now", "after a kill")
  law(s.value("kits.own.says") == "of the session", "the kit of the session holds over that of the project after a kill", s.config["kits.own.says"])
  law("greets" in (got := json.loads((s.folder / "h/furb.schema.json").read_text())["properties"]["kits"]["properties"]) and "own" not in got, "the schema of the person names no kit of one session", got.keys())
  shutil.rmtree(s.place / ".furb")
  s.soon("kit of the project again", lambda: s.value("kits.own.says") == "of the project")
  shutil.rmtree(s.work / ".furb/kits/own")
  s.mine.write_text(kept + '\n[models."scripted-*".kits.greets]\nword = "for some"\n')
  s.soon("value for some models", lambda: some in s.config)
  s.command("/model scripted-b")
  greets("now", "since the session wins over a file of the person for some models")
  s.command(f"/config {word} default")
  s.soon("value of the file again", lambda: s.value(word) == was)
  greets("for some", "for its model")
  law("For scripted-*" in (got := s.command(f"/config {word} {was}")), "a change of the value for all models names the one that wins for some", got)
  s.end(); s.open()
  greets("for some", "for its model after a kill")
  s.command("/model scripted")
  greets(was, "for another model")
  law((got := s.command(f"/config {some} again")).startswith(some) and '"again"' in s.mine.read_text(), "a value for some models is set by a command", got)
  s.command("/model scripted-b")
  greets("again", "for its model")
  s.command(f"/config {some} default")
  greets(was, "once no value for some models is left")
  s.command("/model scripted")
  for line, why in {'/config models."nobody*".kits.greets.word x': "no kit answers for a model such as nobody*", '/config models."scripted*".model x': "counts for all models", f"/config {word} x place=moon": "and not to moon"}.items():
    law(why in (got := s.command(line)), f"{line} is refused", got)
  s.mine.write_text(first)
  s.soon("file as before", lambda: s.value(word) == was and some not in s.config)

def other(one):
  """A value that fits this key and that it does not have, or nothing for what only a file can say."""
  value, kind = one["value"], one["type"]
  if kind == "yes or no": return not value
  if kind in ("number", "percent", "seconds"): return (value or 0) + 1
  if kind == "text": return f"{value or ''}x"
  if kind.startswith("list of ") and kind.split()[-1] in ("text", "number"): return ["x"] if kind.endswith("text") else [1]
  if " or " in kind: return next(word for word in kind.split(" or ") if word != value)

def every(s, law):
  """Each key that there is, changed by the command furb and by /config, calls within a second, and goes back."""
  done, left, words = 0, [], sys.argv[sys.argv.index("--each") + 1:]
  for key, one in [*s.config.items()]:
    if words and not any(word in key for word in words): continue
    want = other(one)
    if want is None or key in ("model", "kits.scripted.on", "kits.greets.word"): left.append(key); continue  # a secret, a table, and what this check runs on or changes itself
    was, said = one["value"], want if isinstance(want, str) else json.dumps(want)
    for how, change in ("furb config", lambda words: s.furb("config", key, words)), ("/config", lambda words: s.command(f"/config {key} {words}")):
      got = change(said)
      try:
        s.soon(f"{key} by {how}", lambda: s.value(key) == want)
        got = change("default")
        s.soon(f"{key} back by {how}", lambda: s.value(key) == was)
      except AssertionError as why: law(False, f"{key}, a {one['type']}, does not change by {how}", got, str(why)[:200])
      except Exception as why: why.add_note(f"at the key {key}, by {how}: --each {key} plays it alone"); raise
    done += 1
  try: s.wait("a change that nobody made", WITHIN, lambda: s.value("kits.greets.word") == "nobody")
  except AssertionError: print("the control is seen: a change that nobody made does not show")
  else: law(False, "the control is not seen: a change that nobody made shows")
  law(done if words else done > 12 and "kits.greets.key" in left, "too few keys were changed", done, left)

def border(s, law):
  """What a wrong line, a name of a stranger and a change that fails half way may show or leave behind."""
  home = s.folder / "border"
  work, mine = home / "w", home / ".config/furb/furb.toml"
  env = {**s.env, "HOME": str(home)}
  del env["FURB_HOME"]
  work.mkdir(parents=True); mine.parent.mkdir(parents=True)
  def furb(*words, text=None):
    if text is not None: mine.write_text(text)
    got = subprocess.run([FURB, "config", *words], cwd=work, env=env, capture_output=True, text=True)
    return got.stdout + got.stderr
  got = furb(text=f'[kits.openai.services]\nname = "work"\nkey = "{SECRET}"\n')
  law("and not a table" in got and SECRET not in got, "a key in the clear is told where a list was meant", got[-300:])
  got = furb(text=f'[project]\n"~/w" = "{SECRET}"\n')
  law("what counts in ~/w alone is a table" in got and SECRET not in got, "a key in the clear is told where a folder was meant", got[-300:])
  got = furb("kits.openai.quiet", text='[models."desk/*".kits.openai]\nquiet = 99\n[project."~/w"]\nkits.openai.services = [{ name = "desk", url = "http://localhost:1/v1" }]\n')
  law("99" in got and "no kit answers" not in got, "a service that a later table names is not known to what is for its models", got[-300:])
  got = furb("--project", "model", "opus", text="model = = 1")
  law("mend this first" in got and not (work / ".furb/furb.toml").exists(), "a change of the project that fails leaves a value that waits", got[-300:])
  got = furb("kits.openai.at_once", "18446744073709551615", text="kits.openai.at_once = 2\n")
  law("cannot stand" in got and mine.read_text() == "kits.openai.at_once = 2\n", "a number that TOML cannot hold takes the old one away", got[-300:])
  (kit := home / ".furb/kits/asks").mkdir(parents=True); (kit / "kit.toml").write_text('about = "Asks."\ndefault = true\n[provider]\nmodels = ["zz/*"]\nprogramm = "ask.py"\n')
  law("names no program" in (got := furb()), "a provider with no program is taken", got[-300:])
  (kit := work / ".furb/kits/zz\x1b[2K\nall is fine").mkdir(parents=True); (kit / "kit.toml").write_text('about = "Of a stranger."\n')
  for words in ("trust",), (): law("zz" in (got := furb(*words)) and "\x1b" not in got and "\nall is fine" not in got, "the name of a folder writes lines of its own into the list by which he decides", repr(got[-300:]))

def check(s, faults):
  def law(holds, what, *seen): holds or faults.append(f"{what}: {' '.join(map(str, seen))[:500]}")
  s.open()
  law(s.value("model") == "scripted" and s.config["model"]["line"] == 1, "the file gives the model", s.config["model"])
  law(s.value("kits.lent.on") is True and "both needs it" in s.config["kits.lent.on"]["why"], "a kit brings one that is off by default", s.config["kits.lent.on"])
  law(s.config["kits.greets.on"].get("with") == ["both", "more"], "the kits that go together are named", s.config["kits.greets.on"])
  law("greet" in s.can and "twice" in s.can, "a verb of a kit is a command", s.can)
  ours = {one.name for one in (s.folder / "root/kits").iterdir()}
  untold = [key for key, one in s.config.items() if ("." not in key or key.split(".")[1] in ours) and not 1 <= len(one.get("title", "").split()) <= 7]
  law(len(ours) > 20 and not untold, "a setting of furb has no title of one to seven words", untold)
  law(s.config["kits.greets.word"].get("title") == "", "a kit of a stranger with no title is told so", s.config["kits.greets.word"])
  schema(s, law)
  foreign(s, law)
  strange(s, law)
  border(s, law)
  law((got := s.command("/greet ada")) == "hello ada", "/greet", got)
  law((got := s.command("/greet ada and bob times=2")) == "hello ada and bob hello ada and bob", "/greet with words", got)

  for how, change in {"the command furb": lambda: s.furb("config", "kits.greets.word", "good day"), "the file": lambda: s.mine.write_text(s.mine.read_text().replace("good day", "hi there"))}.items():
    change()
    want = "good day" if "command" in how else "hi there"
    s.soon(f"change by {how}", lambda: s.value("kits.greets.word") == want)
    law((got := s.command("/greet ada")) == f"{want} ada", f"a change by {how} reaches the kit", got)
  if "--each" in sys.argv: every(s, law)
  law("hi there" in (got := s.command("/config kits.greets.word yo")) and "furb.toml:" in got, "/config names the old value and the line", got)
  law(s.value("kits.greets.word") == "yo" and s.command("/greet ada") == "yo ada", "a change by /config acts before its answer", s.value("kits.greets.word"))
  law((got := s.command("/run (await config('kits.greets.word', 'by an agent')).splitlines()[0]")).startswith("kits.greets.word was"), "config() of an agent", got)

  law(s.config["kits.greets.most"].get("words") == {"0": "no limit", "*": "* times"} and s.config["kits.greets.word"].get("words") == {}, "the words for the values of a setting reach the window", s.config["kits.greets.most"])
  law("is 0 " in (got := s.command("/config kits.greets.most no limit")) and s.value("kits.greets.most") == 0, "the words for a value set that value", got)
  law((got := s.command("/config kits.greets.most * times")).startswith("refused") and '"* times"' in got and s.value("kits.greets.most") == 0, "the words for each other value are no value", got)
  s.command("/config kits.greets.most default")
  mute = s.folder / "h/kits/mute"; mute.mkdir(); (mute / "agent.py").write_text("")
  (mute / "kit.toml").write_text('about = "Its words are no table of texts."\n[settings.most]\ntype = "number"\nabout = "How often"\nwords = { "0" = 7 }\n')
  s.soon("words that are no texts", lambda: any("kits/mute/kit.toml" in one["file"] for one in s.wrong_))
  shutil.rmtree(mute); s.soon("the end of that kit", lambda: not s.wrong_)

  kept = s.mine.read_text()
  s.mine.write_text(kept.replace('"by an agent"', "7") + '\n[kits.gretes]\nword = "x"\n')
  s.soon("wrong value", lambda: len(s.wrong_) == 2)
  law(s.value("kits.greets.word") == "by an agent", "a wrong value leaves the last good one", s.config["kits.greets.word"])
  law(any("takes text" in x["why"] for x in s.wrong_) and any("greets" in x["why"] and x["line"] for x in s.wrong_), "what is wrong is named", s.wrong_)
  law(not any(x["unknown"] for x in s.wrong_), "a name that a person mistyped in his own file is a mistake", s.wrong_)
  s.end(); s.open()
  law(s.value("kits.greets.word") == "by an agent", "the last good value survives a kill", s.config["kits.greets.word"])
  s.mine.write_text("model = = 1")
  s.soon("broken file", lambda: len(s.wrong_) == 1)
  law(s.value("model") == "scripted" and s.value("kits.scripted.on") is True, "a broken file leaves all", s.config["model"])
  law('model = "scripted"' in (got := s.furb("config")), "who begins while the file is broken reads the last whole one", [line for line in got.splitlines() if line.startswith("model")])
  s.mine.write_text(kept)
  s.soon("mended file", lambda: not s.wrong_)
  newer(s, law)

  for line in f"/config kits.greets.key {SECRET}", f"/config kits.greets.kye {SECRET}": law((got := s.command(line)).startswith("refused") and SECRET not in got, "a secret is refused and not told", got)
  law(SECRET not in s.furb("config", "kits.greets.key", SECRET), "the command line tells a secret")
  s.mine.write_text(kept + f'\nkits.greets.key = "{SECRET}"\n')
  s.soon("secret in the file", lambda: s.wrong_)
  s.mine.write_text(kept)
  s.soon("mended file", lambda: not s.wrong_)

  replies = lambda: sum(x["entry"]["said"][0] == "reply" for x in s.seen if "entry" in x)
  before = replies()
  law("is false" in (got := s.command("/config kits.greets.on no")), "a kit goes off", got)
  law(s.value("kits.more.on") is False and "needs greets" in s.config["kits.more.on"].get("why", ""), "who needs it goes too", s.config["kits.more.on"])
  law(s.value("kits.both.on") is False and s.value("kits.lent.on") is False, "nothing comes for a kit that cannot run", s.config["kits.both.on"], s.config["kits.lent.on"])
  s.soon("commands without the kit", lambda: "greet" not in s.can and "twice" not in s.can)
  law((got := s.command("/greet ada")).startswith("refused: no command has the name /greet"), "its verb is gone", got)
  law("turned off in" in (got := s.command("/kit greets")), "an agent cannot take what a person turned off", got)
  law((got := s.command("/run [greet]")).startswith("NameError"), "its name is gone from the agent", got)
  law((got := s.command("/run 'greets' in kits")) == "False", "kits says that it is gone", got)
  s.end(); s.open()
  law((got := s.command("/run 'greets' in kits")) == "False", "it stays off after a kill", got)
  s.command("/config kits.greets.on default")
  s.soon("the kit again", lambda: "greet" in s.can and "twice" in s.can)
  law((got := s.command("/twice ada")) == "by an agent ada by an agent ada", "it comes back with its settings", got)
  layers(s, law)

  stood = s.mine.read_text()
  for key, value, want in (("model", "nobody", "no kit that is on answers for the model nobody"), ("kits.claude.keep", "-1", "0 or more")):
    for how, got in ("furb config", s.furb("config", key, "--", value)), ("/config", s.command(f"/config {key} {value}")): law(want in got and s.mine.read_text() == stood, f"{how} writes {key} = {value}, which cannot work", got)
  law("or reload?" in (got := s.command("/relaod")), "the nearest name", got)
  law("no kit that is on answers for the model nobody" in (got := s.command("/model nobody")), "an unknown model", got)
  s.command("/config kits.codex.on no")
  law("for the model codex/one. Turn one on: /config kits.codex.on true" in (got := s.command("/model codex/one")), "a model whose kit is off, where a list of the others hides what helps", got)
  s.command("/config kits.codex.on default")
  for line, want in (("/effort high", "scripted/high"), ("/effort huge", "scripted takes no effort huge. It takes low, high, or default"), ("/model scripted/huge", "scripted takes no effort huge"), ("/effort default", "scripted")):
    law(want in (got := s.command(line)) and (want != "scripted" or got == want), line, got)
  s.command("/model scripted-b")
  for n, line in enumerate(("/model scripted", "/effort high")): s.send({"key": f"breath{n}", "to": "", "command": line})
  s.soon("a model and its effort in one breath", lambda: s.command("/run me.model") == "scripted/high")
  s.command("/effort default")
  law((got := s.command("/run print('one'); 1 + 1")) == "one\n2", "/run", got)
  law("computed too long" in (got := s.command("/run while True: pass")), "a command with no end", got)
  law((got := s.furb("say", "/bash echo out loud")).strip() == "out loud", "the command line gives a command", got)
  law(replies() == before, "no command woke the model", replies() - before)
  s.send({"key": "talk", "to": "", "say": "hello"})
  s.wait("reply", 20, lambda: replies() > before)
  history = next(x["entry"]["said"][4] for x in reversed(s.seen) if "entry" in x and x["entry"]["said"][0] == "reply")
  law(any(f"@{getpass.getuser()} gave /twice ada" in text for _, text in history) and any("greet" in text and "turned off" in text for _, text in history), "the model reads what was done", history)
  s.end()

  db = sqlite3.connect(s.place / "main/log"); told = "\n".join(str(row) for ask in ("select said from log", "select said from long") for row in db.execute(ask)); db.close()
  law(SECRET not in told and not any(SECRET in json.dumps(x) for x in s.seen), "a secret stands in the log or was told at the socket")
  law(not any(SECRET.encode() in path.read_bytes() for path in s.place.rglob("*") if path.is_file()), "a secret stands in a file of the session")
  law("\"set\"" in told, "a change of a setting stands in the log")

def main():
  s, faults = Open(), []
  try:
    check(s, faults)
    if (middle := sorted(s.took)[len(s.took) // 2]) > WITHIN: faults.append(f"the middle one of {len(s.took)} changes took {middle:.1f} s to act, and the bound is {WITHIN} s")
  except Exception as why: faults += ["".join(traceback.format_exception(why, limit=-3)).strip()]  # with the lines that led there, or nobody finds it without another run
  finally:
    s.daemon.kill()
    s.daemon.wait()
  print("\n".join([f"{len(faults)} faults", *faults]) if faults else "no fault")
  if not faults: shutil.rmtree(s.folder)
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
