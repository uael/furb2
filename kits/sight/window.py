"""sight, in the window: a picture that a person drops or pastes goes to the model as an image, and not as the name of a file.

The window puts the picture into the draft as one thing, which leads from its first moment to the file that will hold it where the session runs. paste.py takes it here, where the
person sits, and gives at once what the terminal draws. look.py then keeps the light one at that name. So he can send his words before it is there: agent.py holds the reply until it is."""
import hashlib, re, shlex, types
ICONS["plays"] = "▶", "accent"

KINDS = re.compile(r"\.(png|jpe?g|gif|webp|hei[cf]|tiff?|bmp|avif)$", re.I)
SENT = re.compile(r"!\[[^\]\n]+\]\(([^)\n]*/furb/images/([0-9a-f]{64})\.[\w.]+)\)")
own, draft, chips = state("sight", those={}, names={}, folder="~/.local/state/furb/images"), state("draft"), state("chips", held={})
runs = {}  # the program of each picture that is on its way, with the line that it gave
was = types.SimpleNamespace(held=None)  # what stood in the draft before a paste

def waits(label, given):
  """Have a picture of the draft taken. given is its path, or nothing for the clipboard. The thing in the draft leads from now on to the file that will hold it."""
  n = int(me.now * 1000) & 0xFFFFFF
  while str(n) in own.those: n += 1
  one = {"label": label, "given": given, "at": me.now, "name": hashlib.sha256(f"{me.id} {n} {me.now} {label}".encode()).hexdigest(), "sent": False, "tries": 0}
  one["path"] = f"{own.folder}/{one['name']}.jpeg.png"
  on_way = {*coming()}  # one that nobody waits for goes, and never one that is on its way: thirty dropped at once lost nine
  own.those = {**{k: was_ for k, was_ in own.those.items() if k in on_way or me.now - was_["at"] < 60}, str(n): one}
  chips.held = {**chips.held, label: ["picture", one["path"]]}

def coming():
  """The pictures that are on their way, in the draft or sent. One that he took out again is no more."""
  return [n for n, one in own.those.items() if one.get("sent") or one["label"] in draft.text and chips.held.get(one["label"], ["", ""])[1] == one.get("path")]

def put(path=""):
  """Put a picture at the caret, as a drop does."""
  if me.may != "command": return notice(f"you may {me.may} here, and an image needs command", "warn", 8)
  sort = KINDS.search(path)
  n = next(n for n in range(1, 1000) if not any(f"image-{n}." in one for one in chips.held if one in draft.text))
  label = f"⊡\u00a0image-{n}.{sort[1].lower() if sort else 'png'}"
  before, after = draft.text[:draft.caret], draft.text[draft.caret:]
  before += " " * bool(before and not before[-1].isspace()) + label + " " * (not after[:1].isspace())
  draft.text, draft.caret = before + after, len(before)
  waits(label, path)

def fails(n, why, words=""):
  """Take the picture out again, and say why. Its path or the words that he pasted come in its place. Of one that he sent already the agent hears it."""
  runs.pop(n, None)
  one = own.those[n]
  if one["sent"]: do("send", {"look": f"image lost {n}", "kit": "sight", "said": {"name": one["name"], "lost": why or f"his clipboard held no image, but these words: {words[:4000]}"}})
  words, at = words or one["given"] and shlex.quote(one["given"]), draft.text.find(one["label"])
  own.those = {k: v for k, v in own.those.items() if k != n}
  if at >= 0 and not one["sent"]:
    size = len(one["label"])
    draft.text = draft.text[:at] + words + draft.text[at + size:]
    if draft.caret > at: draft.caret = max(at, draft.caret + len(words) - size)
    chips.held = {k: v for k, v in chips.held.items() if k != one["label"]}
  if why: notice(f"no image: {why}", "warn", 12)

