"""replies: what an agent runs of a reply that holds more than a program, with faults that each must be seen by a case.

A model can write words before its program or after it, or the start of a call of a tool. Of 27 replies of Haiku to three asks, 17 did.

  uv run --no-project -p 3.15 python -B xtask/check/replies.py"""
# /// script
# requires-python = "==3.15.*"
# [tool.furb.replies]
# when = "commit"
# reads = ["crates/furb-agent/text", "crates/furb-agent/interpreter/kernel.py", "crates/furb-agent/interpreter/renew.py", "kits"]
# ///
import sys
from orders import KERNEL, TEXTS, Walk

SAME = None  # what no program can be found in stays as it is, so its fault is told
TOOL = "raise Refused('This reply began to call a tool, and you have none: write Python, such as await bash(command)')"
NOTE = "A reply is one Python program, with no prose"
VALUE = "raise Refused('This reply is a value alone, which does nothing: write Python that acts, such as await bash(command) or answer(value)')"
CASES = [
  ("x = 1", SAME), ("\n  x = 1\n  if x:\n    print(x)", "\nx = 1\nif x:\n  print(x)"), ("I look.\n\n  x = 1\n  print(x)", "# I look.\n\nx = 1\nprint(x)"), ('x = """\n   \n"""', SAME), ("# plan\nx = 1", SAME), ("\n<init\nx = 1", "\n\nx = 1"), ("= None\nx = 1", "\nx = 1"), ("<trace_eng = None\nimport ast", "\nimport ast"),
  ("I'll read `a()` first, so I know.\n\nx = 1", "# I'll read `a()` first, so I know.\n\nx = 1"), ("I see it.\nNow the change: a line.\n= None\nx = 1", "# I see it.\n# Now the change: a line.\n\nx = 1"),
  ("x = 1\nprint(x)\n\nI'll wait for it.", "x = 1\nprint(x)\n\n# I'll wait for it."), ("I look.\nx = 1\nThen I wait.", "# I look.\nx = 1\n# Then I wait."),
  ("x = 1\n</invoke>", "x = 1\n"), ("I have nothing to do.", SAME), ("# I have nothing to do.", SAME), ("", SAME),
  ('await bash("cd x"\nawait bash("rm it")', SAME), ('got = bash("cd to it"\nprint(1)', SAME), ("x = = 3\nprint(x)", SAME), ("a = 1\nif a\n  print(1)\nb = 2", SAME), ("for x in y print(x)\nanswer(1)", SAME), ("a = 1\nb = = 2\nc = 3", SAME),
  ('<invoke name="bash"><parameter name="command">ls</parameter></invoke>', TOOL), ('I look.\n<function_calls>\n<invoke name="bash">\n<parameter name="command">\nls\n</parameter>\n</invoke>', "# I look.\n\n" + TOOL),
  ('x = 1\n<invoke name="Bash">\n<parameter name="command">rm it', "x = 1\n" + TOOL), ('<invoke name="python">\nx = 1\n</invoke>', "\nx = 1\n"), ('x = """\n<invoke name="bash">\n"""\ny = = 1', SAME), ('x = """\n<invoke name="bash">\n"""', SAME),
  ('{"tool": "bash", "command": "ls"}', '# {"tool": "bash", "command": "ls"}\n' + VALUE), ('<tool_call>\n{"name": "bash",\n "wait": true}\n</tool_call>', '\n# {"name": "bash",\n#  "wait": true}\n' + VALUE + "\n"), ("-42", "# -42\n" + VALUE), ("[print(1)]", SAME), ("x", SAME),
]
SPOKEN = [  # in the room
  ("<parameter_check_placeholder>\n</parameter_check_placeholder>", SAME), ("\U0001f44d", "say('\U0001f44d')"),
  ("Done.", "say('Done.')"), ("The word is fb3ff816.\n\nOutput:\nfb3ff816\n", "say('The word is fb3ff816.\\n\\nOutput:\\nfb3ff816')"), ("- Fixed `total()` in cart.py (line 3).\n- It holds.", "say('- Fixed `total()` in cart.py (line 3).\\n- It holds.')"),
  ("y = foo bar", SAME), ('I look.\nawait bash("cd x"', SAME), ("if a\n  print(1)", SAME), ("I look.\nx = = 1", SAME), ("done", SAME), ("I look.\nx = 1", "# I look.\nx = 1"), ("", SAME),
]
ANSWERED = [  # of an ask that takes a str
  ("Done.", True), ("The port is 8080, since `PORT = 8080` stands in a.py.", True), ("I changed two files:\n\n- `a.py`: x = 3 now\n- b.py (line 4)\n\nAll 12 tests pass.", True), ("notes.txt", False), ("**Fixed.** See https://a.b/c?d=1", True),
  ("I'll look at the files first.", False), ("I see it.\n\nNow I change the line.", False), ("The files:", False), ("", False), ("y = foo(", False), ("x = = 1", False), ("I look.\nx = = 1", False), ("if a\n  print(1)", False), ('await bash("cd x"', False),
  ("bash(ls -la)", False), ("import os,\nprint 1", False), ("for x in y print(x)", False), ("\n<parameter_placeholder>", False), ("<b>Fixed.</b>", True),
]
PLANTS = [
  ("an answer in words is refused", 'to == "answer" and', "False and"), ("what an agent does next is taken for its answer", "(?i)\\b(i'll|i will|i am going to|i'm going to|let me|let's|next,? i|now i)", "(?i)\\b(zzz)"), ("a tag alone is the answer, or a word to the person", "if said and (", "if text.strip() and ("), ("words are the answer once a program ran", " and not p.last", ""),
  ("words alone in the room raise", 'to == "say" and speech(rows) or', "False or"), ("a broken program is said in the room", '"=" not in row and ', ""),
  ("a broken statement is taken for words", "fault([row]) and not misspelled(row) and not keyword.iskeyword(row.split()[0]) ", "fault([row]) "), ("an open bracket is taken for words", 'all(text.count(a) == text.count(b) for a, b in ("()", "[]", "{}")) and ', ""),
  ("a program that is indented as a whole is refused", 'textwrap.dedent("\\n".join(rows[head:]))', '"\\n".join(rows[head:])'), ("a program that is right is changed", "  if fault(rows) is None: return \"\\n\".join(acting(rows, ran))\n", ""),
  ("words after a program refuse it", "tail = len(body) if at is None else at - 1", "tail = len(body)"), ("a line loses its number", 'else "" for row in part]', 'else "" for row in part if row]'),
  ("the past keeps the words", 'mended(text, "say" if p', 'str(text) if last else text if True else (text, "say" if p'),
  ("a call of a tool is no fault that says so", "if TOOL.match(row)", "if False"), ("a value alone that comes while the model writes says nothing", " if ran or acting(bare[:cuts[-1]]) == bare[:cuts[-1]] else ([], text)", ""), ("a value alone does nothing and says nothing", "  if not alone: return rows\n", "  return rows\n"),
]

