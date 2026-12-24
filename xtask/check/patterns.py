"""patterns.py: no regular expression of the window runs on for ever. One whose parts can take the same sign in two ways tries each of them once a text does not end: 34 line ends in an answer that
was still written took all that a frame may compute, and the window of a person ended with a red line. No count of steps in Python sees that, since one call of `re` holds them all.
Each text in the code that is a pattern is played, with and without re.S, on texts that begin a string, a list or a table and never end it. The control is the pattern that did it."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.patterns]
# when = "commit"
# reads = ["crates/furb-window/widgets", "kits/*/window.py"]
# ///
import ast, multiprocessing, pathlib, re, signal, sys, warnings
from concurrent.futures import ProcessPoolExecutor

root = pathlib.Path(__file__).resolve().parents[2]
MOST = 0.25  # seconds of the processor for one text of LONG signs: a good one takes some microseconds
LONG = 400
BEGINS = ["", 'say("""', "say('", "x = \"", "`", "[", "(", "| ", "**", "http://"]
AGAIN = ["a\\n b ", "\\", "a ", "a", '"', "'", "`", "(", "[", "*", "_ ", " ", "\n", "a/", "1", "- ", "| a ", "a.b,"]
TEXTS = [begin + (again * LONG)[:LONG] + end for begin in BEGINS for again in AGAIN for end in ("", "!")]

class Late(Exception): pass
def late(*_): raise Late
signal.signal(signal.SIGVTALRM, late)

def slow(form):
  """The first text on which a pattern takes too long, or nothing."""
  for flags in 0, re.S:
    find = re.compile(form, flags)
    for text in TEXTS:
      for way in (find.search, find.match, find.fullmatch):
        signal.setitimer(signal.ITIMER_VIRTUAL, MOST)
        try: way(text)
        except Late: return text
        finally: signal.setitimer(signal.ITIMER_VIRTUAL, 0)

def patterns(text):
  """Each constant text that is a pattern with something that repeats: where none is one, it does no harm to play it."""
  for d in ast.walk(ast.parse(text)):
    if isinstance(d, ast.Constant) and isinstance(d.value, str) and re.search(r"[)\].][*+{]", d.value):
      try: re.compile(d.value)
      except (re.error, OverflowError): continue
      yield d.lineno, d.value

warnings.simplefilter("ignore")
if not slow(r"""say\((\"\"\"|\')(?:\\.|(?!\1).)*\1"""): sys.exit("FAULT the control is not seen: a pattern that takes a backslash in two ways")
files, seen, faults = [*root.glob("crates/furb-window/widgets/*.py"), *root.glob("kits/*/window.py")], {}, []
for path in sorted(files):
  for line, form in patterns(path.read_text()):
    seen.setdefault(form, (path, line))
with ProcessPoolExecutor(mp_context=multiprocessing.get_context("fork")) as pool:  # 10 s of one core took 120 on a busy machine
  for (form, (path, line)), text in zip(seen.items(), pool.map(slow, seen)):
    if text: faults.append(f"FAULT {path.relative_to(root)}:{line} runs on for ever on {text[:24]!r}..: {form[:120]!r}. Let no two of its parts take the same sign")
if len(seen) < 100: sys.exit(f"FAULT only {len(seen)} patterns were found in {len(files)} files")
print("\n".join(faults) or f"{len(seen)} patterns of {len(files)} files end on {len(TEXTS)} texts each, and the control is seen")
sys.exit(bool(faults))
