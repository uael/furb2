#!/usr/bin/env python3
"""try.py: does the kit ask Rex for what it says, and has each agent one pane? Two stand-ins for the command rex: one writes down how it was called, the other
keeps tabs with panes as Rex does. Each case has a planted fault.

  python3 kits/rex/try.py          the cases
  python3 kits/rex/try.py --real   the same verbs on the Rex of this machine, in a session of their own that ends with it"""
# /// script
# [tool.furb.rex]
# when = "change"
# reads = ["kits/rex"]
# ///
import asyncio, concurrent.futures, fcntl, json, os, pty, re, signal, struct, subprocess, sys, tempfile, termios, threading, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
FAKE = '''#!%s
import json, os, sys
words = sys.argv[1:]
with open(os.environ['ASKED'], 'a') as file:
  file.write(json.dumps([words, '' if words[0] != 'send' else sys.stdin.read()]) + chr(10))
if words[:2] == ['block', 'inspect']:
  sys.exit(words[2] != 'block:me')
if words[:2] == ['block', 'call']:
  print(json.dumps({'last_exit': None, 'child': {'pid': int(os.environ['PID'])}}) if 'PID' in os.environ else sys.exit('it says nothing'))
if words[0] in ('split', 'run'):
  print('block:new')
if words[0] == 'wait':
  if words[-1] == 'block:new':
    print(json.dumps({'exit_code': 7, 'error': 'exit status 7'}))
    sys.exit(7)
  sys.exit('no block has this name')
''' % sys.executable
RUNS = ['-c', os.path.realpath(HERE), '--focus=false', '--env=FURB_HOME=/a home', '--keep-open', '--', 'sh', '-c', 'PATH="$PATH${1:+:$1}"; echo \'a  b\'', 'sh']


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
  return (await rex.pane("echo 'a  b'")).id, [['split', '-b', 'block:me', '--split=right', *RUNS, os.environ['FURB_AT']]]

async def named(rex):
  os.environ['REX_BLOCK'] = 'block:me'
  await rex.pane('less it', label="the day's report")
  return 'block:new', [['split', '-b', 'block:me', '--split=right', *RUNS[:4], "--label=the day's report", *RUNS[4:-2], RUNS[-2].replace("echo 'a  b'", 'less it'), 'sh', os.environ['FURB_AT']]]

async def narrow(rex):
  """A window that would be too narrow to read is not cut, and one with room is."""
  os.environ['REX_BLOCK'] = 'block:me'
  for wide in 212, 106:
    ours, its = pty.openpty()
    fcntl.ioctl(its, termios.TIOCSWINSZ, struct.pack('HHHH', 50, wide, 0, 0))
    runs = subprocess.Popen(['sleep', '60'], stdin=its, start_new_session=True, preexec_fn=lambda: fcntl.ioctl(0, termios.TIOCSCTTY, 0))
    os.environ['PID'] = str(runs.pid)
    try:
      await rex.pane("echo 'a  b'")
    finally:
      runs.kill(), runs.wait(), os.close(ours), os.close(its)
      del os.environ['PID']
  return 'block:new', [['split', '-b', 'block:me', '--split=right', *RUNS, os.environ['FURB_AT']], ['run', *RUNS, os.environ['FURB_AT']]]

async def alone(rex):
  os.environ['REX_BLOCK'] = 'block:gone'
  return (await rex.pane("echo 'a  b'")).id, [['run', *RUNS, os.environ['FURB_AT']]]

async def tab(rex):
  os.environ.update(REX_BLOCK='block:me', SHELL='/bin/zsh')
  return (await rex.pane(side='tab')).id, [['run', *RUNS[:4], '--', '/bin/zsh', '-l']]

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
  beside: ('block:new', ('exec rex split', 'rex split')), alone: ('block:new', ('rex block inspect "$REX_BLOCK"', 'true')), tab: ('block:new', ('side != "tab"', 'True')), named: ('block:new', ('* bool(label)', '* 0')), narrow: ('block:new', ('-ge 110', '-ge 10')),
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
  calls = [words for words, _ in said if words[:2] not in (['block', 'inspect'], ['block', 'call'])]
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
    column(made['session_id'], place)
  finally:
    subprocess.run(['rex', 'session', 'kill', made['session_id']], check=True)
  print('Rex ran it, took what was typed, and gave its end and its screen. The panes of agents stand as panes.py asks')


