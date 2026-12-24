#!/usr/bin/env python3
"""panes: shows an agent in a pane of Rex beside the window that started this, and knows which panes stand. It runs where the person sits.

It also keeps one name for this pane and its session: a new one for either of them is that of both.

It reads lines of JSON. {"open": agent} is his own wish: the pane of that agent gets the focus, or a new one opens and takes it. {"auto": [agent, ...]}
are the agents that the setting names and that live: each gets one pane, with no focus. {"shows": agent} comes from a window that is such a pane itself.
{"named": true} begins the watch of the names, and {"leave": to} closes this pane, since another session has the work. With each
come `session`, `words` that open each agent, `cells` of the window and its `folder`. It writes {"opened": agent}, {"there": agent}, {"shut": agent}, {"fault": why}, {"unnamed": why}, {"stays": why} and whether it is busy.

panes.json in the folder where furb starts it says for each session and agent which pane it has, beside which window that was opened, and whether the person closed
it. All windows of this machine read it under one lock, so an agent has one pane. A session gives a name once, so an agent that begins anew has another one. A pane
that is gone while the window beside it stands was closed by him, and one that went with that window was not."""
import contextlib, fcntl, json, os, re, select, subprocess, sys, threading, time

WINDOW = os.environ.get("REX_BLOCK", "")
WIDE = 110  # a window with fewer columns is not cut: the pane is a tab
TALL = 18  # a pane of the column is halved only when each half keeps so many rows. The next one is a tab
OWN = re.compile(r"shell|(Block|Window) [0-9a-f]{8}")  # what Rex calls a pane or a tab that nobody named
LONGEST = 80  # the signs that furb takes for the name of a session
out, waits = threading.Lock(), {}


class Fault(Exception):
  """Why no pane can open, as the person reads it."""


def emit(**line):
  with out, contextlib.suppress(OSError, ValueError):
    print(json.dumps(line), flush=True)


