"""The accounts of Claude: which one serves an ask, what is known of its limits, and how Claude Code runs as it."""
import glob, hashlib, json, os, re, subprocess, time

KEEPS = 300  # how long Claude keeps what it cached, in seconds. An hour costs 2 times the input at each write, and this 1.25 times
SIGNED_OUT = 'signed out'
AGAIN = 1800  # an account at its limit is tried again after so long, since a limit can be lifted before its reset
STATE = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'furb', 'claude')
# Nothing of the person's own setup, no other model and no change of the past may enter the ask.
CLEAN = dict.fromkeys('''CLAUDE_CODE_DISABLE_AUTO_MEMORY CLAUDE_CODE_DISABLE_FILE_MENTIONS CLAUDE_CODE_DISABLE_ATTACHMENTS
  CLAUDE_CODE_DISABLE_CLAUDE_MDS CLAUDE_CODE_DISABLE_ENVIRONMENT_INFO CLAUDE_CODE_DISABLE_BUNDLED_SKILLS CLAUDE_CODE_DISABLE_CURRENT_DATE
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC CLAUDE_CODE_DISABLE_NONSTREAMING_FALLBACK CLAUDE_CODE_NO_MODEL_FALLBACK
  CLAUDE_CODE_DISABLE_REFUSAL_FALLBACK DISABLE_COMPACT DISABLE_AUTO_COMPACT DISABLE_AUTOUPDATER'''.split(), '1')


class Fault(Exception):
  """Why a try gave no whole reply. Its kind says what follows. After `limit` and `signed out` another account may serve, after `busy`,
  `no network`, `hangs` and `cut` it is asked again, and after `odd` a few times. `too long`, `refused` and `needs a person` end the ask."""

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


def load(path, other=None):
  try:
    with open(path) as file:
      return json.load(file)
  except (OSError, ValueError):
    return other


def secret(place):
  """The secret that a setting names. A failure names the place, never the secret."""
  (kind, name), found = next(iter(place.items())), ''
  if kind == 'env':
    found = os.environ.get(name, '')
  elif kind == 'keychain':
    found = subprocess.run(['security', 'find-generic-password', '-w', '-s', name], stdout=subprocess.PIPE).stdout.decode()
  elif os.path.exists(os.path.expanduser(name)):
    with open(os.path.expanduser(name)) as file:
      found = file.read()
  if not found.strip():
    raise Fault(SIGNED_OUT, 'no token in %s %s' % (kind, name))
  return found.strip()


