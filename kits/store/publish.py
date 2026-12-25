#!/usr/bin/env python3
"""Makes a kit of a person into a public repository of his account at GitHub, OWNER/furb-NAME, and later brings there what he changed in it.

  publish.py looks NAME [--license=MIT]
  publish.py goes NAME [--license=MIT] --seen=DIGEST

`looks` changes nothing: its first line names all that would go out, and what stands below it is for the person who decides. `goes` takes only what that line names, and goes on where one before it was cut.
What goes out is one commit with the files that he read, by an address of GitHub: no commit and no address of his own leaves this machine. A key, a private path or a name stops both, with its place. A line that says `furb: public` is his word that nothing in it is private.
GitHub is asked by its own program gh, which holds his sign-in."""
import argparse, ast, fcntl, hashlib, json, os, pathlib, re, subprocess, sys, tempfile, time

import look, store
from store import git

FURB = 'uael/furb2'  # where the program stands that plays the scenes of a kit
MOST = 400_000  # bytes of a file: look.py reads none that is larger
SAYS = 'furb: public'
LEFT = '__pycache__/', 'node_modules/', '.venv/', '.DS_Store', '*.pyc'
IMAGES = '.png', '.jpg', '.jpeg', '.gif', '.webp'
KEYS = [(what, re.compile(form)) for what, form in (
  ('a private key', r'-----BEGIN [A-Z ]*PRIVATE KEY'),
  ('a key of a service', r'\b(sk|pk|rk)[-_][\w-]{20,}|\bgh[pousr]_\w{30,}|\bgithub_pat_\w{30,}|\bglpat-[\w-]{18,}|\bxox[abeoprs]-[\w-]{10,}|\b(AKIA|ASIA)[0-9A-Z]{16}\b|\bAIza[\w-]{35}|\bnpm_\w{30,}|\bhf_\w{30,}|hooks\.slack\.com/services/\w+'),
  ('a token', r'\beyJ[\w-]{10,}\.eyJ[\w-]{10,}|(?i:\bbearer\s+)(?=[\w.-]*\d)[\w.-]{20,}'),
  ('a password in an address', r'://[^/\s:@{}$]+:[^/\s@{}$]+@'),
  ('what looks like a key', r'(?i:(api_?key|token|secret|passw(or)?d|credential)[\w-]{0,40}["\']?\s*[:=]\s*["\'])(?=[^"\']*\d)(?=[^"\']*[A-Za-z])[\w+/=.-]{16,}["\']'))]
# Each form begins at fixed signs or where a word begins: a file can be one line of 400 kB, and a search from each letter of it takes minutes.
SECRET = re.compile(r'(^|/)(\.env(\..*)?|\.netrc|\.npmrc|\.pypirc|id_(rsa|ed25519|ecdsa)|.*\.(pem|p12|pfx|key|keystore)|credentials(\.json)?)$')
PRIVATE = [('a path of a person', re.compile(r'(?<![\w.~-])/(Users|home)/(?!(you|me|user|username|name|someone|runner)\b)[A-Za-z0-9][\w.-]*|[A-Z]:\\+Users\\+\w+')),
  ('an address of e-mail', re.compile(r'(?<![\w/.+-])(?!git@)[\w.+-]+@(?!([\w-]+\.)*(example|localhost|invalid|test)\b)(?!users\.noreply\.github\.com)([\w-]+\.)+[a-z]{2,}\b')),
  ('a host of a private network', re.compile(r'(?<![\w-])[\w-]+\.(internal|corp|intranet|ts\.net)\b'))]


def gh(*words, ok=(0,)):
  try:
    ran = subprocess.run(['gh', *words], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, env=dict(os.environ, GH_PROMPT_DISABLED='1'))
  except FileNotFoundError:
    sys.exit('this needs gh, the program of GitHub: https://cli.github.com says how to get it. Then `gh auth login` signs you in')
  if ran.returncode not in ok:
    sys.exit('gh %s: %s' % (' '.join(words[:2]), ran.stderr.strip()[-600:]))
  return ran.stdout if ran.returncode == 0 else ''


