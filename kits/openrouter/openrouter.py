#!/usr/bin/env python3
"""Turns an ask of an agent into a reply of a model of OpenRouter: it reads ask.json and writes JSON lines, text, waits, and done at the end.
A model is named openrouter/<maker>/<model>, and an effort can follow. The maker can be left out when one model alone has that name. The same
turns always give the same bytes, so the host of the model reads them from its cache.

A model that was trained to call tools writes a call even when it was given none, and its host then throws the whole reply away: DeepSeek V4.1
Flash gave a program in 4 of 32 replies as plain text, and in 32 of 32 as the argument of one tool. So each reply is asked as that call.

What the model thought before a program goes back to it with that program, as the host gave it. It stands in a file whose name is the digest
of the model and of all that came before. So a past that a compaction changed finds none, no other model reads it, and a lost file costs no more.

What fails has a class, and its words begin with it. A `limit` waits for its reset. `busy`, `no network` and `hangs` are asked again, later
each time. The others end the ask, and stderr says why: `too long`, `cut` in the middle of the reply, `refused`, and `needs a person`."""
import base64, hashlib, http.client, itertools, json, os, queue, re, subprocess, sys, threading, time, urllib.error, urllib.request

EFFORTS = 'none|minimal|low|medium|high|xhigh|max'
AGAIN = 'limit', 'busy', 'no network', 'hangs'  # what a later try can cure
STATUS = {401: 'needs a person', 402: 'needs a person', 404: 'needs a person', 413: 'too long',
  **dict.fromkeys((408, 409, 425, 429, 500, 502, 503, 504, 520, 522, 524, 529), 'busy')}
LONG = re.compile('context length|context window|too long|too many tokens', re.I)
KEEPS = 300  # how long Claude keeps what it cached, in seconds. No other host says it
STATE = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'furb', 'openrouter.json')
THOUGHTS = os.path.join(os.path.dirname(STATE), 'openrouter')
HEAD = re.compile(r'^#(?=@|(ask|reply)\d|(from|kit) |(turn|past|start|go on)$)', re.M)  # a line in a text that would stand there as its own turn
HINTS = {401: 'OpenRouter refuses the key: ', 402: 'OpenRouter has no credit left, add some at https://openrouter.ai/credits: '}
ENDS = {None: 'the host left before its end', 'length': 'the reply was longer than the model may write', 'content_filter': 'a filter of the host stopped it'}
TOOL = {'type': 'function', 'function': {'name': 'python', 'description': 'Runs your reply, which is one Python program.', 'parameters': {
  'type': 'object', 'properties': {'program': {'type': 'string', 'description': 'The whole program'}}, 'required': ['program']}}}
# The part of a JSON string that can be decoded before the rest arrives: it ends before its quote, a cut escape or half of a pair.
WHOLE = re.compile(r'(?:[^"\\]|\\[^u]|\\u(?![dD][89abAB])[0-9a-fA-F]{4}|\\u[dD][89abAB]..\\u[0-9a-fA-F]{4})*')

# A line that names a snapshot which the program see.py of the kit sight kept. The snapshot goes to the model after its line.
SNAPSHOT = re.compile(r'^\[snapshot ([0-9a-f]{64}\.(?:png|jpeg|gif|webp))\]$', re.M)
SNAPSHOTS = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'furb', 'snapshots')


def say(**line):
  print(json.dumps(line), flush=True)


class Fault(Exception):
  """The class of what went wrong, then why, then when a limit ends, in seconds since the epoch."""


def refusal(status, said, headers):
  """What an error means. A header names the end of a limit, in seconds from now or in milliseconds since the epoch."""
  after, reset = headers.get('Retry-After') or '', headers.get('X-RateLimit-Reset') or ''
  until = time.time() + int(after) if after.isdigit() else int(reset) / 1000 if reset.isdigit() else 0
  kind = 'too long' if LONG.search(said) else 'limit' if until else STATUS.get(status, 'refused')
  return Fault(kind, '%s%s (%s)' % (HINTS.get(status, ''), said.strip()[:500], status), until)