class Accounts:
  """Which account serves. What is known of each stands in files that every ask of this person reads."""

  def __init__(self, model, settings, system, said):
    self.model, self.settings, self.all = model, settings, settings['accounts'] or [{'name': 'login'}]
    self.out = {}  # which account is signed out here, as [times, until, why]. Another ask can read the login that this one cannot
    self.billed = set()  # the accounts that answer with credits, which the person pays beside his subscription
    self.marks, sofar = [], hashlib.sha256(json.dumps([model, system]).encode())
    for role, text in said:
      sofar.update(json.dumps([role, text]).encode())
      self.marks += [os.path.join(STATE, 'held', sofar.hexdigest()[:32])] * (role == 'user')

  def path(self, name, *more):
    return os.path.join(STATE, 'accounts', re.sub(r'\W', '_', name), *more)

  def limits(self, name):
    return load(self.path(name, 'limits.json'), {'resets': 0, 'until': {}, 'why': ''})

  def until(self, name):
    """When the account serves this model again. A past time means that it serves now."""
    ends = self.limits(name)['until']
    return max(ends.get('all', 0), ends.get(self.model, 0), self.out.get(name, (0, 0))[1])

  def why(self, name):
    """Why the account does not serve now."""
    return self.out[name][2] if name in self.out else self.limits(name)['why']

  def signed_out(self, name, why):
    """No other ask hears of it. One process that could not reach the login stopped each session of the machine for a minute at a time."""
    times = self.out.get(name, (0,))[0] + 1
    self.out[name] = times, time.time() + min(600, 2 ** times), '%s (%s): run `claude setup-token` or `claude /login`' % (SIGNED_OUT, why)

  def lost(self):
    """Whether each account said four times, over 14 seconds, that it is signed out, so that only a person can help."""
    return all(self.out.get(one['name'], (0,))[0] > 3 for one in self.all)

  def pick(self):
    """The account whose cache holds the most of this conversation, else the first in the order of the settings, else none."""
    free = [one for one in self.all if self.until(one['name']) <= time.time()]
    if self.settings['order'] == 'reset':
      free.sort(key=lambda one: self.limits(one['name'])['resets'])
    warm = [load(mark) for mark in reversed(self.marks) if os.path.exists(mark) and time.time() - os.path.getmtime(mark) < KEEPS]
    return min(free, key=lambda one: warm.index(one['name']) if one['name'] in warm else len(warm), default=None)

  def thought(self, at):
    """What this model thought before the reply to the message of the user at this place, and the name that it had. A past that a compaction
    changed has another mark, so no thought ever stands behind words that it was not made from."""
    return load(os.path.join(STATE, 'thoughts', os.path.basename(self.marks[at])), {})

  def held(self, name, thought=None):
    """Remember which account cached this conversation and what the model thought, and forget what is too old to serve."""
    save(self.marks[-1], json.dumps(name))
    if thought:
      save(os.path.join(STATE, 'thoughts', os.path.basename(self.marks[-1])), json.dumps(thought))
    for one in glob.glob(os.path.join(STATE, 'held', '*')) + glob.glob(os.path.join(STATE, 'thoughts', '*')):
      try:
        if time.time() - os.path.getmtime(one) > (KEEPS if 'held' in one[len(STATE):] else 30 * 86400):
          os.remove(one)
      except OSError:
        pass  # another ask removed it first

  def park(self, name, why, until, key='all'):
    known = self.limits(name)
    known['until'][key], known['why'] = until, why
    save(self.path(name, 'limits.json'), json.dumps(known))

  def told(self, name, info):
    """Keep what Claude tells of the limits, and park the account when they stop it. Say whether they do."""
    (self.billed.add if info.get('isUsingOverage') else self.billed.discard)(name)
    windows, known = list((info.get('unifiedWindows') or {}).values()), self.limits(name)
    known['resets'] = max([one.get('resetsAt') or 0 for one in windows] or [known['resets']])
    known['windows'] = {kind: [one.get('utilization') or 0, one.get('resetsAt') or 0] for kind, one in (info.get('unifiedWindows') or {}).items()}
    save(self.path(name, 'limits.json'), json.dumps(known))
    if info.get('status') != 'rejected' and (self.settings['credits'] or not info.get('isUsingOverage')):
      return False
    end = max([info.get('resetsAt') or 0] + [one.get('resetsAt') or 0 for one in windows if one.get('status') == 'rejected'])
    one_model = re.search('opus|sonnet|haiku|fable', info.get('rateLimitType') or '')
    end = end if end > time.time() else time.time() + 300
    self.park(name, 'at its limit until ' + time.strftime('%a %H:%M', time.localtime(end)), min(end, time.time() + AGAIN), self.model if one_model else 'all')
    return True

  def environment(self, account):
    """The environment of Claude Code: no key of the API, and a folder of its own, so no setup of the person."""
    ours = {key: value for key, value in os.environ.items() if not key.startswith(('ANTHROPIC_', 'CLAUDE'))}
    ours.update(CLEAN, CLAUDE_CODE_PROMPT_CACHE_TTL='5m', CLAUDE_CONFIG_DIR=self.path(account['name'], 'config'))
    if 'token' in account:
      return dict(ours, CLAUDE_CODE_OAUTH_TOKEN=secret(account['token']))
    return dict(ours, CLAUDE_SECURESTORAGE_CONFIG_DIR=os.path.expanduser(account.get('folder', '')))  # where he signed in

  def learn(self, name, session):
    """A login tells the model the email of the person beside the newest message, and nothing turns that off. Keep these words, so that
    each later ask has them at its start, where the first ask had them. Else no ask would begin as the one before."""
    for path in glob.glob(self.path(name, 'config', 'projects', '*', session + '.jsonl')):
      with open(path) as file:
        for row in map(json.loads, file):
          if (row.get('attachment') or {}).get('type') == 'session_context':
            save(self.path(name, 'context.json'), json.dumps(row['attachment']))
      os.remove(path)
