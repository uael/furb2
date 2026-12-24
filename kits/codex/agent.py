"""codex: the models of ChatGPT."""

# What follows is in no text that you read at your start. await read("furb://kits/codex/agent.py", span()) shows it.
COMMANDS = {"codex": "Sign in to ChatGPT"}
import shlex

def codex(device=False):
  """Sign in to ChatGPT, whose subscription pays for the models codex/*. With device=yes you enter a code in any browser."""
  return bash(f"python3 -B {shlex.quote(settings['folder'] + '/codex.py')} login {shlex.quote(settings['login']['file'])}{' --device' * device}", timeout=1000, show=span())