def signed_in():
  """Who publishes, as GitHub knows him, and the words of him that no file may hold."""
  head, _, body = gh('api', '-i', 'user').partition('\n\n')
  may = re.search(r'(?im)^x-oauth-scopes: *(\S.*)$', head)  # a token of the newer kind names none
  if may and not {'repo', 'workflow'} <= set(re.split(r'[, ]+', may.group(1).strip())):
    sys.exit('your sign-in to GitHub may not make a repository with tests: `gh auth refresh -s repo,workflow` allows it')
  me = json.loads(body)
  word = lambda key: git('config', '--global', key, ok=(0, 1))
  names = [('your name', one) for one in (me.get('name'), word('user.name')) if one and ' ' in one.strip()]
  names += [('your address of e-mail', one) for one in (me.get('email'), word('user.email')) if one and 'noreply' not in one]
  names += [('your account on this machine', one) for one in [pathlib.Path.home().name] if len(one) > 3 and one.lower() not in ('root', 'user', 'admin', 'runner', me['login'].lower())]
  names += [('where you work', one.strip().lstrip('@')) for one in (me.get('company'), *(one['login'] for one in json.loads(gh('api', 'user/orgs', ok=(0, 1)) or '[]'))) if one and len(one.strip()) > 3]
  return {'login': me['login'], 'id': me['id'], 'mail': '%s+%s@users.noreply.github.com' % (me['id'], me['login']), 'names': dict((one.strip().lower(), (what, re.compile(r'(?<!\w)%s(?!\w)' % re.escape(one.strip()), re.I))) for what, one in names)}


def his(folder):
  """Each file that belongs to a kit, as {path: (bytes, whether it runs)}. What git ignores stays here."""
  with tempfile.TemporaryDirectory() as empty:
    at = folder / '.git'
    if not at.exists():
      git('init', '--quiet', empty)
      at = pathlib.Path(empty) / '.git'
    those = git('--git-dir', at, '--work-tree', folder, 'ls-files', '-z', '--cached', '--others', '--exclude-standard', *('--exclude=' + one for one in LEFT), at=folder).split('\0')
  got = {}
  for path in sorted({*those} - {''}):
    one = folder / path
    if one.is_symlink() or one.is_dir():
      sys.exit('%s is a link or a repository of its own, which nobody else would get: put its files there' % path)
    if one.exists():
      got[path] = one.read_bytes(), os.access(str(one), os.X_OK)
  return got


def found(files, names):
  """What must not go out, each with its place, and the images, which only he can judge. A key is named and never shown."""
  bad, images = [], []
  for path, (data, _) in files.items():
    lines = data.decode(errors='replace').split('\n')
    if SECRET.search(path):
      bad.append('`%s` holds secrets, by its name' % path)
    elif len(data) >= MOST:
      bad.append('`%s` has %d kB, and nobody could read a file over %d kB in `/kits`' % (path, len(data) // 1000, MOST // 1000))
    elif path.lower().endswith(IMAGES):
      images.append(path)
    elif b'\0' in data:
      bad.append('`%s` is no text, so nobody can say what stands in it' % path)
    else:
      for n, line in enumerate([path, *lines]):
        if SAYS in line:
          continue
        at = '`%s:%d`' % (path, n) if n else 'the name `%s`' % path
        key = next((what for what, form in KEYS if form.search(line)), '')
        bad += ['%s holds %s' % (at, key)] * bool(key)
        bad += ['%s holds %s, `%s`' % (at, what, got.group(0)) for what, form in [*PRIVATE, *names.values()] for got in [form.search(line)] if got and not key]
  return list(dict.fromkeys(bad)), images


def verbs(agent):
  """Each command of a kit with what it says of itself to people."""
  try:
    tree = ast.parse(agent)
  except SyntaxError as no:
    sys.exit('agent.py does not run: %s in line %s' % (no.msg, no.lineno))
  says = {}
  for one in tree.body:
    if isinstance(one, ast.Assign) and getattr(one.targets[0], 'id', '') == 'COMMANDS':
      try:
        says = ast.literal_eval(one.value)
      except ValueError:
        pass
  return {one.name: says.get(one.name) or (ast.get_docstring(one) or '').split('\n')[0] for one in tree.body if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef)) and one.name[0] != '_' and not one.decorator_list}


