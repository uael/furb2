import subprocess
WORDS = '''await asyncio.gather(*[write(path, "a = 1\\n") for path in ("window/widgets.py", "docs/wide-window.md", "crates/log/src/lib.rs", "README.md")])
say("They are here.")'''
PLANT = """@wrap("list")
def _(below): return None if "looking for files" in str(below) else below
"""

def finds_late(w):
  """While nobody answers yet the list behind `@` says that it looks for files, and the row that he chose meanwhile stays the one that is taken once files come in."""
  w.until("Describe a task"); w.type("go\r"); w.until("They are here"); w.rest(1.5)  # the page behind a bare @ is here by now
  subprocess.run(["pkill", "-STOP", "-f", f"serve {w.room}"], check=True)
  try:
    w.type("@wid"); w.until("looking for files"); w.type("\x15"); w.until("Message main")
    w.type("@m"); w.until("looking for more"); w.until("◇ main +agent"); w.type("\x1b[A"); w.rest(0.3)  # the last row, and that is main
    assert "≡ docs/wide-window" not in w.text(), w.text()
  finally: subprocess.run(["pkill", "-CONT", "-f", f"serve {w.room}"])
  w.until(r"(?s)◇ main.*≡ docs/wide-window\.md|≡ docs/wide-window\.md.*◇ main", 30); w.until(r"(?s)\A(?!.*looking for)")
  w.type("\t"); w.until(r"┃ ◇main\s")
