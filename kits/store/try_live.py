"""Installs, renews and takes away a kit in an open session of a real daemon, by the commands that a person gives. Its model is a script.

Run it after a build of furb. It plays the same again on copies of the kit with a planted fault, each of which must be seen."""
# /// script
# [tool.furb.install]
# when = "after"
# builds = true
# reads = ["kits/store", "kits/compact", "xtask/check/kit.py"]
# ///
import os, pathlib, re, shutil, subprocess, sys, traceback
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'xtask/check'))
from settings import WITHIN, Open

KIT = 'about = "Greets."\n'
AGENT = 'def hail(who: str):\n  """Greet somebody."""\n  return "%s " + who\n'
PLANTED = {
  'the kit is not turned on': ('  await config(f"kits.{name}.on", "yes", place=place)\n', ''),
  'it is told before the kit runs': ('  if why := await _refused(name): raise Refused(f"The kit {name} is there', '  if why := "": raise Refused(f"The kit {name} is there'),
  'one that does not run is told as new': ('  if why := await _refused(name): raise Refused(f"{took', '  await reload()\n  if why := "": raise Refused(f"{took'),
  'the clone stays old': ('(await _store("upgrade", name, "--seen=" + new)).strip()', '"told"'),
  'the kit is not taken away': ("(await _store('uninstall', name)).strip()", "f'{name} is gone.'"),
}


def plays(s):
  """What does not hold, or nothing."""
  notes = s.folder / 'furb-hails'

  def commit(word, code=AGENT):
    notes.mkdir(exist_ok=True)
    (notes / 'kit.toml').write_text(KIT)
    (notes / 'agent.py').write_text(code % word)
    (notes / '.git').exists() or subprocess.run(['git', 'init', '--quiet', '-b', 'main'], cwd=str(notes), env=s.env, check=True)
    for words in ('add', '-A'), ('-c', 'user.name=ada', '-c', 'user.email=ada@example.com', 'commit', '--quiet', '-m', 'say ' + word):
      subprocess.run(['git', *words], cwd=str(notes), env=s.env, check=True)

  def law(holds, *seen):
    if not holds:
      raise AssertionError(' '.join(map(str, seen))[:900])

  def upgrade():
    """/upgrade of a person, who says yes to what he reads."""
    s.keys += 1
    key, many = f'c{s.keys}', len(s.seen)
    s.send({'key': key, 'to': '', 'command': '/upgrade hails'})
    said = lambda: next((x['entry'] for x in s.seen[many:] if 'entry' in x and x['entry']['said'][0] == 'ask' and x['entry']['said'][2] == '@people'), None)
    asked = s.wait('question of /upgrade', 60, said)
    law('Take what is new in hails?' in asked['said'][4], 'the question', asked)
    law((was := s.command('/hail ada')) == before[0], 'what is new runs before the yes', was)
    s.send({'key': key + 'y', 'to': 'main', 'answer': f"ask{asked['row']}", 'value': 'Take it'})
    name = f"command{s.wait('its row', 60, lambda: next((x for x in s.seen if x.get('kept') == key), None))['row']}"
    return s.wait('answer to /upgrade', 60, lambda: next((x['entry']['said'][4] for x in s.seen if 'entry' in x and x['entry']['said'][:2] == ['say', name] and x['entry']['said'][3] == name), None))

  before = ['hello ada']
  s.open()
  commit('hello')
  got = s.command('/install %s' % notes)
  law('hails is on, at' in got, '/install', got)
  law((got := s.command('/hail ada')) == 'hello ada', '/hail right after /install', got)
  s.wait('its verb after /install', WITHIN, lambda: 'hail' in s.can)
  s.end()
  s.open()
  law((got := s.command('/hail ada')) == 'hello ada', '/hail after a kill', got)
  commit('good day')
  law((got := s.command('/hail ada')) == 'hello ada', 'a new commit runs before /upgrade', got)
  got = upgrade()
  law('runs from now on' in got, '/upgrade', got)
  law((got := s.command('/hail ada')) == 'good day ada', '/hail after /upgrade', got)
  before = [got]
  mine = s.folder / 'h/kits/hails/agent.py'
  mine.write_text('def bye(who: str):\n  return "bye " + who\n\n\n' + mine.read_text())
  commit('good evening')
  got = upgrade()
  law('Your change in agent.py stays on top' in got, '/upgrade over his change says', got)
  law((got := s.command('/hail ada')) == 'good evening ada', '/hail after /upgrade over his change', got)
  before = [got]
  law((got := s.command('/bye ada')) == 'bye ada', 'his change after /upgrade', got)
  mine.write_text(AGENT % 'good evening')
  commit('broken', 'raise ValueError("%s")\n')
  got = upgrade()
  law('does not run' in got and 'broken' in got, '/upgrade to one that does not run', got)
  law((got := s.command('/hail ada')) == 'good evening ada', '/hail after a newer one that does not run', got)
  commit('good night')
  law('runs from now on' in (got := upgrade()), '/upgrade to the repaired one', got)
  law((got := s.command('/hail ada')) == 'good night ada', '/hail after the repair', got)
  law('hails' in (got := s.command('/install %s' % notes)), '/install once more', got)
  got = s.command('/uninstall hails')
  law('The kit hails is gone' in got, '/uninstall', got)
  s.wait('no verb after /uninstall', WITHIN, lambda: 'hail' not in s.can)
  law((got := s.command('/hail ada')).startswith('refused'), 'its verb still runs', got)
  law(not (s.folder / 'h/kits/hails').is_symlink() and [*(s.folder / 'h/repos').iterdir()] == [s.folder / 'h/repos/.lock'], 'its files stay', [*(s.folder / 'h/repos').iterdir()])
  law('no kit hails was installed' in (got := s.command('/uninstall hails')), '/uninstall of nothing', got)
  got = s.command('/run await install(%r)' % str(notes))
  law('hails is on, at' in got, 'install() of an agent', got)
  s.end()


