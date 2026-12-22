#!/usr/bin/env python3
"""Turns an ask of a mind into a reply of Claude, through Claude Code and the subscription of the person.

It reads ask.json in its folder and writes JSON lines: text, waits, and done at the end. Each ask is a new process of Claude Code, which
resumes a conversation that stands in this folder. The same turns always give the same bytes, so Claude reads them from its cache.
"""
import hashlib, json, os, queue, re, subprocess, sys, threading, time, uuid

HOUR = 3600  # how long Claude keeps what it cached
POLL = 300  # the wait for a limit that names no end
STATE = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'furb', 'claude')
# Nothing of the person's own setup, and no change of the past, may enter the ask.
CLEAN = dict.fromkeys('''CLAUDE_CODE_DISABLE_AUTO_MEMORY CLAUDE_CODE_DISABLE_FILE_MENTIONS CLAUDE_CODE_DISABLE_ATTACHMENTS
  CLAUDE_CODE_DISABLE_CLAUDE_MDS CLAUDE_CODE_DISABLE_ENVIRONMENT_INFO CLAUDE_CODE_DISABLE_BUNDLED_SKILLS
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC CLAUDE_CODE_DISABLE_CURRENT_DATE CLAUDE_CODE_NO_MODEL_FALLBACK CLAUDE_CODE_DISABLE_REFUSAL_FALLBACK
  CLAUDE_CODE_DISABLE_NONSTREAMING_FALLBACK DISABLE_COMPACT DISABLE_AUTO_COMPACT DISABLE_AUTOUPDATER'''.split(), '1')
CLEAN['CLAUDE_CODE_PROMPT_CACHE_TTL'] = '1h'
FLAGS = '''-p --verbose --input-format stream-json --output-format stream-json --include-partial-messages --no-session-persistence
  --system-prompt-file system.md --system-prompt-snapshot off --strict-mcp-config --disable-slash-commands'''.split()
SIGNED_OUT = re.compile('run /login|not logged in|invalid api key|oauth token|authentication_error|invalid bearer', re.I)
PASSES = re.compile('connect|network|socket|fetch failed|timed? ?out|ENOTFOUND|ECONN|overloaded|internal server error|unavailable', re.I)


def say(**line):
  print(json.dumps(line), flush=True)


def wait(why, until):
  """Say why nothing comes, then wait for a moment on the clock of the wall, which also passes while the machine sleeps."""
  say(waits=why, until=until)
  while time.time() < until:
    time.sleep(min(20, max(0.05, until - time.time())))