def begin(n):
  """Have the program take the image. After a restart of the window this happens again for each one that was on its way."""
  def heard(line):
    if runs.get(n) is not its: return
    if line is None and its.line: return
    if line is None:  # it ended with no word, as when the kits of a session change under it: the next frame begins it anew
      runs.pop(n)
      own.those = {**own.those, n: {**own.those[n], "tries": own.those[n]["tries"] + 1}}
      return again(0.5) if own.those[n]["tries"] < 3 else fails(n, its.program.why or "the program that reads the clipboard ended")
    if "first" in line: return arrives(shots.setdefault(own.those[n]["path"], types.SimpleNamespace(asked=me.now, sha="", bytes="", size=None, why="")), data=line["first"], sha=own.those[n]["name"])
    if "text" in line: return fails(n, "", line["text"])
    if line.get("missing") and own.those[n]["given"]: line = {"given": own.those[n]["given"]}  # it can stand where the session runs, so look.py seeks it there
    if "why" in line: return fails(n, line["why"])
    its.line = line
    goes(n)
  its = runs[n] = types.SimpleNamespace(line=None, at=0.0, program=None)
  its.program = Program("paste.py", heard, own.those[n]["given"], own.those[n]["name"])

def goes(n):
  """Send it to where the session runs, and again when the link was lost on the way."""
  its = runs[n]
  if not its.line or not me.linked or me.now - its.at < 12: return
  its.at, key_ = me.now, f"image {n}"
  seen[key_] = {"at": me.now, "got": None}
  do("send", {"look": key_, "kit": "sight", "said": {**its.line, "name": own.those[n]["name"]}})

@on("line")
def came(said):
  word, _, n = str(said.get("seen", "")).partition(" ") if isinstance(said, dict) else ("", "", "")
  if word != "image" or n not in runs or n not in own.those: return
  got = said.get("kit") or {}
  if not got.get("path") and not got.get("over") and me.now - own.those[n]["at"] < 120:  # look.py did not run: a window has eight programs of kits at once, and others had them
    runs[n].at = me.now - 11
    return again(1)
  if not got.get("path"): return fails(n, got.get("why") or "the session could not save it")
  runs.pop(n)
  one = own.those[n]
  own.names = {**dict([*own.names.items()][-60:]), **dict.fromkeys((one["path"], got["path"]), re.sub(r"[\[\]\n]", "", got["from"]))}
  own.folder, own.those = got["path"].rpartition("/")[0], {k: v for k, v in own.those.items() if k != n}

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
    if kind == "picture" and "/furb/images/" not in what and before.get(label) != [kind, what]: waits(label, what)

@key("ctrl+v")
def takes():
  """Paste the copied image"""
  put()

@command
def image(path=""):
  """Put an image into the message: that of the clipboard, or the file at a path on this machine."""
  put(path if path[:1] in ("", "/", "~") else f"{me.folder}/{path}")
image.words = {"path": "file"}

@wrap("says")
def named(below, said):
  """The name of each picture says where its file stands, when it stands on the machine of the session, so the agent can work with it. One that is still on its way goes on when its words have left."""
  said = below or said
  left = {m[2] for v in said.values() if isinstance(v, str) for m in SENT.finditer(v)}
  if any(one.get("name") in left for one in own.those.values()): own.those = {k: {**one, "sent": one["sent"] or one["name"] in left} for k, one in own.those.items() if "name" in one}
  full = lambda words: SENT.sub(lambda m: f"![{own.names[m[1]]}]({m[1]})" if own.names.get(m[1]) else m[0], words)
  return {k: full(v) if k in ("say", "command", "value") and isinstance(v, str) else v for k, v in said.items()}

def drawn(path): return bool(getattr(shots.get(path), "size", None))

