import shlex
from kills import FURB

def across(s):
  """An agent gives a function and a value to an agent of another session, and has them used there: with the command furb alone, as a person would."""
  two = s.folder / "two"; two.mkdir()
  hands = f"import inspect, shlex\ndef twice(x): return x * 2\nrows = {{'red': [1, 2]}}\nfurb = {shlex.quote(str(FURB))!r}\n"
  hands += f"there = lambda code: bash(f'cd {two} && {{furb}} say {{shlex.quote(\"/run \" + code)}}', timeout=50)\n"
  got = s.answer(s.ask("a", hands + "await there(inspect.getsource(twice) + f'\\nrows = {rows!r}\\nrows[None] = 3')\nanswer([str(await there('twice(rows[\"red\"]), rows[None]')).strip(), None in rows])"), most=90)
  law(got == ["([1, 2, 1, 2], 3)", False], "the other session has the function and the value as", got)
