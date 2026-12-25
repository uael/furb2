#!/usr/bin/env python3
"""Turns an ask of an agent into a reply of Claude, through Claude Code and the subscription of the person, or his key of the API.

It reads ask.json in its folder and writes JSON lines: text, waits, and done at the end. Each ask is a new process of Claude Code, which
resumes a conversation that stands in this folder. The same turns always give the same bytes, so Claude reads them from its cache.

What fails has a class, and its words begin with it. A `limit` waits for its reset. `busy`, `no network` and `hangs` are asked again, later
each time, and so is a reply that was `cut` in the middle, whose text a line with `again` takes back. `signed out` is asked again four times,
and an account that Claude itself shut is left alone for a day. The others end the ask, and stderr says why: `too long`, `too much`, `refused`, and `needs a person`.
"""
import base64, contextlib, fnmatch, hashlib, json, os, queue, re, socket, subprocess, sys, tempfile, threading, time, uuid
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True  # the folder of a kit holds only what its author wrote
from accounts import API_KEY, KEEPS, KEY, LOCKED, SHUT, SIGNED_OUT, STATE, Accounts, Beside, Fault, called, load, save, signs, tidy, touched

FLAGS = '''-p --verbose --input-format stream-json --output-format stream-json --include-partial-messages --strict-mcp-config
  --system-prompt-file system.md --system-prompt-snapshot off --disable-slash-commands --setting-sources= --tools='''.split()
# What the words of Claude Code mean, since they are all that it gives. The first that fits counts.
CLASSES = [(kind, re.compile(words, re.I | re.S)) for kind, words in (
  (SHUT, 'account is on hold|organization has been disabled|disabled Claude subscription access'),
  ('limit', '(?<!not your )(usage|spend) limit|credit balance|out of (extra )?usage|limit.*resets'),
  (SIGNED_OUT, '/login|not logged in|invalid api key|oauth (access )?token|authentication_error|invalid bearer'),
  ('too long', 'too long|context (limit|window)|request too large'),
  ('needs a person', 'issue with the selected model'),
  ('no network', 'connect|network|socket|fetch failed|ENOTFOUND|ECONN'),
  ('busy', 'timed? ?out|overloaded|internal server error|unavailable'))]
STATUS = {401: SIGNED_OUT, 403: SIGNED_OUT, 404: 'needs a person', 413: 'too long', **dict.fromkeys((408, 429, 500, 502, 503, 504, 529), 'busy')}
START, EARLY = time.time(), 50  # when this ask began, and how many seconds before its end a past is read again
AWAY = 600  # seconds that Claude Code may be gone while it updates itself: npm removes it first and then loads 340 MB
READY = 600  # seconds for which a Claude Code stands ready for the next words of a person
FINAL = 'too long', 'too much', 'refused', 'needs a person'  # what the same ask would only meet again
# A line of a file or of a message can look like the head of a part, such as what a person says. It gets a space, and every other line stays as it is.
HEAD = re.compile(r'^#(?=@|(ask|reply)\d|(from|kit) |(turn|past|start|go on)$)', re.M)

# A line that names an image which the program see.py of the kit sight kept. The image goes to the model after its line.
IMAGE = re.compile(r'(?:^\[image |!\[[^\n]{0,300}?\]\([^)\n]*/furb/images/)([0-9a-f]{64}\.(?:png|jpeg|gif|webp))(?:\.png)?(?:\)|\]$)', re.M)
COPY = re.compile(r'(?<=\n\n)(?=#created\n)')  # where an agent became a copy of another one
IMAGES = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'furb', 'images')

# What a program writes for a terminal alone: links, colors and moves.
STEERS = re.compile(r'\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]')

TAKES = '/claude_accounts api key=%s' % KEY  # by which a person takes the key that stands in his environment
SAID = [None]  # the last line, so that a wait that goes on after a try is not told again

PARENT = os.getppid()  # what supervises this program: once it was killed nobody reads the answer, and one waited here for 15 hours


def say(**line):
  SAID[0] = line
  print(json.dumps(line), flush=True)


def wait(why, until, sooner=lambda: None, shown=0, **more):
  """Say why nothing comes, then wait for a time of the wall clock, which also passes while the machine sleeps. What is shown can be later than the next try."""
  line = dict(waits=why, until=until if shown == 0 else shown, **more)
  if SAID[0] != line:
    say(**line)
  while time.time() < until and not sooner():
    if os.getppid() != PARENT:
      sys.exit('who asked is gone')
    time.sleep(min(1, max(0.05, until - time.time())))


def lost(accounts, began, why, then, until, tell=wait, **more):
  """Say that Claude gives no answer, since when, why and what comes next. Each ask of this machine says the same moment in `down`, so a window can show one cause once."""
  since = accounts.unanswered(began)
  clock = lambda form, at: time.strftime(form, time.localtime(at))
  tell('Claude has given no answer since %s (%s). %s %s' % (clock('%H:%M', since), why.rstrip('. '), then, clock('%H:%M:%S', until)), until, down=since, **more)


