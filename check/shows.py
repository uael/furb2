"""shows: what Text and each show give, on small files, with faults that each must be seen by a case.

  uv run --no-project -p 3.15 python -B check/shows.py"""
# /// script
# requires-python = "==3.15.*"
# [tool.furb.shows]
# when = "change"
# reads = ["text", "interpreter/kernel.py", "interpreter/renew.py", "kits"]
# ///
import sys
from orders import TEXTS, Walk

PY = "import os\nLIMIT = 3\n\n@wraps\ndef receive(a,\n  b,\n):\n  x = LIMIT\n\n  return x\n\nclass Walk:\n  def receive(self): return 1\n  def tell(self): return receive(2, 3)\n"
RS = "/// Reads.\n#[test]\npub(crate) fn read(a: Walk) -> u8 {\n  1\n}\n\nimpl Drop for Walk {\n  fn drop(&mut self) {\n  }\n}\n"
A = "Text('a', 'one\\ntwo\\nthree\\n')"
CASES = [
  (f"{A}.lines", ["one", "two", "three"]), ("Text('a').lines", []), ("Text('a', 'x\\n\\n').lines", ["x", ""]),
  (f"{A}.replace('two', '2')", "one\n2\nthree\n"), (f"{A}.replace('t', 'T')", "Refused"), (f"{A}.replace('t', 'T', 0)", "one\nTwo\nThree\n"), (f"{A}.replace('none', '', 0)", "Refused"),
  (f"{A}.edit(2, 3, 'x\\ny')", "one\nx\ny\n"), (f"{A}.edit(3, 4, 'x')", "Refused"), (f"{A}.edit(0, 1, 'x')", "Refused"), (f"{A}.insert(1, 'zero\\n')", "zero\none\ntwo\nthree\n"),
  (f"{A}.insert(4, '\\n')", "one\ntwo\nthree\n\n"), (f"{A}.delete(1, 2)", "three\n"), (f"{A}.append('four')", "one\ntwo\nthree\nfour\n"), ("Text('a').append('x')", "x\n"),
  (f"{A}.delete(1, 1).append('x').undo()", "two\nthree\n"), (f"{A}.undo()", "one\ntwo\nthree\n"), (f"{A}.delete(1, 1).path", "a"),
  ("[*span()('abcd')]", [1, 2, 3, 4]), ("[*span(2, 3)('abcd')]", [2, 3]), ("[*span(-2)('abcd')]", [3, 4]), ("[*span(-9, 1)('abcd')]", [1]),
  ("sorted(grep('b|d')('abcde'))", [2, 4]), ("sorted(grep('c', 1)('abcde'))", [2, 3, 4]),
  (f"differs({A})({A}.insert(2, 'new').lines)", [2]), (f"differs({A})({A}.edit(3, 3, 'x\\ny').lines)", [3, 4]), (f"differs({A})({A}.delete(1, 1).lines)", []),
  (f"sorted(defined()(Text('', {PY!r}).lines))", [5, 12, 13, 14]), (f"sorted(defined('receive')(Text('', {PY!r}).lines))", [4, 5, 6, 7, 8, 9, 10, 13]),
  (f"sorted(defined('LIMIT')(Text('', {PY!r}).lines))", [2]), (f"sorted(defined('Walk')(Text('', {PY!r}).lines))", [12, 13, 14]),
  (f"sorted(defined('read')(Text('', {RS!r}).lines))", [1, 2, 3, 4, 5]), (f"sorted(defined('Walk')(Text('', {RS!r}).lines))", [7, 8, 9, 10]), (f"sorted(defined('drop')(Text('', {RS!r}).lines))", [8, 9]),
  (f"{A}.show(grep('o'))", "a, 2 of 3 lines\none\ntwo"), (f"{A}.show(grep('three'))", "a, 1 of 3 lines\n@3\nthree"), (f"{A}.show(lambda rows: [1, 3, 9])", "a, 2 of 3 lines\none\n@3\nthree"),
]
PLANTS = [
  ("a replace takes any number", "if not seen or count and seen != count:", "if not seen:"), ("an edit past the end is taken", "<= len(rows) + 1: raise", "<= len(rows) + 9: raise"),
  ("undo keeps the change", "return self if self.before is None else self.before", "return self"), ("grep shows nothing around", "range(n - around, n + around + 1)", "range(n, n + 1)"),
  ("a decorator is left out", "(@|#\\[|///)", "(#!)"), ("a definition ends at its bracket", 'not in ")]}"', 'not in "!"'), ("a definition runs into its outer end", "if depth(rows[m]) < depth(row) +", "if depth(rows[m]) + 1 == depth(row) +"),
  ("a gap has no number", "(n - 1 not in picked)", "0"), ("a line that moved differs", 'if op != "equal"', "if True"),
]

def faults(engine):
  furb, bad = Walk({**TEXTS, "engine": engine}, []).furb, []
  for code, want in CASES:
    furb.inbox.clear()
    try: got = eval(code, vars(furb))
    except furb.Refused: got = "Refused"
    if furb.inbox: got = furb.inbox[0][1]
    if got != want: bad.append(f"{code[:120]}: {got!r} and not {want!r}")
  return bad

bad = faults(TEXTS["engine"])
print("\n".join(bad) or f"{len(CASES)} cases hold")
for name, old, new in PLANTS:
  there = TEXTS["engine"].count(old) == 1
  if not there or not faults(TEXTS["engine"].replace(old, new)): bad.append(name); print(f"planted: {name}: {'NOT SEEN' if there else 'its place is gone'}")
sys.exit(bool(bad))
