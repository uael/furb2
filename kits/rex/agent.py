"""rex: what you start in a pane of Rex, the terminal, where a person sees it and types in it. It outlives you and furb."""
import shlex

class Pane:
  """A pane, by its id. Its command goes on without furb."""
  def __init__(self, id): self.id = id
  def __repr__(self): return f"Pane({self.id!r})"
  def _at(self): return f"-s {shlex.quote(self.id)} -b {shlex.quote(self.id)}"  # its id finds its session too, wherever a person moved it
  def screen(self, show=None):
    """What it shows, with what scrolled away. You read its last 60 lines, or what show picks."""
    return bash(f"rex capture {self._at()} --trim --unwrap", timeout=30, show=show or span(-60))
  def type(self, text, enter=True): return bash(f"rex send {self._at()}" + f" && rex send-key {self._at()} enter" * enter, text, timeout=30)
  def press(self, *keys): return bash(f"rex send-key {self._at()} {shlex.join(keys)}", timeout=30)
  def close(self): return bash("rex block close -s {0} {0}".format(shlex.quote(self.id)), timeout=30)
  def ended(self, timeout=3600):
    """The exit code of its command, once that ended."""
    a = bash("rex wait --json -s {0} {0}".format(shlex.quote(self.id)), timeout=timeout)
    a.made = lambda got: _code(got[1])
    return a

def _code(said):
  found = re.search(r'"exit_code":\s*(\d+)', said)
  if not found: raise Refused(said.strip())
  return int(found[1])

async def pane(command="", side="", focus=False, label=""):
  """Run a command in a pane beside the window of furb, or a shell with none, for a Pane p: p.screen(), p.type("text"), p.press("ctrl+c"), await p.ended() for its exit code, p.close() once nobody needs it. side is right, left, above, below or tab: with none it stands at the right while the window keeps room to read, else in a tab. label is its name. Another session of furb for a person is pane("cd ../shop && furb say '/model opus/high' && exec furb"), ready once its screen says "to main". For a report at an hour, give schedule() a def that calls this."""
  return await _pane(command, side, focus, label)

async def bring_back(session):
  """Open a session of furb in a pane that bears its name, for a person who wants it back: its name, an older one, its id or how that begins. bash("furb sessions") lists them. His keys stay where he types."""
  return await _bring_back(session)

async def hand_on(session, work, leave=False):
  """Give all work of this session to another one, for a person who goes on there. work says what is open, what is decided and where it stands. You get its answer, and once it has the work, the pane of this session closes by itself. leave=True leaves to this session what still runs here, such as a server."""
  return await _hand_on(session, work, leave)

def panes():
  """Each pane of this session of Rex, for Pane(its id)."""
  return bash("rex block ls --short=false", timeout=30, show=span())

def open_on_desktop(what):
  """Open a file, an image or an address on the computer where the person sits, also when furb runs on another one."""
  return bash(f"rex open {shlex.quote(what)}", timeout=60)

# What follows is in no text that you read at your start. await read("furb://kits/rex/agent.py", span()) shows it.
COMMANDS = {**dict.fromkeys("pane panes open_on_desktop hand_on".split(), ""), "bring_back": "Open a session in a pane. By its name, its id or how that begins", "reveal": "/open_on_desktop"}
WORDS = {"bring_back": {"session": ""}}
import json

async def _pane(command, side, focus, label):
  if side not in ("", "right", "left", "above", "below", "tab"): raise Refused(f"side is right, left, above, below or tab, and not {side!r}")
  # The pane has the environment of a login, so it gets what leads to this furb: its folder, and the home of its files when that is another one.
  what = """--keep-open -- sh -c %s sh "$(command -v furb | sed 's,/[^/]*$,,')\"""" % shlex.quote('PATH="$PATH${1:+:$1}"; ' + command) if command else '-- "${SHELL:-sh}" -l'
  how = f'-c "$PWD" --focus={"true" if focus else "false"}' + ' ${FURB_HOME:+"--env=FURB_HOME=$FURB_HOME"} ${FURB_ROOT:+"--env=FURB_ROOT=$FURB_ROOT"}' + f" --label={shlex.quote(label)}" * bool(label) + f" {what}"
  # Rex tells no size of a pane, so its terminal is asked. One that says nothing is taken as wide.
  room = """{ pid=$(rex block call -s "$REX_BLOCK" -b "$REX_BLOCK" process 2> /dev/null | grep -o '"pid": *[0-9]*' | head -1 | grep -o '[0-9]*$')
wide=$(stty size 2> /dev/null < "/dev/$(ps -o tty= -p "${pid:-0}" 2> /dev/null | tr -d ' ')" | cut -d' ' -f2); [ "${wide:-110}" -ge 110 ]; } && """ * (not side)
  beside = f'rex block inspect "$REX_BLOCK" > /dev/null 2>&1 && {room}exec rex split -b "$REX_BLOCK" --split={side or "right"} {how}\n' * (side != "tab")
  return Pane((await bash(f"{beside}rex run {how}", timeout=30)).strip())

async def _bring_back(session):
  word = shlex.quote(session)
  _, said = await asyncio.gather(bash(f"furb --in {word} config model", timeout=30), bash("furb sessions --json", timeout=30))  # the first one says which sessions stand when the word fits none
  begins = [one["name"] for one in json.loads(said)["sessions"] if one["id"].startswith(session) or one["id"].partition("-")[2].startswith(session)]
  return await _pane(f"exec furb --in {word}", "", False, begins[0] if len(begins) == 1 else session)

async def _hand_on(session, work, leave):
  open_ = [a.id for a in calls.values() if a.by and a.id not in asks and a.what[0] != "reply"]
  busy = [f"{one['name']} has work" for one in await talk("", look="", agents=True) if one["name"] != me.name and not one.get("ended") and set(one.get("asks") or {}) - {"room"}]
  if (busy or open_) and not leave: raise Refused(f"not all of it can go: {', '.join([*busy, *(f'{id} still runs' for id in open_)])}. Let it end or stop it, then hand it on, or leave it here by leave=True")
  said = await bash(f"furb --in {shlex.quote(session)} ask 'Another session hands its work on to you, and its person goes on here. Read it. Answer with the words `I have it` once you can go on with it, and else with what is missing.'", f"\n{work}", timeout=3600)
  if not re.match(r"\W*I have it\b", said, re.I): raise Refused(f"{session} does not have it yet, so the pane of this session stays: {said.strip()}")
  say(f"/close_pane {session}", about="/")
  return said
