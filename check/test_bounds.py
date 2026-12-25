"""The bounds see each way around them that was gone before: git itself commits planted changes in a repository of its own.
uv run -q --no-project -p 3.14 python -B check/test_bounds.py"""
import pathlib, shutil, subprocess, sys, tempfile

here = pathlib.Path(__file__).resolve().parent
words, rows = lambda n: "#" + " word" * (n - 1), lambda n: "let a = 1;\n" * n
ENGINE, KERNEL, RUST, TESTS = "crates/furb-agent/text/engine.py", "crates/furb-agent/interpreter/kernel.py", "crates/furb-daemon/src/a.rs", "#[cfg(test)]\nmod tests {\n  fn a() {}\n}\n"
loose = (here / "bounds.py").read_text().replace("4_000, 2_000", "9_000, 9_000")
def kit(says, body="pass"): return {"kits/web/agent.py": f"'web'\ndef page():\n  '{says}'\n  {body}\n"}
CASES = [  # what it is, the commits as files, and a word of the refusal of the last one: "" is for one that passes
  ("an engine at its bound", [{ENGINE: words(4000)}], ""),
  ("an engine above it", [{ENGINE: words(4001)}], "engine whole, tokens: 4,001 of 4,000"),
  ("an engine in two files", [{ENGINE: words(3000), "crates/furb-agent/text/more.md": words(1100)}], "engine whole"),
  ("a kernel in two files", [{KERNEL: words(1500), "crates/furb-agent/interpreter/more.py": words(600)}], "kernel whole"),
  ("a kernel that moves beside its folder", [{"crates/furb-agent/src/more.py": words(2100)}], "kernel whole"),
  ("another number beside other files", [{"check/bounds.py": loose, ENGINE: words(5000)}], "only by itself"),
  ("another number with no terminal", [{"check/bounds.py": loose}], "word of Abel"),
  ("an open edit of the bounds", [{ENGINE: words(5000), "open:check/bounds.py": loose}], "engine whole"),
  ("Rust at its bound, with tests", [{RUST: rows(9000) + TESTS, "crates/furb-daemon/tests/b.rs": rows(500)}], ""),
  ("Rust behind its tests", [{RUST: TESTS + rows(9001)}], "daemon, lines: 9,001"),
  ("Rust in long lines", [{RUST: ("/" * 141 + "\n") * 4501}], "daemon, lines"),
  ("documentation is read too", [{RUST: "/// a\n" * 9001}], "daemon, lines"),
  ("a kit that says too much", [kit(words(1100))], "kit web"),
  ("a kit whose bodies are long", [kit("Read.", words(1100))], ""),
  ("files of nobody", [{"more/a.md": words(36000)}], "reserve, tokens"),
  ("lines of kits", [{"kits/web/agent.py": "a = 1\n" * 3051}], "reserve, lines"),
  ("what main gave", [{"check/given.toml": "[daemon]\nlines = 100\nwhy = 'a'\n"}, {RUST: rows(9100)}], ""),
  ("more than main has", [{"more/a.md": words(30000)}, {"check/given.toml": "[daemon]\ntokens = 9000\n"}], "reserve, tokens"),
  ("a gift beside other files", [{"check/given.toml": "[daemon]\nlines = 100\n", RUST: rows(9100)}], "only by itself"),
  ("less, though still above", [{"force": "", ENGINE: words(6000)}, {ENGINE: words(5000)}], ""),
  ("elsewhere, though above here", [{"force": "", ENGINE: words(6000)}, {"docs/a.md": "a"}], ""),
  ("more, and above before", [{"force": "", ENGINE: words(6000)}, {ENGINE: words(6001)}], "engine whole"),
]

def main():
  missed = 0
  with tempfile.TemporaryDirectory() as folder:
    at = pathlib.Path(folder)
    def git(*words): return subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b", *words], cwd=at, capture_output=True, text=True, start_new_session=True)
    git("init", "-qb", "main")
    git("commit", "-qm", "0", "--allow-empty")
    git("config", "core.hooksPath", "check/hooks")
    shutil.copytree(here / "hooks", at / "check/hooks")
    shutil.copy(here / "bounds.py", at / "check")
    git("add", "-A")
    assert not (first := git("commit", "-qm", "1")).returncode, first.stderr
    git("tag", "base")
    for name, commits, want in CASES:
      git("reset", "-q", "--hard", "base")
      git("clean", "-qfd")
      for files in commits:
        for path, text in files.items():
          if path == "force": continue
          one = at / path.removeprefix("open:")
          one.parent.mkdir(parents=True, exist_ok=True)
          one.write_text(text)
          path[:5] == "open:" or git("add", path)
        got = git("commit", "-qm", name, *["--no-verify"] * ("force" in files))
      right = want in got.stderr and bool(got.returncode) == bool(want)
      missed += not right
      print("holds:" if right else "BLIND:", name, "" if right else got.stderr[-400:])
  sys.exit(bool(missed))

if __name__ == "__main__": main()
