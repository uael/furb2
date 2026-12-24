WORDS = '''await asyncio.gather(*[write(path, "a = 1\\n") for path in ("window/widgets.py", "docs/wide-window.md", "crates/log/src/lib.rs", ".agents/one.md")])
await start_agent("winner")
say("They are here.")'''
PLANT = """@complete("@")
def _(so): return [[p, "", "", "file"] for p in look(paths=so) if so.lower() in p.lower()]
"""

def finds(w):
  """Behind `@` a few letters of any part of a path find the file, also over a `/`. Each way that a path can begin lists what stands there, a sign says what a row is,
  and a folder opens on enter until a file is taken."""
  w.resize(66, 40)
  w.until("Say what you want"); w.type("go\r"); w.until("They are here")
  for letters, row in {
    "winwid": r"≡ window/widgets\.py", "lo/li": r"≡ crates/log/src/lib\.rs", "cral": r"▰ crates/log/", "winn": "◇ winner +agent", "./": r"▰ \./crates/", "../": r"▰ \.\./room/",
    "~/": r"▰ ~/\w", "/": r"▰ /\w", ".": r"▰ \.agents/", ".ag": r"▰ \.agents/",
  }.items():
    w.type("@" + letters); w.until(rf"(?m)^ *{row}"); w.type("\x15"); w.until("Say what (you want|comes next)")
  w.type("@crat"); w.until("▰ crates/\n"); w.type("\r"); w.until(r"(?s)▰ crates/log/\n.*@crates/\s"); w.type("\r"); w.until(r"(?s)▰ crates/log/src/\n.*@crates/log/\s")
  w.type("\x15"); w.until("Say what comes next"); w.type("@docs/\r"); w.until(r"(?m)^\W*@docs/wide-window\.md *$")  # an enter right behind it sends no half of a path, and takes the first row once that is here
  w.type("\x15"); w.until("Say what comes next"); w.type("@docs/"); w.until(r"(?s)≡ docs/wide-window\.md.*@docs/\s")
  w.press(*w.find(r"≡ docs/wide-window\.md")); w.until(r"(?m)^\W*@docs/wide-window\.md *$")
