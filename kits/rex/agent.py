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

async def pane(command="", side="right", focus=False):
  """Run a command in a pane beside the window of furb, or a shell with none, for a Pane p: p.screen(), p.type("text"), p.press("ctrl+c"), await p.ended() for its exit code, p.close() once nobody needs it. side is right, left, above, below or tab. Another session of furb for a person is pane("cd ../shop && furb say '/model opus/high' && exec furb"), ready once its screen says "to main"."""
  if side not in ("right", "left", "above", "below", "tab"): raise Refused(f"side is right, left, above, below or tab, and not {side!r}")
  what = f"--keep-open -- sh -c {shlex.quote(command)}" if command else '-- "${SHELL:-sh}" -l'
  how = f'-c "$PWD" --focus={"true" if focus else "false"} {what}'
  beside = f'rex block inspect "$REX_BLOCK" > /dev/null 2>&1 && exec rex split -b "$REX_BLOCK" --split={side} {how}\n' * (side != "tab")
  return Pane((await bash(f"{beside}rex run {how}", timeout=30)).strip())

def panes():
  """Each pane of this session of Rex, for Pane(its id)."""
  return bash("rex block ls --short=false", timeout=30, show=span())

def reveal(what):
  """Open a file, an image or an address on the computer where the person sits, also when furb runs on another one."""
  return bash(f"rex open {shlex.quote(what)}", timeout=60)

# What follows is in no text that you read at your start. await read("furb://kits/rex/agent.py", span()) shows it.
COMMANDS = {**dict.fromkeys("pane panes reveal".split(), "")}