def cell(text):
  return text.replace('|', '\\|').replace('\n', ' ')


def readme(name, repo, one, agent, toml, license):
  """The page of a repository: what the kit gives, how it is tried in a minute, and what can be set."""
  does = verbs(agent)
  first = next(iter(does), '')
  rest = [each for each in one['does'] if each[1:] not in does]
  said = ['# ' + one['title'], one['about'], '## Try it in a minute', 'In a session of [furb](https://github.com/%s):' % FURB, '```\n/install %s place=session\n```' % repo,
    'It runs in that session alone%s. `/install %s` brings it to all your sessions, and `/uninstall %s` takes it away.' % (', and `/%s` begins it' % first if first else '', repo, name)]
  if does:
    said += ['## What it adds', '| Command | What it does |\n|---|---|\n' + '\n'.join('| `/%s` | %s |' % (verb, cell(says)) for verb, says in does.items())]
  if rest:
    said += [*['## What it adds'] * (not does), 'In the window it changes %s.' % ', '.join(rest)]
  sets = [(key, re.search(r'(?m)^default\s*=\s*(.*?)\s*(#.*)?$', part), look.said(part, 'about')) for key, part in re.findall(r'(?ms)^\[settings\.([\w-]+)\]\n(.*?)(?=^\[|\Z)', toml)]
  if sets:
    said += ['## Settings', '| Setting | At first | What it does |\n|---|---|---|\n' + '\n'.join('| `kits.%s.%s` | %s | %s |' % (name, key, '`%s`' % cell(at.group(1)) if at else '', cell(about)) for key, at, about in sets)]
  if agent:
    said += ['## Work on it', 'GitHub plays its scenes at each push. Here they run in seconds, with no model:', '```\ngit clone --depth 1 https://github.com/%s furb\nuv run furb/xtask/check/kit.py furb-%s\n```' % (FURB, name)]
  return '\n\n'.join([*said, *['## License', license] * bool(license)]) + '\n'


CHECK = '''"""The scenes of this kit, which furb plays with no model: uv run furb/xtask/check/kit.py FOLDER"""

def begins(texts, Walk):
  """An agent begins with it, loses it and gets it back, and reads of no fault."""
  w = Walk(texts, [NAME]); w.say('')
  w.on.discard(NAME); w.step('kit', NAME, None); w.on.add(NAME); w.step('kit', *w.kits[NAME])
  if bad := [text for _, text in w.furb.history + w.furb.inbox if 'Traceback' in text or 'Error:' in text]: return bad[0]
  if lacks := [verb for verb in VERBS if not callable(getattr(w.furb.kits.get(NAME), verb, None))]: return f'these commands are not there: {lacks}'

SCENES = {'it begins, goes and comes back': begins}
'''


def workflow(files):
  plays = ['      - run: ~/.local/bin/uv run -q --no-project -p 3.15 python -m py_compile window.py'] * ('window.py' in files) + ['      - run: |\n          git clone -q --depth 1 https://github.com/%s "$RUNNER_TEMP/furb"\n          ~/.local/bin/uv run -q "$RUNNER_TEMP/furb/xtask/check/kit.py" "$PWD"' % FURB] * ('agent.py' in files)
  return '# Plays the scenes of this kit as furb plays those that come with it.\nname: check\non: [push, pull_request, workflow_dispatch]\npermissions: { contents: read }\njobs:\n  check:\n    runs-on: ubuntu-latest\n    timeout-minutes: 10\n    steps:\n      - uses: actions/checkout@v7\n      - run: curl -LsSf https://astral.sh/uv/install.sh | sh\n%s\n' % '\n'.join(plays)


