#!/usr/bin/env python3
"""Keeps the kits that came from repositories. A clone stands in repos/ of the home of furb, and kits/<name> there is a link to its kit.

  store.py asks REPOSITORY [--kit=NAME]
  store.py install REPOSITORY [--kit=NAME] [--version=REV] [--seen=COMMIT]
  store.py news [NAME]
  store.py upgrade [NAME] --seen=COMMIT,..
  store.py holds NAME
  store.py uninstall NAME

The commit that runs is the one that the clone holds, so nothing changes before `upgrade`, and that takes only a commit that `news` told: its first line names them, and what stands below it is for the person who decides. One of these programs runs at a time. A clone with a change of yours is never thrown away.
`asks` prints what a person decides on before the first kit of somebody comes here, and nothing when one of his is here already. --seen is the commit that he looked at: a newer one waits for `upgrade`.
The last line of `install` is what stands there now, as JSON."""
import argparse, fcntl, json, os, pathlib, re, shlex, shutil, subprocess, sys, tarfile, tempfile

import look

HOME = pathlib.Path(os.environ.get('FURB_HOME') or os.path.expanduser('~/.furb'))
KITS, REPOS = HOME / 'kits', HOME / 'repos'
OWN = pathlib.Path(__file__).resolve().parents[1]  # the kits that came with furb


def git(*words, at=None, ok=(0,), who=('furb', 'furb@localhost')):
  # No git may ask for a password here, since nobody could answer.
  if at and not at.is_dir():
    sys.exit('%s is gone: uninstall what came from it, then install it again' % at)
  # What is written here, to put his change on a newer commit, bears no name of his.
  who = {'GIT_%s_%s' % (one, what): said for one in ('AUTHOR', 'COMMITTER') for what, said in zip(('NAME', 'EMAIL'), who)}
  ran = subprocess.run(['git', *map(str, words)], cwd=at, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, env=dict(os.environ, GIT_TERMINAL_PROMPT='0', **who))
  if ran.returncode not in ok:
    sys.exit('git %s: %s' % (words[0], ran.stderr.strip()[-600:]))
  return ran.stdout.strip()


def held_back(name, toml):
  """Why the furb of this session is too old for a kit, by its own words, or nothing. It is asked before the kit stands where a session would read it, since an older furb leaves such a kit off and its text of before does not run on."""
  program = next((one for one in (os.path.join(os.environ.get('FURB_SESSION', ''), '.build/furb'), os.environ.get('FURB_BIN', '')) if os.path.isfile(one)), '')
  if not program or not re.search(r'^furb\s*=', toml, re.M):
    return ''
  with tempfile.TemporaryDirectory() as home:
    (pathlib.Path(home) / 'kits' / name).mkdir(parents=True)
    (pathlib.Path(home) / 'kits' / name / 'kit.toml').write_text(toml)
    said = subprocess.run([program, 'config'], cwd=home, env=dict(os.environ, FURB_HOME=home), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=30).stdout
  found = re.search(r'kits/%s/kit\.toml:\d+: (it needs furb .*)' % re.escape(name), said)
  return found.group(1) if found else ''


def bare(name):
  return re.sub(r'^furb-(kit-)?', '', name)


def address_of(repository):
  local = os.path.expanduser(repository)
  if os.path.isdir(local):
    return os.path.abspath(local)
  if re.search(r'://|^[\w.-]+@[\w.-]+:', repository):
    return repository
  if not re.fullmatch(r'[\w.-]+/[\w.-]+', repository):
    sys.exit('%s is no repository: give owner/repo, an address of git or a folder' % repository)
  return '%s/%s' % (look.WEB, repository)


def on_github(address):
  """owner/repo when it stands there, else nothing."""
  found = re.fullmatch(re.escape(look.WEB) + r'/([\w.-]+/[\w.-]+?)(\.git)?/*', address)
  return found.group(1) if found else ''


def numbers(repo):
  """The number of a repository and that of its owner. A name can be given to somebody else, and a number never is."""
  one = json.loads(look.fetched('%s/repos/%s' % (look.API, repo)))
  return one['id'], one['owner']['id']