def secret(place):
  """The secret that a setting names. A failure names the place and never the secret."""
  found = os.environ.get(place.get('env', ''), '')
  if 'env' not in place:
    keychain = ['security', 'find-generic-password', '-w', '-s', place.get('keychain', '')]
    words = ['cat', os.path.expanduser(place['file'])] if 'file' in place else keychain
    found = subprocess.run(words, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode()
  if not found.strip():
    raise Fault('needs a person', 'no key of OpenRouter in %s. Make one at https://openrouter.ai/keys' % json.dumps(place))
  return found.strip()


def thoughts(name, ask):
  """For each place in the turns, the file of what this model thought when it replied there. The last is the place of the reply that comes."""
  sofar, made = hashlib.sha256(json.dumps([name, ask['system']]).encode()), []
  for turn in ask['history'] + [None]:
    made.append(os.path.join(THOUGHTS, sofar.hexdigest()[:32]))
    sofar.update(json.dumps(turn).encode())
  return made


def load(path):
  try:
    with open(path) as file:
      return json.load(file)
  except (OSError, ValueError):
    return {}


def save(path, value):
  os.makedirs(os.path.dirname(path), exist_ok=True)
  part = '%s.%d' % (path, os.getpid())
  with open(part, 'w') as file:
    json.dump(value, file)
  os.replace(part, path)


def snapshots(texts):
  """The snapshots that lines of texts name, by name, as base64. A request holds 32 MB, so past 20 MB the oldest 10 MB stay as their lines alone,
  and what was cached changes only then."""
  found, total = {}, 0
  for name in dict.fromkeys(name for text in texts for name in SNAPSHOT.findall(text)):
    try:
      with open(os.path.join(SNAPSHOTS, name), 'rb') as file:
        found[name] = base64.b64encode(file.read()).decode()
    except OSError:
      continue  # it was removed after its days, or no program here ever saw it
    total += len(found[name])
  while total > 20 << 20:
    gone = 0
    while gone < 10 << 20:
      size = len(found.pop(next(iter(found))))
      gone, total = gone + size, total - size
  return found


def messages(ask, calls, places=(), sight=True):
  """The system text, then the turns, with what stands together in one message. A reply or a crafted one is of the model, as text or as a call,
  with what it thought before it. A snapshot stands after the text that names it, and in a message of its own after a result, which takes text alone."""
  whose = lambda turn: 'assistant' if turn[0].startswith(('reply', 'first_programs')) else 'user'
  made, more = [{'role': 'system', 'content': ask['system']}] * bool(ask['system']), whose(ask['history'][-1]) == 'assistant'
  at, seen = 0, snapshots(text for name, text in ask['history'] if whose([name]) == 'user') if sight else {}
  for role, history in itertools.groupby(ask['history'] + [['go on', '']] * more, whose):
    history = [*history]
    text = '\n\n'.join((text.strip() and text or 'pass') if role == 'assistant' else '#%s\n%s' % (name, HEAD.sub(' #', text)) for name, text in history)
    looks = [one for name in SNAPSHOT.findall(text) * (role == 'user') if name in seen for one in (
      {'type': 'text', 'text': '[snapshot %s]' % name}, {'type': 'snapshot_url', 'snapshot_url': {'url': 'data:snapshot/%s;base64,%s' % (name.split('.')[1], seen[name])}})]
    kept, at = load(places[at]) if places and role == 'assistant' else {}, at + len(history)
    if calls and role == 'assistant':
      call = {'id': kept.get('id') or 'call_%d' % len(made), 'type': 'function', 'function': {'name': 'python', 'arguments': json.dumps({'program': text})}}
      made.append({'role': role, 'content': None, 'tool_calls': [call]})
    elif calls and made and made[-1]['role'] == 'assistant':
      made.append({'role': 'tool', 'tool_call_id': made[-1]['tool_calls'][0]['id'], 'content': text})
      made += [{'role': role, 'content': looks}] * bool(looks)
    else:
      made.append({'role': role, 'content': [{'type': 'text', 'text': text}] + looks if looks else text})
    if kept:
      made[-1]['reasoning_details'] = kept['details']
  return made


# Results come from the world alone, and furb has no tools. A model that writes on past its program makes both up, so its reply ends there.
MADE_UP = re.compile(r'^(?:(#(?:reply|first_programs)\d+)|#(?:(?:from )?(?:bash|read|write|files|ask|reply|first_programs|command)\d+|turn|go on)|</?(?:antml:)?(?:function|tool)_(?:result|output)s?\b.*|(<(?:antml:)?invoke name="(?!python).*))$', re.M)
# A comment, or a text of a program. The second group of a long one is empty when it is still open.
TEXTS = re.compile(r'''#[^\n]*|("""|\'\'\')(?:\\.|(?!\1).)*(\1|\Z)|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*\'''', re.S)


def ends(text, seen):
  """Where a reply goes on with what a model can only make up, and what stands in its place. A line inside a text of the program is no such place."""
  for m in MADE_UP.finditer(text, seen):
    began = not text[:m.start()].strip()
    if began and m[1] or any(one[1] and not one[2] for one in TEXTS.finditer(text, 0, m.start())):
      continue
    if m[2]:
      return m.start(), "raise Refused('This reply began to call a tool, and you have none: write Python, such as await bash(command)')\n"
    return m.start(), "raise Refused('This reply began with a result, which the world alone gives: write a program')\n" if began else '# furb ended this reply here: results come from the world alone\n'
  return len(text), ''


class Reply:
  """The program as it comes, with no fence around it. It is over before what a model can only make up."""
  kept, sent, fenced, text, over, index, raw, opened = '', False, False, '', False, 0, '', False

  def call(self, index, piece):
    """Take a piece of the argument of a call. A second call goes on in the same program."""
    if index != self.index:
      self.index, self.raw, self.opened = index, '', False
      self.add('\n')
    self.raw += piece
    if not self.opened:
      self.raw, self.opened = re.subn(r'\A\s*\{\s*"program"\s*:\s*"', '', self.raw)
    part = WHOLE.match(self.raw).group() if self.opened else ''
    self.raw = self.raw[len(part):]
    self.add(json.loads('"%s"' % part, strict=False))

  def add(self, text, last=False):
    if self.over:
      return
    self.kept += text
    if not self.sent and not self.fenced:
      if not last and re.fullmatch(r'\s*(`{0,2}|```[^\n]*)', self.kept):
        return  # it may still become the line that opens a fence
      self.kept, self.fenced = re.subn(r'\A\s*```[^\n]*\n', '', self.kept)
    end = re.search(r'\n?`{0,3}\s*\Z', self.kept).start() if self.fenced else len(self.kept)
    whole, self.kept = self.text + self.kept[:end], self.kept[end:]
    whole += self.kept if last and self.kept.strip() != '```' else ''
    line = whole.rfind('\n') + 1
    if whole[line:line + 1] in ('#', '<') and not last:
      whole, self.kept = whole[:line], whole[line:] + self.kept  # it is judged once it is whole
    at, instead = ends(whole, len(self.text))
    piece, self.over = whole[len(self.text):at] + instead, bool(instead)
    if piece:
      self.sent, self.text = True, self.text + piece
      say(text=piece)


def joined(blocks, piece):
  """Take a piece of what the model thought. A stream cuts a text, and its signature comes with the last piece."""
  last, key = blocks[-1] if blocks else {}, {'reasoning.text': 'text', 'reasoning.summary': 'summary'}.get(piece.get('type'))
  if not key or (last.get('type'), last.get('index')) != (piece['type'], piece.get('index')) or last.get('signature'):
    return blocks.append(dict(piece))
  last.update({one: value for one, value in piece.items() if value is not None}, **{key: (last.get(key) or '') + (piece.get(key) or '')})


def listen(request, calls, quiet, stall):
  """Say one reply as it comes, and give what it used and what the model thought. A comment of OpenRouter only says that the host has not begun."""
  box, reply, used, why, heard, told, beside, thought = queue.Queue(), Reply(), {}, None, time.time(), None, '', {'details': []}

  def pump():
    try:
      for line in urllib.request.urlopen(request, timeout=stall + 60):
        line.startswith(b'data:') and box.put(line[5:].strip())
      box.put(b'[DONE]')
    except Exception as no:
      box.put(no)
  threading.Thread(target=pump, daemon=True).start()
  while True:
    try:
      line = box.get(timeout=max(0.01, heard + (stall if told == 'quiet' else quiet) - time.time()))
    except queue.Empty:
      if told == 'quiet':
        raise Fault('cut' if reply.sent else 'hangs', 'the model said nothing for %d seconds' % stall)
      told = 'quiet'
      say(waits='The model has said nothing for %d seconds. It is asked again then' % quiet, until=heard + stall)
      continue
    if isinstance(line, Exception):
      raise Fault('cut', ENDS[None]) if reply.sent else line
    if line == b'[DONE]':
      break
    heard, event = time.time(), json.loads(line)
    if event.get('error'):
      no = refusal(event['error'].get('code'), str(event['error'].get('message')), {})
      raise Fault('cut', no.args[1]) if reply.sent else no
    used = event.get('usage') or used
    for choice in event.get('choices') or []:
      delta, why = choice.get('delta') or {}, choice.get('finish_reason') or why
      for one in delta.get('reasoning_details') or []:
        joined(thought['details'], one)
      for call in delta.get('tool_calls') or []:
        thought.setdefault('id', call.get('id'))
        reply.call(call.get('index') or 0, call['function'].get('arguments') or '')
      if calls:
        beside += delta.get('content') or ''  # what stands beside a call is no program, and it is one when no call comes
      else:
        reply.add(delta.get('content') or '')
      if (delta.get('reasoning') or delta.get('reasoning_details')) and told != 'thinks':
        told = 'thinks'
        say(waits='The model thinks', until=None)
    if reply.over:  # what it used stays unknown, since OpenRouter says that at the end alone
      why = 'stop'
      break
  reply.add('' if reply.sent else beside, last=True)
  if why not in ('stop', 'tool_calls'):
    raise Fault('cut' if reply.sent else 'busy' if why in (None, 'error') else 'refused', ENDS.get(why, 'the reply stopped: %s' % why))
  tokens, out, parts = used.get('prompt_tokens') or 0, used.get('completion_tokens') or 0, used.get('prompt_tokens_details') or {}
  read, written = parts.get('cached_tokens') or 0, parts.get('cache_write_tokens') or 0
  return {'used': tokens + out, 'read': read, 'written': written, 'new': tokens - read - written, 'out': out}, thought


def known(url, heads):
  """The models of OpenRouter with the window of each, as they were at most a day ago."""
  if os.path.exists(STATE) and time.time() - os.path.getmtime(STATE) < 86400 and load(STATE):
    return load(STATE)
  with urllib.request.urlopen(urllib.request.Request(url + '/models', headers=heads), timeout=60) as answer:
    models = {one['id']: one.get('context_length') for one in json.load(answer)['data']}
  save(STATE, models)
  for one in os.scandir(THOUGHTS) if os.path.isdir(THOUGHTS) else ():  # once a day, what a month did not renew goes
    if time.time() - one.stat().st_mtime > 30 * 86400:
      os.remove(one.path)
  return models


def window(name, url, heads):
  """How much the model reads at most. A reply that came stands without it."""
  try:
    models = known(url, heads)
    return models.get(name) or models.get(name.partition(':')[0])
  except (OSError, http.client.HTTPException, ValueError, KeyError):
    return None


def attempt(ask, settings):
  """Ask once. The name of the agent and its first turn keep a conversation on the host that holds its cache."""
  url = (os.environ.get('OPENROUTER_BASE_URL') or settings['url']).rstrip('/')
  heads = {'Authorization': 'Bearer ' + secret(settings['key']), 'Content-Type': 'application/json', 'X-Title': 'furb'}
  name, effort = re.fullmatch(r'[^/]+/(.+?)(?:/(%s))?' % EFFORTS, ask['model']).groups()
  if '/' not in name:
    found = [one for one in known(url, heads) if one.split('/')[-1] == name]
    if len(found) != 1:
      raise Fault('needs a person', '%s names %s of OpenRouter. Write openrouter/<maker>/<model>' % (name, ', '.join(found) or 'no model'))
    name = found[0]
  claude = name.startswith('anthropic/')  # it writes a program as text, and refuses a forced call while it thinks
  calls, places, sight = not claude, thoughts(name, ask), True
  mine = places[-1]
  while True:
    body = {'model': name, 'messages': messages(ask, calls, places, sight), 'stream': True, 'usage': {'include': True}, 'reasoning': effort and {'effort': effort},
      'tools': calls and [TOOL], 'tool_choice': calls and {'type': 'function', 'function': {'name': 'python'}},
      'provider': settings['hosts'] and {'order': settings['hosts'], 'allow_fallbacks': False}, 'cache_control': claude and {'type': 'ephemeral'},
      'session_id': hashlib.sha256(json.dumps([ask.get('agent'), ask['system'], ask['history'][:1]]).encode()).hexdigest()}
    body = json.dumps({key: value for key, value in body.items() if value}).encode()
    try:
      used, thought = listen(urllib.request.Request(url + '/chat/completions', body, heads), calls, settings['quiet'], settings['stall'])
      if thought['details']:
        save(mine, thought)
      return dict(used, window=window(name, url, heads), keeps=KEEPS if claude else None)
    except urllib.error.HTTPError as no:
      said = no.read().decode(errors='replace')
      if places and no.code == 400 and re.search('reasoning|thinking|signature|thought', said):
        places = ()  # a host that does not take back what it gave is asked without it
      elif sight and no.code in (400, 404, 422) and 'snapshot' in said:
        sight = False  # the model takes no snapshot, and it reads the name and the size of each
      elif calls and no.code in (400, 404, 422) and 'tool' in said:
        calls = False  # the model takes no tool, and it is asked for text
      else:
        raise refusal(no.code, said, no.headers)


def main():
  ask = json.load(open('ask.json'))
  given = {'key': {'env': 'OPENROUTER_API_KEY'}, 'url': 'https://openrouter.ai/api/v1', 'hosts': [], 'quiet': 30, 'stall': 600}
  for tries in itertools.count(1):
    try:
      return say(done=attempt(ask, dict(given, **ask.get('settings') or {})))
    except urllib.error.HTTPError as no:
      kind, why, until = refusal(no.code, no.read().decode(errors='replace'), no.headers).args
    except (OSError, http.client.HTTPException) as no:
      kind, why, until = 'no network', 'OpenRouter cannot be reached (%s)' % (getattr(no, 'reason', None) or no), 0
    except Fault as no:
      kind, why, until = (*no.args, 0)[:3]
    if kind not in AGAIN:
      sys.exit('%s: %s' % (kind, why))
    until = max(until, time.time() + min(60, 2 ** tries))
    say(waits='%s: %s. It is asked again then' % (kind, why), until=until)
    while time.time() < until:  # the clock of the wall also passes while the machine sleeps
      time.sleep(min(20, max(0.05, until - time.time())))


main()
