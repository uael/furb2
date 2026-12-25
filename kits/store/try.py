"""Runs store.py and publish.py on repositories of git in a folder of its own, with no network and no account. Each case must hold, and each planted fault must break its case."""
# /// script
# [tool.furb.store]
# when = "after"
# reads = ["kits/store"]
# ///
import fcntl, json, os, pathlib, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'xtask/check'))
import kills  # noqa: F401 since it takes away what names a repository from outside
import try_github
ENV = dict(os.environ, GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1', GIT_ALLOW_PROTOCOL='file:http', GITHUB_API_URL='http://127.0.0.1:9', GITHUB_SERVER_URL='http://127.0.0.1:9', GIT_AUTHOR_NAME='ada', GIT_AUTHOR_EMAIL='ada@example.com', GIT_COMMITTER_NAME='ada', GIT_COMMITTER_EMAIL='ada@example.com')
KIT = 'about = "keeps notes"\nprogram = "notes.py"\n'


class Place:
  """A home of furb, the repositories beside it, and the program between the kits that come with furb."""
  def __init__(self, base, texts):
    self.base, self.home, self.program = base, base / 'home', base / 'furb/kits/store/store.py'
    self.program.parent.mkdir(parents=True)
    for name, text in texts.items():
      (self.program.parent / name).write_text(text)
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

  def words(self, *words): return [sys.executable, '-B', str(self.program.with_name('publish.py') if words[0] in ('looks', 'goes') else self.program), *words]

  def runs(self, *words, code=0, says=()):
    ran = subprocess.run(self.words(*words), env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=60)
    told = ran.stdout if code == 0 else ran.stderr
    assert ran.returncode == code and 'Traceback' not in ran.stderr and all(one in told for one in says), (words, ran.returncode, ran.stdout, ran.stderr)
    return ran.stdout

  def renews(self, *words, code=0, says=()):
    """/upgrade of a person who says yes to what he reads."""
    ran = subprocess.run(self.words('news', *words), env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=60)
    if ran.returncode == 0 and ran.stdout.split('\n')[0]:
      after = subprocess.run(self.words('upgrade', *words, '--seen=' + ran.stdout.split('\n')[0]), env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=60)
      ran.returncode, ran.stdout, ran.stderr = after.returncode, ran.stdout + after.stdout, after.stderr
    told = ran.stderr if code else ran.stdout
    assert ran.returncode == code and 'Traceback' not in ran.stderr and all(one in told for one in says), (words, ran.returncode, ran.stdout, ran.stderr)
    return told

  def hub(self):
    """A GitHub of its own, with three kits of two makers."""
    hub = try_github.GitHub(self.base / 'hub')
    try_github.some(hub)
    self.env.update(hub.env)
    return hub

  def publishes(self, files):
    """A kit `tools` that ada keeps for all her sessions, and a GitHub that knows her. Her home is a folder here."""
    hub = self.hub()
    (self.base / 'people/ada').mkdir(parents=True)
    self.env.update(hub.signs_in(), HOME=str(self.base / 'people/ada'))
    self.kit = self.home / 'kits/tools'
    for path, text in files.items():
      (self.kit / path).parent.mkdir(parents=True, exist_ok=True)
      (self.kit / path).write_text(text)
    return hub

  def goes(self, *words, **more):
    """/publish of a person who says yes to what he reads."""
    said = self.runs('looks', 'tools', *words)
    return said, self.runs('goes', 'tools', *words, '--seen=' + said.split('\n')[0], **more)

  def looks(self, **asks):
    """What look.py says to the window, from the folder of a project."""
    work, session = self.base / 'work', self.home / 'sessions/one'
    work.mkdir(exist_ok=True), session.mkdir(parents=True, exist_ok=True)
    ran = subprocess.run([sys.executable, '-B', str(self.program.parent / 'look.py')], input=json.dumps(asks), cwd=str(work), env=dict(self.env, FURB_SESSION=str(session)), stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=60)
    assert ran.returncode == 0, ran.stderr
    return json.loads(ran.stdout)

  def kits(self): return sorted(one.name for one in (self.home / 'kits').iterdir()) if (self.home / 'kits').is_dir() else []

  def clones(self): return sorted(one.name for one in (self.home / 'repos').iterdir() if one.name != '.lock')


def one_kit(at):
  told = at.runs('install', at.commit('furb-kit-notes', {'kit.toml': KIT}), says=['Its program notes.py runs'])
  one = json.loads(told.splitlines()[-1])
  assert (one['name'], one['title'], len(one['sha'])) == ('notes', 'notes', 7) and at.kits() == ['notes'] and (at.home / 'kits/notes/kit.toml').read_text() == KIT, (told, at.kits())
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
  at.runs('install', notes, '--version=v1')
  at.renews(says=['stays at'])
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
  at.renews('notes', says=['is at its newest commit'])
  at.commit('notes', {'kit.toml': KIT + '# new\n'}, 'second')
  at.renews(says=['Take what is new in notes?', '- second', '+# new', 'notes is at'])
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
    at.renews(says=[word, 'Your change in more stays on top'])
    said = (here / 'more').read_text()
    assert 'mine\n' in said and 'theirs %d\n' % n in said and (here / 'own').read_text() == 'new', said
  assert at.git(here, 'status', '--porcelain').split() == ['M', 'more', '??', 'own'] and at.git(here, 'log', '-1', '--format=%s') == 'third', at.git(here, 'status')
  at.renews(says=['is at its newest commit'])


def a_change_taken_back(at):
  """A file with the words of before and another time is no change of his."""
  at.runs('install', at.commit('notes', {'kit.toml': KIT, 'more': LONG}))
  (at.home / 'kits/notes/more').write_text('mine')
  (at.home / 'kits/notes/more').write_text(LONG)
  os.utime(str(at.home / 'kits/notes/more'), (1, 1))
  at.commit('notes', {'kit.toml': KIT + '# new\n'}, 'second')
  assert 'stays on top' not in at.renews(says=['second']), 'a change that is gone is told'


def the_same_lines(at):
  """Where both changed one line nothing moves, and the others are renewed."""
  for name in 'notes', 'other':
    at.runs('install', at.commit(name, {'kit.toml': KIT, 'more': 'a\n'}))
    at.commit(name, {'more': 'b\n'}, 'second')
  here = at.home / 'kits/notes'
  (here / 'more').write_text('mine\n')
  was = at.git(here, 'rev-parse', 'HEAD')
  at.renews('notes', code=1, says=['the same lines as you in more', 'git merge origin/main'])
  at.renews(says=['notes: what is new changes', 'other is at'])
  assert ((here / 'more').read_text(), at.git(here, 'rev-parse', 'HEAD')) == ('mine\n', was), (here / 'more').read_text()


def his_own_commit(at):
  """What he committed stays a commit of his, beside what he only wrote."""
  at.runs('install', at.commit('notes', {'kit.toml': KIT, 'more': LONG}))
  here = at.home / 'kits/notes'
  (here / 'more').write_text(LONG.replace('line 3\n', 'mine\n'))
  at.git(here, 'commit', '--quiet', '-am', 'of mine')
  (here / 'more').write_text(LONG.replace('line 3\n', 'mine\n').replace('line 17\n', 'written\n'))
  at.commit('notes', {'more': LONG.replace('line 10\n', 'theirs\n')}, 'second')
  at.renews(says=['second', 'Your change in more stays on top'])
  said, log = (here / 'more').read_text(), at.git(here, 'log', '--format=%s').split('\n')
  assert all(one in said for one in ('mine\n', 'written\n', 'theirs\n')) and {'of mine', 'second'} <= set(log) and at.git(here, 'status', '--porcelain') == 'M more', (said, log)


def written_anew(at):
  """A history that its owner wrote anew is taken for no change of his, at the second try too."""
  notes = at.commit('notes', {'kit.toml': KIT, 'more': 'a\n'})
  at.runs('install', notes)
  at.git(notes, 'commit', '--quiet', '--amend', '-m', 'another first')
  for _ in range(2):
    at.renews('notes', code=1, says=['git merge: '])


def cut_short(at):
  """A kill in the middle leaves his change where git keeps it, and the next upgrade says where."""
  at.runs('install', at.commit('notes', {'kit.toml': KIT, 'more': LONG}))
  here = at.home / 'kits/notes'
  (here / 'more').write_text('mine\n')
  at.git(here, 'update-ref', 'MERGE_AUTOSTASH', at.git(here, 'stash', 'create'))
  at.git(here, 'checkout', '--quiet', '.')
  at.commit('notes', {'kit.toml': KIT + '# new\n'}, 'second')
  at.renews(code=1, says=['git stash apply'])


def gone_upstream(at):
  at.runs('install', at.commit('kits', {'kits/one/kit.toml': KIT, 'more': 'a'}))
  at.commit('kits', {'kits/one/kit.toml': None}, 'second')
  at.renews(says=['one is no longer in its repository'])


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
  at.renews(code=1, says=['is gone: uninstall'])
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


def the_first_of_a_maker(at):
  """A person decides on the first kit of somebody by what its code names. The next one of the same owner asks nothing, and none of who makes furb does."""
  hub = at.hub()
  said = at.runs('asks', 'someone/furb-pocket', says=['Pocket, your first kit from someone', '/pocket', 'programs beside furb: pocket.js', 'all that you can do'])
  assert at.kits() == [] and 'commit ' in said, said
  at.runs('install', 'someone/furb-pocket')
  hub.put('renamed/furb-second', {'kit.toml': KIT}, owner=7)
  hub.put('someone/furb-third', {'kit.toml': KIT}, owner=8)
  assert at.runs('asks', 'renamed/furb-second') == '' == at.runs('asks', 'maker/furb-speech', '--kit=voice'), 'it asks for one that he trusts'
  at.runs('asks', 'someone/furb-third', says=['your first kit from someone'])


def the_commit_that_he_saw(at):
  hub = at.hub()
  saw = hub.git(hub.folder / 'someone/furb-pocket', 'rev-parse', 'HEAD').decode().strip()
  hub.put('someone/furb-pocket', {'pocket.js': 'another'}, 'second')
  at.runs('install', 'someone/furb-pocket', '--seen=' + saw[:12])
  assert at.git(at.home / 'kits/pocket', 'rev-parse', 'HEAD') == saw, 'code that he never saw runs'
  at.renews(says=['second'])


def before_an_upgrade(at):
  """He reads what is new before any of it runs: the commits, what the kit does now that it did not, and the lines. A commit that came after that waits for the next question."""
  hub = at.hub()
  at.runs('install', 'someone/furb-pocket')
  here = at.home / 'kits/pocket'
  text = (here / 'agent.py').read_text()
  hub.put('someone/furb-pocket', {'agent.py': text + 'def wallet():\n  return 1\n', 'more.sh': 'true\n'}, 'Add a wallet')
  said = at.runs('news', 'pocket', says=['Take what is new in Pocket?', '- Add a wallet\n', 'New in Pocket: /wallet, the program more.sh.', '/someone/furb-pocket/compare/', '+def wallet():'])
  assert (here / 'agent.py').read_text() == text and at.looks()['came']['pocket']['base'][0] != said.split('\n')[0], 'it runs before he said so'
  hub.put('someone/furb-pocket', {'agent.py': 'third'}, 'third')
  at.runs('news')
  at.runs('upgrade', '--seen=' + said.split('\n')[0])
  assert (here / 'agent.py').read_text() == text, 'a commit that he never read runs'
  at.renews(says=['third'])
  assert (here / 'agent.py').read_text() == 'third' and at.looks()['came']['pocket']['base'][0] == at.git(here, 'rev-parse', 'HEAD')


def another_hand(at):
  """A name at GitHub that leads to another repository or another owner by now brings nothing, and neither does one of which GitHub says nothing."""
  hub = at.hub()
  at.runs('install', 'someone/furb-pocket')
  was = at.git(at.home / 'kits/pocket', 'rev-parse', 'HEAD')
  number = hub.repos['someone/furb-pocket']['id']
  for more, says in ({'id': 5}, 'is another repository by now'), ({'id': number, 'owner': 8}, 'is of somebody else by now'):
    hub.put('someone/furb-pocket', {'pocket.js': str(more)}, 'theirs', **more)
    at.renews(code=1, says=[says])
  hub.down = 500
  at.renews(code=1, says=['nobody can say whether someone/furb-pocket'])
  assert at.git(at.home / 'kits/pocket', 'rev-parse', '@{upstream}') == was, 'it was fetched all the same'


def too_old_a_furb(at):
  """A kit for a newer furb than this one is not put in place, and the version that runs stays."""
  furb = at.base / 'furb.py'
  furb.write_text('#!%s\nimport os, pathlib\nfor one in pathlib.Path(os.environ["FURB_HOME"]).glob("kits/*/kit.toml"):\n  if "9.0" in one.read_text(): print("wrong\\n  %%s:1: it needs furb 9.0, and this is furb 0.5.0: x says how to get a newer one" %% one)\n' % sys.executable)
  furb.chmod(0o755)
  at.env['FURB_BIN'] = str(furb)
  new = 'furb = "9.0"\n' + KIT
  at.runs('install', at.commit('later', {'kit.toml': new}), code=1, says=['later is not installed: it needs furb 9.0, and this is furb 0.5.0'])
  assert (at.kits(), at.clones()) == ([], []), (at.kits(), at.clones())
  at.runs('install', at.commit('notes', {'kit.toml': 'furb = "0.1"\n' + KIT}))
  at.commit('notes', {'kit.toml': new}, 'second')
  at.renews(code=1, says=['notes runs on as it stands: it needs furb 9.0'])
  assert '"0.1"' in (at.home / 'kits/notes/kit.toml').read_text(), 'the version that ran is gone'


def no_github(at):
  hub = at.hub()
  hub.down = 403
  at.runs('asks', 'someone/furb-pocket', code=1, says=['answers no more questions for now'])
  at.runs('install', 'someone/furb-pocket', code=1, says=['git clone'])
  assert 'answers no more' in at.looks(others='')['why'] and (at.kits(), at.clones()) == ([], [])


def the_catalogue(at):
  """What bears the topic, by stars, each kit of a repository a row, and what holds none left out. GitHub is asked once a day, and an older answer holds while it cannot be."""
  hub = at.hub()
  got = at.looks(others='')
  assert [(one['name'], one['title'], one['stars'], one['maker'], one['owner']) for one in got['kits']] == [('subtitles', 'Subtitles', 41, 'maker', 22837557), ('voice', 'Voice', 41, 'maker', 22837557), ('pocket', 'Pocket', 7, 'someone', 7)], got
  many = len(hub.asked)
  assert at.looks(others='') == got and len(hub.asked) == many, 'it asks again within the day'
  [seen] = (at.home / 'repos/.seen').iterdir()
  os.utime(str(seen), (1, 1))
  hub.down = 500
  assert at.looks(others='') == got, 'the list is empty as soon as GitHub is down'


def before_it_runs(at):
  """All of a kit that a person reads before he installs it comes in memory, and what stands here is found as furb finds it."""
  at.hub()
  one = at.looks(repo='someone/furb-pocket', kit='pocket')['kit']
  assert (one['programs'], one['acts'], one['does'], at.kits(), len(one['sha'])) == (['pocket.js'], ['commands', 'the web'], ['/pocket', 'a line at the top of the window'], [], 40), one
  at.runs('install', 'someone/furb-pocket')
  came = at.looks()['came']['pocket']
  assert (came['repo'], came['owner'], came['sha']) == ('someone/furb-pocket', 7, one['sha']), came
  for place in at.home / 'sessions/one', at.base / 'work':
    (place / '.furb/kits/tools').mkdir(parents=True)
    (place / '.furb/kits/tools/kit.toml').write_text(KIT)
  assert (at.looks(kit='pocket')['kit']['place'], at.looks(kit='tools')['kit']['place'], [one['name'] for one in at.looks()['made']]) == ('mine', 'session', ['tools'])


TOOLS = {'kit.toml': 'title = "Tools"\nabout = "Counts the lines of a file."\n[settings.most]\ntype = "number"\ndefault = 9  # lines\nabout = "How many | are shown"\n', 'agent.py': '"""tools: `await lines("a.py")` counts."""\n\nasync def lines(path):\n  """How many lines a file has"""\n  return await bash(f"wc -l {path}")\n', '__pycache__/a.pyc': 'x', 'count.sh': 'wc -l "$1"\n'}


def published(at):
  """A kit of his becomes a repository with all that others need, once he read it, and runs on here. Somebody else installs it from there."""
  hub = at.publishes(TOOLS)
  (at.kit / 'count.sh').chmod(0o755)
  said, told = at.goes()
  for one in 'Publish Tools for everyone, as ada/furb-tools?', '| Public at | [ada/furb-tools](', '| Your copy | `', '| `LICENSE` (MIT), `README.md`, `check.py`, a test at each push |', '/install ada/furb-tools place=session\n```\n', '/.drafts/tools.md`', 'No key, private path or name of yours':
    assert one in said, (one, said)
  there = hub.folder / 'ada/furb-tools'
  for one in '| `/lines` | How many lines a file has |', '| `kits.tools.most` | `9` | How many \\| are shown |':
    assert one in hub.git(there, 'show', 'main:README.md').decode(), one
  assert hub.git(there, 'ls-files', '--', '.').decode() == '' and sorted(hub.git(there, 'ls-tree', '-r', '--name-only', 'main').decode().split()) == ['.github/workflows/check.yml', '.gitignore', 'LICENSE', 'README.md', 'agent.py', 'check.py', 'count.sh', 'kit.toml'], hub.git(there, 'ls-tree', '-r', 'main')
  assert hub.git(there, 'log', '--format=%an %ae %cn %ce').decode() == 'ada 77+ada@users.noreply.github.com ada 77+ada@users.noreply.github.com\n' and b'100755' in hub.git(there, 'ls-tree', 'main', 'count.sh')
  assert hub.repos['ada/furb-tools'].get('topics') == ['furb-kit'] and hub.repos['ada/furb-tools']['about'] == 'Counts the lines of a file.' and re.search(r'Copyright \(c\) 20\d\d ada\n', hub.git(there, 'show', 'main:LICENSE').decode())
  came = at.looks()['came']['tools']
  assert at.kit.is_symlink() and (at.kit / '__pycache__/a.pyc').is_file() and (came['repo'], came['owner'], bool(came['base'])) == ('ada/furb-tools', 77, True) and '/install ada/furb-tools' in told, (came, told)
  at.env['FURB_HOME'] = str(at.base / 'theirs')
  at.runs('install', 'ada/furb-tools', says=['"does": ["/lines"]'])
  at.git(at.base, 'clone', '-q', str(there), 'furb-tools')
  plays = subprocess.run(['uv', 'run', '-q', '--no-project', '-p', '3.15', 'python', '-B', str(HERE.parents[1] / 'xtask/check/kit.py'), str(at.base / 'furb-tools'), '--walks', '4'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, env=dict(os.environ, **{key: value for key, value in at.env.items() if key[:3] == 'GIT'}))
  assert plays.returncode == 0 and '1 scenes' in plays.stdout, plays.stdout


def published_again(at):
  """What he changes later goes there as one commit with what he read, and none of his own commits, which can hold what he took out again."""
  hub = at.publishes(TOOLS)
  at.goes()
  at.runs('looks', 'tools', says=['All of tools is at'])
  for text in 'gone = "ghp_' + 'a1' * 20 + '"\n', TOOLS['agent.py'] + '# more\n':
    (at.kit / 'agent.py').write_text(text)
    at.git(at.kit, 'commit', '-qam', 'mine')
  (at.kit / 'new.py').write_text('print(1)\n')
  said, _ = at.goes(says=['is at '])
  there = hub.folder / 'ada/furb-tools'
  assert 'Bring what you changed in Tools to everyone?' in said and '`agent.py` +1 -0\n\n```diff\n' in said and '`new.py`, new +1 -0' in said and 'index ' not in said and '+# more' in said and '+print(1)' in said and 'README' not in said, said
  assert hub.git(there, 'log', '--format=%s %ae', 'main').decode() == 'Change tools 77+ada@users.noreply.github.com\nPublish tools 77+ada@users.noreply.github.com\n' and at.git(at.kit, 'status', '--porcelain') == ''
  (at.kit / 'new.py').write_text('print(3)\n')
  at.git(at.kit, 'commit', '-qam', 'all of it is committed')
  at.goes(says=['is at '])
  assert hub.git(there, 'log', '--format=%s %ce', 'main').decode().split('\n')[0] == 'Change tools 77+ada@users.noreply.github.com' and b'print(3)' in hub.git(there, 'show', 'main:new.py'), 'his own commit goes out, with his address'
  hub.git(there, 'reset', '-q', '--hard')
  hub.put('ada/furb-tools', {'more.py': 'x'}, 'theirs')
  (at.kit / 'new.py').write_text('print(2)\n')
  at.runs('looks', 'tools', code=1, says=['/upgrade tools takes it first'])


def kept_back(at):
  """A key, a private path and a name stop it, each with its place, and no key is shown. His own word on a line lets that line go."""
  hub = at.publishes(TOOLS)
  hub.me['company'], home = '@engines', str(at.base / 'people/ada')
  key = 'sk-' + 'ab12' * 8
  for path, text, says in (('a.py', 'x\nk = "%s"\n' % key, '`a.py:2` holds a key of a service'), ('a.py', 'TOKEN = "%s"' % ('q9' * 12), '`a.py:1` holds what looks like a key'), ('a.py', 'https://ada:hunter2@host.example', 'a password in an address'), ('a.py', 'see /Users/bob/notes', 'a path of a person, `/Users/bob`'), ('a.py', 'write to bob@lovelace.org', 'an address of e-mail'),
      ('a.py', 'By Ada Lovelace', 'holds your name'), ('a.py', 'for Engines alone', 'holds where you work'), ('a.py', 'ssh box.corp', 'a host of a private network'), ('.env', 'A=1', '`.env` holds secrets, by its name'), ('a.bin', '\0\1', '`a.bin` is no text'), ('big.txt', 'x' * 400_000, '`big.txt` has 400 kB')):
    (at.kit / path).write_text(text)
    at.runs('looks', 'tools', code=1, says=[says, 'tools stays here'])
    ran = subprocess.run(at.words('looks', 'tools'), env=at.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    assert key not in ran.stdout and 'hunter2' not in ran.stdout and home not in ran.stdout, 'it shows the key'
    (at.kit / path).unlink()
  (at.kit / 'a.py').write_text('see /Users/bob/notes  # furb: public\n@wrap("top")\nname@example.com ada git@github.com:a/b\n')
  (at.kit / 'shot.png').write_bytes(b'\x89PNG\0')
  (at.kit / 'one.js').write_text('token.a-b/' * 39_999)  # the longest line that a file can have is looked through in a moment too
  at.runs('looks', 'tools', says=['Look at `shot.png` yourself'])
  (at.kit / 'link').symlink_to('/etc')
  at.runs('looks', 'tools', code=1, says=['link is a link'])
  (at.kit / 'link').unlink()
  (at.kit / 'kit.toml').write_text('about = "What main made for this session"\n')
  at.runs('looks', 'tools', code=1, says=['it says nothing to them yet'])
  assert 'ada/furb-tools' not in hub.repos and not at.kit.is_symlink() and not (at.kit / 'README.md').exists()


def cut_while_published(at):
  """One that GitHub or a kill cut in the middle goes on, also after another change, and nothing is made twice. What changed after he read it waits."""
  hub = at.publishes(TOOLS)
  said = at.runs('looks', 'tools')
  (at.kit / 'late.py').write_text('print("late")')
  at.runs('goes', 'tools', '--seen=' + said.split('\n')[0], code=1, says=['is not what you read any more'])
  assert 'ada/furb-tools' not in hub.repos and not (at.kit / 'README.md').exists()
  gh = hub.folder / '.bin/gh'
  whole = gh.read_text()
  gh.write_text(whole.replace('["repo", "edit"]', '["none"]'))
  said = at.runs('looks', 'tools')
  for _ in range(2):
    at.runs('goes', 'tools', '--seen=' + said.split('\n')[0], code=1, says=['gh repo edit'])
  assert not at.kit.is_symlink() and 'topics' not in hub.repos['ada/furb-tools']
  gh.write_text(whole)
  (at.kit / 'late.py').write_text('print("later")')
  at.goes()
  assert at.kit.is_symlink() and hub.asked.count('POST /api/user/repos') == 1 and hub.git(hub.folder / 'ada/furb-tools', 'rev-list', '--count', 'main') == b'2\n' and hub.repos['ada/furb-tools']['topics'], hub.asked
  at.kit.unlink()
  at.runs('looks', 'tools', says=['All of tools is at'])
  assert at.kit.is_symlink(), 'a kill between the last two steps left no kit'


def not_his_to_publish(at):
  """What came from somebody else, what is another repository by that name, a history that nobody looked through and a sign-in that may not: each says what to do, and changes nothing."""
  hub = at.publishes(TOOLS)
  at.runs('install', 'someone/furb-pocket')
  at.runs('looks', 'pocket', code=1, says=['came from someone/furb-pocket'])
  at.runs('looks', 'none', code=1, says=['no kit none stands in', 'make_kit('])
  at.runs('looks', 'tools', '--license=mine', code=1, says=['GitHub knows no license mine'])
  assert 'LICENSE`' not in at.runs('looks', 'tools', '--license=none')
  hub.scopes = 'gist, repo'
  at.runs('looks', 'tools', code=1, says=['gh auth refresh -s repo,workflow'])
  hub.scopes = 'repo, workflow'
  at.git(at.kit, 'init', '-q')
  at.runs('looks', 'tools', code=1, says=['has a history of its own'])
  shutil.rmtree(at.kit / '.git')
  hub.put('ada/furb-tools', {'README.md': 'another'}, owner=77)
  at.runs('looks', 'tools', code=1, says=['stands at GitHub already'])
  at.env['PATH'] = str(at.base / 'none')
  (at.base / 'none').mkdir()
  (at.base / 'none/git').symlink_to(shutil.which('git'))
  at.runs('looks', 'tools', code=1, says=['this needs gh'])


# Each case with the faults that it must see: what stands in store.py, look.py or publish.py, and what takes its place.
CASES = {
  one_kit: [("bare(parts[-1]) if", "parts[-1] if"), ("runs and print(", "None and print(")],
  one_of_several: [("    if new:\n      shutil.rmtree(clone)\n    elif", "    if new:\n      pass\n    elif"), ("not kit and len(folders) > 1", "False")],
  a_kit_of_yours: [("if (link.exists() or link.is_symlink()) and not", "if False and not"), ("if name and name not in links:", "if False:")],
  a_version: [("git('checkout', '--quiet', version, at=clone)", "pass"), ("if stands_at(clone) == was:", "if False:"), ("if version.startswith('-'):", "if False:")],
  a_version_that_fits_not: [("git('checkout', '--quiet', was, at=clone)", "pass"), ("version and others and print(", "None and print(")],
  newer: [("git('merge', '--quiet', '--ff-only', '--autostash', fits(clone, was, new), at=clone)", "pass")],
  a_change_of_yours: [("'--ff-only', '--autostash', fits", "'--ff-only', fits"), ("' Your change in %s stays on top.' % ', '.join(mine) * bool(mine)", "''")],
  a_change_taken_back: [("git('update-index', '-q', '--refresh', at=clone, ok=(0, 1))", "pass")],
  the_same_lines: [("written and joined(new, written, clone)", "None"), ("if faults and not asks and not rest:", "if faults:")],
  his_own_commit: [("ok=(0, 1)) != was:", "ok=(0, 1)) == '':")],
  written_anew: [("git('merge-base', '--fork-point', '@{upstream}', at=clone, ok=(0, 1)) != was", "git('rev-list', '@{upstream}..HEAD', at=clone)")],
  cut_short: [("  if cut:", "  if False:")],
  gone_upstream: [("if top + 'kit.toml' not in those:", "if False:")],
  uninstalls: [("if one != name and clone_of(link) == clone]", "if False]"), ("others or mine or shutil.rmtree", "True or shutil.rmtree")],
  a_commit_of_yours: [(" or git('log', '--oneline', 'HEAD', '--branches', '--not', '--remotes', at=clone)", "")],
  a_commit_at_a_version: [("'HEAD', '--branches', '--not'", "'--branches', '--not'"), (" or git('stash', 'list', at=clone)", "")],
  another_version_over_a_commit: [("      if alone:", "      if False:")],
  a_clone_that_is_gone: [("not others and clone.is_dir() and", "not others and"), ("  if at and not at.is_dir():", "  if False:")],
  the_place_of_another: [("(OWN / name).is_dir() and", "None and")],
  no_repository: [("if not re.fullmatch(r'[\\w.-]+/[\\w.-]+', repository):", "if False:"), ("if not folders:", "if False:"), ("if not re.fullmatch(r'\\w[\\w-]*', name, re.A):", "if False:")],
  the_first_of_a_maker: [("owner == look.MAKER or any(", "any("), ("git('config', key, number, at=part)", "pass"), ("== str(owner) for clone", "!= '' for clone")],
  the_commit_that_he_saw: [("if seen and not version:", "if False:")],
  before_an_upgrade: [("if new not in those or not git(", "if not git("), ("if one not in before['does'])", "if False)")],
  another_hand: [("if had and had != str(number):", "if False:")],
  too_old_a_furb: [("if why := held_back(name, (folder / 'kit.toml').read_text()):", "if why := '':"), ("git('show', '%s:./kit.toml' % sha, at=installed(one)[one].resolve(), ok=(0, 128))", "''")],
  no_github: [("except (OSError, tarfile.TarError) as no:\n", "except ZeroDivisionError as no:\n"), ("except (OSError, tarfile.TarError) as no: got", "except ZeroDivisionError as no: got"), ("if no.code in (403, 429):", "if False:")],
  the_catalogue: [("    if old is None: raise\n    return old", "    raise"), ("if age < last: return old", "if False: return old"), ("except OSError: return {kit: files", "except OSError: return {} and {kit: files")],
  before_it_runs: [('for place, folder in ("session", session), ("project", project),', 'for place, folder in ("project", project), ("session", session),'), ('sha = those.pax_headers.get("comment", "")', 'sha = ""')],
  two_at_once: [("fcntl.flock(lock, fcntl.LOCK_EX)  # one at a time\n", "pass\n")],
  published: [("one.chmod(0o755 if runs else 0o644)", "pass"), ("gh('repo', 'edit', repo, '--add-topic', look.TOPIC)", "pass"), ("at=folder, who=who)", "at=folder)"), ("*('--exclude=' + one for one in LEFT)", "*()"), ("w.step('kit', *w.kits[NAME])", "w.step('kit', *w.kits[NAME]); return 'broken'")],
  published_again: [("== '|'.join((it['tip'], by, by, words))", "!= ''"), ("*(['-p', it['tip']] if it['tip'] else [])", "*[]"), ("if it['tip'] and not changed and it['again']:", "if False:")],
  kept_back: [("if SAYS in line:", "if False:"), ("SECRET.search(path)", "False"), ("len(data) >= MOST", "False"), ("elif b'\\0' in data:", "elif False:"), ("if form.search(line)), '')", "if False), '')"), ("[*PRIVATE, *names.values()]", "[*names.values()]"), ("[*PRIVATE, *names.values()]", "PRIVATE"), ("if one.is_symlink() or one.is_dir():", "if False:"), ("endswith('made for this session')):", "endswith('x')):")],
  cut_while_published: [("(head == it['tip'] or ", "("), ("if digest(it, tree) != seen:", "if False:"), ("if not it['stands']:", "if True:"), ("link.is_symlink() or link.symlink_to(clone)  # one", "None  # one")],
  not_his_to_publish: [("!= me['login'].lower():", "== '':"), ("if may and not", "if False and not"), ("git('config', 'furb.publish', at=folder, ok=(0, 1)) != repo:", "False:"), ("if tip and not (", "if False and not ("), ("except FileNotFoundError:", "except ZeroDivisionError:")],
}


def broken(case, good='', wrong=''):
  """Why a case does not hold on the program, or on a copy with a fault."""
  texts = {name: (HERE / name).read_text() for name in ('store.py', 'look.py', 'publish.py')}
  assert not good or sum(text.count(good) for text in texts.values()) == 1, 'the fault for %s has no place to stand: %s' % (case.__name__, good)
  with tempfile.TemporaryDirectory() as folder:
    try:
      case(Place(pathlib.Path(folder).resolve(), {name: text.replace(good, wrong) if good else text for name, text in texts.items()}))
    except (AssertionError, OSError, ValueError, subprocess.TimeoutExpired) as no:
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
