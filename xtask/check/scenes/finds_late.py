import os, subprocess
WORDS = '''await asyncio.gather(*[write(path, "a = 1\\n") for path in ("window/widgets.py", "docs/wide-window.md", "crates/log/src/lib.rs", "README.md")])
say("They are here.")'''
PLANT = """@wrap("list")
def _(below): return None if "looking for files" in str(below) else below
"""

def finds_late(w):
  """While a slow git still names its files the list behind `@` says so, and the row that he chose meanwhile stays the one that is taken once files come in above it."""
  w.until("Describe a task"); w.type("go\r"); w.until("They are here"); w.rest(1); w.kill()
  slow = w.base / "slow"; slow.mkdir()
  (slow / "git").write_text('#!/bin/sh\ncase "$*" in *ls-files*) sleep $(cat "$0.for");; esac\nexec /usr/bin/git "$@"\n'); (slow / "git").chmod(0o755); (slow / "git.for").write_text("10")
  subprocess.run(["git", "init", "-q"], cwd=w.room, check=True)
  w.env = {**w.env, "PATH": f"{slow}:{os.environ['PATH']}"}; w.daemon(); w.open(); w.until("They are here"); w.until("to main +script")
  w.type("@./"); w.until(r"◧ \./docs/\n", 9); (slow / "git.for").write_text("4"); w.type("\x15"); w.rest(0.3)  # one folder holds the answer, so no git holds it up
  w.type("@"); w.until("◇ main +agent"); w.until("looking for files")
  w.type("\x1b[A"); w.rest(0.3); assert "◧ docs/" not in w.text(), w.text()  # the last row, and that is main
  w.until(r"(?s)◧ docs/\n.*◇ main", 30); assert "looking for files" not in w.text(), w.text()
  w.type("\t"); w.until(r"┃ @main\s")
  w.type("\x15"); w.rest(0.3); (slow / "git.for").write_text("0.15"); w.type("@m"); w.until("◇ main"); assert "README.md" in w.text(), w.text()  # it comes whole, so the lit row stays