def messages(history):
  """The turns as [role, text], neighbours joined. A message stays one block: Claude looks back only 20 blocks for what it cached."""
  made = [['user', '#start']] if not history or history[0][0].startswith(('reply', 'first_programs')) else []
  for name, text in history:
    role = 'assistant' if name.startswith(('reply', 'first_programs')) else 'user'
    text = '#%s\n%s' % (name, HEAD.sub(' #', text)) if role == 'user' else text if text.strip() else 'pass'
    if made and made[-1][0] == role:
      made[-1][1] += '\n\n' + text
    else:
      made.append([role, text])
  return made + [['user', '#go on']] * (made[-1][0] == 'assistant')


def images(texts):
  """The images that lines of texts name, by name, as base64. A request holds 32 MB, so past 20 MB the oldest 10 MB stay as their lines alone,
  and what was cached changes only then."""
  found, total = {}, 0
  for name in dict.fromkeys(name for text in texts for name in IMAGE.findall(text)):
    try:
      with open(os.path.join(IMAGES, name), 'rb') as file:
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


def kind(name, data):
  """What an image is, by its first bytes. Its name is given before a picture is made smaller, so the ending can be of another kind."""
  return {'iVBO': 'png', '/9j/': 'jpeg', 'R0lG': 'gif', 'UklG': 'webp'}.get(data[:4], name.split('.')[1])


def blocks(text, seen):
  """A text as the content of a message: each image stands after the line that names it."""
  made, at = [], 0
  for line in IMAGE.finditer(text):
    if line.group(1) in seen:
      image = {'type': 'base64', 'media_type': 'image/' + kind(line.group(1), seen[line.group(1)]), 'data': seen[line.group(1)]}
      made += [{'type': 'text', 'text': text[at:line.end()]}, {'type': 'image', 'source': image}]
      at = line.end()
  return made + [{'type': 'text', 'text': text[at:]}] * bool(text[at:].strip() or not made)


def turned(text, seen):
  """What a user says, as the content of a message. Where an agent became a copy a block begins, since all before it is the same in each copy of one agent. It begins there for good, so a copy of the copy reads the same."""
  return [block for part in COPY.split(text) for block in blocks(part, seen)]


def begins(history):
  """How many messages stand at the beginning that each agent gets alike, up to the last program of its setup, or 0. A compaction leaves them at their place."""
  at = 0
  for n, (name, _) in enumerate(history if history[:1] and history[0][0] == 'setup' else ()):
    if name.startswith('first_programs'):
      at = n + 1
    elif re.match(r'past$|created$|@|(ask|reply)\d', name):
      break
  return len(messages(history[:at])) - 1 if at else 0