def asks(repository, kit):
  address = address_of(repository)
  if os.path.isabs(address):
    return  # it is on this machine already
  repo, clones = on_github(address), {clone_of(link) for link in installed().values()}
  if not repo:
    maker = address.rpartition('/')[0]
    if all(git('remote', 'get-url', 'origin', at=clone).rpartition('/')[0] != maker for clone in clones):
      print('Install %s? It is your first kit from %s. A kit can do all that you can do on this machine, and furb does not stop it.' % (kit or 'what stands in ' + address, maker))
    return
  _, owner = numbers(repo)
  if owner == look.MAKER or any(git('config', 'furb.owner', at=clone, ok=(0, 1)) == str(owner) for clone in clones):
    return
  sha, _, kits = look.archive(repo)
  names = [kit] if kit in kits else sorted(kits)
  if len(names) != 1:
    return  # `install` says which there are
  one = look.told(names[0], kits[names[0]])
  does = [*one['does'][:8], *(['programs beside furb: ' + ', '.join(one['programs'][:4])] if one['programs'] else []), *(['commands'] if 'commands' in one['acts'] else []), *(['the web'] if 'the web' in one['acts'] else [])]
  print('Install %s, your first kit from %s?\n\n%s\n\nIts code names: %s. It can do all that you can do on this machine, and furb does not stop it. This is [commit %s](%s/%s/tree/%s), of %s lines.' % (one['title'], repo.partition('/')[0], one['about'], ', '.join(does) or 'nothing that furb knows', sha[:7], look.WEB, repo, sha, one['lines']))


def installed(name=''):
  """The link of each installed kit, or that of one."""
  links = {one.name: one for one in sorted(KITS.iterdir()) if one.is_symlink() and REPOS in pathlib.Path(os.readlink(one)).parents} if KITS.is_dir() else {}
  if name and name not in links:
    own = ' It stands in %s with no repository, so only you take it away.' % (KITS / name) if (KITS / name).exists() else ''
    sys.exit('no kit %s was installed.%s Installed: %s' % (name, own, ', '.join(links) or 'none'))
  return {name: links[name]} if name else links


def clone_of(link):
  target = pathlib.Path(os.readlink(link))
  return REPOS / target.relative_to(REPOS).parts[0]


def beside(name, clone):
  """The other installed kits of a clone."""
  return [one for one, link in installed().items() if one != name and clone_of(link) == clone]


def stands_at(clone):
  """The branch of a clone, or its commit when a version was named."""
  branch = git('rev-parse', '--abbrev-ref', 'HEAD', at=clone)
  return git('rev-parse', 'HEAD', at=clone) if branch == 'HEAD' else branch


