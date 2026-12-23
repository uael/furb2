def source(s):
  """`inspect.getsource` of a function of furb raised, a path that stood was not there for Python, and a fault in a library did not name the line of the agent."""
  (s.work / "f").write_text("one\n")
  law((got := s.answer(s.ask("a", "def mine(): return 1\nanswer([inspect.getsource(f).splitlines()[0] for f in (mine, bash, fork, Text, send, json.dumps)])")))
    == ["def mine(): return 1", 'def bash(command, stdin="", timeout=600, ok=(0,), show=None):', 'def fork(label="fork", keep=None, source="", model="", first_programs=()):', "class Text(str):", "def send(kind, *words):", "def dumps(obj, *, skipkeys=False, ensure_ascii=True, check_circular=True,"],
    "the code of what an agent calls begins with", got)
  got = s.answer(s.ask("b", """import subprocess
def tried(f):
  try: return str(f())
  except Exception as why: return f"{type(why).__name__}: {why}"
answer([tried(f) for f in (lambda: os.path.exists("f"), lambda: glob.glob("*"), lambda: pathlib.Path("f").exists(), lambda: pathlib.Path("f").read_text(), os.getcwd, lambda: subprocess.run("ls"),
  lambda: pathlib.PurePath("a/b").name + os.path.join("a", "b") + urllib.parse.quote("a b"))])"""))
  law([why.rpartition(". Use ")[2] for why in got] == [*["await files(['src/*.py'])"] * 3, "await read(path), or write(path, text)", "me.cwd", "await bash(command)", "ba/ba%20b"], "what Python cannot do here says", got)
  got = s.answer(s.ask("c", "def far():\n  return json.loads('{')\nfar()", "answer(next(t[1] for t in reversed(history) if t[0].startswith('from')))"))
  law(all(words in got for words in ("line 3, in <module>", "return json.loads('{')", "JSONDecodeError")) and "in decode" not in got, "a fault in a library reads", got)
  s.again()
  law("def bash(" in s.answer(s.ask("d", "answer(inspect.getsource(bash))")), "after a restart the code is", s.said("answer"))