def apart(s):
  """A kit that comes with furb, taken out of it and into a repository of its own, passes there what it passes here: its scenes, its part of the window, its settings."""
  own, root, link = s.folder / 'furb-compact', s.folder / 'root', s.folder / 'h/kits/compact'
  shutil.move(str(root / 'kits/compact'), str(own))
  shutil.copytree(str(HERE.parents[1] / 'crates/furb-window/widgets'), str(root / 'crates/furb-window/widgets'), dirs_exist_ok=True)
  for words in ('init', '--quiet', '-b', 'main'), ('add', '-A'), ('-c', 'user.name=ada', '-c', 'user.email=ada@example.com', 'commit', '--quiet', '-m', 'a kit of its own'):
    subprocess.run(['git', *words], cwd=str(own), env=s.env, check=True)

  def law(holds, *seen):
    if not holds:
      raise AssertionError(' '.join(map(str, seen))[:900])

  def check(*words, **more):
    ran = subprocess.run(['uv', 'run', '-q', '--no-project', *words], cwd=str(HERE.parents[1]), env=dict(os.environ, FURB_ROOT=str(root), **more), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    return ran.returncode, ran.stdout[-700:]

  scenes = lambda: check('-p', '3.15', 'python', '-B', 'xtask/check/kit.py', str(link), '--walks', '12')
  s.open()
  law('compact' not in s.can and 'kits.compact.limit' not in s.config, 'furb still holds the kit, so this proves nothing')
  law('is on, at' in (got := s.command('/install %s' % own)), '/install of a kit of furb', got)
  s.wait('its verb and its settings', WITHIN, lambda: 'compact' in s.can and 'kits.compact.limit' in s.config)
  s.command('/config kits.compact.limit 200000')
  s.wait('its setting', WITHIN, lambda: s.value('kits.compact.limit') == 200000)
  law((got := scenes())[0] == 0 and re.search(r'[1-9]\d* scenes, [1-9]\d* planted', got[1]), 'its scenes in the clone', *got)
  for name in 'shortens', 'shortens!':
    law((got := check('xtask/check/window.py', name, KIT=str(link)))[0] == 0, 'its part of the window', *got)
  code = link / 'agent.py'
  right = code.read_text()
  old = '(getattr(me, "window", None) or 1e9)'  # as in the PLANTS of its check.py
  law(old in right, 'the fault for the clone finds no place there any more:', old)
  code.write_text(right.replace(old, '1e9'))
  law(scenes()[0], 'a fault in the clone is not seen, so another text was played')
  code.write_text(right)
  law('compact is gone' in (got := s.command('/uninstall compact')), '/uninstall', got)
  s.wait('no verb after /uninstall', WITHIN, lambda: 'compact' not in s.can)
  s.end()


def fails(name='', plays=plays):
  # Not by the words of the fault: a socket takes a path of 104 bytes on macOS, and a daemon that cannot open one shows no fault.
  s = Open('store%s' % (['', *PLANTED].index(name) or plays.__name__[0]))
  s.last, send = None, s.send
  def sends(line):
    s.last = line
    send(line)
  s.send = sends
  try:
    if name:
      # A kit in the home of a person takes the place of the one that comes with furb.
      copy, (good, wrong) = s.folder / 'h/kits/store', PLANTED[name]
      shutil.copytree(str(HERE), str(copy))
      text = (copy / 'agent.py').read_text()
      if text.count(good) != 1:
        raise ValueError('the planted fault has no place to stand')
      (copy / 'agent.py').write_text(text.replace(good, wrong))
    plays(s)
  except AssertionError as why:
    return str(why)
  except Exception as why:
    where = ' < '.join('%s:%d' % (one.name, one.lineno) for one in reversed(traceback.extract_tb(why.__traceback__)))
    return 'it did not play: %s: %s in %s, after %s. The daemon %s and said: %s' % (type(why).__name__, why, where, s.last, 'runs' if s.daemon.poll() is None else 'ended with %s' % s.daemon.poll(), s.told())
  finally:
    if hasattr(s, 'daemon'):
      s.daemon.kill()
      s.daemon.wait()
    shutil.rmtree(str(s.folder), ignore_errors=True)


def main():
  with ThreadPoolExecutor(4) as pool:
    own, (right, *seen) = pool.submit(fails, '', apart), pool.map(fails, ['', *PLANTED])
  bad = [why for why in (right, own.result()) if why] + ['the planted fault is not seen: %s %s' % (name, why or '') for name, why in zip(PLANTED, seen) if not why or why.startswith('it did not play')]
  print('2 sessions, %d planted faults, %d do not hold' % (len(PLANTED), len(bad)), *bad, *(['seen: %s' % why[:200] for why in seen if why] if '-v' in sys.argv else []), sep='\n')
  return bool(bad)


if __name__ == '__main__':
  sys.exit(main())