def lacking(name, repo, me, files, license):
  """What a repository has and this kit has not, as {path: text}."""
  text = {path: files[path][0].decode(errors='replace') if path in files else '' for path in look.FILES}
  has = lambda form: any(re.match(form, path, re.I) for path in files)
  new = {}
  if not has(r'(licen[cs]e|copying)\b') and license.lower() != 'none':
    got = gh('api', 'licenses/' + license.lower(), ok=(0, 1))
    if not got:
      sys.exit('GitHub knows no license %s: take one as MIT, Apache-2.0 or GPL-3.0, or none' % license)
    got = json.loads(got)
    new['LICENSE'] = got['body'].replace('[year]', time.strftime('%Y')).replace('[fullname]', me['login'])
    license = got['spdx_id']
  elif has(r'(licen[cs]e|copying)\b'):
    license = 'See ' + next(path for path in files if re.match(r'(licen[cs]e|copying)\b', path, re.I))
  else:
    license = ''
  if not has(r'readme\b'):
    new['README.md'] = readme(name, repo, look.told(name, text), text['agent.py'], text['kit.toml'], license)
  if text['agent.py'] and 'check.py' not in files:
    new['check.py'] = CHECK.replace('NAME', repr(name)).replace('VERBS', repr([*verbs(text['agent.py'])]))
  if not has(r'\.github/workflows/'):
    new['.github/workflows/check.yml'] = workflow(files)
  if '.gitignore' not in files:
    new['.gitignore'] = '\n'.join(LEFT) + '\n'
  return new


def treed(at, files):
  """The tree of these files in the repository whose .git stands there. Its index stays as it is."""
  with tempfile.TemporaryDirectory() as part:
    for path, (data, runs) in files.items():
      one = pathlib.Path(part) / 'all' / path
      one.parent.mkdir(parents=True, exist_ok=True)
      one.write_bytes(data)
      one.chmod(0o755 if runs else 0o644)
    words = '--git-dir', at, '--work-tree', part + '/all'
    os.environ['GIT_INDEX_FILE'] = part + '/index'
    try:
      git(*words, 'add', '--all', '--force', '.', at=pathlib.Path(part) / 'all')
      return git(*words, 'write-tree', at=pathlib.Path(part) / 'all')
    finally:
      del os.environ['GIT_INDEX_FILE']


def tip_of(address, branch):
  """The commit that stands at GitHub, or nothing."""
  return git('ls-remote', address, 'refs/heads/' + branch).partition('\t')[0]


def holds(clone, old, new):
  return bool(new) and not git('rev-list', '--max-count=1', old, '^' + new, at=clone, ok=(0, 128)) and bool(git('rev-parse', '--quiet', '--verify', old + '^{commit}', at=clone, ok=(0, 1, 128)))


