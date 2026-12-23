#!/usr/bin/env python3
"""try.py: does the kit ask Rex for what it says? A stand-in for the command rex writes down how it was called. Each case has a planted fault.

  python3 kits/rex/try.py          the cases
  python3 kits/rex/try.py --real   the same verbs on the Rex of this machine, in a session of their own that ends with it"""
# /// script
# [tool.furb.rex]
# when = "change"
# reads = ["kits/rex"]
# ///
import asyncio, json, os, re, subprocess, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
FAKE = '''#!%s
import json, os, sys
words = sys.argv[1:]
with open(os.environ['ASKED'], 'a') as file:
  file.write(json.dumps([words, '' if words[0] != 'send' else sys.stdin.read()]) + chr(10))
if words[:2] == ['block', 'inspect']:
  sys.exit(words[2] != 'block:me')
if words[0] in ('split', 'run'):
  print('block:new')
if words[0] == 'wait':
  if words[-1] == 'block:new':
    print(json.dumps({'exit_code': 7, 'error': 'exit status 7'}))
    sys.exit(7)
  sys.exit('no block has this name')
''' % sys.executable
RUNS = ['-c', os.path.realpath(HERE), '--focus=false', '--keep-open', '--', 'sh', '-c', "echo 'a  b'"]


class Refused(Exception):
  pass


class Call:
  """A command as furb runs it: its made turns the code and the output into what an await gives."""
  def __init__(self, command, given, ok):
    self.command, self.given, self.ok = command, given, ok

  def made(self, got):
    if got[0] not in self.ok:
      raise Refused(got[1])
    return got[1]

  def __await__(self):
    yield from asyncio.sleep(0).__await__()
    got = subprocess.run(['/bin/sh', '-c', self.command], input=self.given.encode(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=HERE, timeout=60)
    return self.made([got.returncode, got.stdout.decode()])


def kit(source):
  space = {'bash': lambda command, stdin='', timeout=600, ok=(0,), show=None: Call(command, stdin, ok), 'Refused': Refused, 'span': lambda *_: None, 're': re}
  exec(compile(source, 'rex', 'exec'), space)
  return types.SimpleNamespace(**space)


async def beside(rex):
  os.environ['REX_BLOCK'] = 'block:me'
  return (await rex.pane("echo 'a  b'")).id, [['split', '-b', 'block:me', '--split=right', *RUNS]]

async def alone(rex):
  os.environ['REX_BLOCK'] = 'block:gone'
  return (await rex.pane("echo 'a  b'")).id, [['run', *RUNS]]

async def tab(rex):
  os.environ.update(REX_BLOCK='block:me', SHELL='/bin/zsh')
  return (await rex.pane(side='tab')).id, [['run', *RUNS[:3], '--', '/bin/zsh', '-l']]

async def typed(rex):
  await rex.Pane('my logs').type("it's $HOME")
  return "it's $HOME", [['send', '-s', 'my logs', '-b', 'my logs'], ['send-key', '-s', 'my logs', '-b', 'my logs', 'enter']]

async def ended(rex):
  return await rex.Pane('block:new').ended(), [['wait', '--json', '-s', 'block:new', 'block:new']]

async def lost(rex):
  try:
    return await rex.Pane('block:old').ended(), []
  except Refused as why:
    return str(why), [['wait', '--json', '-s', 'block:old', 'block:old']]

CASES = {  # what each gives, and a fault as (old, new)
  beside: ('block:new', ('exec rex split', 'rex split')), alone: ('block:new', ('rex block inspect "$REX_BLOCK"', 'true')), tab: ('block:new', ('side != "tab"', 'True')),
  typed: ("it's $HOME", ('enter" * enter, text', 'enter" * enter, ""')), ended: (7, ('a.made = lambda got: _code(got[1])', 'pass')), lost: ('no block has this name', ('if not found: raise Refused(said.strip())', 'if not found: return 1'))}


def wrong(case, source, place):
  """What is wrong in a case, or nothing."""
  asked = os.environ['ASKED'] = os.path.join(place, 'asked')
  open(asked, 'w').close()
  try:
    got, want = asyncio.run(case(kit(source)))
  except Exception as why:
    return repr(why)
  with open(asked) as file:
    said = [json.loads(line) for line in file]
  calls = [words for words, _ in said if words[:2] != ['block', 'inspect']]
  given = ''.join(text for _, text in said)
  if got != CASES[case][0] or calls != want or case is typed and given != got:
    return 'it gives %r and asks %r, given %r' % (got, calls, given)


async def real(rex, place):
  """A command in a pane of the real Rex reads what is typed, and its end and its screen come back."""
  made = json.loads(subprocess.run(['rex', 'new', 'furb-try', '-c', place, '--json'], stdout=subprocess.PIPE, check=True).stdout)
  os.environ['REX_BLOCK'] = made['initial_windows'][0]['block_ids'][0]
  try:
    pane = await rex.pane('read said; echo "got $said"; exit 3', side='below')
    await pane.type('hello $HOME')
    code, screen = await pane.ended(30), await pane.screen()
    assert code == 3 and 'got hello $HOME' in screen, (code, screen)
    shell = await rex.pane(side='tab')
    listed = await rex.panes()
    assert pane.id != shell.id and pane.id in listed and shell.id in listed, listed
    await pane.close()
    await shell.press('ctrl+d')
    try:
      raise AssertionError('a pane that was closed ends with %r' % await pane.ended(30))
    except Refused as why:
      print('a pane that was closed:', why)
  finally:
    subprocess.run(['rex', 'session', 'kill', made['session_id']], check=True)
  print('Rex ran it, took what was typed, and gave its end and its screen')


def main():
  with open(os.path.join(HERE, 'agent.py')) as file:
    source = file.read()
  with tempfile.TemporaryDirectory() as place:
    if sys.argv[1:] == ['--real']:
      return asyncio.run(real(kit(source), place))
    with open(os.path.join(place, 'rex'), 'w') as file:
      file.write(FAKE)
    os.chmod(file.name, 0o700)
    os.environ['PATH'] = place + ':' + os.environ['PATH']
    failed = []
    for case, (_, (old, new)) in CASES.items():
      bad, seen = wrong(case, source, place), old in source and wrong(case, source.replace(old, new), place)
      bad and failed.append('%s: %s' % (case.__name__, bad))
      seen or failed.append('%s: the planted fault was not seen' % case.__name__)
  print('%d cases, each with a planted fault, %d wrong' % (len(CASES), len(failed)), *failed, sep='\n')
  sys.exit(bool(failed))


if __name__ == '__main__':
  main()