def hand_over(model, system, said, session, context=None, thought=lambda at: {}, begun=0, shares=True):
  """Write what Claude Code reads: the system text, the past as a conversation, and the last message. Give the words that name the past, and a mark of what
  stands in it beside the texts. A thought holds only behind the same images and the same context: Claude refuses a request with any other, and Claude Code then sends it again with no thought at all."""
  rows = [{'type': 'attachment', 'attachment': context}] * isinstance(context, dict)
  seen, beside = images(text for role, text in said if role == 'user'), hashlib.sha256(json.dumps(context, sort_keys=True).encode())
  for at, (role, text) in enumerate(said):
    if role == 'user':
      beside.update(''.join(name for name in IMAGE.findall(text) if name in seen).encode())
    if at == len(said) - 1:
      break
    kept = thought(at // 2) if role == 'assistant' else {}
    if kept.get('beside', beside.hexdigest()) != beside.hexdigest():
      kept = {}
    message = {'role': role, 'content': kept.get('blocks', []) + (turned(text, seen) if role == 'user' else blocks(text, ()))}
    rows.append({'type': role, 'message': dict(message, model=kept.get('model', model)) if role == 'assistant' else message})
  for at, row in enumerate(rows):
    row.update(uuid=str(uuid.UUID(int=at + 1)), parentUuid=str(uuid.UUID(int=at)) if at else None, sessionId=session, isSidechain=False,
      userType='external', cwd='/', timestamp='2026-01-01T00:00:00.000Z')
  # A version of Claude Code may add a line of its own after the last message, so the message carries its own mark for the cache.
  # While nothing of its past is in the cache, what an agent shares with others has one too, so the first of them writes it and the others read it. A copy shares all before the part
  # where it became one, and agents that begin alike `begun` messages, also behind a compaction: its mark stands at the last message of the user there. No other ask has it, since the API refused some for a fifth mark, which no try showed.
  last = turned(said[-1][1], seen)
  copied = max([at for at, one in enumerate(last) if one.get('text', '').startswith('#created\n')] or [-1])
  shared = ((rows and rows[-1].get('message', {}).get('content') or []) + last[:copied])[-1:] if copied >= 0 else rows[len(rows) - len(said) + begun - 1]['message']['content'][-1:] if begun > 1 else []
  for one in shared * shares + last[-1:]:
    one['cache_control'] = {'type': 'ephemeral', 'ttl': '5m'}
  save('system.md', system or ' ')
  save('past.jsonl', ''.join(json.dumps(row) + '\n' for row in rows))
  save('last.jsonl', json.dumps({'type': 'user', 'message': {'role': 'user', 'content': last}, 'client_composed': True}) + '\n')
  return ['--resume', os.path.abspath('past.jsonl')] if said[1:] else ['--session-id', session], beside.hexdigest()


# Results come from the world alone, and furb has no tools. A model that writes on past its program makes both up, so its reply ends there.
MADE_UP = re.compile(r'^(?:(#(?:reply|first_programs)\d+)|#(?:(?:from )?(?:bash|read|write|files|ask|reply|first_programs|command)\d+|turn|go on)|</?(?:antml:)?(?:function|tool)_(?:result|output)s?\b.*|(<(?:antml:)?invoke name="(?!python).*))$', re.M)
# A comment, or a text of a program. The second group of a long one is empty when it is still open.
TEXTS = re.compile(r'''#[^\n]*|("""|\'\'\')(?:\\.|(?!\1).)*(\1|\Z)|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*\'''', re.S)


def ends(text, seen):
  """Where a reply goes on with what a model can only make up, and what stands in its place, and whether that is a result or a tool. A line inside a text of the program is no such place."""
  for m in MADE_UP.finditer(text, seen):
    began = not text[:m.start()].strip()
    if began and m[1] or any(one[1] and not one[2] for one in TEXTS.finditer(text, 0, m.start())):
      continue
    if m[2]:
      return m.start(), "raise Refused('This reply began to call a tool, and you have none: write Python, such as await bash(command)')\n", 'tool'
    return m.start(), "raise Refused('This reply began with a result, which the world alone gives: write a program')\n" if began else '# furb ended this reply here: results come from the world alone\n', 'result'
  return len(text), '', ''


class Reply:
  """The text of the reply as it comes, with no fence around it. It is over before what a model can only make up."""
  kept, sent, fenced, text, over, thought = '', False, False, '', '', False

  def thinks(self, **what):
    """Say what a person alone reads of a thought: `thinks`, its next words, or `thought`, how many tokens it has by now."""
    self.thought = True
    say(**what)

  def add(self, text, last=False):
    if self.over:
      return
    self.kept += text
    if not self.sent and not self.fenced:
      if not last and re.fullmatch(r'\s*(`{0,2}|```[^\n]*)', self.kept):
        return  # it can still become the line that opens a fence
      self.kept, self.fenced = re.subn(r'\A\s*```[^\n]*\n', '', self.kept)
    if not self.sent:  # Haiku began 1 of 24 programs with `= await read(..)` or `, b = ..`: the name `_` before it is lost in what Claude sends already
      self.kept = re.sub(r'\A\s*(?=[=,])', '_ ', self.kept)
    end = re.search(r'\n?`{0,3}\s*\Z', self.kept).start() if self.fenced else len(self.kept)
    whole, self.kept = self.text + self.kept[:end], self.kept[end:]
    whole += self.kept if last and self.kept.strip() != '```' else ''
    line = whole.rfind('\n') + 1
    if whole[line:line + 1] in ('#', '<') and not last:
      whole, self.kept = whole[:line], whole[line:] + self.kept  # it is judged once it is whole
    at, instead, self.over = ends(whole, len(self.text))
    piece = whole[len(self.text):at] + instead
    if last and (self.text + piece).strip() and not (self.text + piece).endswith('\n'):
      piece += '\n'  # furb runs a statement once its line has ended, and this program goes on for seconds after the last word of Claude
    if piece:
      self.sent, self.text = True, self.text + piece
      say(text=piece)


def fault(said, status=None):
  """The class of an error of Claude Code. A limit and an account that is shut name themselves in their words alone, and any other by its status first."""
  found = next((kind for kind, words in CLASSES if words.search(said)), 'refused' if said else 'odd')
  return Fault(found if found in ('limit', SHUT) else STATUS.get(status, found), said)


def parsed(line):
  """A line as an event, or nothing when it is none. One that was torn within the text of the reply would leave a hole in the program."""
  try:
    event = json.loads(line)
    of = {'assistant': 'message', 'stream_event': 'event'}.get(event['type'])
    if not of or of == 'message' and event[of].keys() or event[of]['type']:
      return event
  except (ValueError, KeyError, TypeError, AttributeError):
    if b'text_delta' in line:
      raise Fault('cut', 'a line of Claude Code came torn')
  print('note: Claude Code wrote a line that is no event: %.200s' % line.decode(errors='replace').strip(), file=sys.stderr)


def events(child, quiet, stall, silence):
  """Each event of Claude Code as it comes. Silence is told, and a long one is a fault."""
  box, silent = queue.Queue(), 0
  threading.Thread(target=lambda: [box.put(line) for line in child.stdout] + [box.put(None)], daemon=True).start()
  while True:
    try:
      line = box.get(timeout=max(0.01, stall - silent) if silent else min(quiet, stall))
    except queue.Empty:
      if silent:
        raise Fault('hangs', 'Claude said nothing for %g seconds' % stall)
      silent = quiet
      silence('Claude has said nothing for %g seconds' % quiet, time.time() + stall - quiet)
      continue
    silent = 0
    if line is None:
      return
    event = line.startswith(b'{') and parsed(line)
    if event:
      yield event


def listen(child, reply, settings, told, begun, none=lambda why, then, until: None):
  """Say the reply of one process as it comes, and give what it used and what the model thought."""
  thought = {'blocks': []}
  used, window, usd, whole = {}, None, None, False

  def silence(why, until):
    say(waits=why + '. At this time it is asked again', until=until) if used else none(why, 'It is asked again at', until)
  for event in events(child, settings['quiet'], settings['stall'], silence):
    if event['type'] == 'rate_limit_event':
      if told(event.get('rate_limit_info') or {}) and not reply.sent:
        raise Fault('limit', 'at its limit')
    elif event['type'] == 'system' and event.get('subtype') == 'api_retry':
      why = 'Claude gave no answer (%s)' % (event.get('error') or event.get('error_status') or 'no network')
      if reply.sent:
        raise Fault('cut', why)
      none('%s, tried %d times' % (event.get('error') or event.get('error_status') or 'no network', event.get('attempt') or 1), 'Claude Code asks again at', time.time() + (event.get('retry_delay_ms') or 0) / 1000)
    elif event['type'] == 'system' and event.get('subtype') == 'thinking_tokens':
      reply.thinks(thought=event.get('estimated_tokens'))
    elif event['type'] == 'assistant':
      blocks = [one for one in event['message'].get('content') or [] if one['type'] in ('thinking', 'redacted_thinking')]
      thought.update(model=event['message'].get('model'), blocks=thought['blocks'] + blocks)
    elif event['type'] == 'result':
      window = max([one.get('contextWindow') or 0 for one in (event.get('modelUsage') or {}).values()] or [0]) or None
      usd = event.get('total_cost_usd')
      if event.get('is_error') and not whole:
        raise fault(str(event.get('result') or event.get('errors') or event.get('subtype')), event.get('api_error_status'))
      break
    elif event['type'] == 'stream_event':
      event = event['event']
      if event['type'] == 'message_start':
        if reply.sent:
          raise Fault('cut', 'Claude Code began another reply')
        used, thought['by'] = dict(event['message'].get('usage') or {}), event['message'].get('model')
        begun(spent(used))
      elif event['type'] == 'content_block_start' and 'thinking' in event['content_block']['type']:
        say(waits='Claude thinks', until=None)
      elif event['type'] == 'content_block_delta' and event['delta'].get('thinking'):  # empty without the setting `thoughts`
        reply.thinks(thinks=event['delta']['thinking'])
      elif event['type'] == 'content_block_delta' and event['delta']['type'] == 'text_delta':
        reply.add(event['delta']['text'])
        if reply.over:  # how much it wrote stays unknown, since Claude says that at the end alone
          whole = True
          child.kill()
          break
      elif event['type'] == 'message_delta':
        used.update({key: value for key, value in (event.get('usage') or {}).items() if value})
        why = event['delta'].get('stop_reason')
        if why not in ('end_turn', 'stop_sequence'):
          words = {'max_tokens': 'longer than Claude may write', 'refusal': 'stopped by a safety check of Claude, and the same words would be stopped again. Say it in another way, go back before them with /rewind, or take another model with /model'}
          raise Fault('too much' if why == 'max_tokens' else 'refused', words.get(why, str(why)))
        whole = True
        reply.add('', last=True)
        threading.Thread(target=lambda: time.sleep(5) or child.kill(), daemon=True).start()  # only its last words are still to come
  if not whole:
    with open(child.errors) as file:
      raise fault(file.read().strip()[-500:])
  return dict(spent(used, window, usd), **{'made_up': reply.over} if reply.over else {}), thought


def spent(used, window=None, usd=None):
  read, written, new, out = (used.get(key + '_tokens') or 0 for key in ('cache_read_input', 'cache_creation_input', 'input', 'output'))
  return {'used': read + written + new + out, 'read': read, 'written': written, 'new': new, 'out': out, 'window': window, 'keeps': KEEPS, 'usd': usd}


def asks(ask, said, accounts, account, session, shares=True):
  """The command that asks Claude, once what it reads stands in files, and a mark of what stands in the past beside the texts."""
  begun = begins(ask['history']) or len(said) - 1 if not any(name.startswith('reply') for name, _ in ask['history']) else begins(ask['history'])
  past, beside = hand_over(ask['model'], ask['system'], said, session, load(accounts.path(account['name'], 'context.json')), accounts.thought, begun * accounts.cold(account['name']), shares)
  words = ask['settings']['command'] + FLAGS + ['--model', accounts.asked] + ['--effort', ask['effort']] * bool(ask['effort']) + ['--settings', '{"showThinkingSummaries": true}'] * bool(ask['settings'].get('thoughts'))
  return words + ['--no-session-persistence'] * bool({'token', 'key'} & set(account)) + past, beside  # a login leaves its conversation for learn(), which removes it


def began(words, env, errors='claude.err'):
  with open('last.jsonl') as last, open(errors, 'w') as err:
    child = subprocess.Popen(words, stdin=last, stdout=subprocess.PIPE, stderr=err, env=env)
  child.errors = errors
  return child


@contextlib.contextmanager
def meets():
  """Be in the folder where who holds a Claude Code and who wants it meet. The path of a socket may have some 100 signs, so it goes by its name alone."""
  place, here = os.path.join(STATE, 'ready'), os.getcwd()
  os.makedirs(place, mode=0o700, exist_ok=True)
  os.chdir(place)
  try:
    yield
  finally:
    os.chdir(here)


def stands_for(words, account, env, session):
  """What a Claude Code was begun with, as a name: with another account, model, effort, system text or past it is another one."""
  made = [one for one in words if one not in (session, os.path.abspath('past.jsonl'))], account['name'], sorted(one for one in env.items() if one[0].startswith(('ANTHROPIC_', 'CLAUDE')))
  made = hashlib.sha256(json.dumps(made).encode())
  for name in 'system.md', 'past.jsonl':
    with open(name, 'rb') as file:
      made.update(file.read().replace(session.encode(), b''))
  return made.hexdigest()[:32]


class Taken:
  """A Claude Code that stood ready, with its next words given. The program that began it ends it once this line is closed, also by a kill of this one."""
  def __init__(self, line):
    self.line = line
    told, (into, out), *_ = socket.recv_fds(line, 4096, 2)
    self.stdout = os.fdopen(out, 'rb')
    with os.fdopen(into, 'wb') as stdin, open('last.jsonl', 'rb') as last:
      self.__dict__.update(json.loads(told))
      stdin.write(last.read())

  def kill(self):
    self.line.close()


def taken(name):
  """The Claude Code that stands ready for this very ask, or None."""
  line = socket.socket(socket.AF_UNIX)
  try:
    line.settimeout(2)
    with meets():
      line.connect(name)
    return Taken(line)
  except (OSError, ValueError, AttributeError):  # none stands there, it ended meanwhile, or this Python is older than 3.9
    line.close()


def ready(folder):
  """Begin a Claude Code that reads the past of a reply, whose folder this is and whose text comes in, and hold it until the next words are there: its start takes 1 to 5 s, for which a person who talks with an agent would wait.
  An ask that has any other past, account or model finds nothing under its name and begins one of its own."""
  ask, text = load(os.path.join(folder, 'ask.json')), sys.stdin.read()
  if not ask:
    return
  with tempfile.TemporaryDirectory() as place:
    os.chdir(place)
    ask['history'].append(['reply', text])
    said = messages(ask['history'] + [['turn', '']])
    accounts, session = Accounts(ask['model'], ask['settings'], ask['system'], said), str(uuid.uuid4())
    account = accounts.pick()
    if not account:
      return
    words, _ = asks(ask, said, accounts, account, session)
    env, door = accounts.environment(account), socket.socket(socket.AF_UNIX)
    name, until = stands_for(words, account, env, session), time.time() + READY
    with open('claude.err', 'w') as err:
      child = subprocess.Popen(words, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, env=env)
    try:
      with meets():
        for old in os.listdir('.'):  # a kill leaves one behind
          if old == name or time.time() - touched(old) > READY:
            tidy(lambda old=old: os.remove(old))
        door.bind(name)
        door.listen(1)
      door.settimeout(1)
      while time.time() < until and child.poll() is None and os.getppid() == PARENT:
        try:
          line, _ = door.accept()
        except socket.timeout:
          continue
        os.remove(os.path.join(STATE, 'ready', name))
        socket.send_fds(line, [json.dumps({'session': session, 'errors': os.path.abspath('claude.err')}).encode()], [child.stdin.fileno(), child.stdout.fileno()])
        child.stdin.close()
        child.stdout.close()
        line.settimeout(None)
        line.recv(1)  # it comes back once who took it lets go
        return
      tidy(lambda: os.remove(os.path.join(STATE, 'ready', name)))
    finally:
      child.kill()
      child.wait()
      os.chdir('/')


class Kept(Exception):
  """The past was read, and nobody wants a reply."""


def renew(ask, said, accounts, account, runs=lambda child: None):
  """Ask an ask once more and stop at its first word, so that Claude keeps its past 5 minutes longer. It gives what that read, or nothing: what stops this costs nobody a word, and the next ask writes the past again."""
  child = None

  def read(got):
    raise Kept(got)
  try:
    words, _ = asks(ask, said, accounts, account, str(uuid.uuid4()))
    child = began(words, accounts.environment(account), 'kept.err')
    runs(child)
    listen(child, Reply(), dict(ask['settings'], quiet=60, stall=60), lambda info: accounts.told(account['name'], info), read)
  except Kept as got:
    return got.args[0]
  except (OSError, Fault) as no:
    print('note: the past was not kept: %s' % no, file=sys.stderr)
  finally:
    child and child.kill()


class Keeps(threading.Thread):
  """Beside a reply that takes longer than Claude keeps its past, which counts from the moment when it was asked: the past is read again each time before it goes."""
  def __init__(self, since, work):
    super().__init__(daemon=True)
    self.since, self.work, self.read, self.over, self.child = since, work, [], threading.Event(), None

  def run(self):
    while not self.over.wait(max(0, self.since + KEEPS - EARLY - time.time())):
      at = time.time()
      got = self.work(lambda child: setattr(self, 'child', child))
      if not got or self.over.is_set():
        return
      self.since = at
      self.read.append(got)

  def stop(self):
    self.over.set()
    self.child and self.child.kill()
    self.ident and self.join(1)

  def end(self, done, version):
    """What the reply used, with what this cost, and until when its past is kept, counted from the start of this program."""
    self.stop()
    done['keeps'] += round(self.since - START)
    if self.read:
      done['kept'] = round(sum(weighs(one, version) for one in self.read))
      if done['usd']:  # Claude Code tells no price of what was stopped. What a model writes costs 5 times what it reads, for each model of Claude
        done['usd'] *= 1 + done['kept'] / (weighs(done, version) + 5 * done['out'])
    return done


def weighs(used, version):
  """What was read, as tokens that no cache holds, by the prices at platform.claude.com/docs/en/build-with-claude/prompt-caching."""
  cached = 0.025 if re.search(r'(fable|mythos)-5-[1-9]', version) else 0.05 if re.search(r'(opus|sonnet)-5-[5-9]', version) else 0.1
  return cached * used['read'] + 1.25 * used['written'] + used['new']


def keep(ask):
  """Read the past of the last ask once more, for an agent at rest. Nobody asks an account for it that was full and did not answer since, and no other account has that past."""
  said = messages(ask['history'][:-1])
  accounts, used = Accounts(ask['model'], ask['settings'], ask['system'], said), dict(spent({}), keeps=None)
  mark = load(accounts.marks[-1]) or {}
  account = next((one for one in accounts.all if one['name'] == mark.get('name') and not accounts.full(accounts.limits(one['name']))), None)
  accounts.asked = mark.get('model') or ask['model']
  if got := account and renew(ask, said, accounts, account):
    used = dict(got, window=mark.get('window'), plan=accounts.plan(account['name']))
    tidy(lambda: os.utime(accounts.marks[-1]))
  say(done=used)


def for_long(until):
  """A limit that ends only hours later is one cause for all that wait on it: the window shows one row for the same `down`, and who asked such an agent is told. Two answers of a host name its end a second apart."""
  if until - time.time() < 900:
    return '', {}
  return ', and another model goes on meanwhile once /config kits.claude.fallback names it', {'down': round(until / 600) * 600}


def main():
  ask = load('ask.json')
  if ask['history'][-1:] == [['keep', '']]:
    return keep(ask)
  settings, said, model = ask['settings'], messages(ask['history']), ask['model']
  accounts, reply, tries, before, back = Accounts(model, settings, ask['system'], said), Reply(), 0, None, 0
  begun = begins(ask['history'])
  accounts.shared = accounts.shared or [json.dumps(said[:begun - 1])] * (begun > 1)
  shares = True
  while True:
    account = accounts.pick(full=True)
    if account and not accounts.takes(account['name']):
      continue  # another ask tries it at this moment
    if account is None:
      states = {one['name']: accounts.why(one['name']) for one in accounts.all}
      why = 'no account of Claude can answer: ' * (len(states) > 1) + ', '.join('%s is %s' % (called(name), why) for name, why in states.items())
      if accounts.lost():
        sys.exit('needs a person: ' + why + '. /claude_login NAME adds another account' * any(map(accounts.shut, states)) + ('. Or %s takes your key of the API, billed by use' % TAKES) * bool(accounts.loose == 'offered'))
      resets, until = [accounts.until(one) for one in states if one not in accounts.out], min(map(accounts.until, states))
      kind = 'limit' if resets else SIGNED_OUT
      if settings.get('fallback') and resets and min(resets) > time.time() + 60:
        sys.exit('limit: %s [%d %s]' % (why, min(resets), settings['fallback']))  # the kit patience takes that model until then
      opens = [accounts.opens(one) for one in states]
      more, long = for_long(0 if None in opens or not resets else min(opens))
      wait('%s: %s%s. It goes on by itself then, or a minute after a limit is lifted' % (kind, why, more), until, lambda: accounts.pick(full=True), None if None in opens else min(opens), **long)
      continue
    name, session, child, keeps, begun, since = account['name'], str(uuid.uuid4()), None, None, lambda came: None, time.time()
    if before not in (None, name):
      say(waits='The account %s goes on in place of %s, which is %s' % (name, before, accounts.why(before)), until=None)
    before = name
    words, beside = asks(ask, said, accounts, account, session, shares)
    gone = False  # whether Claude Code itself is not there, and no other file
    try:
      env = accounts.environment(account, say)
      payer, begun = Beside(lambda: accounts.who(account)), accounts.first(name, say)
      child = taken(stands_for(words, account, env, session)) or began(words, env)
      session = getattr(child, 'session', session)
      paid = lambda used, wait: dict(used, plan=accounts.plan(name), who=payer.within(wait) or called(name))
      keeps = Keeps(since, lambda runs: renew(ask, said, accounts, account, runs))
      done, thought = listen(child, reply, settings, lambda info: accounts.told(name, info), lambda used: say(spent=paid(used, 0)) or tidy(begun, accounts.speaks, lambda: accounts.answers(name, since), *[keeps.start] * bool(settings['keep'])),
        lambda *what: lost(accounts, since, *what, tell=lambda why, until, **more: say(waits=why, until=until, **more)))
      version = thought.get('by')
      say(done=dict(paid(keeps.end(done, version or ''), 2), version=version, passed=accounts.passed(name), limits=accounts.limits(name).get('windows') or {}))
      return tidy(lambda: current(model, version, done['window']), lambda: accounts.held(name, dict(thought, beside=beside) if thought['blocks'] else None, thought.get('by'), done['window'], keeps.since))
    except OSError as no:
      problem, gone = Fault('odd', '%s: %s' % (no.filename, no.strerror)), no.filename == words[0]
      if gone and answered():
        back = back or time.time() + AWAY
        if time.time() < back:
          wait('odd: Claude Code is away, as while it updates itself (%s). It goes on once it is back' % problem, time.time() + 3, shown=back)
          continue
    except Fault as no:
      problem = no
    finally:
      child and child.kill()
      keeps and keeps.stop()
      tidy(lambda: begun(False), lambda: accounts.learn(name, session))
    if shares and 'cache_control' in str(problem):
      shares = False  # Claude takes four marks, and Claude Code sets some of its own: without this one the past only costs more
      continue
    tries += problem.kind not in (SIGNED_OUT, LOCKED, SHUT, 'limit')  # how often a host failed in a row: `furb run` ends by it, and never for a limit, whose end is known
    back, why = 0, str(problem) or 'Claude Code stopped with no word'
    if (reply.sent or reply.thought) and problem.kind not in FINAL:
      say(again=True)
      reply, problem = Reply(), Fault('cut' if problem.kind == 'odd' else problem.kind, why)
    if problem.kind == 'odd' and tries > (2 if gone else 5):
      sys.exit('needs a person: %s. Install Claude Code, or name it in kits.claude.command' % why if gone else 'needs a person: ' + why)
    if problem.kind == 'refused' and settings.get('refused') and why.startswith('stopped by a safety check'):
      sys.exit('refused: stopped by a safety check of Claude [0 %s]' % settings['refused'])  # the kit patience lets that model give this one reply
    if problem.kind in FINAL:
      sys.exit('%s: %s' % (problem.kind, why))
    if problem.kind in (SIGNED_OUT, LOCKED):
      accounts.signed_out(name, why, 4 if problem.kind == LOCKED else 1)
    elif problem.kind == SHUT:
      accounts.park(name, '%s: %s' % (SHUT, why[:200]), time.time() + 86400)
    elif problem.kind == 'limit':
      accounts.until(name) > time.time() or accounts.park(name, 'at its limit: ' + why[:200], time.time() + 300)
    else:
      until = time.time() + min(60, 2 ** tries)
      if problem.kind in ('busy', 'no network', 'hangs'):
        lost(accounts, since, '%s: %s' % (problem.kind, why), 'Nothing is lost: try %d comes at' % (tries + 1), until, tries=tries)
      else:
        wait('%s: %s. Nothing is lost: try %d comes at %s' % (problem.kind, why, tries + 1, time.strftime('%H:%M:%S', time.localtime(until))), until, tries=tries)


def answered():
  """Whether Claude Code gave a reply on this machine before, so that one that is gone comes back."""
  return load(os.path.join(STATE, 'models.json'))


def current(model, version, window):
  """Keep which version answered last to a name such as opus, and how much it reads. Claude says it with a reply alone, since no other request may take the token of a subscription."""
  path = os.path.join(STATE, 'models.json')
  kept = load(path) or {}
  one = {version: window or kept.get(model, {}).get(version)}
  if version and kept.get(model) != one:
    save(path, json.dumps(dict(kept, **{model: one})))


def has(name):
  """Which versions a name stands for, with how much each reads, as the last replies told it."""
  kept = load(os.path.join(STATE, 'models.json')) or {}
  return {version: reads for one, versions in kept.items() for version, reads in versions.items() if one == name or '*' in name and fnmatch.fnmatch(version, name)}


def who():
  """Say who answers for each model that stdin names, before anybody asks one: the account that a new conversation takes, and those after it. With it go the versions that a name stands for."""
  ask = json.load(sys.stdin)
  says = lambda who, why: print(json.dumps({name: {'who': who, 'why': why, 'has': has(name)} for name in ask['models']}))
  accounts, told, lost = Accounts('', ask['settings'], '', []), [], []
  first = accounts.pick()
  if first is None:
    full = ', '.join('%s is %s' % (called(one['name']), accounts.why(one['name'])) for one in accounts.all)
    way = '/claude_accounts NAME tries one now' if ask['settings']['accounts'] else 'Another account goes on at once: /claude_login NAME adds one'
    return says(None, '%s. %s' % (full, way))
  for account in sorted(accounts.all, key=lambda one: one is not first):
    try:
      told.append(accounts.who(account))
    except Fault as no:
      lost.append(str(no))
  says(', then '.join(told) or None, None if told else '; '.join(lost))


def sign_in(name, given):
  """Sign in to an account through Claude Code, which opens the browser. The code of the page comes in the file `given`, when that browser stands on another machine.
  It prints the address first, since the window shows it, and at its end who is signed in, or why nobody is."""
  settings = json.load(sys.stdin)
  account, said, ends, told, gone = dict(settings['account'], name=name), [], time.time() + 900, False, None
  account.get('folder') and os.makedirs(os.path.expanduser(account['folder']), mode=0o700, exist_ok=True)
  os.path.exists(given) and os.remove(given)  # a code of an older try
  try:
    child = subprocess.Popen(settings['command'] + ['auth', 'login'], env=signs(account), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
  except OSError as no:
    sys.exit('%s: %s. %s' % (no.filename, no.strerror, 'Claude Code is away, as while it updates itself: try again in a minute' if answered() else 'Install Claude Code, or name it in kits.claude.command'))

  def listens():
    for some in iter(lambda: os.read(child.stdout.fileno(), 65536), b''):  # its question for a code ends no line
      said.append(some)
  ear = threading.Thread(target=listens, daemon=True)
  ear.start()
  try:
    while gone is None and time.time() < ends:
      gone = child.poll()
      words = STEERS.sub('', b''.join(said).decode(errors='replace'))
      address = re.search(r'(https://\S+)\s', words)
      if address and not told:
        told = True
        print('%s\nyour browser asks you to sign in' % address[1], flush=True)
      if os.path.exists(given):
        with open(given) as file:
          code = file.read().strip()
        os.remove(given)
        print('Claude looks at the code', flush=True)
        try:
          child.stdin.write(code.encode() + b'\n')
          child.stdin.flush()
        except OSError:
          pass  # it ended meanwhile, and says why
      gone is None and time.sleep(0.1)
  finally:
    child.poll() is None and child.kill()
  if gone is None:
    sys.exit('nobody signed in within 15 minutes')
  ear.join(5)
  accounts = Accounts('', dict(settings, accounts=[account], order='list'), '', [])
  login = accounts.login(account)
  if gone or not login.get('loggedIn'):
    rows = [row.strip() for row in STEERS.sub('', b''.join(said).decode(errors='replace')).splitlines() if row.strip()]
    sys.exit(re.sub(r"^(Paste code here if prompted >\s*)?(Couldn't log in: )?| Run the command again\.$", '', rows[-1]) if rows and gone else 'Claude Code says that nobody is signed in')
  tidy(lambda: accounts.who(account))  # the window and what waits for this account read it there
  print('%s is signed in%s' % (called(name), ' as ' + login['email'] if login.get('email') else ''))


def signed():
  """Wait until one of the accounts that were signed out has a login or another token, by whatever way the person took, or one that was shut is to be tried again."""
  settings, began, looked = json.load(sys.stdin), time.time(), time.time()
  accounts = Accounts('', settings, '', [])
  shut = [one['name'] for one in accounts.all if accounts.shut(one['name'])]
  while all(map(accounts.shut, shut)):
    for one in accounts.all:
      path = accounts.path(one['name'], 'payer.json')
      if touched(path) > began and 'out' not in (load(path) or {'out': 0}):
        return
      if time.time() - looked > 60 and one['name'] not in shut and 'keychain' not in one.get('token', {}):  # that one would ask the person each minute
        with contextlib.suppress(Fault):
          return Accounts('', settings, '', []).who(one) and None
    looked = time.time() if time.time() - looked > 60 else looked
    time.sleep(1)


def show(name=None):
  """Say what each account has left, the one that is taken first at the top. The one that is named is tried again by the next ask."""
  accounts = Accounts('', json.load(sys.stdin), '', [])
  if name:
    accounts.lift(name)

  def told(one):
    try:
      return '%s: %s' % (accounts.who(one), accounts.stands(one['name']))
    except Fault as no:
      return '%s: %s' % (called(one['name']), no)
    except Exception as no:  # one that cannot be told costs its own line alone
      return '%s: what is known of it cannot be read (%s: %s)' % (called(one['name']), type(no).__name__, no)
  with ThreadPoolExecutor() as pool:  # each asks who pays
    print(*pool.map(told, accounts.line()), sep='\n')
  if accounts.loose == 'offered':
    print('%s: not used. %s holds one, and a key is billed by use, so it waits for your word: %s' % (API_KEY, KEY, TAKES))
  if accounts.loose == 'serves':
    print('It stands in %s and serves since nobody is signed in to Claude. /claude_login signs you in, and your subscription answers then' % KEY)


def first():
  """Say which model and effort a person set in Claude Code, and when he last used it, for the first start of furb. No model is one that he left to Claude Code."""
  folder = os.path.expanduser(os.environ.get('CLAUDE_CONFIG_DIR') or '~/.claude')
  used = [at for at in (touched(os.path.join(folder, name)) for name in ('settings.json', 'history.jsonl')) if at]
  try:
    with open(os.path.join(folder, 'settings.json')) as file:
      said = json.load(file)
  except (OSError, ValueError):
    said = {}
  name = re.sub(r'\[\w+\]$', '', os.environ.get('ANTHROPIC_MODEL') or said.get('model') or '')
  name = {'opusplan': 'sonnet'}.get(name, name)  # Opus only while he plans
  if not re.fullmatch(r'claude-[\w.-]+|haiku|sonnet|opus|fable', name):
    name = None
  each = said.get('modelSettings')  # the effort of each model by its whole name, and before 2.1.251 one for all
  if name and each is not None:
    mine = [one for one in each if one == name or one.startswith('claude-%s-' % name)]
    newest = max(mine, key=lambda one: [int(part) for part in re.findall(r'\d+', one)], default=None)
    said = each.get(newest) or {}
  effort = said.get('effortLevel')
  print(json.dumps({'model': name and name + ('/' + effort if effort else ''), 'at': max(used), 'of': 'Claude Code'} if used else None))


if __name__ == '__main__':
  {'who': who, 'first': first, 'accounts': show, 'sign_in': sign_in, 'signed': signed, 'ready': ready}[sys.argv[1]](*sys.argv[2:]) if sys.argv[1:] else main()