@wrap("input")
def stands(below):
  """The pictures of the draft, small above it, where the terminal can draw one."""
  if not below: return below
  slow = False
  busy = sum(n in runs for n in coming())
  for n in coming():
    if n not in runs:
      if busy >= 8: continue  # each is a program of its own on his machine
      begin(n); busy += 1
    goes(n)
    slow = slow or me.now - own.those[n]["at"] > 1 and not own.those[n]["sent"] and not drawn(own.those[n]["path"])
    again(1)
  if slow: again(0.12)
  those = [what for label, (kind, what) in chips.held.items() if kind == "picture" and label in draft.text and (what in own.names or drawn(what))] if me.cell and me.height >= 30 else []
  if not slow and not those: return below
  most = max(1, (me.width - 4) // 30)
  small = [column(picture(what, next(label[2:] for label, held in chips.held.items() if held[1] == what), 24), w=30) for what in those[:most]]
  wait = text(*shine("reading the image"), cut=True, grow=True) if slow else text((f"+{len(those) - most}", "dim") if len(those) > most else "", grow=True)
  return column(row(text("", w=2), *small, wait), below)

SEEN = re.compile(r"\[image ([0-9a-f]{64}\.\w+)\]")
pngs = {}  # the PNG of each picture, once the session told it

def png_of(name):
  """Where the PNG of a picture stands that an agent looked at, or nothing yet: a terminal draws no other kind. Only the machine of the session knows the folder."""
  if name not in pngs and (got := look(kit="sight", said={"seen": name})): pngs[name] = got.get("path", "")
  return pngs.get(name, "")

@wrap("program")
def looked(below, i):
  """What the agent looked at stands small below its open program, so a person sees what its words are about."""
  a = i.call
  if not below or not me.cell or getattr(i, "how", "shut") == "shut": return below
  those = [(b, m) for b in sorted(programs.get((a.agent, a.name), []), key=lambda b: b.row) if b.kind == "bash" and b.end is not None and not b.error and "/see.py" in str(b.words[0]) for m in [SEEN.search(str(b.value[1]))] if m]
  if not those: return below
  most = max(1, (me.width - 4) // 30)
  small = [column(picture(path, shlex.split(b.words[0])[3].rpartition("/")[2], 24), w=30) for b, m in those[:most] for path in [png_of(m[1])] if path]
  return column(below, row(text("", w=2), *small, text((f"+{len(those) - most}", "dim") if len(those) > most else "", grow=True)))

FILM = re.compile(r"\.(gif|mp4|m4v|mov|webm|mkv|avi)$", re.I)
films = {}  # of each film its frames, how long each stays, and since when it plays
@widget("picture")
def film(path, name="", wide=0):
  """A film plays twice in its place, and again while the pointer rests on it: one that never ends would draw the page all day. Where no terminal draws it, a sign and its name stand there."""
  if not FILM.search(path): return None
  own_, over = films.setdefault(path, types.SimpleNamespace(got=None, since=0.0)), me.rests.removeprefix("tell ") == f"file {path}"
  if me.cell and not own_.got: own_.got = look(kit="sight", said={"film": path})
  got = own_.got or {}
  said = [(*icon("plays"), f"file {path}"), (name or path, "link", f"file {path}"), (f"  {got.get('why', '')}", "faint")]
  if not got.get("frames"): return text(*said)
  there = [one for one in got["frames"] if drawn(one)]
  for one in [one for one in got["frames"] if not drawn(one)][:4]: picture(one)  # it asks for the bytes
  if not there: again(0.2); return text(*said)
  if len(there) < len(got["frames"]): again(0.2); own_.since = 0.0  # it begins once all of it is here
  elif not own_.since or over and me.now - own_.since > got["each"] * len(there): own_.since = me.now
  gone = me.now - own_.since if own_.since else 0
  plays = own_.since and me.focused and gone < 2 * got["each"] * len(there)
  if plays: again(got["each"] - gone % got["each"])
  made = picture(there[int(gone / got["each"]) % len(there) if plays else 0], wide=wide)
  return column(*[text(*[[p[0], p[1], f"tell file {path}"] for p in one[2]], cut=True) for one in made[2][:-1]], text(*said))  # what takes a press gets the ink of the pointer, and an image has its number there