def save(path, text):
  """Write a file whole or not at all, for this person alone."""
  os.makedirs(os.path.dirname(path) or '.', mode=0o700, exist_ok=True)
  part = '%s.%d' % (path, os.getpid())
  with open(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as file:
    file.write(text)
  os.replace(part, path)


def messages(turns):
  """The turns as [role, text] by turns of the person and of the model. A message is one block, so the cache finds its end again."""
  made = []
  for name, text in turns:
    role = 'assistant' if name.startswith(('reply', 'craft')) else 'user'
    text = (text.strip() and text or 'pass') if role == 'assistant' else '#%s\n%s' % (name, text)
    if made and made[-1][0] == role:
      made[-1][1] += '\n\n' + text
    else:
      made.append([role, text])
  if not made or made[0][0] == 'assistant':
    made.insert(0, ['user', '#start'])
  return made + [['user', '#go on']] * (made[-1][0] == 'assistant')


def hand_over(ask, said):
  """Write what Claude Code reads: the system text, the past as a conversation that it resumes, and the last message."""
  save('system.md', ask['system'] or ' ')
  past, parent = [], None
  for at, (role, text) in enumerate(said[:-1]):
    one = str(uuid.UUID(int=at + 1))
    message = {'role': role, 'content': [{'type': 'text', 'text': text}]}
    if role == 'assistant':
      message['model'] = ask['model'].split('/')[0]
    past.append({'type': role, 'uuid': one, 'parentUuid': parent, 'sessionId': str(uuid.UUID(int=0)), 'isSidechain': False, 'userType': 'external',
      'cwd': '/', 'timestamp': '2026-01-01T00:00:00.000Z', 'message': message})
    parent = one
  save('past.jsonl', ''.join(json.dumps(one) + '\n' for one in past))
  # Claude Code can add a line of its own after the last message, so the message carries its own mark for the cache.
  last = {'type': 'text', 'text': said[-1][1], 'cache_control': {'type': 'ephemeral', 'ttl': '1h'}}
  save('last.jsonl', json.dumps({'type': 'user', 'message': {'role': 'user', 'content': [last]}, 'client_composed': True}) + '\n')
  return ['--resume', os.path.abspath('past.jsonl')] if past else []


class Accounts:
  """Which account serves. What is known of the limits stands in files that each ask of this person reads."""

  def __init__(self, ask, said):
    self.model, self.settings = ask['model'].split('/')[0], ask['settings']
    self.all = self.settings['accounts'] or [{'name': ''}]
    self.marks, sofar = [], hashlib.sha256(json.dumps([self.model, ask['system']]).encode())
    for role, text in said:
      sofar.update(json.dumps([role, text]).encode())
      if role == 'user':
        self.marks.append(os.path.join(STATE, 'held', sofar.hexdigest()[:32]))

  def path(self, name):
    return os.path.join(STATE, 'limits', re.sub(r'\W', '_', name or 'login') + '.json')

  def limits(self, name):
    try:
      with open(self.path(name)) as file:
        return json.load(file)
    except (OSError, ValueError):
      return {'windows': {}, 'until': {}, 'why': ''}

  def until(self, name):
    """When the account serves this model again, or 0 when it serves now."""
    ends = self.limits(name)['until']
    end = max(ends.get('all', 0), ends.get(self.model, 0))
    return end if end > time.time() else 0

  def pick(self):
    """The account that holds this conversation in its cache, else the first in the order of the settings. None when each one is at its limit."""
    free = [one for one in self.all if not self.until(one['name'])]
    for mark in reversed(self.marks):
      try:
        with open(mark) as file:
          held = file.read() if time.time() - os.path.getmtime(mark) < HOUR else None
      except OSError:
        continue
      for one in free:
        if one['name'] == held:
          return one
    if self.settings['order'] == 'reset':
      free.sort(key=lambda one: max([end or 0 for end in self.limits(one['name'])['windows'].values() if (end or 0) > time.time()] or [0]))
    return free[0] if free else None

  def held(self, name):
    save(self.marks[-1], name)
    folder = os.path.dirname(self.marks[-1])
    for one in os.listdir(folder):
      try:
        time.time() - os.path.getmtime(os.path.join(folder, one)) > HOUR and os.remove(os.path.join(folder, one))
      except OSError:
        pass  # another ask removed it

  def told(self, name, info):
    """Keep what Claude tells of the limits. Give the end of the limit that stops the account now, or 0."""
    windows = info.get('unifiedWindows') or {}
    known = self.limits(name)
    known['windows'] = {key: one.get('resetsAt') for key, one in windows.items()} or known['windows']
    paid = info.get('isUsingOverage') and not self.settings['credits']
    end = 0
    if info.get('status') == 'rejected' or paid:
      ends = [info.get('resetsAt')] + [one.get('resetsAt') for one in windows.values() if one.get('status') == 'rejected']
      end = max([one for one in ends if one and one > time.time()] or [time.time() + POLL])
      one_model = re.search('opus|sonnet|haiku|fable', info.get('rateLimitType') or '')
      known['until'][self.model if one_model else 'all'] = end
    save(self.path(name), json.dumps(known))
    return end

  def environment(self, account):
    """The environment of Claude Code for an account, with no key of the API. A token goes there alone, never in a file or a message."""
    ours = {key: value for key, value in os.environ.items() if not key.startswith(('ANTHROPIC_', 'CLAUDE'))}
    ours.update(CLEAN)
    if 'folder' in account:
      ours['CLAUDE_CONFIG_DIR'] = os.path.expanduser(account['folder'])
    elif 'token' in account:
      ours['CLAUDE_CONFIG_DIR'] = os.path.join(STATE, 'config')  # its own, since a login there would tell the model an email
      ours['CLAUDE_CODE_OAUTH_TOKEN'] = secret(account['token'])
    else:
      ours.update({key: os.environ[key] for key in ('CLAUDE_CONFIG_DIR', 'CLAUDE_CODE_OAUTH_TOKEN') if key in os.environ})
    return ours


def secret(place):
  """The secret that a setting names. A failure names the place and never the secret."""
  try:
    if 'file' in place:
      with open(os.path.expanduser(place['file'])) as file:
        found = file.read()
    elif 'env' in place:
      found = os.environ.get(place['env'], '')
    else:
      found = subprocess.run(['security', 'find-generic-password', '-w', '-s', place['keychain']], stdout=subprocess.PIPE, check=True).stdout.decode()
  except (OSError, subprocess.CalledProcessError):
    found = ''
  if not found.strip():
    raise Fault('login', 'no token in %s' % json.dumps(place))
  return found.strip()


class Fault(Exception):
  """Why a try gave no whole reply: login, limit, passes or ends."""

  def __init__(self, kind, why, until=0):
    super().__init__(why)
    self.kind, self.until = kind, until


class Reply:
  """The text of the reply as it comes, with no fence around it."""

  def __init__(self):
    self.kept, self.sent, self.fenced = '', False, False

  def add(self, text, last=False):
    self.kept += text
    if not self.sent and not last and re.fullmatch(r'\s*(`{0,2}|```[^\n]*)', self.kept):
      return  # it may still become the line that opens a fence
    if not self.sent:
      self.kept, count = re.subn(r'\A\s*```[^\n]*\n', '', self.kept)
      self.fenced = bool(count)
    end = re.search(r'\n?`{0,3}\s*\Z', self.kept).start() if self.fenced else len(self.kept)
    piece, self.kept = self.kept[:end], self.kept[end:]
    if last and self.kept.strip() != '```':
      piece += self.kept
    if piece:
      self.sent = True
      say(text=piece)


def listen(child, ask, tell):
  """Say the reply of one process as it comes, and give what it used."""
  box, reply, used, window, ended = queue.Queue(), Reply(), {}, None, False

  def pump():
    for line in child.stdout:
      box.put(line)
    box.put(None)
  threading.Thread(target=pump, daemon=True).start()
  silent = 0
  while True:
    step = 5 if ended else ask['settings']['stall'] - silent if silent else ask['settings']['quiet']
    try:
      line = box.get(timeout=step)
    except queue.Empty:
      if ended:
        break
      silent += step
      if silent >= ask['settings']['stall']:
        raise Fault('ends' if reply.sent else 'passes', 'Claude said nothing for %d seconds' % silent)
      say(waits='Claude has said nothing for %d seconds. It is asked again then' % silent, until=time.time() + ask['settings']['stall'] - silent)
      continue
    silent = 0
    if line is None:
      break
    try:
      event = json.loads(line)
    except ValueError:
      continue
    kind = event.get('type')
    if kind == 'rate_limit_event':
      end = tell(event.get('rate_limit_info') or {})
      if end and not reply.sent:
        raise Fault('limit', 'at its limit', end)
    elif kind == 'system' and event.get('subtype') == 'api_retry':
      say(waits='Claude cannot be reached (%s). Claude Code tries again' % (event.get('error') or event.get('error_status') or 'no answer'),
        until=time.time() + (event.get('retry_delay_ms') or 0) / 1000)
    elif kind == 'result':
      window = max([one.get('contextWindow') or 0 for one in (event.get('modelUsage') or {}).values()] or [0]) or None
      if event.get('is_error') and not ended:
        raise fault(str(event.get('result') or event.get('errors') or event.get('subtype')), event.get('api_error_status'))
      break
    elif kind == 'stream_event':
      event = event['event']
      kind = event['type']
      if kind == 'message_start':
        if reply.sent:
          raise Fault('ends', 'the reply was cut, and what came next was another one')
        used = dict(event['message'].get('usage') or {})
      elif kind == 'content_block_start' and 'thinking' in event['content_block']['type']:
        say(waits='Claude thinks', until=None)
      elif kind == 'content_block_delta' and event['delta']['type'] == 'text_delta':
        reply.add(event['delta']['text'])
      elif kind == 'message_delta':
        used.update({key: value for key, value in (event.get('usage') or {}).items() if value})
        why = event['delta'].get('stop_reason')
        if why not in ('end_turn', 'stop_sequence'):
          reply.add('', last=True)
          raise Fault('ends', {'max_tokens': 'the reply was longer than Claude may write', 'refusal': 'a safety check of Claude stopped the reply'}
            .get(why, 'the reply stopped: %s' % why))
        ended = True
  if not ended:
    with open('claude.err') as file:
      said = file.read().strip()[-500:]
    if reply.sent:
      raise Fault('ends', 'the reply was cut: Claude Code stopped. ' + said)
    raise fault(said or 'Claude Code stopped with no word', None)
  reply.add('', last=True)
  read, written, new, out = (used.get(key) or 0 for key in ('cache_read_input_tokens', 'cache_creation_input_tokens', 'input_tokens', 'output_tokens'))
  return {'used': read + written + new + out, 'read': read, 'written': written, 'new': new, 'out': out, 'window': window}


def fault(said, status):
  """What an error of Claude Code means. Its words are all that it gives."""
  low = said.lower()
  if 'usage limit' in low or 'limit' in low and 'resets' in low:
    return Fault('limit', 'at its limit', time.time() + POLL)
  if status in (401, 403) or SIGNED_OUT.search(said):
    return Fault('login', said)
  return Fault('passes' if status in (408, 429, 500, 502, 503, 504, 529) or PASSES.search(said) else 'ends', said)


def main():
  with open('ask.json') as file:
    ask = json.load(file)
  given = {'command': ['claude'], 'accounts': [], 'order': 'reset', 'credits': False, 'quiet': 30, 'stall': 600}
  ask['settings'] = dict(given, **ask.get('settings') or {})
  said = messages(ask['turns'])
  accounts = Accounts(ask, said)
  model, _, effort = ask['model'].partition('/')
  words = ask['settings']['command'] + FLAGS + ['--model', model, '--tools', '', '--setting-sources', ''] + ['--effort', effort] * bool(effort)
  words += hand_over(ask, said)
  tries, before = 0, None
  while True:
    account = accounts.pick()
    if account is None:
      ends = {one['name']: accounts.until(one['name']) for one in accounts.all}
      name = min(ends, key=ends.get)
      wait('Each account of Claude is at its limit. %s comes back first' % (name or 'Yours'), ends[name])
      continue
    name = account['name']
    if before is not None and before != name:
      say(waits='The account %s goes on in place of %s' % (name, before), until=None)
    before, child = name, None
    try:
      with open('last.jsonl') as last, open('claude.err', 'w') as err:
        child = subprocess.Popen(words, stdin=last, stdout=subprocess.PIPE, stderr=err, env=accounts.environment(account))
      done = listen(child, ask, lambda info: accounts.told(name, info))
      accounts.held(name)
      return say(done=done)
    except OSError as no:
      problem = Fault('passes' if tries < 5 else 'ends', 'the program %s does not start: %s' % (words[0], no.strerror))
    except Fault as no:
      problem = no
    finally:
      child and child.poll() is None and child.kill()
    if problem.kind == 'ends':
      sys.exit(str(problem))
    if problem.kind == 'passes':
      tries += 1
      wait('No reply yet: %s. It is asked again' % problem, time.time() + min(60, 2 ** tries))
      continue
    known = accounts.limits(name)
    known['until']['all'] = max(accounts.until(name), problem.until, time.time() + 60)
    save(accounts.path(name), json.dumps(known))
    if problem.kind == 'login':
      say(waits='The account %s is signed out: %s. Sign it in with `claude setup-token`' % (name or 'of Claude Code', problem), until=time.time() + 60)


if __name__ == '__main__':
  main()
