"""codex: the models of ChatGPT."""

# What follows is in no text that you read at your start. await read("furb://kits/codex/agent.py", span()) shows it.
COMMANDS = {"codex_login": "Sign in to ChatGPT", "codex": "/codex_login"}
import shlex

def codex_login(device=False):
  """Sign in to ChatGPT, whose subscription pays for the models codex/*. With device=yes you enter a code in any browser."""
  return bash(f"python3 -B {shlex.quote(settings['folder'] + '/codex.py')} login {shlex.quote(settings['login']['file'])}{' --device' * device}", timeout=1000, show=span())

_SIGN = "Sign in with the command /codex_login"  # how each fault of a login ends in codex.py

@on("done")
async def _signed(id, value=None, error=None):
  """A person signs in once, here or in another session, and each agent that could not go on without it does."""
  if not (error or "").startswith("needs a person") or _SIGN not in error or getattr(me, "awaits_codex", "") in calls: return
  looks = bash(f"python3 -B {shlex.quote(settings['folder'] + '/codex.py')} signed {shlex.quote(settings['login']['file'])} {loop().time()}", timeout=7 * 86400)
  me.awaits_codex = looks.id
  await looks
  _goes_on(_SIGN)