def rex(*words, ok=(0,)):
  try:
    got = subprocess.run(["rex", *words], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
  except FileNotFoundError:
    raise Fault("this window finds no command rex: put it on the PATH, then open furb again")
  except subprocess.TimeoutExpired:
    raise Fault("Rex did not answer in 30 s")
  if got.returncode not in ok:
    said = got.stderr.decode(errors="replace").strip() or "exit %d" % got.returncode
    raise Fault("rex %s failed: %s" % (words[0], said.splitlines()[0]))
  return got


def lives(block):
  """Whether a pane is there. Rex says 3 for one that is gone, and any other failure is no answer."""
  return bool(block) and rex("block", "inspect", "-s", block, block, ok=(0, 3)).returncode == 0


def runs(block):
  """Whether a pane is there and furb still runs in it: Rex keeps one whose program failed at its start."""
  if not lives(block):
    return False
  got = rex("block", "call", "-s", block, "-b", block, "process", ok=(0, 1, 2, 3))
  return got.returncode != 0 or not json.loads(got.stdout).get("last_exit")


@contextlib.contextmanager
def book(session):
  """What is known of the panes of a session, kept at the end. One program at a time."""
  with open("lock", "w") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
      with open("panes.json") as file:
        all_ = json.load(file)
    except (OSError, ValueError):
      all_ = {}
    try:
      yield all_.setdefault(session, {})
    finally:
      with open("panes.new", "w") as file:
        json.dump(all_, file)
      os.replace("panes.new", "panes.json")


def rects(layout):
  """The place of each pane of a tab, as parts of it: x, y, width, height."""
  if "block_id" in layout:
    return {layout["block_id"]: layout["rect"]}
  split = layout.get("split") or {}
  return {**rects(split.get("before") or {}), **rects(split.get("after") or {})}


def place(known, cells):
  """Where the next pane goes: at the right of the window, below in the column of those that stand there, or a tab when that leaves too little."""
  tabs = json.loads(rex("session", "inspect", "--json").stdout)["windows"]
  for tab in tabs:
    for layer in tab["layers"]:
      at = rects(layer.get("layout") or {})
      if WINDOW not in at:
        continue
      column = [one["pane"] for one in known.values() if one["pane"] in at and one["pane"] != WINDOW]
      if not column:
        return ["split", "-s", WINDOW, "-b", WINDOW, "--split=right", "--ratio=45"] if cells[0] >= WIDE else None
      tallest = max(column, key=lambda pane: at[pane][3])
      if cells[1] / at[WINDOW][3] * at[tallest][3] >= 2 * TALL:
        return ["split", "-s", tallest, "-b", tallest, "--split=below"]
      return None
  return None


def opens(known, agent, asked, focus):
  """Open the pane of an agent, and know it."""
  how = place(known, asked["cells"])
  folder = ["--cwd=" + asked["folder"]] if os.path.isdir(asked["folder"]) else []
  made = rex(*(how or ["window", "new", agent, "-s", WINDOW]), *(["--label=" + agent] if how else []), *folder, "--focus=" + ("true" if focus else "false"), "--json", "--", *asked["words"][agent])
  known[agent] = {"pane": json.loads(made.stdout)["block_ids"][0], "beside": WINDOW, "shut": False}
  emit(opened=agent, tab=not how)


def beside():
  if not WINDOW:
    raise Fault("this window is in no pane of Rex, so none can open beside it: open furb in Rex")
  if not lives(WINDOW):
    raise Fault("the pane of Rex that this window was started in is gone: open furb in a pane of Rex that you see")


def open_(known, asked):
  """He asks for it: the pane that stands gets the focus, and else a new one opens."""
  agent = asked["open"]
  beside()
  one = known.get(agent, {})
  if runs(one.get("pane", "")):
    if one["pane"] != WINDOW:
      rex("focus", "-s", one["pane"], one["pane"])
    return emit(there=agent, here=one["pane"] == WINDOW)
  if lives(one.get("pane", "")):
    rex("block", "close", "-s", one["pane"], one["pane"], ok=(0, 3))
  opens(known, agent, asked, True)


def auto(known, asked):
  """The setting asks for these. One that he closed stays closed."""
  beside()
  for agent in asked["auto"]:
    one = known.get(agent)
    if one and not lives(one["pane"]):
      one["shut"] = one["shut"] or not one["beside"] or lives(one["beside"])
    if not one or not one["shut"] and not lives(one["pane"]):
      opens(known, agent, asked, False)


def shows(known, asked):
  """This window is a pane, and shows that agent now. So that one is found here, and the one before is not."""
  agent = asked["shows"]
  if not WINDOW:
    return
  for name, one in known.items():
    if one["pane"] == WINDOW and name != agent:
      one.update(pane="", shut=True)
  one = known.get(agent)
  if not one or one["pane"] != WINDOW and not lives(one["pane"]):
    known[agent] = {"pane": WINDOW, "beside": "", "shut": False}


def watch(session, agent, pane):
  """Wait for the end of a pane. When the window beside it stands on, the person closed it."""
  waiter = waits[pane] = subprocess.Popen(["rex", "wait", "-s", pane, pane], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  waiter.wait()
  time.sleep(1)  # a tab that closes takes its panes one after the other
  with contextlib.suppress(Fault):
    if not runs(pane) and lives(WINDOW):
      with book(session) as known:
        if known.get(agent, {}).get("pane") == pane:
          known[agent]["shut"] = True
      emit(shut=agent)


def labels():
  """The session of Rex that has this pane, the pane as Rex lists it, and its tab when it stands there alone."""
  now = json.loads(rex("window", "list", "-s", WINDOW, "--json").stdout)
  for tab in now["windows"]:
    blocks = [block for layer in tab["layers"] for block in layer["blocks"]]
    for block in blocks:
      if block["block_id"] == WINDOW:
        return now["session_id"], block, tab if len(blocks) == 1 else None
  raise Fault("Rex lists no pane %s" % WINDOW)


def named(session):
  """The files with the names that he gave the session and those of a model, one to a line, the newest last."""
  at = os.path.join(os.environ.get("FURB_HOME") or os.path.expanduser("~/.furb"), "sessions", session)
  return [os.path.join(at, "named.person"), os.path.join(at, "named.model")]


def given(session):
  """The name that somebody gave the session, or nothing. One of his goes before each one of a model."""
  for path in named(session):
    try:
      with open(path) as file:
        return file.read().rstrip("\n").split("\n")[-1]
    except (OSError, ValueError):
      pass
  return ""


def furb(program, *words):
  got = subprocess.run([*program, "sessions", *words], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
  if got.returncode:
    raise Fault(got.stderr.decode(errors="replace").strip().split("\n")[0])
  return json.loads(got.stdout)


def agree(session, program):
  """Give this pane, its tab when it is alone there, and the session one name, and tell which session of Rex they are in. What changed since they last
  had one name wins, and the name of the session when both did. A tab that he named for more than this pane keeps its own."""
  with book("names") as names:
    at, block, tab = labels()
    known, name = names.pop(WINDOW, {}), given(session)
    first, last, was = known.get("session") != session, known.get("name", ""), known.get("tab")
    # Where another session ran in this pane, the name of that one is no word on this one.
    his = lambda label, before: label != before and not OWN.fullmatch(label)
    news = [" ".join(block["label"].split())[:LONGEST].strip()] if his(block["label"], last) else []
    if tab and (not known or was is not None) and his(tab["label"], was):
      news.append(" ".join(tab["label"].split())[:LONGEST].strip())
    if name and (first or name != last) or not news:
      name = name or ("" if first else last)
    else:
      name = news[0]
      try:
        # A pane can open with the first words that somebody said there, and those are no name that he gave.
        if not first or name not in [word for one in furb(program, "--json")["sessions"] if one["id"] == session for word in (one["name"], one["first"])]:
          if why := furb(program, "rename", "--json", session, name).get("why"):
            raise Fault(why)
      except Fault as why:
        emit(unnamed=str(why))
    if block["label"] != name and (name or block["label"] == last):
      rex("block", "rename", "-s", WINDOW, WINDOW, name or "shell")
    if tab and tab["label"] != name and (tab["label"] in (last, *news) or name and OWN.fullmatch(tab["label"])):
      rex("window", "rename", "-s", WINDOW, tab["window_id"], name)
      tab["label"] = name
    names[WINDOW] = {"session": session, "name": name, "tab": tab and tab["label"]}
    for old in [*names][:-200]:
      del names[old]
  return at


def names(session, program):
  """Look at the names again whenever Rex or furb changed one."""
  listens, at, seen = None, None, None
  while True:
    try:
      now = agree(session, program)
    except (Fault, ValueError, LookupError):
      now = None  # Rex does not answer, or the pane is gone
    if listens and (now != at or listens.poll() is not None):
      listens.kill()
      listens.wait()
      listens = None
    if now and not listens:
      at, listens = now, subprocess.Popen(["rex", "events", "-s", now, "--json"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    waits["names"] = listens
    moved = False
    while not moved:
      if not listens:
        time.sleep(5)
      elif select.select([listens.stdout], [], [], 1)[0]:
        said = os.read(listens.stdout.fileno(), 1 << 16)
        moved = b"_changed" in said or not said
      new = [os.path.getmtime(path) for path in named(session) if os.path.exists(path)]
      moved, seen = moved or not listens or new != seen, new


def leave():
  if not WINDOW:
    raise Fault("this window is in no pane of Rex, so nothing closes")
  rex("block", "close", "-s", WINDOW, WINDOW, ok=(0, 3))


def main():
  for line in sys.stdin:
    asked = json.loads(line)
    if "named" in asked:
      way = next(iter(asked["words"].values()))
      if WINDOW and way[-4] == "--in" and "names" not in waits:  # the files of a session on another machine stand there
        waits["names"] = None
        threading.Thread(target=names, args=(way[-3], way[:-4]), daemon=True).start()
      continue
    if "leave" in asked:
      try:
        leave()
      except Fault as why:
        emit(stays=str(why))
      continue
    emit(busy=True)  # a newer furb takes over only once the pane that opened is known
    try:
      with book(asked["session"]) as known:
        (open_ if "open" in asked else auto if "auto" in asked else shows)(known, asked)
        stand = {} if "shows" in asked else {agent: one["pane"] for agent, one in known.items() if one["beside"] == WINDOW and not one["shut"]}
      for agent, pane in stand.items():
        if pane not in waits:
          waits[pane] = None
          threading.Thread(target=watch, args=(asked["session"], agent, pane), daemon=True).start()
    except Fault as why:
      emit(fault=str(why))
    emit(busy=False)
  for waiter in filter(None, waits.values()):
    with contextlib.suppress(OSError):
      waiter.kill()


if __name__ == "__main__":
  main()