def column(session, place):
  """On the real Rex: the key opens a pane and goes there, the setting opens the next one below it and leaves the focus, and one that is closed is known as closed."""
  def tab():
    said = json.loads(subprocess.run(['rex', 'session', 'inspect', session, '--json'], stdout=subprocess.PIPE, check=True).stdout)
    return next(one for one in said['windows'] if one['window_id'] == said['active_window_id'])
  desk = types.SimpleNamespace(faults=None, place=place, program=os.path.join(HERE, 'panes.py'), env=os.environ)
  one = Beside(desk, os.environ['REX_BLOCK'], (200, 60))
  try:
    words = {name: ['sh', '-c', 'echo this is %s; exec cat' % name] for name in ('ada', 'bob')}
    same(one.say(open='ada', words=words), [{'opened': 'ada', 'tab': False}], 'the key says')
    with open(place + '/panes.json') as file:
      ada = json.load(file)['home']['ada']['pane']
    same(tab()['focused_block_id'], ada, 'the focus after the key')
    same(one.say(auto=['ada', 'bob'], words=words), [{'opened': 'bob', 'tab': False}], 'the setting says')
    same(tab()['focused_block_id'], ada, 'the focus after the setting')
    same(tab()['layers'][0]['layout']['split']['after']['split']['direction'], 'vertical', 'the column')
    subprocess.run(['rex', 'block', 'close', '-s', ada, ada], check=True)
    one.hears({'shut': 'ada'})
    same(one.say(auto=['ada', 'bob'], words=words), [], 'the setting says of a pane that he closed')
  finally:
    one.kill()