def install(repository, kit, version, seen):
  address = address_of(repository)
  parts = re.split(r'[/:]', re.sub(r'(\.git)?/*$', '', address))
  clone = REPOS / '-'.join(parts[-2:])
  new = not clone.exists()
  if version.startswith('-'):
    sys.exit('%s is no version: give a branch, a tag or a commit' % version)
  if new:
    part = REPOS / ('.%s.%d' % (clone.name, os.getpid()))
    try:
      git('clone', '--quiet', address, part)
      if on_github(address):
        for key, number in zip(('furb.repository', 'furb.owner'), numbers(on_github(address))):
          git('config', key, number, at=part)
      if seen and not version:
        git('reset', '--quiet', '--hard', seen, at=part)
      os.rename(part, clone)
    finally:
      shutil.rmtree(part, ignore_errors=True)
  elif git('remote', 'get-url', 'origin', at=clone) != address:
    sys.exit('%s holds another repository, %s' % (clone, git('remote', 'get-url', 'origin', at=clone)))
  was = stands_at(clone)
  try:
    if version:
      alone = git('log', '--format=%h', 'HEAD', '--not', '--branches', '--tags', '--remotes', at=clone).split()
      if alone:
        sys.exit('your commit %s in %s is on no branch, so another version would leave it behind. Keep it first: git -C %s branch mine' % (alone[0], clone, shlex.quote(str(clone))))
      git('fetch', '--quiet', '--tags', 'origin', at=clone)
      git('checkout', '--quiet', version, at=clone)
    folders = {bare(parts[-1]) if one.parent == clone else one.parent.name: one.parent for one in [clone / 'kit.toml', *sorted(clone.glob('*/kit.toml')), *sorted(clone.glob('kits/*/kit.toml'))] if one.exists()}
    if not folders:
      sys.exit('%s holds no kit: no kit.toml stands at its top, in a folder there or in kits/' % repository)
    if kit and kit not in folders or not kit and len(folders) > 1:
      sys.exit('%s holds these kits: %s. Name one, as /install %s kit=%s' % (repository, ', '.join(folders), repository, next(iter(folders))))
    name = kit or next(iter(folders))
    link, folder = KITS / name, folders[name]
    if not re.fullmatch(r'\w[\w-]*', name, re.A):
      sys.exit('%s is no name for a kit: it takes letters, digits, _ and -' % name)
    if (link.exists() or link.is_symlink()) and not (link.is_symlink() and os.readlink(link) == str(folder)):
      sys.exit('a kit %s stands in %s already' % (name, link))
    if why := held_back(name, (folder / 'kit.toml').read_text()):
      sys.exit('%s is not installed: %s' % (name, why))
    KITS.mkdir(parents=True, exist_ok=True)
    link.is_symlink() or link.symlink_to(folder)
  except SystemExit:
    if new:
      shutil.rmtree(clone)
    elif version:
      git('checkout', '--quiet', was, at=clone)
    raise
  runs = re.search(r'^program\s*=\s*"(.*)"', (folder / 'kit.toml').read_text(), re.M)
  runs and print('Its program %s runs on this machine with your rights.' % runs.group(1))
  (OWN / name).is_dir() and print('It takes the place of the kit %s that comes with furb, until you uninstall it.' % name)
  others = beside(name, clone)
  version and others and print('%s now runs this version too, since one clone holds them.' % ', '.join(others))
  one, (sha, date) = look.told(name, look.standing(folder)), git('log', '-1', '--format=%h %as', at=clone).split()
  print(json.dumps({'name': name, 'title': one['title'], 'sha': sha, 'date': date, 'does': one['does'][:8]}))


def joined(new, mine, clone):
  """The tree that holds what both commits changed. Nothing of the clone moves, so where both changed the same lines the version of before runs on."""
  tree, *files = git('merge-tree', '--write-tree', '--name-only', '--no-messages', new, mine, at=clone, ok=(0, 1)).split('\n')
  if files:
    sys.exit('what is new changes the same lines as you in %s, so the version of before runs on with your change. In %s commit yours, then git merge %s and settle these lines' % (', '.join(files), clone, git('rev-parse', '--abbrev-ref', '@{upstream}', at=clone)))
  return tree


def fits(clone, was, new):
  """The commit that holds `new` and what he committed there, and what he only wrote, or why both do not go together. Nothing of the clone moves."""
  cut = git('rev-parse', '--quiet', '--verify', 'MERGE_AUTOSTASH', at=clone, ok=(0, 1))
  if cut:
    sys.exit('an upgrade was cut before it put your change back. In %s run git stash apply %s, then git update-ref -d MERGE_AUTOSTASH' % (clone, cut[:9]))
  # A history that was written anew there is no change of his: the fork point knows each commit that the branch once had.
  if git('merge-base', '--fork-point', '@{upstream}', at=clone, ok=(0, 1)) != was:
    new = git('commit-tree', joined(new, was, clone), '-p', was, '-p', new, '-m', 'Take what is new', at=clone)
  git('update-index', '-q', '--refresh', at=clone, ok=(0, 1))  # a change that he took back has another time, and stash ends with 1 on it
  written = git('stash', 'create', at=clone)
  written and joined(new, written, clone)
  return new


def same_hands(clone):
  """Stops when the name of a repository leads to another one by now, or to another owner, since who has a name next is not who he trusted."""
  repo = on_github(git('remote', 'get-url', 'origin', at=clone))
  if not repo:
    return
  try:
    now = numbers(repo)
  except OSError as no:
    sys.exit('nobody can say whether %s is still of the same person, so nothing was taken: %s' % (repo, no))
  for what, key, number in zip(('another repository', 'somebody else'), ('furb.repository', 'furb.owner'), now):
    had = git('config', key, at=clone, ok=(0, 1))
    if had and had != str(number):
      sys.exit('%s at GitHub is %s by now, so nothing was taken. What runs here stays as it is, and /uninstall takes it away' % (repo, what if key == 'furb.repository' else 'of ' + what))


