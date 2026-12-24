"""sight, in the window: a picture that a person drops or pastes goes to the model as an image, and not as the name of a file.

The window puts the picture into the draft as one thing. Then paste.py takes it here, where the person sits, look.py keeps it where the session runs, and the thing in the
draft leads to that file, which the programs that ask a model send as an image."""
import re, shlex, types

KINDS = re.compile(r"\.(png|jpe?g|gif|webp|hei[cf]|tiff?|bmp|avif)$", re.I)
SENT = re.compile(r"!\[[^\]\n]+\]\(([^)\n]*/furb/images/[0-9a-f]{64}\.[\w.]+)\)")
own, draft, chips = state("sight", those={}, names={}), state("draft"), state("chips", held={})
runs = {}  # the program of each picture that is on its way, with the line that it gave
was = types.SimpleNamespace(held=None)  # what stood in the draft before a paste

def waits(label, given):
  """Have a picture of the draft taken. given is its path, or nothing for the clipboard."""
  n = int(me.now * 1000) & 0xFFFFFF
  while str(n) in own.those: n += 1
  own.those = {**dict([*own.those.items()][-20:]), str(n): {"label": label, "given": given, "at": me.now}}

def coming():
  """The pictures of the draft that are on their way. One that he took out again is no more."""
  return [n for n, one in own.those.items() if one["label"] in draft.text and chips.held.get(one["label"], ["", ""])[1] == (one["given"] or "clipboard.png")]

def put(path=""):
  """Put a picture at the caret, as a drop does."""
  if me.may != "command": return notice(f"you may {me.may} here, and an image needs command", "warn", 8)
  sort = KINDS.search(path)
  n = next(n for n in range(1, 1000) if not any(f"image-{n}." in one for one in chips.held))
  label = f"▣\u00a0image-{n}.{sort[1].lower() if sort else 'png'}"
  before, after = draft.text[:draft.caret], draft.text[draft.caret:]
  before += " " * bool(before and not before[-1].isspace()) + label + " " * (not after[:1].isspace())
  chips.held = {**chips.held, label: ["picture", path or "clipboard.png"]}
  draft.text, draft.caret = before + after, len(before)
  waits(label, path)

def fails(n, why, words=""):
  """Take the picture out again, and say why. Its path or the words that he pasted come in its place."""
  runs.pop(n, None)
  one = own.those[n]
  words, at = words or one["given"] and shlex.quote(one["given"]), draft.text.find(one["label"])
  own.those = {k: v for k, v in own.those.items() if k != n}
  if at >= 0:
    size = len(one["label"])
    draft.text = draft.text[:at] + words + draft.text[at + size:]
    if draft.caret > at: draft.caret = max(at, draft.caret + len(words) - size)
    chips.held = {k: v for k, v in chips.held.items() if k != one["label"]}
  if why: notice(f"no image: {why}", "warn", 12)

def begin(n):
  """Have the program take the image. After a restart of the window this happens again for each one that was on its way."""
  def heard(line):
    if runs.get(n) is not its: return
    if line is None: return None if its.line else fails(n, its.program.why or "the program that takes it ended")
    if "text" in line: return fails(n, "", line["text"])
    if line.get("missing") and own.those[n]["given"]: line = {"given": own.those[n]["given"]}  # it can stand where the session runs, so look.py seeks it there
    if "why" in line: return fails(n, line["why"])
    its.line = line
    goes(n)
  its = runs[n] = types.SimpleNamespace(line=None, at=0.0, program=None)
  its.program = Program("paste.py", heard, *[own.those[n]["given"]] * bool(own.those[n]["given"]))

def goes(n):
  """Send it to where the session runs, and again when the link was lost on the way."""
  its = runs[n]
  if not its.line or not me.linked or me.now - its.at < 12: return
  its.at, key_ = me.now, f"image {n}"
  seen[key_] = {"at": me.now, "got": None}
  do("send", {"look": key_, "kit": "sight", "said": {k: its.line[k] for k in ("name", "data", "shown", "from", "whole", "given") if k in its.line}})

@on("line")
def came(said):
  word, _, n = str(said.get("seen", "")).partition(" ") if isinstance(said, dict) else ("", "", "")
  if word != "image" or n not in runs or n not in own.those: return
  got = said.get("kit") or {}
  if not got.get("path"): return fails(n, got.get("why") or "the session did not keep it")
  line, label, here = runs.pop(n).line, own.those[n]["label"], n in coming()
  shot = shots[got["path"]] = types.SimpleNamespace(asked=me.now, sha="", bytes="", size=None, why="")
  if "data" in line: arrives(shot, data=line["shown"] or line["data"], sha=line["name"].split(".")[0])  # it is here already, so nothing is asked for
  else: shot.asked = 0.0
  own.names = {**dict([*own.names.items()][-60:]), got["path"]: re.sub(r"[\[\]\n]", "", got["from"])}
  own.those = {k: v for k, v in own.those.items() if k != n}
  if here: chips.held = {**chips.held, label: ["picture", got["path"]]}

@key("paste")
def pastes(said):
  was.held = dict(chips.held)
  if said.strip() or me.may != "command": return False
  put()  # a terminal that has only an image to paste gives an empty text

@on("paste")
def pasted(said):
  """Each picture that the paste brought is taken. One of a message that came back stands with the session already."""
  before, was.held = was.held, None
  if before is None or me.may != "command": return
  for label, (kind, what) in chips.held.items():
    if kind == "picture" and what != "clipboard.png" and before.get(label) != [kind, what]: waits(label, what)

@key("ctrl+v")
def takes(): put()

@command
def image(path=""):
  """Put an image into the message: that of the clipboard, or the file at a path on this machine."""
  put(path)

@key("enter")
def enter():
  if not coming(): return False
  notice("the image is on its way: enter again sends it once it is here", "warn", 3)

@wrap("says")
def named(below, said):
  """The name of each picture says where its file stands, when it stands on the machine of the session, so the agent can work with it."""
  said = below or said
  full = lambda words: SENT.sub(lambda m: f"![{own.names[m[1]]}]({m[1]})" if own.names.get(m[1]) else m[0], words)
  return {k: full(v) if k in ("say", "command", "value") and isinstance(v, str) else v for k, v in said.items()}

@wrap("input")
def stands(below):
  """The pictures of the draft, small above it, where the terminal can draw one."""
  if not below: return below
  slow = False
  for n in coming():
    if n not in runs: begin(n)
    goes(n)
    slow = slow or me.now - own.those[n]["at"] > 1
    again(1)
  if slow: again(0.12)
  those = [what for label, (kind, what) in chips.held.items() if kind == "picture" and label in draft.text and what in own.names] if me.cell and me.height >= 30 else []
  if not slow and not those: return below
  most = max(1, (me.width - 4) // 30)
  small = [column(picture(what, next(label[2:] for label, held in chips.held.items() if held[1] == what), 24), w=30) for what in those[:most]]
  wait = text(("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"[int(me.now * 8) % 10] + " ", "accent"), ("reads the image", "dim"), cut=True, grow=True) if slow else text((f"+{len(those) - most}", "dim") if len(those) > most else "", grow=True)
  return column(row(text("", w=2), *small, wait), below)