WORLD = '''#!%s
import fcntl, json, os, sys, time
words, at = sys.argv[1:], os.environ['WORLD']
flag = lambda name, default='': next((word.split('=', 1)[1] for word in words if word.startswith('--' + name + '=')), default)
after = lambda name: words[words.index(name) + 1]
if os.path.exists(at + '/down'):
  sys.exit('Error: cannot connect to the server')
def world(change=None):
  with open(at + '/turn', 'w') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    with open(at + '/world') as file:
      now = json.load(file)
    got = change and change(now)
    if change:
      with open(at + '/new', 'w') as file:
        json.dump(now, file)
      os.replace(at + '/new', at + '/world')
    return got if change else now
def stands(block):
  if not any(block in tab for tab in world()['tabs']):
    sys.stderr.write('Error: block target "%%s" not found' %% block)
    sys.exit(3)
def layout(tab):
  if len(tab) == 1:
    return {'rect': [0, 0, 1, 1], 'block_id': tab[0]}
  part = lambda blocks, y, h: {'rect': [.5, y, .5, h], 'block_id': blocks[0]} if len(blocks) == 1 else {'rect': [.5, y, .5, h],
    'split': {'before': part(blocks[:1], y, h / 2), 'after': part(blocks[1:], y + h / 2, h / 2)}}
  return {'rect': [0, 0, 1, 1], 'split': {'before': {'rect': [0, 0, .5, 1], 'block_id': tab[0]}, 'after': part(tab[1:], 0, 1)}}
def make(now):
  new, beside = 'block:%%d' %% len(now['made']), words[0] == 'split'
  if beside:
    next(tab for tab in now['tabs'] if after('-b') in tab).append(new)
  else:
    now['tabs'].append([new])
  if flag('label'):
    now.setdefault('labels', {})[new] = flag('label')
  if flag('focus') != 'false':
    now['focus'] = new
  now['made'].append([new, flag('split') if beside else 'tab', words[words.index('--') + 1:]])
  return new
def close(now):
  for tab in now['tabs']:
    if words[-1] in tab:
      tab.remove(words[-1])
  now['tabs'] = [tab for tab in now['tabs'] if tab]
def named(now):
  now.setdefault('labels', {})[words[-2]] = words[-1]
def listed():
  now = world()
  label = lambda id, own: now.get('labels', {}).get(id) or own
  return {'session_id': 'session:1', 'windows': [{'window_id': 'window:' + tab[0], 'label': label('window:' + tab[0], 'Window 0123abcd'), 'layers': [{'blocks': [{'block_id': block, 'label': label(block, 'shell')} for block in tab]}]} for tab in now['tabs']]}
kind = ' '.join(word for word in words[:2] if word[:1] != '-' and ':' not in word)
if kind == 'block inspect': stands(words[-1])
elif kind == 'block call': print(json.dumps({'last_exit': {'exit_code': 1} if after('-b') in world()['dead'] else None}))
elif kind == 'block close': stands(words[-1]); world(close)
elif kind == 'session inspect': print(json.dumps({'windows': [{'layers': [{'layout': layout(tab)}]} for tab in world()['tabs']]}))
elif kind in ('split', 'window new'): stands(after('-s' if '-s' in words else '-b')); new = world(make); print(json.dumps({'block_ids': [new]}) if '--json' in words else new)
elif kind == 'window list': stands(after('-s')); print(json.dumps(listed()))
elif kind in ('block rename', 'window rename'): stands(after('-s')); world(named)
elif kind == 'events':
  was = listed()
  while True:
    time.sleep(.02)
    if was != (was := listed()): print(json.dumps({'type': 'session_event', 'payload': {'event': {'type': 'session_view_changed'}}}), flush=True)
elif kind == 'focus': stands(words[-1]); world(lambda now: now.update(focus=words[-1]))
elif kind == 'wait':
  while any(words[-1] in tab for tab in world()['tabs']):
    time.sleep(.02)
else: sys.exit('this stand-in knows no rex ' + ' '.join(words))
''' % sys.executable


FURB = '''#!%s
import json, os, sys
home, words = os.environ['FURB_HOME'] + '/sessions/', sys.argv[1:]
at = lambda id: home + id + '/named.person'
rows = {id: {'first': 'the first words', **({'name': open(at(id)).read().splitlines()[-1], 'named': 'person'} if os.path.exists(at(id)) else {'name': 'its folder', 'named': 'folder'})} for id in os.listdir(home)}
if words == ['sessions', '--json']: print(json.dumps({'sessions': [{'id': id, **row} for id, row in rows.items()], 'wrong': []}))
elif words[:3] == ['sessions', 'rename', '--json']:
  if os.path.exists(home + 'no'): sys.exit(print(json.dumps({'id': words[3], 'why': 'it takes no name'})))
  was = open(at(words[3])).read() if os.path.exists(at(words[3])) else ''
  with open(home + words[3] + '/new.' + str(os.getpid()), 'w') as file: file.write(was + words[4] + chr(10))
  os.replace(file.name, at(words[3]))  # another one reads it at any moment
  print(json.dumps({'id': words[3], 'did': True}))
else: sys.exit('this stand-in knows no furb ' + ' '.join(words))
''' % sys.executable


