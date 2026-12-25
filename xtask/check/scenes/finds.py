WORDS = '''await asyncio.gather(*[write(path, "a = 1\\n") for path in ("window/widgets.py", "docs/wide-window.md", "crates/log/src/lib.rs", ".agents/one.md", "names.md", "docs/names.md", "lib.rs", "docs/lib.rs")])
await bash("git init -q . && git add . && git -c user.name=a -c user.email=a commit -qm a && echo b >> docs/names.md && echo b >> docs/lib.rs")
await start_agent("winner")
say("They are here.")'''
PLANT = """@complete("@")
def _(so): return [[p, "", "", "file"] for p in look(paths=so) if so.lower() in p.lower()]
"""

def finds(w):
  """Behind `@` a few letters of any part of a path find the file, also over a `/`. Each way that a path can begin lists what stands there, a sign says what a row is,
  and a folder opens on enter until a file is taken."""
  import re, subprocess
  w.resize(66, 40)
  w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("They are here")
  for letters, row in {
    "winwid": r"≡ window/widgets\.py", "lo/li": r"≡ crates/log/src/lib\.rs", "cral": r"◧ crates/log/", "winn": "◇ winner +agent", "./": r"◧ \./crates/", "../": r"◧ \.\./room/",
    "~/": r"◧ ~/\w", "/": r"◧ /\w", ".": r"◧ \.agents/", ".ag": r"◧ \.agents/",
  }.items():
    w.type("@" + letters); w.until(rf"(?m)^ *{row}"); w.type("\x15"); w.until("Describe a task|Message main")
  for name in "names.md", "lib.rs": w.type("@" + name); w.until(rf"(?s)≡ {name}\n.*≡ docs/{name}"); w.type("\x15"); w.until("Message main")  # the nearest of one name comes first, also when another one changed
  w.type("@l"); w.until("≡ docs/lib.rs"); w.rest(1)
  subprocess.run(["pkill", "-STOP", "-f", f"serve {w.room}"], check=True)  # nobody answers a word now, so what is known stands in the frame of its key
  try:
    for letters in "@li", "@lib", "@lib.": w.type(letters[-1]); w.until(rf"(?m)^\W*{re.escape(letters)}\W*$"); law = w.text(); assert "≡ docs/lib.rs" in law and "docs/wide-window" not in law, law
    w.rest(1); stood = w.find("≡ lib.rs"), w.find("≡ docs/lib.rs")
  finally: subprocess.run(["pkill", "-CONT", "-f", f"serve {w.room}"])
  w.rest(2); assert stood == (w.find("≡ lib.rs"), w.find("≡ docs/lib.rs")), w.text()
  w.type("\x15"); w.until("Message main")
  w.type("@crat"); w.until("◧ crates/\n"); w.type("\r"); w.until(r"(?s)◧ crates/log/\n.*◧crates/\s"); w.type("\r"); w.until(r"(?s)◧ crates/log/src/\n.*◧crates/log/\s")
  w.type("\x15"); w.until("Message main"); w.type("@docs/\r"); w.until(r"(?m)^\W*≡docs/lib\.rs *$")  # an enter right behind it sends no half of a path, and takes the first row once that is here
  w.type("\x15"); w.until("Message main"); w.type("@docs/"); w.until(r"(?s)≡ docs/wide-window\.md.*◧docs/\s")
  w.press(*w.find(r"≡ docs/wide-window\.md")); w.until(r"(?m)^\W*≡docs/wide-window\.md *$")