SHOWS = 60  # the lines of a change that a person reads in the question itself: more hides what he is asked


def fenced(text, kind):
  return '{0}{1}\n{2}\n{0}'.format('`' * max(3, 1 + max(map(len, re.findall('`+', text)), default=0)), kind, text)


def by_file(diff):
  """The lines of a change as a person reads them: each file with how many came and went, and nothing of how git writes it."""
  said, left, rest = [], SHOWS, []
  for part in re.split(r'(?m)^diff --git ', diff)[1:]:
    head, *lines = part.split('\n')
    at = next((n for n, line in enumerate(lines) if line.startswith('@@')), len(lines))
    names = [line[6:] for line in lines[:at] if line[:6] in ('--- a/', '+++ b/')] or [head.rpartition(' b/')[2]]
    rows = ['…' if line.startswith('@@') else line for line in lines[at + 1:] if line and line[0] != '\\']
    new = ', new' * any(line.startswith('new file') for line in lines[:at]) + ', taken away' * any(line.startswith('deleted') for line in lines[:at])
    told = '`%s`%s +%d -%d' % (names[-1], new, *(sum(row[0] == mark for row in rows) for mark in '+-'))
    if left <= 0:
      rest.append(told)
      continue
    said += [told, *[fenced('\n'.join(rows[:left]), 'diff')] * bool(rows), *['%d lines more stand there.' % (len(rows) - left)] * (len(rows) > left)]
    left -= len(rows)
  return said + ['Also changed: %s' % ', '.join(rest[:12]) + ' and %d more' % (len(rest) - 12) * (len(rest) > 12)] * bool(rest)


def changes(clone, names, was, new):
  """What is new, for a person who decides on it: the commits, what the kit does now that it did not, and the lines."""
  said = [git('log', '--reverse', '--format=- %s', was + '..' + new, at=clone)]
  for name in names:
    folder = installed(name)[name].resolve()
    top = '' if folder == clone.resolve() else str(folder.relative_to(clone.resolve())) + '/'
    those = [one for one in git('ls-tree', '-r', '--name-only', new, '--', top or '.', at=clone).split('\n') if re.search(r'\.(toml|py|js|ts|sh|rb|swift)$', one)]
    if top + 'kit.toml' not in those:
      said.append('%s is no longer in its repository, so it runs no more after this.' % name)
      continue
    now, before = look.told(name, {one[len(top):]: git('show', '%s:%s' % (new, one), at=clone) for one in those}), look.told(name, look.standing(folder))
    more = [*(one for one in now['does'] if one not in before['does']), *('the program ' + one for one in now['programs'] if one not in before['programs']), *(one.replace('commands', 'commands of the shell') for one in now['acts'] if one not in before['acts'])]
    more and said.append('New in %s: %s.' % (now['title'], ', '.join(more)))
  base = git('merge-base', was, new, at=clone, ok=(0, 1)) or was
  repo = on_github(git('remote', 'get-url', 'origin', at=clone))
  return '\n\n'.join([*said, *by_file(git('diff', '--no-color', '--no-ext-diff', base, new, at=clone)), '[All of it at GitHub](%s/%s/compare/%s...%s)' % (look.WEB, repo, base, new) if repo else 'All of it: `git -C %s diff %s %s`' % (clone, base[:9], new[:9])])


def clones_of(name):
  """Each clone with the names of its kits, or that of one."""
  clones = {}
  for one, link in installed(name).items():
    clones.setdefault(clone_of(link), []).append(one)
  return clones.items()