class Desk:
  """A Rex with one pane, block:me, in which the window of a person stands, and the folder where panes.py keeps what it knows."""
  def __init__(self, place, program, rex, faults=None):
    self.place, self.program, self.faults = place, program, faults
    self.most = 3 if faults else 20  # a planted fault is seen by what never comes
    self.env = {'PATH': rex + ':' + os.environ['PATH'], 'WORLD': place}
    self.windows = []
    self.put({'tabs': [['block:me']], 'focus': 'block:me', 'dead': [], 'made': []})
  @property
  def now(self):
    with open(self.place + '/world') as file:
      return json.load(file)
  def put(self, now):
    with open(self.place + '/new', 'w') as file:
      json.dump(now, file)
    os.replace(file.name, self.place + '/world')  # a rex that waits reads it at any moment
  def label(self, **names):
    """The person names panes and tabs in Rex: me is his pane, and tab the tab of it."""
    now = self.now
    now.setdefault('labels', {}).update({{'me': 'block:me', 'tab': 'window:block:me'}[key]: name for key, name in names.items()})
    self.put(now)
  def furb(self, *words): return json.loads(subprocess.run(['furb', 'sessions', *words], env=self.env, stdout=subprocess.PIPE, check=True).stdout)
  def names(self, *want, session='home'):
    """The names of his pane, of its tab and of the session, once they are these and stay so."""
    until, stays = time.monotonic() + self.most, 0
    while stays < 5:
      labels = self.now.get('labels', {})
      got = labels.get('block:me', 'shell'), labels.get('window:block:me', ''), next(row['name'] for row in self.furb('--json')['sessions'] if row['id'] == session)
      stays = stays + 1 if got == want else 0
      assert time.monotonic() < until, 'the pane, its tab and the session have the names %r, and not %r' % (got, want)
      time.sleep(.05)
  def close(self, *blocks):
    """The person closes panes, all at one moment."""
    now = self.now
    now['tabs'] = [left for left in ([block for block in tab if block not in blocks] for tab in now['tabs']) if left]
    self.put(now)
  def window(self, block='block:me', cells=(200, 60)):
    self.windows.append(one := Beside(self, block, cells))
    return one


class Beside:
  """panes.py beside one window."""
  def __init__(self, desk, block, cells):
    self.cells, self.most = cells, desk.most
    self.runs = subprocess.Popen([sys.executable, '-B', desk.program], cwd=desk.place, env={**desk.env, **({'REX_BLOCK': block} if block else {})}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=desk.faults, start_new_session=True)
  def ask(self, **said):
    names = said.get('auto') or [said.get('open') or said.get('shows')]
    self.runs.stdin.write((json.dumps({'session': 'home', 'words': {name: ['furb', '--in', 'home', '--agent', name] for name in names}, 'cells': self.cells, 'folder': '~', **said}) + '\n').encode())
    self.runs.stdin.flush()
  def hears(self, last={'busy': False}):
    """What it says up to such a line."""
    said, late = [], threading.Timer(self.most, self.runs.kill)  # what never comes ends here
    late.daemon = True
    late.start()
    for line in self.runs.stdout:
      if json.loads(line) == last:
        late.cancel()
        return [one for one in said if 'busy' not in one]
      said.append(json.loads(line))
    raise AssertionError('panes.py ended after %r' % said)
  def say(self, **said):
    self.ask(**said)
    return self.hears()
  def kill(self):
    """End it with each rex that it began, and wait until all are gone: one that still waits for a pane writes into the folder while that is taken away."""
    until = time.monotonic() + 60
    while True:
      try:
        os.killpg(self.runs.pid, signal.SIGKILL)  # again and again, since one that was just being started heard nothing of the first
      except ProcessLookupError:
        break
      except PermissionError:
        pass  # macOS says so while all are dead and not yet taken
      self.runs.wait()
      assert time.monotonic() < until, 'a rex that was killed still runs'
      time.sleep(.005)
    self.runs.wait()
    self.runs.stdout.close()
  def end(self):
    self.runs.stdin.close()
    self.runs.wait()


words = lambda agent: ['furb', '--in', 'home', '--agent', agent]

def same(got, want, what):
  assert got == want, '%s: %r, and not %r' % (what, got, want)

