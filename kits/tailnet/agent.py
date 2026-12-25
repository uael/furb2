"""tailnet: a person reaches his sessions from his phone and his other machines, as /tailnet on."""

# What follows is in no text that you read at your start. await read("furb://kits/tailnet/agent.py", span()) shows it.
import shlex

COMMANDS = {"tailnet": "Open sessions from other devices. A phone or another machine comes through Tailscale. on signs this machine in, end refuses one device"}
WORDS = {"tailnet": {"act": ["on", "off", "logout", "end", "let"], "device": ""}}
def tailnet(act="", device: str = None):
  """For a person who asks: which of his devices reach his sessions through Tailscale, and the code for his phone. act: on and off for this machine, logout to sign it out, end or let with the name of a device to refuse it, with its open windows, or to let it in again."""
  return bash(shlex.join(["python3", settings["folder"] + "/tailnet.py", act, *[device] * bool(device)]), timeout=900)