def news(name):
  """Fetches what is new and takes none of it: a person reads it first."""
  new, asks, rest, faults = [], [], [], []
  for clone, names in clones_of(name):
    try:
      was = git('rev-parse', 'HEAD', at=clone)
      if stands_at(clone) == was:
        rest.append('%s stays at %s, the version that you named.' % (', '.join(names), was[:7]))
        continue
      same_hands(clone)
      git('fetch', '--quiet', 'origin', at=clone)
      sha = git('rev-parse', '@{upstream}', at=clone)
      if not git('rev-list', was + '..' + sha, at=clone):
        rest.append('%s is at its newest commit, %s.' % (', '.join(names), sha[:7]))
        continue
      fits(clone, was, sha)
      for one in names:
        if why := held_back(one, git('show', '%s:./kit.toml' % sha, at=installed(one)[one].resolve(), ok=(0, 128))):
          sys.exit('what is new waits, and %s runs on as it stands: %s' % (one, why))
      asks.append((names, changes(clone, names, was, sha)))
      new.append(sha)
    except SystemExit as no:
      faults.append('%s: %s' % (', '.join(names), no))
  if faults and not asks and not rest:
    sys.exit('\n'.join(faults))
  titles = [look.told(one, look.standing(installed(one)[one]))['title'] for names, _ in asks for one in names]
  print(','.join(new))
  titles and print('Take what is new in %s?\n' % ' and '.join(filter(None, [', '.join(titles[:-1]), titles[-1]])))
  print('\n\n'.join([*(('**%s**\n\n' % ', '.join(names) if len(asks) > 1 else '') + said for names, said in asks), *rest, *faults] or ['no kit was installed from a repository']))


def upgrade(name, seen):
  faults, those = [], seen.split(',')
  for clone, names in clones_of(name):
    try:
      was = git('rev-parse', 'HEAD', at=clone)
      new = '' if stands_at(clone) == was else git('rev-parse', '@{upstream}', at=clone)
      if new not in those or not git('rev-list', was + '..' + new, at=clone):
        continue  # another commit than the one that he read waits for the next question
      git('merge', '--quiet', '--ff-only', '--autostash', fits(clone, was, new), at=clone)
      mine = git('diff', '--name-only', new, at=clone).split()
    except SystemExit as no:
      faults.append('%s: %s' % (', '.join(names), no))
      continue
    print('%s is at %s.' % (', '.join(names), new[:7]) + ' Your change in %s stays on top.' % ', '.join(mine) * bool(mine))
  if faults:
    sys.exit('\n'.join(faults))


def uninstall(name):
  link = installed(name)[name]
  clone = clone_of(link)
  others = beside(name, clone)
  # At a version that was named HEAD is on no branch, so a commit of his there is found by HEAD alone. A tag that left all branches keeps its clone too, since nobody can tell whose it is.
  mine = not others and clone.is_dir() and (git('status', '--porcelain', at=clone) or git('log', '--oneline', 'HEAD', '--branches', '--not', '--remotes', at=clone) or git('stash', 'list', at=clone))
  link.unlink()
  others or mine or shutil.rmtree(clone, ignore_errors=True)
  print('%s is gone.%s' % (name, ' Its clone holds a change that no branch of its repository has, so it stays in %s' % clone if mine else ''))


def main():
  words = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  each = words.add_subparsers(dest='does', required=True)
  one = each.add_parser('install')
  one.add_argument('repository')
  one.add_argument('--kit', default='')
  one.add_argument('--version', default='')
  one.add_argument('--seen', default='')
  one = each.add_parser('asks')
  one.add_argument('repository')
  one.add_argument('--kit', default='')
  for name in 'news', 'upgrade':
    one = each.add_parser(name)
    one.add_argument('name', nargs='?', default='')
  one.add_argument('--seen', required=True)
  for name in 'holds', 'uninstall':
    each.add_parser(name).add_argument('name')
  given = vars(words.parse_args())
  does = given.pop('does')
  REPOS.mkdir(parents=True, exist_ok=True)
  with open(str(REPOS / '.lock'), 'w') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)  # one at a time
    try:
      {'asks': asks, 'install': install, 'news': news, 'upgrade': upgrade, 'holds': installed, 'uninstall': uninstall}[does](**given)
    except (OSError, tarfile.TarError) as no:
      sys.exit('%s: %s' % (given.get('repository') or given.get('name') or 'the kits', no))


if __name__ == '__main__':
  main()