def pressed(desk):
  """The key opens the agent at the right of the window and goes there, and a second press goes to that pane and opens none."""
  one = desk.window()
  same(one.say(open='ada'), [{'opened': 'ada', 'tab': False}], 'the first press says')
  same((desk.now['made'], desk.now['focus']), ([['block:0', 'right', words('ada')]], 'block:0'), 'the first press')
  desk.put({**desk.now, 'focus': 'block:me'})
  same(one.say(open='ada'), [{'there': 'ada', 'here': False}], 'the second press says')
  same((len(desk.now['made']), desk.now['focus']), (1, 'block:0'), 'the second press')

def chosen(desk):
  """The agents of the setting stand in one column beside the window, one that would be too low gets a tab, and the focus stays where he types."""
  desk.window().say(auto=['ada', 'bob', 'cy'])
  same([(way, said[-1]) for _, way, said in desk.now['made']], [('right', 'ada'), ('below', 'bob'), ('tab', 'cy')], 'the panes')
  same((desk.now['tabs'], desk.now['focus']), ([['block:me', 'block:0', 'block:1'], ['block:2']], 'block:me'), 'the tabs and the focus')

def narrow(desk):
  """A narrow window is not cut."""
  desk.window(cells=(100, 60)).say(open='ada')
  same(desk.now['tabs'], [['block:me'], ['block:0']], 'the tabs')

def closed(desk):
  """A pane that he closed stays closed, also for the next window in another pane, until he asks for it."""
  one = desk.window()
  one.say(auto=['ada'])
  desk.close('block:0')
  one.hears({'shut': 'ada'})
  desk.put({**desk.now, 'tabs': [['block:other']]})
  two = desk.window('block:other')
  two.say(auto=['ada', 'bob'])
  same([said[-1] for _, _, said in desk.now['made']], ['ada', 'bob'], 'what opened')
  two.say(open='ada')
  same([said[-1] for _, _, said in desk.now['made']], ['ada', 'bob', 'ada'], 'what opened once he asked')

def alone_closed(desk):
  """He closed the pane while no window of furb was open, and the pane of his window stood on: that is his wish too."""
  one = desk.window()
  one.say(auto=['ada'])
  one.end()
  desk.close('block:0')
  desk.window().say(auto=['ada'])
  same(len(desk.now['made']), 1, 'how many opened')

def ended_tab(desk):
  """A pane that went with the tab of its window was not closed by him, so it stands again beside the next window."""
  one = desk.window()
  one.say(auto=['ada'])
  desk.close('block:me', 'block:0')
  one.runs.kill()
  desk.put({**desk.now, 'tabs': [['block:other']]})
  desk.window('block:other').say(auto=['ada'])
  same(desk.now['tabs'], [['block:other', 'block:1']], 'the tabs')

def together(desk):
  """Two windows of a session that open at one moment give an agent one pane, and so does a window that begins again."""
  those = [desk.window() for _ in range(4)]
  for one in those: one.ask(auto=['ada', 'bob'])
  for one in those: one.hears()
  desk.window().say(auto=['ada', 'bob'])
  same(sorted(said[-1] for _, _, said in desk.now['made']), ['ada', 'bob'], 'what opened')

def moved(desk):
  """A pane in which he went to another agent is the pane of that one."""
  one = desk.window()
  one.say(open='ada')
  view = desk.window('block:0')
  view.say(shows='ada')
  same(view.say(open='ada'), [{'there': 'ada', 'here': True}], 'the pane says of itself')
  view.say(shows='bob')
  same(one.say(open='bob'), [{'there': 'bob', 'here': False}], 'the window says of bob')
  one.say(open='ada')
  same([said[-1] for _, _, said in desk.now['made']], ['ada', 'ada'], 'what opened')

def failed(desk):
  """A pane that Rex kept since its program failed is no view: the next press opens another in its place."""
  one = desk.window()
  one.say(open='ada')
  desk.put({**desk.now, 'dead': ['block:0']})
  one.say(open='ada')
  same(desk.now['tabs'], [['block:me', 'block:1']], 'the tabs')

