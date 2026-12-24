"""web: `search_web("words")` searches, `page(url, grep("^#"))` reads a page, a PDF or a video. It gives you no orders."""

# What follows is in no text that you read at your start. await read("furb://kits/web/agent.py", span()) shows it.
import shlex
COMMANDS = {"page": "", "search_web": "", "web": "/search_web"}

def page(url, show=None):
  """The page at an address as Markdown, what it is about first and its menus last, or as it is when it is other text. Look at grep("^#") first, then at the part that you need. A PDF, what is said in a video of YouTube, and a public page that takes no program or needs a browser come from a reader outside of this machine: the first line says which one, why, and of which day it is."""
  a = _ask("page", url, show)
  made = a.made
  a.made = lambda got: Text(url, made(got))
  return a

def search_web(query, show=None):
  """Search the web, for titles, addresses and excerpts. A word such as site:docs.python.org keeps to one site, and a month or a year in the words brings what is new. Read what you rest on with page()."""
  return _ask("search", query, show or span())

def _ask(what, about, show):
  return bash(f"python3 -B {shlex.quote(settings['folder'] + '/web.py')} {what} {shlex.quote(about)}{'' if settings['reader'] else ' --alone'}", timeout=120, show=show)
