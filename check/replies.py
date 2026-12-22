"""replies: what a mind runs of a reply that holds more than a program, with faults that each must be seen by a case.

A model can write words before its program or after it, or the start of a call of a tool. Of 27 replies of Haiku to three asks, 17 did.

  uv run --no-project -p 3.15 python -B check/replies.py"""
import sys
from orders import KERNEL, TEXTS, Walk

SAME = None  # what no program can be found in stays as it is, so its fault is told
CASES = [
  ("x = 1", SAME), ("\n  x = 1\n  if x:\n    print(x)", "\nx = 1\nif x:\n  print(x)"), ("I look.\n\n  x = 1\n  print(x)", "# I look.\n\nx = 1\nprint(x)"), ('x = """\n   \n"""', SAME), ("# plan\nx = 1", SAME), ("\n<init\nx = 1", "\n\nx = 1"), ("= None\nx = 1", "\nx = 1"), ("<trace_eng = None\nimport ast", "\nimport ast"),
  ("I'll read `a()` first, so I know.\n\nx = 1", "# I'll read `a()` first, so I know.\n\nx = 1"), ("I see it.\nNow the change: a line.\n= None\nx = 1", "# I see it.\n# Now the change: a line.\n\nx = 1"),
  ("x = 1\nprint(x)\n\nI'll wait for it.", "x = 1\nprint(x)\n\n# I'll wait for it."), ("I look.\nx = 1\nThen I wait.", "# I look.\nx = 1\n# Then I wait."),
  ("x = 1\n</invoke>", "x = 1\n"), ("I have nothing to do.", SAME), ("# I have nothing to do.", SAME), ("", SAME),
  ('await bash("cd x"\nawait bash("rm it")', SAME), ('got = bash("cd to it"\nprint(1)', SAME), ("x = = 3\nprint(x)", SAME), ("a = 1\nif a\n  print(1)\nb = 2", SAME), ("for x in y print(x)\nclose(1)", SAME), ("a = 1\nb = = 2\nc = 3", SAME),
]
PLANTS = [
  ("a broken statement is taken for words", "and not keyword.iskeyword(row.split()[0]) ", ""), ("an open bracket is taken for words", 'all(text.count(a) == text.count(b) for a, b in ("()", "[]", "{}")) and ', ""),
  ("a program that is indented as a whole is refused", 'textwrap.dedent("\\n".join(rows[head:]))', '"\\n".join(rows[head:])'), ("a program that is right is changed", "  if fault(rows) is None: return text\n", ""),
  ("words after a program refuse it", "tail = len(body) if at is None else at - 1", "tail = len(body)"), ("a line loses its number", 'else "" for row in part]', 'else "" for row in part if row]'),
  ("the past keeps the words", "event[2][0] = mended(event[2][0])", "pass"),
]

def faults(kernel):
  walk, bad = Walk({**TEXTS, "kernel": kernel}, []), []
  for text, want in CASES:
    got = walk.kernel.mended(text)
    if got != (text if want is SAME else want): bad.append(f"{text!r}: {got!r}")
  walk.step("prompt", "prompt9", "int", "do it", [])
  walk.give(next(n for n, (kind, *_) in walk.open.items() if kind == "reply"), ["I look.\nseen = 7\nclose(seen)", 1])
  if walk.kernel.names.get("seen") != 7 or not any(text == "# I look.\nseen = 7\nclose(seen)" for _, text in walk.furb.turns): bad.append("a reply with words before its program does not run, or its past holds them")
  return bad

bad = faults(KERNEL)
print("\n".join(bad) or f"{len(CASES) + 1} cases hold")
for name, old, new in PLANTS:
  there = KERNEL.count(old) == 1
  if not there or not faults(KERNEL.replace(old, new)): bad.append(name); print(f"planted: {name}: {'NOT SEEN' if there else 'its place is gone'}")
sys.exit(bool(bad))
