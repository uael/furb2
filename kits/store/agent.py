"""store: `/install owner/repo` brings a kit from a repository of its own, `/upgrade` takes its newest commit and `/uninstall` lets it go."""

# What follows is in no text that you read at your start. await read("furb:kits/store/agent.py", span()) shows it.
import shlex

def _store(*words): return bash(shlex.join(["python3", "-B", settings["folder"] + "/store.py", *filter(None, words)]), timeout=300, show=span())

async def install(repository, kit="", version=""):
  """Bring a kit from a repository, as owner/repo or any address of git, and turn it on. kit names one of several there, and version a branch, a tag or a commit."""
  name = (await _store("install", repository, kit and "--kit=" + kit, version and "--version=" + version)).lines[-1].split()[0]
  await config(f"kits.{name}.on", "yes")
  return f"The kit {name} runs from now on. /uninstall {name} takes it away."

async def upgrade(name=""):
  """Take the newest commit of an installed kit, or of each, and tell what changed."""
  await _store("upgrade", name)
  await reload()
  return "What is new runs from now on."

async def uninstall(name):
  """Turn an installed kit off and take it away. Its settings stay in furb.toml."""
  await _store("holds", name)
  await config(f"kits.{name}.on", "no")
  await _store("uninstall", name)
  return f"The kit {name} is gone."
