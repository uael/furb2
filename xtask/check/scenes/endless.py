WORDS = 'say("heard")'
PLANT = '@wrap("notices")\ndef raw(below): return None\n'

def endless(w):
  """A kit that computes without end as its file is read, one that is no Python and one that raises each lose their own part, one that keeps or shows what JSON cannot hold loses nothing, and all are named, in a window that opens with them there and in one that stands open."""
  def brings(name, code):
    kit = w.base / "home/kits" / name; kit.mkdir(parents=True)
    (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n'); (kit / "window.py").write_text(code)
  w.until("to main +script"); w.type("my draft"); w.until("┃ +my draft")
  brings("round", "while True: pass\n"); w.until(r"window\.py\s+of\s+round\s+computed\s+too\s+long"); w.until("┃ +my draft")
  brings("sound", '@wrap("foot")\ndef _(foot): return column(foot, text("SOUND"))\n'); w.until("SOUND")
  brings("torn", "def (\n"); w.until("torn")
  brings("raises", "1 / 0\n"); w.until("raises"); w.until("division")
  brings("odd", '@wrap("foot")\ndef _(foot): state("odd").x = [{1, 2}, b"abc", float("inf")]; return column(foot, ["t", {"odd": {3}}, text("ODD")[2]])\n'); w.until("ODD"); w.until(r"what\s+no\s+window\s+can\s+hold")
  w.until("SOUND"); w.until("┃ +my draft")
  other = type(w)(w.base)
  other.until("to main +script"); other.until("SOUND"); other.until(r"round\s+computed\s+too\s+long"); other.type("\x15go\r"); other.until("(?m)^ +heard"); other.kill()