def outside(desk):
  """Outside of Rex, and when Rex does not answer, he reads why. A Rex that does not answer closed no pane."""
  why = desk.window('').say(open='ada')
  assert len(why) == 1 and 'in no pane of Rex' in why[0].get('fault', ''), why
  why = desk.window('block:gone').say(open='ada')
  assert len(why) == 1 and 'is gone' in why[0].get('fault', ''), why
  one = desk.window()
  one.say(auto=['ada'])
  open(desk.place + '/down', 'w').close()
  why = one.say(auto=['ada'])
  assert len(why) == 1 and 'cannot connect' in why[0].get('fault', ''), why
  os.remove(desk.place + '/down')
  one.say(auto=['ada'])
  same((len(desk.now['made']), desk.window().say(open='ada')), (1, [{'there': 'ada', 'here': False}]), 'after Rex came back')

def one_name(desk):
  """A new name of the pane, of its tab or of the session is that of all three."""
  one = desk.window()
  one.ask(open='ada', named=True)
  desk.names('shell', '', 'its folder')
  desk.furb('rename', '--json', 'home', 'red door')
  desk.names('red door', 'red door', 'red door')
  desk.label(me='  blue\tdoor ')
  desk.names('blue door', 'blue door', 'blue door')
  desk.label(tab='green')
  desk.names('green', 'green', 'green')

def shared_tab(desk):
  """A tab that he named for several panes keeps its name, and gives it to no session, also once this pane is alone there."""
  desk.put({**desk.now, 'tabs': [['block:me', 'block:x']], 'labels': {'window:block:me': 'work'}})
  desk.window().ask(open='ada', named=True)
  desk.names('shell', 'work', 'its folder')
  desk.label(me='red')
  desk.names('red', 'work', 'red')
  desk.close('block:x')
  desk.names('red', 'work', 'red')
  desk.label(tab='blue')
  desk.names('blue', 'blue', 'blue')

def next_session(desk):
  """The next session that opens in a pane does not get the name of the one before."""
  desk.label(me='red')
  one = desk.window()
  one.ask(open='ada', named=True)
  desk.names('red', 'red', 'red')
  one.end()
  desk.window().ask(open='ada', named=True, words={'ada': ['furb', '--in', 'other', '--agent', 'ada']})
  desk.names('shell', '', 'its folder', session='other')

def renamed_away(desk):
  """A name that he gave in Rex while no window of the session was open is taken at the next one, and one that furb refuses is told once."""
  desk.furb('rename', '--json', 'home', 'red')
  one = desk.window()
  one.ask(open='ada', named=True)
  desk.names('red', 'red', 'red')
  one.end()
  desk.label(me='blue')
  one = desk.window()
  one.ask(open='ada', named=True)
  desk.names('blue', 'blue', 'blue')
  open(desk.place + '/sessions/no', 'w').close()
  desk.label(me='green')
  one.hears({'unnamed': 'it takes no name'})

def first_words(desk):
  """A pane that opens with the first words that he said in the session is no name that he gave."""
  desk.label(me='the first words')
  desk.window().ask(open='ada', named=True)
  desk.names('the first words', 'the first words', 'its folder')
  same(os.path.exists(desk.place + '/sessions/home/named.person'), False, 'a name was given')

def left(desk):
  """The pane of a session that handed its work on closes, that one alone, and a window outside of Rex says why it stays."""
  desk.put({**desk.now, 'tabs': [['block:me', 'block:x']]})
  one = desk.window()
  one.ask(open='ada', leave='other')
  one.runs.stdin.close()
  one.runs.wait()
  same(desk.now['tabs'], [['block:x']], 'the tabs')
  one = desk.window('')
  one.ask(open='ada', leave='other')
  one.hears({'stays': 'this window is in no pane of Rex, so nothing closes'})