def faults(texts):
  walk, bad, seen = Walk(texts, []), [], []
  for text, want in CASES:
    got = walk.kernel.mended(text)
    if got != (text if want is SAME else want): bad.append(f"{text!r}: {got!r}")
  walk.step("ask", "ask9", "int", "do it", [])
  walk.give(next(n for n, (kind, *_) in walk.open.items() if kind == "reply"), ["I look.\nseen = 7\nanswer(seen)", 1])
  if walk.kernel.names.get("seen") != 7 or not any(text == "# I look.\nseen = 7\nanswer(seen)" for _, text in walk.furb.history): bad.append("a reply with words before its program does not run, or its past holds them")
  for text, want in [("I will look at the files first.", NOTE), ("While I wait, nothing.", NOTE), ('{"tool": "bash", "command": "ls"}', "is a value alone"), ('<invoke name="bash"><parameter name="command">ls</parameter></invoke>', "began to call a tool")] * 2:
    lost, streams = Walk(texts, []), (text, want) in seen
    seen.append((text, want))
    lost.step("ask", "ask9", "int", "do it", [])
    name = next(n for n, (kind, *_) in lost.open.items() if kind == "reply")
    if streams: text += "\n"; lost.step("wrote", name, 0, text)  # the same reply, which comes while the model writes
    if name in lost.open: lost.give(name, [text, 1])
    read = "\n".join(text for name, text in lost.furb.history if name.startswith("from reply"))
    if want not in read or not any(kind == "reply" for kind, *_ in lost.open.values()): bad.append(f"{text!r} is no program, and its agent is not asked again with the reason: {read!r}")
  for text, want in SPOKEN:
    got = walk.kernel.mended(text, "say")
    if got != (text if want is SAME else want): bad.append(f"in the room {text!r}: {got!r}")
  for text, want in ANSWERED:
    got = walk.kernel.mended(text, "answer")
    if got != (f"answer({text.strip()!r})" if want else text): bad.append(f"as an answer {text!r}: {got!r}")
  for answer_type, ends in ("str", True), ("int", False):
    for runs in "", "job = bash('x')", "seen = 1":
      asked = Walk(texts, []); asked.step("ask", "ask9", answer_type, "do it", [])
      give = lambda code: asked.give(next(n for n, (kind, *_) in asked.open.items() if kind == "reply"), [code, 1])
      if runs: give(runs + "\nprint(1)")
      give("The port is 8080.")
      if ("ask9" not in asked.answer_types) != (ends and not runs): bad.append(f"words alone for {answer_type} after {runs or 'nothing'} leave open {[*asked.answer_types]}")
  talk = Walk(texts, [])
  talk.step("message", "@ada", "", "", "hi")
  talk.give(next(n for n, (kind, *_) in talk.open.items() if kind == "reply"), ["It is done.", 1])
  if talk.furb.history[-1][1] != "say('It is done.')" or talk.furb.asks["room"].state != "rests": bad.append(f"words alone in the room are not said there: {talk.furb.history[-1]}")
  talk.step("message", "@ada", "", "", "again")
  talk.give(next(n for n, (kind, *_) in talk.open.items() if kind == "reply"), ['say("one")\nsay("t" + "wo")', 1])
  if (told := [text for name, text in talk.furb.inbox if name == "told"]) != ["two"]: bad.append(f"an agent reads {told} of what it told, and not alone what its program worked out")
  return bad

WHOLE = {**TEXTS, "kernel": KERNEL}
bad = faults(WHOLE)
print("\n".join(bad) or f"{len(CASES) + len(SPOKEN) + len(ANSWERED) + 15} cases hold")
ENGINE_PLANTS = [("a broken reply is not told what a reply is", 'if getattr(x, "filename", "") == (program.get() or None): ', "if False: "), ("an agent never reads what its program told", 'to_inbox("told", str(text))', "pass"), ("an agent reads twice what it told", "if not any(t[0] == program.get() and str(text) in t[1] for t in history): ", "")]
for where, name, old, new in [("kernel", *one) for one in PLANTS] + [("engine", *one) for one in ENGINE_PLANTS]:
  there = WHOLE[where].count(old) == 1
  if not there or not faults({**WHOLE, where: WHOLE[where].replace(old, new)}): bad.append(name); print(f"planted: {name}: {'NOT SEEN' if there else 'its place is gone'}")
sys.exit(bool(bad))
