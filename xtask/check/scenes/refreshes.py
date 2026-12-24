import re
WORDS = 'say("heard")'
KIT = """state_ = types.SimpleNamespace(born=0)
@on("open")
def _(*_): state_.born = me.now
@wrap("foot")
def _(foot): return column(foot, text(f"BORN {state_.born:.2f};"))
"""
PLANT = '@key("f7", over=True)\ndef _(): state("draft").text = ""; do("anew")\n'

def refreshes(w):
  """f7 begins the window anew at once, also over a list that is open, and his draft, its caret and the page stand as before. The list of all that he can do shows that key."""
  kit = w.base / "home/kits/born"; kit.mkdir(parents=True)
  (kit / "window.py").write_text(KIT); (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +heard"); w.until(r"BORN (?!0\.00)[\d.]+;"); w.type("my draft"); w.until("┃ +my draft"); w.type("\x1b[D" * 5)
  was = re.search(r"BORN ([\d.]+);", w.text())[1]
  w.type("\x10"); w.until("Search commands"); w.type("refresh"); w.until("Refresh.* f7")
  w.type("\x1b[18~"); w.until(rf"BORN (?!{re.escape(was)})[\d.]+;"); w.until("┃ +my draft"); w.until("(?m)^ +heard")
  w.type("own "); w.until("┃ +my own draft")