PANES = {  # each with a fault of panes.py as (old, new)
  pressed: ('  if runs(one.get("pane", "")):', '  if False:'),
  chosen: ('opens(known, agent, asked, False)', 'opens(known, agent, asked, True)'),
  narrow: ('if cells[0] >= WIDE else None', ''),
  closed: ('known[agent]["shut"] = True', 'pass'),
  alone_closed: ('one["shut"] or not one["beside"] or lives(one["beside"])', 'one["shut"]'),
  ended_tab: ('or lives(one["beside"])', 'or True'),
  together: ('fcntl.flock(lock, fcntl.LOCK_EX)', 'pass'),
  moved: ('one.update(pane="", shut=True)', 'pass'),
  failed: ('return got.returncode != 0 or not json.loads(got.stdout).get("last_exit")', 'return True'),
  outside: ('ok=(0, 3)).returncode == 0', 'ok=(0, 1, 3)).returncode == 0'),
  one_name: ('furb(program, "rename", "--json", session, name)', 'pass'),
  shared_tab: ('if tab and (not known or was is not None) and', 'if tab and'),
  next_session: ('his(block["label"], last)', 'his(block["label"], "")'),
  renamed_away: ('emit(unnamed=str(why))', 'pass'),
  first_words: ('if not first or name not in', 'if True or name not in'),
  left: ('"close", "-s", WINDOW, WINDOW, ok', '"inspect", "-s", WINDOW, WINDOW, ok')}


def breaks(case, source, faults=None):
  """What is wrong in a case of panes.py, or nothing. What a planted fault raises there is no fault of ours, so it goes nowhere."""
  with tempfile.TemporaryDirectory() as place:
    for name, text in (('rex', WORLD), ('furb', FURB), ('panes.py', source)):
      with open(os.path.join(place, name), 'w') as file:
        file.write(text)
      os.chmod(file.name, 0o700)
    for name in 'home', 'other': os.makedirs(place + '/state/sessions/' + name)
    desk = Desk(place + '/state', place + '/panes.py', place, faults)
    desk.env['FURB_HOME'] = desk.place
    try:
      case(desk)
    except Exception as why:
      return repr(why)
    finally:
      for one in desk.windows:
        one.kill()


def main():
  with open(os.path.join(HERE, 'panes.py')) as file:
    panes = file.read()
  with open(os.path.join(HERE, 'agent.py')) as file:
    source = file.read()
  with tempfile.TemporaryDirectory() as place:
    if sys.argv[1:] == ['--real']:
      return asyncio.run(real(kit(source), place))
    with open(os.path.join(place, 'rex'), 'w') as file:
      file.write(FAKE)
    os.chmod(file.name, 0o700)
    with open(os.path.join(place, 'furb'), 'w') as file:
      file.write('#!/bin/sh')
    os.chmod(file.name, 0o700)
    os.environ.update(PATH=place + ':' + os.environ['PATH'], FURB_AT=place, FURB_HOME='/a home')
    os.environ.pop('FURB_ROOT', None)
    failed = []
    for case, (_, (old, new)) in CASES.items():
      bad, seen = wrong(case, source, place), old in source and wrong(case, source.replace(old, new), place)
      bad and failed.append('%s: %s' % (case.__name__, bad))
      seen or failed.append('%s: the planted fault was not seen' % case.__name__)
  for case, (old, new) in PANES.items():
    panes.count(old) == 1 or failed.append('%s: its planted fault has no place' % case.__name__)
  with concurrent.futures.ThreadPoolExecutor(8) as pool:
    tries = [(case, pool.submit(breaks, case, panes), pool.submit(breaks, case, panes.replace(*fault), subprocess.DEVNULL)) for case, fault in PANES.items()]
    for case, right, planted in tries:
      right.result() and failed.append('%s: %s' % (case.__name__, right.result()))
      planted.result() or failed.append('%s: the planted fault was not seen' % case.__name__)
  print('%d cases, each with a planted fault, %d wrong' % (len(CASES) + len(PANES), len(failed)), *failed, sep='\n')
  sys.exit(bool(failed))


if __name__ == '__main__':
  main()