def plan(name, license):
  """All that goes out and where, worked out anew at each run, so one that was cut goes on."""
  if pathlib.PurePath(name).name != name or name[:1] == '.':
    sys.exit('%s is no name of a kit' % name)
  me = signed_in()
  link = store.KITS / name
  repo = '%s/furb-%s' % (me['login'], name)
  clone = store.REPOS / repo.replace('/', '-')
  if not link.exists() and (clone / 'kit.toml').is_file():
    link.is_symlink() or link.symlink_to(clone)  # one before was cut between its two last steps
  if not (link / 'kit.toml').is_file():
    sys.exit('no kit %s stands in %s: a kit goes out from there. One that was made in a session comes there by `make_kit(%r, place="mine", about="What it gives")`' % (name, store.KITS, name))
  again = link.is_symlink()
  if again:
    if link not in store.installed().values():
      sys.exit('%s leads to a folder of yours, %s: a repository there is yours to push' % (link, os.readlink(str(link))))
    folder = store.clone_of(link)
    repo = store.on_github(git('remote', 'get-url', 'origin', at=folder)) or git('remote', 'get-url', 'origin', at=folder)
    if repo.partition('/')[0].lower() != me['login'].lower():
      sys.exit('%s came from %s, so it is his to publish: send him what you changed there' % (name, repo))
    store.same_hands(folder)
    branch = store.stands_at(folder)
    if branch == git('rev-parse', 'HEAD', at=folder):
      sys.exit('%s stays at the version that you named, so nothing goes out from there' % name)
  else:
    folder, branch = link, 'main'
    if clone.exists():
      sys.exit('%s is in the way: another kit came from %s' % (clone, repo))
    if (folder / '.git').exists() and git('config', 'furb.publish', at=folder, ok=(0, 1)) != repo:
      sys.exit('%s has a history of its own, which nobody looked through. Take its .git away for a new one, or push it by hand and give it the topic %s' % (folder, look.TOPIC))
  files = his(folder)
  toml = files.get('kit.toml', (b'',))[0].decode(errors='replace')
  if not again and (not look.said(toml, 'about') or look.said(toml, 'about').endswith('made for this session')):
    sys.exit('others read of %s what `about` in its kit.toml says, and it says nothing to them yet: write there what it gives' % name)
  bad, images = found(files, me['names'])
  if bad:
    sys.exit('%s stays here, since this would go out with it:\n\n%s%s\n\nTake it out, or let the line end with `%s` where nothing in it is private.' % (name, '\n'.join('- ' + one for one in bad[:20]), '\n- and %d more' % (len(bad) - 20) if len(bad) > 20 else '', SAYS))
  new = {} if again else {path: text for path, text in lacking(name, repo, me, files, license).items()}
  files.update({path: (text.encode(), False) for path, text in new.items()})
  address = '%s/%s' % (look.WEB, repo)
  one = gh('api', 'repos/' + repo, ok=(0, 1))
  tip = tip_of(address, branch) if one else ''
  if one and json.loads(one).get('private'):
    sys.exit('%s is private at GitHub, so nobody could install it: change that there first' % repo)
  if tip and not ((folder / '.git').exists() and holds(folder, tip, git('rev-parse', '--quiet', '--verify', 'HEAD', at=folder, ok=(0, 1)))):
    sys.exit('%s holds what is not here: /upgrade %s takes it first' % (repo, name) if again else '%s stands at GitHub already and is another one: give this kit another name' % repo)
  return dict(me=me, link=link, repo=repo, clone=clone, again=again, folder=folder, branch=branch, files=files, new=new, images=images, address=address, stands=bool(one), tip=tip, toml=toml)


def digest(it, tree):
  return hashlib.sha256(('%s %s' % (it['repo'], tree)).encode()).hexdigest()[:20]


def home(path):
  return str(path).replace(str(pathlib.Path.home()), '~')


PAGE = 11  # the rows of the README in the question: what it gives and how it is tried


def looks(name, license):
  it = plan(name, license)
  with tempfile.TemporaryDirectory() as empty:
    at = it['folder'] / '.git'
    if not at.exists():
      git('init', '--quiet', empty)
      at = pathlib.Path(empty) / '.git'
    tree = treed(at, it['files'])
    changed = git('diff', '--no-color', '--no-ext-diff', it['tip'], tree, at=it['folder']) if it['tip'] else ''
  if it['tip'] and not changed and it['again']:
    print('\nAll of %s is at %s already.' % (name, it['address']))
    return
  title = look.said(it['toml'], 'title') or name
  lines = sum(data.count(b'\n') for data, _ in it['files'].values())
  clean = 'No key, private path or name of yours was found in these %s lines. That look knows the usual forms alone, and what was public once nobody takes back.' % format(lines, ',')
  seen = ['Look at %s yourself: nobody can read what an image shows.' % ' and '.join('`%s`' % one for one in it['images'])] * bool(it['images'])
  if it['again']:
    said = ['Bring what you changed in %s to everyone?' % title, 'It goes to [%s](%s) as one commit of %s.' % (it['repo'], it['address'], it['me']['login']), clean, *seen, *store.by_file(changed)]
  else:
    kept = [path for path in it['files'] if path not in it['new']]
    made = {'LICENSE': '`LICENSE` (%s)' % license, 'README.md': '`README.md`', 'check.py': '`check.py`', '.github/workflows/check.yml': 'a test at each push'}
    said = ['Publish %s for everyone, as %s?' % (title, it['repo']),
      '| Public at | [%s](%s) |\n|---|---|\n| Your copy | `%s` |\n| Yours | %s |' % (it['repo'], it['address'], home(it['clone']), ', '.join('`%s`' % one for one in kept[:12]) + ' and %d more' % (len(kept) - 12) * (len(kept) > 12))
      + '\n| New | %s |' % ', '.join(made[one] for one in made if one in it['new']) * any(one in made for one in it['new']), clean, *seen]
    if 'README.md' in it['new']:
      page = store.REPOS / '.drafts' / (name + '.md')
      page.parent.mkdir(exist_ok=True)
      page.write_text(it['new']['README.md'])
      lines = it['new']['README.md'].rstrip('\n').split('\n')
      said += [store.fenced('\n'.join(lines[:PAGE]), 'markdown'), 'All %d lines of it: `%s`' % (len(lines), home(page))]
  print(digest(it, tree))
  print('\n\n'.join(said))


