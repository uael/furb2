"""The accounts of Claude: which one serves an ask, what is known of its limits, and how Claude Code runs as it."""
import contextlib, fcntl, glob, hashlib, json, os, re, subprocess, sys, threading, time

KEEPS = 300  # how long Claude keeps what it cached, in seconds. An hour costs 2 times the input at each write, and this 1.25 times
SIGNED_OUT, LOCKED, SHUT = 'signed out', 'locked', 'shut by Claude'
WINDOWS = {'five_hour': '5 h', 'seven_day': 'week'}  # the limits of Claude by the names that it gives them
SPANS = {'five_hour': '5-hour ', 'seven_day': 'weekly '}  # which limit stopped an account, for the person: beside a week that is half used `its limit` alone reads as wrong
AGAIN = 1800  # an account at its limit is tried again after so long, since a limit can be lifted before its reset
QUIET, PATIENCE = 900, 30  # so long an ask that got no answer speaks for all others, and so long in all an ask waits for the cache of another one
SOON = 60  # and after so long by one ask alone while no other account serves: he lifted it and looks on. What Claude refuses costs no token
KEY, API_KEY, BY_USE = 'ANTHROPIC_API_KEY', 'API key', 'billed by use'  # the variable of a key that nobody named, what its account is called, and how each key is paid
STATE = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'furb', 'claude')
# Nothing of the person's own setup, no other model and no change of the past may enter the ask.
CLEAN = dict.fromkeys('''CLAUDE_CODE_DISABLE_AUTO_MEMORY CLAUDE_CODE_DISABLE_FILE_MENTIONS CLAUDE_CODE_DISABLE_ATTACHMENTS
  CLAUDE_CODE_DISABLE_CLAUDE_MDS CLAUDE_CODE_DISABLE_ENVIRONMENT_INFO CLAUDE_CODE_DISABLE_BUNDLED_SKILLS CLAUDE_CODE_DISABLE_CURRENT_DATE
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC CLAUDE_CODE_DISABLE_NONSTREAMING_FALLBACK CLAUDE_CODE_NO_MODEL_FALLBACK
  CLAUDE_CODE_DISABLE_REFUSAL_FALLBACK DISABLE_COMPACT DISABLE_AUTO_COMPACT DISABLE_AUTOUPDATER'''.split(), '1')


class Fault(Exception):
  """Why a try gave no whole reply. Its kind says what follows. After `limit` and `signed out` another account may serve, after `busy`,
  `no network`, `hangs` and `cut` it is asked again, and after `odd` a few times. `too long`, `too much`, `refused` and `needs a person` end the ask."""

  def __init__(self, kind, why):
    super().__init__(why)
    self.kind = kind


