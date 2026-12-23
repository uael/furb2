"""Installs, renews and takes away a kit in an open session of a real daemon, by the commands that a person gives. Its model is a script.

Run it after a build of furb. It plays the same again on copies of the kit with a planted fault, each of which must be seen."""
# /// script
# [tool.furb.install]
# when = "after"
# builds = true
# reads = ["kits/store"]
# ///
import pathlib, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'check'))
from settings import WITHIN, Open

KIT = 'about = "Greets."\n'
AGENT = 'def hail(who: str):\n  """Greet somebody."""\n  return "%s " + who\n'
PLANTED = {
  'the kit is not turned on': ('  await config(f"kits.{name}.on", "yes")\n', ''),
  'the clone stays old': ('await _store("upgrade", name)', 'await _store("holds", name)'),
  'the kit is not taken away': ('  await _store("uninstall", name)\n', ''),
}


def plays(s):
  """What does not hold, or nothing."""
  notes = s.folder / 'furb-hails'

  def commit(word):
    notes.mkdir(exist_ok=True)
    (notes / 'kit.toml').write_text(KIT)
    (notes / 'agent.py').write_text(AGENT % word)
    (notes / '.git').exists() or subprocess.run(['git', 'init', '--quiet', '-b', 'main'], cwd=str(notes), env=s.env, check=True)
    for words in ('add', '-A'), ('-c', 'user.name=ada', '-c', 'user.email=ada@example.com', 'commit', '--quiet', '-m', 'say ' + word):
      subprocess.run(['git', *words], cwd=str(notes), env=s.env, check=True)

  def law(holds, *seen):
    if not holds:
      raise AssertionError(' '.join(map(str, seen))[:900])

  s.open()
  commit('hello')
  got = s.command('/install %s' % notes)
  law('The kit hails runs' in got, '/install', got)
  s.wait('its verb after /install', WITHIN, lambda: 'hail' in s.can)
  law((got := s.command('/hail ada')) == 'hello ada', '/hail', got)
  s.end()
  s.open()
  law((got := s.command('/hail ada')) == 'hello ada', '/hail after a kill', got)
  commit('good day')
  law((got := s.command('/hail ada')) == 'hello ada', 'a new commit runs before /upgrade', got)
  got = s.command('/upgrade hails')
  law('runs from now on' in got, '/upgrade', got)
  law((got := s.command('/hail ada')) == 'good day ada', '/hail after /upgrade', got)
  law('hails' in (got := s.command('/install %s' % notes)), '/install once more', got)
  got = s.command('/uninstall hails')
  law('The kit hails is gone' in got, '/uninstall', got)
  s.wait('no verb after /uninstall', WITHIN, lambda: 'hail' not in s.can)
  law((got := s.command('/hail ada')).startswith('refused'), 'its verb still runs', got)
  law(not (s.folder / 'h/kits/hails').is_symlink() and [*(s.folder / 'h/repos').iterdir()] == [s.folder / 'h/repos/.lock'], 'its files stay', [*(s.folder / 'h/repos').iterdir()])
  law('no kit hails was installed' in (got := s.command('/uninstall hails')), '/uninstall of nothing', got)
  got = s.command('/run await install(%r)' % str(notes))
  law('The kit hails runs' in got, 'install() of an agent', got)
  s.end()


def fails(name=''):
  s = Open(name.replace(' ', '-') or 'right')
  try:
    if name:
      # A kit in the home of a person takes the place of the one that comes with furb.
      copy, (good, wrong) = s.folder / 'h/kits/store', PLANTED[name]
      shutil.copytree(str(HERE), str(copy))
      text = (copy / 'agent.py').read_text()
      assert text.count(good) == 1, 'the fault has no place to stand'
      (copy / 'agent.py').write_text(text.replace(good, wrong))
    plays(s)
  except Exception as why:
    return '%s: %s' % (type(why).__name__, why)
  finally:
    if hasattr(s, 'daemon'):
      s.daemon.kill()
      s.daemon.wait()
    shutil.rmtree(str(s.folder), ignore_errors=True)


def main():
  with ThreadPoolExecutor(4) as pool:
    right, *seen = pool.map(fails, ['', *PLANTED])
  bad = [right] * bool(right) + ['the planted fault is not seen: ' + name for name, why in zip(PLANTED, seen) if not why]
  print('1 session, %d planted faults, %d do not hold' % (len(PLANTED), len(bad)), *bad, *(['seen: %s' % why[:200] for why in seen if why] if '-v' in sys.argv else []), sep='\n')
  return bool(bad)


if __name__ == '__main__':
  sys.exit(main())