def goes(name, license, seen):
  it = plan(name, license)
  folder, repo, who = it['folder'], it['repo'], (it['me']['login'], it['me']['mail'])
  if not (folder / '.git').exists():
    git('init', '--quiet', '-b', it['branch'], at=folder)
    git('config', 'furb.publish', repo, at=folder)
  tree = treed(folder / '.git', it['files'])
  if digest(it, tree) != seen:
    sys.exit('%s is not what you read any more, so nothing went out: /publish %s shows it anew' % (name, name))
  for path, text in it['new'].items():
    (folder / path).parent.mkdir(parents=True, exist_ok=True)
    (folder / path).write_text(text)
  head = git('rev-parse', '--quiet', '--verify', 'HEAD', at=folder, ok=(0, 1))
  # A commit of his own can hold what he took out later, and bears his name and words that nobody looked through: what goes out is one commit with what he read.
  words, by = ('Change ' if it['tip'] else 'Publish ') + name, '%s %s' % who
  ours = head and git('rev-parse', head + '^{tree}', at=folder) == tree and (head == it['tip'] or git('log', '-1', '--format=%P|%an %ae|%cn %ce|%B', head, at=folder).strip() == '|'.join((it['tip'], by, by, words)))
  if not ours:
    head = git('commit-tree', tree, *(['-p', it['tip']] if it['tip'] else []), '-m', words, at=folder, who=who)
    git('update-ref', 'HEAD', head, at=folder)
  git('reset', '--quiet', at=folder)
  if not it['stands']:
    gh('repo', 'create', repo, '--public', '--description', look.said(it['toml'], 'about')[:350])
  if git('remote', at=folder) == '':
    git('remote', 'add', 'origin', it['address'], at=folder)
  # gh holds his sign-in, also for each push that he makes there himself later, which then bears no address of his.
  for key, value in ('user.name', who[0]), ('user.email', who[1]), ('credential.%s.helper' % look.WEB, '!gh auth git-credential'):
    git('config', key, value, at=folder)
  git('push', '--quiet', 'origin', 'HEAD:refs/heads/' + it['branch'], at=folder)
  git('fetch', '--quiet', 'origin', at=folder)
  git('branch', '--quiet', '--set-upstream-to=origin/' + it['branch'], at=folder)
  for key, number in zip(('furb.repository', 'furb.owner'), store.numbers(repo)):
    git('config', key, number, at=folder)
  if not it['again']:
    gh('repo', 'edit', repo, '--add-topic', look.TOPIC)
    os.rename(str(folder), str(it['clone']))
    it['link'].symlink_to(it['clone'])
    (store.REPOS / '.drafts' / (name + '.md')).unlink()
  title = look.said(it['toml'], 'title') or name
  print('What you changed in %s is at %s.' % (title, it['address']) if it['again'] else '%s is public: %s. Anyone installs it by `/install %s`. GitHub plays its scenes now, at %s/actions, and `/publish %s` brings what you change later.' % (title, it['address'], repo, it['address'], name))


def main():
  words = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  each = words.add_subparsers(dest='does', required=True)
  for name in 'looks', 'goes':
    one = each.add_parser(name)
    one.add_argument('name')
    one.add_argument('--license', default='MIT')
  one.add_argument('--seen', required=True)
  given = vars(words.parse_args())
  does = given.pop('does')
  store.REPOS.mkdir(parents=True, exist_ok=True)
  with open(str(store.REPOS / '.lock'), 'w') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
      {'looks': looks, 'goes': goes}[does](**given)
    except OSError as no:
      sys.exit('%s: %s' % (given['name'], no))


if __name__ == '__main__':
  main()
