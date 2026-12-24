"""Runs store.py on repositories of git in a folder of its own, with no network. Each case must hold, and each planted fault must break its case."""
# /// script
# [tool.furb.store]
# when = "after"
# reads = ["kits/store"]
# ///
import fcntl, os, pathlib, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'xtask/check'))
import kills  # noqa: F401 since it takes away what names a repository from outside
ENV = dict(os.environ, GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1', GIT_ALLOW_PROTOCOL='file', GIT_AUTHOR_NAME='ada', GIT_AUTHOR_EMAIL='ada@example.com', GIT_COMMITTER_NAME='ada', GIT_COMMITTER_EMAIL='ada@example.com')
KIT = 'about = "keeps notes"\nprogram = "notes.py"\n'


class Place:
  """A home of furb, the repositories beside it, and the program between the kits that come with furb."""
  def __init__(self, base, text):
    self.base, self.home, self.program = base, base / 'home', base / 'furb/kits/store/store.py'
    self.program.parent.mkdir(parents=True)
    self.program.write_text(text)
    (base / 'furb/kits/memory').mkdir()
    self.env = dict(ENV, FURB_HOME=str(self.home))

  def git(self, at, *words):
    return subprocess.run(['git', *words], cwd=str(at), env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, check=True).stdout.strip()

  def commit(self, name, files, title='first'):
    """A repository with a new commit that holds these files. None takes a file away."""
    at = self.base / 'ada' / name
    if not at.exists():
      at.mkdir(parents=True)
      self.git(at, 'init', '--quiet', '-b', 'main')
    for path, text in files.items():
      (at / path).parent.mkdir(parents=True, exist_ok=True)
      (at / path).unlink() if text is None else (at / path).write_text(text)
    self.git(at, 'add', '-A')
    self.git(at, 'commit', '--quiet', '-m', title)
    return str(at)

  def words(self, *words): return [sys.executable, '-B', str(self.program), *words]

  def runs(self, *words, code=0, says=()):
    ran = subprocess.run(self.words(*words), env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=60)
    told = ran.stdout if code == 0 else ran.stderr
    assert ran.returncode == code and 'Traceback' not in ran.stderr and all(one in told for one in says), (words, ran.returncode, ran.stdout, ran.stderr)
    return ran.stdout

  def kits(self): return sorted(one.name for one in (self.home / 'kits').iterdir()) if (self.home / 'kits').is_dir() else []

  def clones(self): return sorted(one.name for one in (self.home / 'repos').iterdir() if one.name != '.lock')


def one_kit(at):
  told = at.runs('install', at.commit('furb-kit-notes', {'kit.toml': KIT}), says=['keeps notes', 'first', 'Its program notes.py runs'])
  assert told.splitlines()[-1].split()[0] == 'notes' and at.kits() == ['notes'] and (at.home / 'kits/notes/kit.toml').read_text() == KIT, (told, at.kits())
  at.runs('install', str(at.base / 'ada/furb-kit-notes'))


def one_of_several(at):
  many = at.commit('kits', {'kits/one/kit.toml': KIT, 'kits/two/kit.toml': KIT})
  at.runs('install', many, code=1, says=['one, two', 'kit=one'])
  assert (at.kits(), at.clones()) == ([], []), (at.kits(), at.clones())
  at.runs('install', many, '--kit=two')
  assert at.kits() == ['two'], at.kits()


def a_kit_of_yours(at):
  mine = at.home / 'kits/notes'
  mine.mkdir(parents=True)
  (mine / 'kit.toml').write_text('about = "mine"\n')
  at.runs('install', at.commit('notes', {'kit.toml': KIT}), code=1, says=['a kit notes stands in'])
  at.runs('uninstall', 'notes', code=1, says=['no repository'])
  assert (mine / 'kit.toml').read_text() == 'about = "mine"\n' and at.clones() == [], at.clones()


def a_version(at):
  notes = at.commit('notes', {'kit.toml': KIT})
  at.git(notes, 'tag', 'v1')
  at.commit('notes', {'kit.toml': KIT + '# new\n'}, 'second')
  at.runs('install', notes, '--version=v1', says=['first'])
  at.runs('upgrade', says=['stays at'])
  assert (at.home / 'kits/notes/kit.toml').read_text() == KIT, 'another version stands there'
  at.runs('install', notes, '--version=-f', code=1, says=['is no version'])


def a_version_that_fits_not(at):
  many = at.commit('kits', {'kits/one/kit.toml': KIT})
  at.git(many, 'tag', 'v1')
  at.commit('kits', {'kits/two/kit.toml': KIT}, 'second')
  at.runs('install', many, '--kit=two')
  at.runs('install', many, '--kit=two', '--version=v1', code=1, says=['holds these kits: one'])
  assert (at.home / 'kits/two/kit.toml').exists(), 'the kit that ran lost its files'
  at.runs('install', many, '--kit=one', '--version=main')
  at.runs('install', many, '--kit=one', '--version=main', says=['two now runs this version too'])


def newer(at):
  notes = at.commit('notes', {'kit.toml': KIT})
  at.runs('install', notes)
  at.runs('upgrade', 'notes', says=['is at its newest commit'])
  at.commit('notes', {'kit.toml': KIT + '# new\n'}, 'second')
  at.runs('upgrade', says=['new commits', 'second'])
  assert (at.home / 'kits/notes/kit.toml').read_text() == KIT + '# new\n', 'the old text stands there'


LONG = ''.join('line %d\n' % n for n in range(20))


def a_change_of_yours(at):
  """What he wrote stays on top of what is new, twice, and as he left it: not committed."""
  at.runs('install', at.commit('notes', {'kit.toml': KIT, 'more': LONG}))
  here = at.home / 'kits/notes'
  (here / 'more').write_text(LONG.replace('line 3\n', 'mine\n'))
  (here / 'own').write_text('new')
  for n, word in enumerate(('second', 'third'), 10):
    at.commit('notes', {'more': LONG.replace('line 10\n', 'theirs %d\n' % n)}, word)
    at.runs('upgrade', says=[word, 'keeps your change in more'])
    said = (here / 'more').read_text()
    assert 'mine\n' in said and 'theirs %d\n' % n in said and (here / 'own').read_text() == 'new', said
  assert at.git(here, 'status', '--porcelain').split() == ['M', 'more', '??', 'own'] and at.git(here, 'log', '-1', '--format=%s') == 'third', at.git(here, 'status')
  at.runs('upgrade', says=['is at its newest commit', 'keeps your change in more'])


def a_change_taken_back(at):
  """A file with the words of before and another time is no change of his."""
  at.runs('install', at.commit('notes', {'kit.toml': KIT, 'more': LONG}))
  (at.home / 'kits/notes/more').write_text('mine')
  (at.home / 'kits/notes/more').write_text(LONG)
  os.utime(str(at.home / 'kits/notes/more'), (1, 1))
  at.commit('notes', {'kit.toml': KIT + '# new\n'}, 'second')
  assert 'keeps your change' not in at.runs('upgrade', says=['second']), 'a change that is gone is told'


def the_same_lines(at):
  """Where both changed one line nothing moves, and the others are renewed."""
  for name in 'notes', 'other':
    at.runs('install', at.commit(name, {'kit.toml': KIT, 'more': 'a\n'}))
    at.commit(name, {'more': 'b\n'}, 'second')
  here = at.home / 'kits/notes'
  (here / 'more').write_text('mine\n')
  was = at.git(here, 'rev-parse', 'HEAD')
  at.runs('upgrade', 'notes', code=1, says=['the same lines as you in more', 'git merge origin/main'])
  at.runs('upgrade', says=['notes: what is new changes', 'other has these new commits'])
  assert ((here / 'more').read_text(), at.git(here, 'rev-parse', 'HEAD')) == ('mine\n', was), (here / 'more').read_text()


def his_own_commit(at):
  """What he committed stays a commit of his, beside what he only wrote."""
  at.runs('install', at.commit('notes', {'kit.toml': KIT, 'more': LONG}))
  here = at.home / 'kits/notes'
  (here / 'more').write_text(LONG.replace('line 3\n', 'mine\n'))
  at.git(here, 'commit', '--quiet', '-am', 'of mine')
  (here / 'more').write_text(LONG.replace('line 3\n', 'mine\n').replace('line 17\n', 'written\n'))
  at.commit('notes', {'more': LONG.replace('line 10\n', 'theirs\n')}, 'second')
  at.runs('upgrade', says=['second', 'keeps your change in more'])
  said, log = (here / 'more').read_text(), at.git(here, 'log', '--format=%s').split('\n')
  assert all(one in said for one in ('mine\n', 'written\n', 'theirs\n')) and {'of mine', 'second'} <= set(log) and at.git(here, 'status', '--porcelain') == 'M more', (said, log)


def written_anew(at):
  """A history that its owner wrote anew is taken for no change of his, at the second try too."""
  notes = at.commit('notes', {'kit.toml': KIT, 'more': 'a\n'})
  at.runs('install', notes)
  at.git(notes, 'commit', '--quiet', '--amend', '-m', 'another first')
  for _ in range(2):
    at.runs('upgrade', 'notes', code=1, says=['git merge: '])


def cut_short(at):
  """A kill in the middle leaves his change where git keeps it, and the next upgrade says where."""
  at.runs('install', at.commit('notes', {'kit.toml': KIT, 'more': LONG}))
  here = at.home / 'kits/notes'
  (here / 'more').write_text('mine\n')
  at.git(here, 'update-ref', 'MERGE_AUTOSTASH', at.git(here, 'stash', 'create'))
  at.git(here, 'checkout', '--quiet', '.')
  at.commit('notes', {'kit.toml': KIT + '# new\n'}, 'second')
  at.runs('upgrade', code=1, says=['git stash apply'])


def gone_upstream(at):
  at.runs('install', at.commit('kits', {'kits/one/kit.toml': KIT, 'more': 'a'}))
  at.commit('kits', {'kits/one/kit.toml': None}, 'second')
  at.runs('upgrade', says=['one is no longer in its repository'])


def uninstalls(at):
  many = at.commit('kits', {'kits/one/kit.toml': KIT, 'kits/two/kit.toml': KIT})
  for name in 'one', 'two':
    at.runs('install', many, '--kit=' + name)
  at.runs('holds', 'one')
  at.runs('uninstall', 'one', says=['one is gone'])
  assert (at.home / 'kits/two/kit.toml').exists() and at.kits() == ['two'], at.kits()
  at.runs('uninstall', 'two')
  assert (at.kits(), at.clones()) == ([], []), (at.kits(), at.clones())
  at.runs('holds', 'two', code=1, says=['no kit two was installed'])


def a_commit_of_yours(at):
  at.runs('install', at.commit('notes', {'kit.toml': KIT}))
  [clone] = at.clones()
  at.git(at.home / 'repos' / clone, 'commit', '--quiet', '--allow-empty', '-m', 'mine')
  at.runs('uninstall', 'notes', says=['notes is gone', 'so it stays in'])
  assert (at.kits(), at.clones()) == ([], [clone]), (at.kits(), at.clones())


def a_commit_at_a_version(at):
  for number, mine in enumerate((['commit', '--quiet', '--allow-empty', '-m', 'mine'], ['stash', '--quiet'], None)):
    name = 'notes%d' % number
    where = at.commit(name, {'kit.toml': KIT})
    at.git(where, 'tag', 'v1')
    at.runs('install', where, '--version=v1')
    [clone] = [one for one in at.clones() if one.endswith(name)]
    if mine and mine[0] == 'stash':
      (at.home / 'repos' / clone / 'kit.toml').write_text(KIT + '# mine')
    mine and at.git(at.home / 'repos' / clone, *mine)
    at.runs('uninstall', name, says=['is gone'])
    assert (clone in at.clones()) == bool(mine), (name, at.clones())


def another_version_over_a_commit(at):
  where = at.commit('notes', {'kit.toml': KIT})
  at.git(where, 'tag', 'v1')
  at.runs('install', where, '--version=v1')
  clone = at.home / 'repos' / at.clones()[0]
  at.git(clone, 'commit', '--quiet', '--allow-empty', '-m', 'mine')
  mine = at.git(clone, 'rev-parse', 'HEAD')
  at.runs('install', where, '--version=v1', code=1, says=['is on no branch', 'branch mine'])
  assert at.git(clone, 'rev-parse', 'HEAD') == mine, 'his commit is left behind'
  at.git(clone, 'branch', 'mine')
  at.runs('install', where, '--version=v1')
  assert at.git(clone, 'rev-parse', 'mine') == mine


def a_clone_that_is_gone(at):
  at.runs('install', at.commit('notes', {'kit.toml': KIT}))
  shutil.rmtree(str(at.home / 'repos' / at.clones()[0]))
  at.runs('upgrade', code=1, says=['is gone: uninstall'])
  at.runs('uninstall', 'notes', says=['notes is gone'])
  assert at.kits() == [], at.kits()


def the_place_of_another(at):
  at.runs('install', at.commit('memory', {'kit.toml': KIT}), says=['takes the place of the kit memory'])


def no_repository(at):
  at.runs('install', 'no such place', code=1, says=['is no repository'])
  at.runs('install', 'ada/none', code=1, says=['git clone'])
  at.runs('install', at.commit('empty', {'more': 'a'}), code=1, says=['holds no kit'])
  at.runs('install', at.commit('a.kit', {'kit.toml': KIT}), code=1, says=['is no name for a kit'])
  assert at.clones() == [], at.clones()


def two_at_once(at):
  notes = at.commit('notes', {'kit.toml': KIT})
  (at.home / 'repos').mkdir(parents=True)
  with open(str(at.home / 'repos/.lock'), 'w') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    child = subprocess.Popen(at.words('install', notes), env=at.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
      child.wait(4)
    except subprocess.TimeoutExpired:
      pass
    early = at.clones()
  assert child.wait(60) == 0 and at.kits() == ['notes'] and early == [], (child.returncode, early)


# Each case with the faults that it must see: what stands in the program, and what takes its place.
CASES = {
  one_kit: [("bare(parts[-1]) if", "parts[-1] if"), ("runs and print(", "None and print(")],
  one_of_several: [("    if new:\n      shutil.rmtree(clone)\n    elif", "    if new:\n      pass\n    elif"), ("not kit and len(folders) > 1", "False")],
  a_kit_of_yours: [("if (link.exists() or link.is_symlink()) and not", "if False and not"), ("if name and name not in links:", "if False:")],
  a_version: [("git('checkout', '--quiet', version, at=clone)", "pass"), ("if stands_at(clone) == was:", "if False:"), ("if version.startswith('-'):", "if False:")],
  a_version_that_fits_not: [("git('checkout', '--quiet', was, at=clone)", "pass"), ("version and others and print(", "None and print(")],
  newer: [("news and renew(clone, was, new)", "None")],
  a_change_of_yours: [("'--ff-only', '--autostash', new", "'--ff-only', new"), ("mine and print('%s keeps", "None and print('%s keeps")],
  a_change_taken_back: [("git('update-index', '-q', '--refresh', at=clone, ok=(0, 1))", "pass")],
  the_same_lines: [("written and joined(new, written, clone)", "None"), ("if faults and len(faults) == len(clones):", "if faults:")],
  his_own_commit: [("ok=(0, 1)) != was:", "ok=(0, 1)) == '':")],
  written_anew: [("git('merge-base', '--fork-point', '@{upstream}', at=clone, ok=(0, 1)) != was", "git('rev-list', '@{upstream}..HEAD', at=clone)")],
  cut_short: [("  if cut:", "  if False:")],
  gone_upstream: [("(KITS / one / 'kit.toml').exists() or", "True or")],
  uninstalls: [("if one != name and clone_of(link) == clone]", "if False]"), ("others or mine or shutil.rmtree", "True or shutil.rmtree")],
  a_commit_of_yours: [(" or git('log', '--oneline', 'HEAD', '--branches', '--not', '--remotes', at=clone)", "")],
  a_commit_at_a_version: [("'HEAD', '--branches', '--not'", "'--branches', '--not'"), (" or git('stash', 'list', at=clone)", "")],
  another_version_over_a_commit: [("      if alone:", "      if False:")],
  a_clone_that_is_gone: [("not others and clone.is_dir() and", "not others and"), ("  if at and not at.is_dir():", "  if False:")],
  the_place_of_another: [("(OWN / name).is_dir() and", "None and")],
  no_repository: [("if not os.path.isdir(local) and address != repository and", "if False and"), ("if not folders:", "if False:"), ("if not re.fullmatch(r'\\w[\\w-]*', name, re.A):", "if False:")],
  two_at_once: [("fcntl.flock(lock, fcntl.LOCK_EX)", "pass")],
}


def broken(case, good='', wrong=''):
  """Why a case does not hold on the program, or on a copy with a fault."""
  text = (HERE / 'store.py').read_text()
  assert not good or text.count(good) == 1, 'the fault for %s has no place to stand: %s' % (case.__name__, good)
  with tempfile.TemporaryDirectory() as folder:
    try:
      case(Place(pathlib.Path(folder).resolve(), text.replace(good, wrong) if good else text))
    except (AssertionError, OSError, ValueError) as no:
      return '%s: %s' % (type(no).__name__, no)


def main():
  faults = [(case, *one) for case, many in CASES.items() for one in many]
  with ThreadPoolExecutor(12) as pool:
    right, seen = pool.map(broken, CASES), pool.map(lambda one: broken(*one), faults)
    bad = ['%s: %s' % (case.__name__, why[:900]) for case, why in zip(CASES, right) if why]
    bad += ['%s: the planted fault %r was not seen' % (case.__name__, wrong) for (case, _, wrong), why in zip(faults, seen) if not why]
  print('%d cases, %d planted faults, %d do not hold' % (len(CASES), len(faults), len(bad)), *bad, sep='\n')
  return bool(bad)


if __name__ == '__main__':
  sys.exit(main())