def save(path, text):
  """Write a file whole or not at all, for this person alone."""
  os.makedirs(os.path.dirname(path) or '.', mode=0o700, exist_ok=True)
  part = '%s.%d' % (path, os.getpid())
  with open(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as file:
    file.write(text)
  os.replace(part, path)


def called(name):
  """What a person calls an account. The one login of a machine has no name of its own."""
  return 'Claude' if name == 'login' else name


def load(path, other=None):
  try:
    with open(path) as file:
      return json.load(file)
  except (OSError, ValueError):
    return other


def touched(path):
  """When a file was last written, or 0 when it is gone: what several asks share can go between two looks."""
  try:
    return os.path.getmtime(path)
  except OSError:
    return 0


def tidy(*calls):
  """Do what follows a whole reply, or stands beside one. It was paid, so nothing that fails here may lose it: that is noted alone."""
  for call in calls:
    try:
      call()
    except Exception as no:
      print('note: %s: %s' % (type(no).__name__, no), file=sys.stderr)


def freed(account):
  """Until when an account has a free reset, or 0. Claude tells that in its own window alone, so a person says the day."""
  try:
    return time.mktime(time.strptime(account.get('free') or '', '%Y-%m-%d')) + 86400
  except ValueError:
    return 0


def door(account):
  """What a person says to sign in again."""
  if 'key' in account:
    return 'put a key that holds into %s %s, or name another place: /claude_accounts %s key=FILE' % (*next(iter(account['key'].items())), re.sub(r'\W+', '-', account['name']))
  return 'say /claude_login' + (' ' + account['name']) * (account['name'] != 'login')


def signs(account):
  """The environment in which Claude Code signs in: the one of the person, or the folder of the account, with no key."""
  ours = {key: value for key, value in os.environ.items() if not key.startswith(('ANTHROPIC_', 'CLAUDE'))}
  return dict(ours, CLAUDE_CONFIG_DIR=os.path.expanduser(account['folder'])) if account.get('folder') else ours


class Beside(threading.Thread):
  """Work beside a reply, which waits for it no longer than it says."""
  got = None

  def __init__(self, work):
    super().__init__(daemon=True, target=lambda: tidy(lambda: setattr(self, 'got', work())))
    self.start()

  def within(self, most):
    self.join(most)
    return self.got


def keychain(name, say=None):
  """What the keychain holds under a name. It can ask the person first, so that is told, and it is given up after a minute."""
  child = subprocess.Popen(['security', 'find-generic-password', '-w', '-s', name], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
  for most in (1, 60) if say else (5,):
    try:
      return child.communicate(timeout=most)[0].decode()
    except subprocess.TimeoutExpired:
      if most == 1:
        say(waits='The keychain of this machine asks you whether the token %s may be read' % name, until=time.time() + 60)
  child.kill()
  raise Fault(LOCKED, 'the keychain did not give %s. Allow `security` to read it' % name)


def secret(place, say=None, what='token'):
  """The secret that a setting names. A failure names the place, never the secret."""
  (kind, name), found = next(iter(place.items())), ''
  if kind == 'env':
    found = os.environ.get(name, '')
  elif kind == 'keychain':
    found = keychain(name, say)
  elif os.path.exists(os.path.expanduser(name)):
    with open(os.path.expanduser(name)) as file:
      found = file.read()
  if not found.strip():
    raise Fault(SIGNED_OUT, 'no %s in %s %s' % (what, kind, name))
  return found.strip()


class Accounts:
  """Which account serves. What is known of each stands in files that every ask of this person reads."""

  def __init__(self, model, settings, system, said):
    self.model, self.settings = model, settings
    self.all = [dict(one, name=one.get('name') or 'account %d' % at) for at, one in enumerate(settings['accounts'], 1)] or [{'name': 'login'}]
    self.loose = self.found()
    if self.loose == 'serves':
      self.all = [{'name': API_KEY, 'key': {'env': KEY}}]
    self.system, self.tokens, self.known = system, {}, {}  # `known` holds the limits that no file took
    self.out = {}  # which account is signed out here, as [times, until, why]. Another ask can read the login that this one cannot
    self.billed = set()  # the accounts that answer with credits, which the person pays beside his subscription
    self.asked = model  # the whole name of the model while the cache of the conversation lasts, since a new one behind a short name reads none of it
    self.passed = ''  # why each account that comes before the one that was picked did not answer, for the feed
    self.quiet, self.patience = os.path.join(STATE, 'silent', re.sub(r'\W', '_', model) + '.json'), PATIENCE
    self.marks, sofar = [], hashlib.sha256(json.dumps([model, system]).encode())
    for role, text in said:
      before = sofar.copy()
      sofar.update(json.dumps([role, text]).encode())
      self.marks += [os.path.join(STATE, 'held', sofar.hexdigest()[:32])] * (role == 'user')
    self.shared = []  # in the first ask of a copy, what names all that it has in common with the other copies of that agent
    if said:
      head, copied, _ = ('\n\n' + text).rpartition('\n\n#created\n')
      before.update(head.encode())
      self.shared = [before.hexdigest()] * bool(copied)

  def path(self, name, *more):
    return os.path.join(STATE, 'accounts', re.sub(r'\W', '_', name), *more)

  def found(self):
    """Whether a key stands in the environment that no account names: '', 'offered' or 'serves'. A key is billed by use, so with nobody asked it serves only where no subscription ever answered
    and Claude Code says that nobody is signed in. A login that did not answer once spends nothing. The window reads it in a file, since the environment is that of the session."""
    path = self.path(API_KEY, 'loose.json')
    if not os.environ.get(KEY) or any('key' in one for one in self.all):
      os.path.exists(path) and tidy(lambda: os.remove(path))
      return ''
    was, serves = load(path), False
    if not self.settings['accounts'] and not load(self.path('login', 'limits.json')):
      fresh = was == 'serves' and time.time() - touched(path) < 600  # to ask Claude Code each time would slow each reply
      serves = fresh or self.login(self.all[0]).get('loggedIn') is False
      if fresh:
        return was
    how = 'serves' if serves else 'offered'
    if how != was or serves:
      tidy(lambda: save(path, json.dumps(how)))
    return how

  def one(self, name):
    return next((one for one in self.all if one['name'] == name), {'name': name})

  def plan(self, name):
    """Whether a subscription covers what this account answers, and the person pays nothing beside it."""
    return name not in self.billed and 'key' not in self.one(name)

  def limits(self, name):
    """What is known of the limits of an account. What another build kept in another form is as if nothing was known."""
    known = self.known.get(name) or load(self.path(name, 'limits.json'))
    fits = isinstance(known, dict) and isinstance(known.get('until'), dict) and isinstance(known.get('why'), str)
    fits = fits and all(isinstance(one, (int, float)) for one in (known.get('resets'), *known['until'].values()))
    return known if fits else {'resets': 0, 'until': {}, 'why': ''}

  def keep(self, name, known):
    try:
      save(self.path(name, 'limits.json'), json.dumps(known))
      self.known.pop(name, None)
    except OSError:
      self.known[name] = known

  def until(self, name):
    """When the account serves this model again. A past time means that it serves now."""
    known = self.limits(name)
    return max([known['until'][key] for key in self.full(known)] + [known.get('tried', 0) + SOON] * bool(self.full(known)) + [self.out.get(name, (0, 0))[1]])

  def full(self, known):
    """By which names an account was full for this model, and did not answer since."""
    return [key for key in ('all', self.model) if key in known['until']]

  def opens(self, name):
    """When the account opens by what Claude said, or None when nobody knows. until() can be sooner, and is later when an ask just tried the account: it did not open, and nobody asks before."""
    known = self.limits(name)
    ends = [(known.get('opens') or {}).get(key) for key in self.full(known)] + [self.out.get(name, (0, None))[1]] * (name in self.out)
    known = max(ends) if ends and None not in ends else None
    return None if known is None else max(known, self.until(name))

  @contextlib.contextmanager
  def changes(self, name):
    """What is known of the limits of an account, for one ask at a time, so that none writes over what another one just learned."""
    lock = None
    try:
      os.makedirs(self.path(name), mode=0o700, exist_ok=True)
      lock = open(self.path(name, 'lock'), 'a')
      fcntl.flock(lock, fcntl.LOCK_EX)
    except OSError:
      pass  # with no file there is nobody to agree with
    try:
      known = self.limits(name)
      was = json.dumps(known)
      yield known
      if json.dumps(known) != was:
        self.keep(name, known)
    finally:
      lock and lock.close()  # and with it the lock

  def takes(self, name):
    """Whether this ask may try the account. One that was full is tried by one ask alone, and the others go on as soon as Claude answers that one."""
    with self.changes(name) as known:
      full = self.full(known)
      mine = not full or self.until(name) <= time.time() or self.soon(name)
      if full and mine:
        known['tried'] = time.time()
      return mine

  def answers(self, name, began):
    """Claude answers as this account, so each ask that waited for it goes on. An answer that began before the account was full says nothing of its limit."""
    with self.changes(name) as known:
      if known.get('asked', 0) < began:
        known['tried'], known['until'] = 0, {key: at for key, at in known['until'].items() if key not in self.full(known)}
    if name in self.tokens and 'out' in (load(self.path(name, 'payer.json')) or {}):
      self.pays(name)

  def soon(self, name):
    """Whether nobody asked a full account for a minute, so that its limit may be lifted by now."""
    known = self.limits(name)
    return name not in self.out and not self.shut(name) and time.time() - max(known.get('asked', 0), known.get('tried', 0)) >= SOON

  def shut(self, name):
    """Whether Claude shut the account itself. No time ends that and each more ask only adds to it, so it is tried once a day, or when a person says so."""
    known = self.limits(name)
    return known['why'].startswith(SHUT) and known['until'].get('all', 0) > time.time()

  def why(self, name):
    """Why the account does not serve now."""
    return self.out[name][2] if name in self.out else self.limits(name)['why']

  def signed_out(self, name, why, count=1):
    """No other ask hears of it. One process that could not reach the login stopped each session of the machine for a minute at a time."""
    times, how = self.out.get(name, (0,))[0] + count, door(self.one(name))
    self.out[name] = times, time.time() + min(600, 2 ** times), '%s%s: %s' % (SIGNED_OUT, '' if '/login' in why else ' (%s)' % why, how)
    if name in self.tokens:  # nothing but an answer of Claude says whether a token holds
      tidy(lambda: self.pays(name, out='Claude refuses the %s of %s: %s' % ('key' if 'key' in self.one(name) else 'token', name, how)))

  def lost(self):
    """Whether only a person can help: each account said four times, over 14 seconds, that it is signed out, or Claude shut it."""
    return all(self.shut(one['name']) or self.out.get(one['name'], (0,))[0] > 3 for one in self.all)

  def warm(self, mark):
    return time.time() - touched(mark) < KEEPS

  def pick(self, full=False):
    """The first account of the list that is free, else none, or with `full` one whose limit may be lifted by now. With the order `reset` the one whose cache holds the most of this conversation, else the one whose rest is lost first."""
    free = ready = [one for one in self.all if self.until(one['name']) <= time.time()]
    if full and not free:
      free = [one for one in self.all if self.soon(one['name'])]
    if self.settings['order'] == 'reset':
      free.sort(key=self.lost_at)
    warm = [load(mark) for mark in filter(self.warm, reversed(self.marks))]
    warm = [one for one in warm if isinstance(one, dict)]
    names = [one.get('name') for one in warm if self.settings['order'] == 'reset' and 'key' not in self.one(one.get('name'))]  # to leave a cache writes the whole past once in another one, which costs less than to go on with a key
    taken = min(free, key=lambda one: names.index(one['name']) if one['name'] in names else len(names), default=None)
    self.asked = next((one['model'] for one in warm if taken and one.get('name') == taken['name'] and one.get('model')), self.model)
    before = [one for one in self.line()[:self.line().index(taken)] if one not in ready] if taken else []
    self.passed = ', '.join('%s is %s' % (called(one['name']), self.why(one['name'])) for one in before)  # at the end of a long reply they may be free again
    return taken

  def lost_at(self, account):
    """When what an account still holds is lost: as its week ends, or before that as its free reset does, since one helps only an account that is used up. A key loses nothing and is billed, so it comes last."""
    if 'key' in account:
      return float('inf')
    resets, free = self.limits(account['name'])['resets'], freed(account)
    return min(resets, free) if free > time.time() else resets

  def line(self):
    """All accounts, the one that is taken first at the top."""
    return sorted(self.all, key=self.lost_at if self.settings['order'] == 'reset' else lambda one: 0)

  def lift(self, name):
    """Forget what is known of the limits of an account, so that the next ask tries it. A reset by hand is seen so at once."""
    with self.changes(name) as known:
      known.update(until=dict.fromkeys(known['until'], 0), opens={}, asked=0, tried=0, why='')

  def stands(self, name):
    """What an account has left, and when it opens."""
    known, hour = self.limits(name), lambda at: time.strftime('%a %H:%M', time.localtime(at))
    shut = {model: at for model, at in known['until'].items() if at > time.time()}
    windows = ['%s %d%% left%s' % (WINDOWS.get(kind, kind.replace('_', ' ')), 100 - 100 * used * (ends > time.time()), ' until ' + hour(ends) if ends > time.time() else '')
      for kind, (used, ends) in (known.get('windows') or {}).items()]
    full = ['%s%s. It is tried again %s' % (known['why'], '' if 'all' in shut else ' for ' + ' and '.join(shut), hour(max(shut.values())))] if shut else []
    free = freed(next((one for one in self.all if one['name'] == name), {}))
    free = ['a free reset until ' + time.strftime('%a %d %b', time.localtime(free - 1))] if free > time.time() else []
    return '; '.join((full + windows or ['each reply is paid, and no subscription limits it' if 'key' in self.one(name) else 'nothing is known of its limits yet']) + free)

  def cold(self, name):
    """Whether nothing of this conversation is in the cache of the account, as at its first ask, behind a compaction and after a long rest."""
    return not any(self.warm(mark) and (load(mark) or {}).get('name') == name for mark in self.marks[:-1])

  def silent(self):
    """Since when Claude gives no ask of this machine an answer as this model, or None."""
    known = load(self.quiet) or {}
    return known['since'] if time.time() - known.get('last', 0) < QUIET else None

  def unanswered(self, began):
    """This ask, which began then, got no answer either. Give since when nobody got one."""
    since = self.silent() or max(began, (load(self.quiet) or {}).get('answered', 0))
    tidy(lambda: save(self.quiet, json.dumps({'since': since, 'last': time.time()})))
    return since

  def speaks(self):
    save(self.quiet, json.dumps({'answered': time.time()}))

  def first(self, name, say):
    """Wait for the start that this ask shares with others: the text of the system, all of a first ask, since agents that begin at once often get the same one,
    and what copies of one agent share, when that agent never asked and so left nothing in the cache."""
    keys = [self.system] + self.marks * (len(self.marks) == 1) + self.shared * self.cold(name)
    until = time.time() + self.patience  # for all keys and all tries of this ask
    begun = [self.start(name, key, say, until) for key in keys]
    self.patience = max(0, until - time.time())
    return lambda came=True: [one(came) for one in begun]

  def start(self, name, key, say, until):
    """Wait while another ask writes the same start into the cache of this account, since each that begins beside it would pay to write it too.
    Nobody waits for the cache while Claude gives no answer. Give what to call once the first words came, or with nothing when none will."""
    mark, told = os.path.join(STATE, 'held', hashlib.sha256(json.dumps([name, self.asked, key, 'start']).encode()).hexdigest()[:32]), False
    try:
      os.makedirs(os.path.dirname(mark), mode=0o700, exist_ok=True)
      file = open(mark, 'a')
    except OSError:
      return lambda came=True: None

    def begun(came=True):
      if came and not file.closed:
        file.write('.')
      file.close()  # and with it the lock

    def stands():
      """Whether the start is in the cache, or None when another ask removed the mark as too old."""
      now = os.fstat(file.fileno())
      return bool(now.st_size and time.time() - now.st_mtime < KEEPS) if now.st_nlink else None
    while time.time() < until and not self.silent() and not stands():
      if stands() is None:
        file.close()
        file = open(mark, 'a')
      try:
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if stands() is False:
          file.truncate(0)
          os.utime(mark)  # so that nobody takes it for too old while this ask holds it
          break
        fcntl.flock(file, fcntl.LOCK_UN)
      except BlockingIOError:
        told = told or say(waits='Another agent begins with the same text, so this one waits for its first words and reads the text from the cache', until=until) or True
        time.sleep(0.05)
    if told:
      say(waits='', until=None)  # what it waited for is over, and Claude is asked
    return begun

  def login(self, account):
    """What Claude Code says of a sign-in: whether there is one, its email and its organization."""
    try:
      return json.loads(subprocess.run(self.settings['command'] + ['auth', 'status'], env=signs(account), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20).stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
      return {}

  def who(self, account):
    """An account with the organization that pays for it, so that nobody spends on the wrong one unseen, and its name alone when nobody can name that one.
    What is found stays in `payer.json`, and why the account is signed out too, since the window shows both. `who.json` is of the builds before, which run beside this one."""
    path, name = self.path(account['name'], 'payer.json'), called(account['name'])
    known = load(path)
    known = known if isinstance(known, dict) else {}
    try:
      new = self.payer(account, known)
    except Fault as no:
      if no.kind == SIGNED_OUT and known.get('out') != str(no):
        tidy(lambda out=str(no): save(path, json.dumps({'out': out})))
      raise
    if new != known:
      tidy(lambda: save(path, json.dumps(new)))
    return '%s (%s)' % (name, new['org']) if new['org'] else name

  def payer(self, account, known):
    """The organization of an account, as `org`. Only a login says it. A token of a subscription is for Claude Code alone, so furb itself asks nobody with it, and the name that the person gave has to do."""
    if not {'token', 'key'} & set(account):
      login = self.login(account)
      if not login.get('loggedIn'):
        raise Fault(SIGNED_OUT, '%s is signed out: %s' % (called(account['name']), door(account)))
      return {'org': ', '.join(login[key] for key in ('email', 'orgName') if login.get(key))}
    self.token(account)
    new = self.of(account['name'])
    if known.get('mark') != new['mark']:
      return new
    if 'out' in known:
      raise Fault(SIGNED_OUT, known['out'])
    return known

  def of(self, name):
    """What is known of a token or a key at first. A build before this one, which can run beside it, reads `at`."""
    return {'mark': hashlib.sha256(self.tokens[name].encode()).hexdigest()[:16], 'at': time.time(), 'org': BY_USE if 'key' in self.one(name) else ''}

  def pays(self, name, **more):
    save(self.path(name, 'payer.json'), json.dumps(dict(self.of(name), **more)))

  def token(self, account, say=None):
    """The token or the key of an account, read once, since a keychain can ask the person each time."""
    if account['name'] not in self.tokens:
      self.tokens[account['name']] = secret(account['token'], say) if 'token' in account else secret(account['key'], say, 'key')
    return self.tokens[account['name']]

  def thought(self, at):
    """What this model thought before the reply to the message of the user at this place, and the name that it had. A past that a compaction
    changed has another mark, so no thought ever stands behind words that it was not made from."""
    kept = load(os.path.join(STATE, 'thoughts', os.path.basename(self.marks[at])))
    return kept if isinstance(kept, dict) and isinstance(kept.get('blocks'), list) else {}

  def held(self, name, thought=None, model=None, window=None, since=None):
    """Remember which account and which model cached this conversation and what the model thought, and forget what is too old to serve. The cache counts from `since`, when it was read last."""
    save(self.marks[-1], json.dumps({'name': name, 'model': model, 'window': window}))
    since and os.utime(self.marks[-1], (since, since))
    if thought:
      save(os.path.join(STATE, 'thoughts', os.path.basename(self.marks[-1])), json.dumps(thought))
    swept, old = os.path.join(STATE, 'swept'), glob.glob(os.path.join(STATE, 'held', '*'))
    if time.time() - touched(swept) > 3600:  # a month leaves 45,000 thoughts: to look at each took 2 to 4 s on a busy machine, and the agent waits for the end of this program
      save(swept, '')
      old += glob.glob(os.path.join(STATE, 'thoughts', '*'))
    for one in old:
      try:
        if time.time() - os.path.getmtime(one) > (KEEPS if 'held' in one[len(STATE):] else 30 * 86400):
          os.remove(one)
      except OSError:
        pass  # another ask removed it first

  def park(self, name, why, until, key='all', opens=None):
    with self.changes(name) as known:
      known['until'][key], known['why'], known['asked'], known['tried'] = until, why, time.time(), 0
      known['opens'] = dict(known.get('opens') or {}, **{key: opens})

  def told(self, name, info):
    """Keep what Claude tells of the limits, and park the account when they stop it. Say whether they do."""
    (self.billed.add if info.get('isUsingOverage') else self.billed.discard)(name)
    windows = list((info.get('unifiedWindows') or {}).values())
    with self.changes(name) as known:
      known['resets'] = max([one.get('resetsAt') or 0 for one in windows] or [known['resets']])
      known['windows'] = {kind: [one.get('utilization') or 0, one.get('resetsAt') or 0] for kind, one in (info.get('unifiedWindows') or {}).items()}
    if info.get('status') != 'rejected' and (self.settings['credits'] or not info.get('isUsingOverage')):
      return False
    ends, kind = max(((one.get('resetsAt') or 0, kind) for kind, one in (info.get('unifiedWindows') or {}).items() if one.get('status') == 'rejected'), default=(0, info.get('rateLimitType') or ''))
    end, which = max(info.get('resetsAt') or 0, ends), next((said for start, said in SPANS.items() if kind.startswith(start)), '')
    one_model = re.search('opus|sonnet|haiku|fable', info.get('rateLimitType') or '')
    end = end if end > time.time() else time.time() + (5 if end > time.time() - 60 else 300)  # one that passed while Claude told it, or while the machine slept, holds nobody up
    self.park(name, 'at its %slimit until ' % which + time.strftime('%a %H:%M', time.localtime(end)), min(end, time.time() + AGAIN), self.model if one_model else 'all', end)
    return True

  def environment(self, account, say=None):
    """The environment of Claude Code: no key of the API but that of the account, and a folder of its own, so no setup of the person."""
    ours = {key: value for key, value in os.environ.items() if not key.startswith(('ANTHROPIC_', 'CLAUDE'))}
    ours.update(CLEAN, CLAUDE_CODE_PROMPT_CACHE_TTL='5m', CLAUDE_CONFIG_DIR=self.path(account['name'], 'config'))
    if 'token' in account:
      return dict(ours, CLAUDE_CODE_OAUTH_TOKEN=self.token(account, say))
    if 'key' in account:
      return dict(ours, ANTHROPIC_API_KEY=self.token(account, say))
    return dict(ours, CLAUDE_SECURESTORAGE_CONFIG_DIR=os.path.expanduser(account.get('folder', '')))  # where he signed in

  def learn(self, name, session):
    """A login tells the model the email of the person beside the newest message, and nothing turns that off. Keep these words, so that
    each later ask has them at its start, where the first ask had them. Else no ask would begin as the one before."""
    for path in glob.glob(self.path(name, 'config', 'projects', '*', session + '.jsonl')):
      with open(path) as file:
        rows = file.read().splitlines()
      os.remove(path)
      for row in rows:
        if '"session_context"' in row:  # a kill can tear any other line
          save(self.path(name, 'context.json'), json.dumps(json.loads(row)['attachment']))
