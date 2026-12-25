"""shows: what Text and each show give, on small files, with faults that each must be seen by a case.

  uv run --no-project -p 3.15 python -B xtask/check/shows.py"""
# /// script
# requires-python = "==3.15.*"
# [tool.furb.shows]
# when = "commit"
# reads = ["crates/furb-agent/text", "crates/furb-agent/interpreter/kernel.py", "crates/furb-agent/interpreter/renew.py", "kits"]
# ///
import sys
from orders import TEXTS, Walk

PY = "import os\nLIMIT = 3\n\n@wraps\ndef receive(a,\n  b,\n):\n  x = LIMIT\n\n  return x\n\nclass Walk:\n  def receive(self): return 1\n  def tell(self): return receive(2, 3)\n"
GO = "package a\n\ntype Element struct {\n\tTag string\n}\n\nfunc New(tag string) *Element {\n\treturn &Element{tag}\n}\n\nfunc (e *Element) CreateAttr(key string) *Attr {\n\treturn e.RemoveAttr(key)\n}\n"
RS = "/// Reads.\n#[test]\npub(crate) fn read(a: Walk) -> u8 {\n  1\n}\n\nimpl Drop for Walk {\n  fn drop(&mut self) {\n  }\n}\n"
TS = "export class Two {\n  @log\n  three(cb: () => void): void {\n    if (x(1)) {\n      run(1)\n    }\n  }\n  async four<T>(\n    a: T,\n  ): Promise<T> {\n    describe('x', () => {\n    })\n  }\n}\n"
MD = "# One\ntext\n## Two words\nclass of its own\n```sh\n# three\n```\n### Four\nmore\n## Five\nend\n"
A = "Text('a', 'one\\ntwo\\nthree\\n')"
CASES = [
  (f"{A}.lines", ["one", "two", "three"]), ("Text('a').lines", []), ("Text('a', 'x\\n\\n').lines", ["x", ""]),
  (f"{A}.replace('two', '2')", "one\n2\nthree\n"), (f"{A}.replace('t', 'T')", "Refused"), (f"{A}.replace('t', 'T', 0)", "one\nTwo\nThree\n"), (f"{A}.replace('none', '', 0)", "Refused"),
  (f"{A}.edit(2, 3, 'x\\ny')", "one\nx\ny\n"), (f"{A}.edit(3, 4, 'x')", "Refused"), (f"{A}.edit(0, 1, 'x')", "Refused"), (f"{A}.insert(1, 'zero\\n')", "zero\none\ntwo\nthree\n"),
  (f"{A}.insert(4, '\\n')", "one\ntwo\nthree\n\n"), (f"{A}.delete(1, 2)", "three\n"), (f"{A}.append('four')", "one\ntwo\nthree\nfour\n"), ("Text('a').append('x')", "x\n"),
  (f"{A}.delete(1, 1).append('x').undo()", "two\nthree\n"), (f"{A}.undo()", "one\ntwo\nthree\n"), (f"{A}.delete(1, 1).path", "a"),
  ("[*span()('abcd')]", [1, 2, 3, 4]), ("[*span(2, 3)('abcd')]", [2, 3]), ("[*span(-2)('abcd')]", [3, 4]), ("[*span(-9, 1)('abcd')]", [1]),
  ("sorted(grep('b|d')('abcde'))", [2, 4]), ("sorted(grep('c', 1)('abcde'))", [2, 3, 4]),
  (f"_changes({A})({A}.insert(2, 'new').lines)", [2]), (f"_changes({A})({A}.edit(3, 3, 'x\\ny').lines)", [3, 4]), (f"_changes({A})({A}.edit(2, 2, 'v\\nw\\nx\\ny\\nz').lines)", [2, 3, 4]), (f"_changes({A})({A}.delete(1, 1).lines)", [1]), (f"_changes({A})({A}.delete(3, 3).lines)", [2]),
  (f"sorted(defined()(Text('', {PY!r}).lines))", [5, 12, 13, 14]), (f"sorted(defined('receive')(Text('', {PY!r}).lines))", [4, 5, 6, 7, 8, 9, 10, 13]),
  (f"sorted(defined('LIMIT')(Text('', {PY!r}).lines))", [2]), (f"sorted(defined('Walk')(Text('', {PY!r}).lines))", [12, 13, 14]),
  (f"sorted(defined('read')(Text('', {RS!r}).lines))", [1, 2, 3, 4, 5]), (f"sorted(defined('Walk')(Text('', {RS!r}).lines))", [7, 8, 9, 10]), (f"sorted(defined('drop')(Text('', {RS!r}).lines))", [8, 9]),
  (f"sorted(defined()(Text('a.ts', {TS!r}).lines))", [1, 3, 8]), (f"sorted(defined('three')(Text('a.ts', {TS!r}).lines))", [2, 3, 4, 5, 6, 7]), (f"sorted(defined('four')(Text('a.ts', {TS!r}).lines))", [*range(8, 14)]),
  (f"sorted(defined('run', 'describe', 'x')(Text('a.ts', {TS!r}).lines))", ['describe', 'run', 'x']), ("[*defined()(['if run(1) {', 'pub(crate) use log::{a};', 'run(1), {2}', 'fn a() {'])]", [4]),
  ("sorted(defined()(['a = 1'] * 50))", [*range(1, 41)]), ("sorted(defined('b')(['a = 1'] * 50))", ["b"]),
  (f"sorted(defined()(Text('a.md', {MD!r}).lines))", [1, 3, 8, 10]), (f"sorted(defined('Two words')(Text('a.md', {MD!r}).lines))", [*range(3, 10)]), (f"sorted(defined('Four', 'Five')(Text('a.md', {MD!r}).lines))", [8, 9, 10, 11]),
  (f"sorted(defined()(Text('a.go', {GO!r}).lines))", [3, 7, 11]), (f"sorted(defined('CreateAttr')(Text('a.go', {GO!r}).lines))", [11, 12, 13]),
  (f"Text('a.go', {GO!r}).show(defined('New', 'CreateAttr', 'RemoveAttr'))", "a.go, 6 of 13 lines, no definition of RemoveAttr\n@7\nfunc New(tag string) *Element {\n\treturn &Element{tag}\n}\n@11\nfunc (e *Element) CreateAttr(key string) *Attr {\n\treturn e.RemoveAttr(key)\n}"),
  ("sorted(defined()(Text('a.py', '# One\\ndef two(): 1\\n').lines))", [2]),
  (f"said(lambda: {A}.replace('  thre', ''))", "a: this stands there 0 times: '  thre'. The nearest is line 3: 'three'"), (f"said(lambda: {A}.replace('one\\ntwi', ''))", "a: this stands there 0 times: 'one\\ntwi'. The nearest is line 2: 'two'"),
  (f"said(lambda: {A}.replace('zzz', ''))", "a: this stands there 0 times: 'zzz'"), (f"said(lambda: {A}.replace('t', ''))", "a: this stands there 2 times: 't', in the lines 2, 3. count=0 takes each"),
  (f"{A}.show('^t')", "a, 2 of 3 lines\n@2\ntwo\nthree"),
  (f"{A}.show(grep('o'))", "a, 2 of 3 lines\none\ntwo"), (f"{A}.show(grep('three'))", "a, 1 of 3 lines\n@3\nthree"), (f"{A}.show(lambda rows: [1, 3, 9])", "a, 2 of 3 lines\none\n@3\nthree"),
]
PLANTS = [
  ("a replace takes any number", "if not seen or count and seen != count:", "if not seen:"), ("an edit past the end is taken", "<= len(rows) + 1: raise", "<= len(rows) + 9: raise"),
  ("undo keeps the change", "return self if self.before is None else self.before", "return self"), ("grep shows nothing around", "range(n - around, n + around + 1)", "range(n, n + 1)"),
  ("a decorator is left out", "(@|#\\[|///)", "(#!)"), ("a definition ends at its bracket", 'not in ")]}"', 'not in "!"'), ("a definition runs into its outer end", "if depth(rows[m]) < depth(row) +", "if depth(rows[m]) + 1 == depth(row) +"),
  ("a method with no word such as def is not found", '[^()=;?]*\\{{"', '[^()=;?]*!"'), ("parameters on lines of their own hide a method", 'if head.endswith("("):', "if 0:"), ("a call that opens a block is a definition", "(?!(pub|if|for", "(?!(pub|for"),
  ("a file with no definition shows nothing", "return found or {*range(1, 41 * (not names))}", "return found"), ("a name that is nowhere shows the first lines", "{*range(1, 41 * (not names))}", "{*range(1, 41)}"),
  ("Markdown has no headings", "and _sections(rows, those) or", "and"), ("a comment in a fence is a heading", "elif head and not fence:", "elif head:"), ("a section runs into the next", "if len(head[1]) <= inner:", "if len(head[1]) < inner:"),
  ("no line is near", "{_nearest(self, old)}", ""), ("a pattern is no show", "{*(grep(how) if isinstance(how, str) else how)(rows)}", "{*how(rows)}"),
  ("a method of Go is not found", r'rf"(\s*\([^()]*\))?[^=(]*?', 'rf"[^=(]*?'), ("a name that is nowhere is not told", "for n in sorted(n for n in got if type(n) is str)", "for n in ()"),
  ("a gap has no number", "(n > 1 and n - 1 not in here)", "0"), ("lines that went show nothing", "max(a + 1, b)", "b"), ("a line that moved differs", 'if op == "equal": continue', "pass"),
]

def faults(engine):
  walk, bad = Walk({**TEXTS, "engine": engine}, []), []
  furb, own = walk.furb, walk.kernel.names  # as a program of an agent, since a Text is a plain str for the library
  def said(f):
    """The words with which a change is refused."""
    try: f()
    except furb.Refused as why: return str(why)
  for k, v in {**vars(furb), "said": said}.items(): own.setdefault(k, v)
  for code, want in CASES:
    furb.inbox.clear()
    try: got = eval(code, own)
    except furb.Refused: got = "Refused"
    except TypeError as why: got = repr(why)
    if furb.inbox: got = furb.inbox[0][1]
    if got != want: bad.append(f"{code[:120]}: {got!r} and not {want!r}")
  return bad

bad = faults(TEXTS["engine"])
print("\n".join(bad) or f"{len(CASES)} cases hold")
for name, old, new in PLANTS:
  there = TEXTS["engine"].count(old) == 1
  if not there or not faults(TEXTS["engine"].replace(old, new)): bad.append(name); print(f"planted: {name}: {'NOT SEEN' if there else 'its place is gone'}")
sys.exit(bool(bad))
