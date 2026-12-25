#!/usr/bin/env python3
"""Turns an ask of an agent into a reply of a model of a ChatGPT subscription: it reads ask.json and writes JSON lines, text, waits, and done at
the end. A model is named codex/<model>, and an effort can follow. The same turns always give the same bytes, so OpenAI reads them from its cache.

  codex.py login FILE            signs in with the browser of this machine
  codex.py login FILE --device   gives a code that a person enters in any browser

The sign-in stands in one file with a lock beside it, in the form of furb-land, so both can use one and neither takes the token of the other.
The file can also be the auth.json of the program codex. Then only that program renews it, and a sign-in changes nothing there but the tokens.

What the model thought before a reply goes back to it with that reply. It stands in a file whose name is the digest of the model and of all
that came before, so a past that a compaction changed finds none.

What fails has a class, and its words begin with it. A `limit` waits for its reset. `busy`, `no network` and `hangs` are asked again, later
each time, and so is a reply that was `cut` in the middle, whose text a line with `again` takes back. The others end the ask, and stderr says
why: `too long`, `too much`, `refused`, and `needs a person`."""
import base64, contextlib, datetime, fcntl, fnmatch, hashlib, http.client, http.server, itertools, json, os, queue, re, secrets, socketserver, sys, threading, time, urllib.error, urllib.parse, urllib.request, webbrowser

PARENT = os.getppid()  # what supervises this program: once it was killed nobody reads the answer, and one waited here for 15 hours

STAND_IN = os.environ.get('FURB_OPENAI_URL')
API, AUTH = (STAND_IN or 'https://chatgpt.com') + '/backend-api/codex', STAND_IN or 'https://auth.openai.com'
CLIENT, VERSION, PORT = 'app_EMoamEEZ73f0CkXaXp7hrann', '0.179.0', 1455  # those that OpenAI gave to the program codex
AGAIN = 'limit', 'busy', 'no network', 'hangs', 'cut'  # what a later try can cure
DOWN = 'busy', 'no network', 'hangs'  # then OpenAI gives no answer at all
FURB = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'furb')
STATE = os.path.join(FURB, 'codex')
SILENT = os.path.join(STATE, 'silent.json')
TRIED, ANSWERED = os.path.join(STATE, 'tried'), os.path.join(STATE, 'answered')  # when an ask was last refused by a limit, and when one was last answered
SOON = 60  # a limit can be lifted before its reset, so one ask of all that wait tries again after so many seconds
# A line that names an image which the kit sight kept, or one that a person gave with his message. The image goes to the model after its line.
IMAGE = re.compile(r'(?:^\[image |!\[[^\n]{0,300}?\]\([^)\n]*/furb/images/)([0-9a-f]{64}\.(?:png|jpeg|gif|webp))(?:\.png)?(?:\)|\]$)', re.M)
HEAD = re.compile(r'^#(?=@|(ask|reply)\d|(from|kit) |(turn|past|start|go on)$)', re.M)  # a line in a text that would stand there as its own turn
ASKS = re.compile(r'\n\[\S+ asks: answer with [^\n]*\]\s*\Z')  # how a question to this agent ends
SIGN = 'Sign in with the command /codex_login'
CODES = {'context_length_exceeded': 'too long', 'usage_limit_reached': 'limit', 'invalid_prompt': 'refused', 'cyber_policy': 'refused'}
STATUS = {401: 'needs a person', 402: 'needs a person', 403: 'needs a person', 404: 'needs a person', 413: 'too long', 429: 'busy'}


def say(**line):
  print(json.dumps(line), flush=True)


class Door(socketserver.ThreadingTCPServer): allow_reuse_address = daemon_threads = True  # HTTPServer asks DNS for the name of this machine, 30 s on a Mac that has none

class Fault(Exception):
  """The class of what went wrong, then why, then when a limit ends, in seconds since the epoch."""


def load(path):
  try:
    with open(path) as file:
      return json.load(file)
  except (OSError, ValueError):
    return {}


def save(path, value):
  os.makedirs(os.path.dirname(path), exist_ok=True)
  part = '%s.%d' % (path, os.getpid())
  with open(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as file:
    json.dump(value, file)
  os.replace(part, path)


def tidy(*calls):
  """Do what follows a whole reply, or stands beside one. It was paid, so nothing that fails here may lose it: that is noted alone."""
  for call in calls:
    try:
      call()
    except Exception as no:
      print('note: %s: %s' % (type(no).__name__, no), file=sys.stderr)


# The sign-in.

def claims(token):
  part = token.split('.')[1]
  return json.loads(base64.urlsafe_b64decode(part + '=' * (-len(part) % 4)))


def account(token):
  return claims(token)['https://api.openai.com/auth']['chatgpt_account_id']


def signed(path):
  """The sign-in of a file, also when it is the auth.json of the program codex, which alone renews that one."""
  held = load(path)
  try:
    access = held['tokens']['access_token']
    return {'access': access, 'expires': claims(access)['exp'] * 1000, 'account': account(access)}
  except (KeyError, IndexError, TypeError, ValueError):
    return held if 'access' in held else {}


def token(**fields):
  """What OpenAI gives for a code or for what renews a sign-in, and the proof of who he is, which the program codex keeps beside it."""
  request = urllib.request.Request(AUTH + '/oauth/token', urllib.parse.urlencode(dict(fields, client_id=CLIENT)).encode())
  with urllib.request.urlopen(request, timeout=20) as answer:
    got = json.load(answer)
  return {'access': got['access_token'], 'refresh': got.get('refresh_token') or fields.get('refresh_token'),
    'expires': int(time.time() + got['expires_in']) * 1000, 'account': account(got['access_token'])}, got.get('id_token')


@contextlib.contextmanager
def room(path):
  """What puts a sign-in into its file. It has its room on the disk before OpenAI is asked, since what renews a sign-in serves once: one that could not be kept signed him out for good."""
  path = os.path.realpath(path)
  part = '%s.%d' % (path, os.getpid())
  try:
    try:
      os.makedirs(os.path.dirname(path), exist_ok=True)
      file = os.fdopen(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w')
      file.write(' ' * 32768)
      file.flush()
      os.fsync(file.fileno())
      file.seek(0)
    except OSError as no:
      raise Fault('busy', 'the login of Codex cannot be kept in %s: %s' % (path, no.strerror or no))

    def puts(held):
      json.dump(held, file)
      file.truncate()
      file.close()
      os.replace(part, path)
    yield puts
  finally:
    os.path.exists(part) and os.remove(part)


@contextlib.contextmanager
def alone(path):
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(os.path.splitext(path)[0] + '.lock', 'a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    yield


def credential(path, refused=None):
  """The sign-in that serves now. One that ended, or that OpenAI refused, is renewed by one process, and the others take what it got."""
  serves = lambda one: one and one['expires'] / 1000 > time.time() + 60 and one['access'] != refused
  held = signed(path)
  if serves(held):
    return held
  if not held:
    raise Fault('needs a person', 'nobody is signed in to Codex. ' + SIGN)
  with alone(path):
    held = signed(path)
    if serves(held):
      return held
    if not held.get('refresh'):
      raise Fault('needs a person', 'the login of Codex has ended. ' + SIGN)
    with room(path) as puts:
      try:
        held, _ = token(grant_type='refresh_token', refresh_token=held['refresh'])
      except urllib.error.HTTPError as no:
        if no.code in (400, 401, 403):
          raise Fault('needs a person', 'OpenAI does not renew the login of Codex (%d). %s' % (no.code, SIGN))
        raise Fault('busy', 'OpenAI does not renew the login of Codex now (%d)' % no.code)
      puts(held)
    return held


def by_browser():
  """The code of a sign-in in the browser of this machine, what proves it, and the address that it names."""
  proof, state, found = secrets.token_urlsafe(64), secrets.token_urlsafe(24), queue.Queue()
  back = 'http://localhost:%d/auth/callback' % PORT

  class Back(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
      pass

    def do_GET(self):
      path, _, words = self.path.partition('?')
      words = dict(urllib.parse.parse_qsl(words))
      right = path == '/auth/callback' and words.get('state') == state
      self.send_response(200 if right else 404)
      self.end_headers()
      self.wfile.write(b'You can close this page and go back to furb.' if right else b'This is no answer to the sign-in that furb began.')
      right and found.put(words)

  try:
    server = Door(('127.0.0.1', PORT), Back)  # a browser opens connections on which it says nothing
  except OSError:
    raise Fault('needs a person', 'another sign-in runs on port %d. End it, or say /codex_login device=yes' % PORT)
  challenge = base64.urlsafe_b64encode(hashlib.sha256(proof.encode()).digest()).rstrip(b'=').decode()
  url = AUTH + '/oauth/authorize?' + urllib.parse.urlencode({'response_type': 'code', 'client_id': CLIENT, 'redirect_uri': back, 'scope': 'openid profile email offline_access',
    'code_challenge': challenge, 'code_challenge_method': 'S256', 'state': state, 'id_token_add_organizations': 'true', 'codex_cli_simplified_flow': 'true', 'originator': 'furb'})
  print('Sign in to ChatGPT in the browser. When it does not open, take this address:\n' + url, flush=True)
  STAND_IN or webbrowser.open(url)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  try:
    words = found.get(timeout=900)
  except queue.Empty:
    raise Fault('needs a person', 'nobody signed in on the page within 15 minutes')
  if 'code' not in words:
    raise Fault('needs a person', 'OpenAI refused the sign-in: %s' % (words.get('error_description') or words.get('error')))
  return words['code'], proof, back


def posted(path, body):
  request = urllib.request.Request(AUTH + '/api/accounts/deviceauth/' + path, json.dumps(body).encode(), {'Content-Type': 'application/json'})
  with urllib.request.urlopen(request, timeout=20) as answer:
    return json.load(answer)


def by_device():
  """The same with a code that a person enters in any browser."""
  try:
    given = posted('usercode', {'client_id': CLIENT})
  except urllib.error.HTTPError as no:
    raise Fault('needs a person', 'OpenAI gives no code (%d). Turn on device codes for Codex in the security settings of ChatGPT, or say /codex_login' % no.code)
  code, until = given.get('user_code') or given['usercode'], time.time() + 900
  print('Open %s/codex/device in any browser and enter %s' % (AUTH, code), flush=True)
  while time.time() < until:
    try:
      got = posted('token', {'device_auth_id': given['device_auth_id'], 'user_code': code})
      return got['authorization_code'], got['code_verifier'], AUTH + '/deviceauth/callback'
    except urllib.error.HTTPError as no:
      if no.code not in (403, 404, 408, 429) and no.code < 500:  # by the first two OpenAI says that nobody entered it yet
        raise Fault('needs a person', 'OpenAI refuses the code (%d). Say /codex_login once more' % no.code)
    except (OSError, http.client.HTTPException, ValueError):
      pass  # the code serves for 15 minutes, also when a host or the network fails between two looks
    time.sleep(max(1, int(given.get('interval') or 5)))
  raise Fault('needs a person', 'nobody entered the code within 15 minutes')


def login(path, device):
  with room(path) as puts:
    code, proof, back = by_device() if device else by_browser()
    held, identity = token(grant_type='authorization_code', code=code, code_verifier=proof, redirect_uri=back)
    with alone(path):
      theirs = load(path)
      if 'access' in theirs or not theirs and os.path.basename(path) != 'auth.json':
        puts(held)
      else:  # the file of the program codex, where a key and more of his can stand
        tokens = {'access_token': held['access'], 'refresh_token': held['refresh'], 'account_id': held['account'], **({'id_token': identity} if identity else {})}
        puts(dict(theirs, tokens=dict(theirs.get('tokens') or {}, **tokens), last_refresh=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))
  try:
    print('Signed in. Its models: ' + ', '.join('codex/' + one for one in known(held, fresh=True)))
  except (OSError, http.client.HTTPException, ValueError, KeyError):
    print('Signed in. OpenAI does not say now which models it has')


# The models and the limits.

PAYER = 'your subscription of ChatGPT'
# Dollars for a million tokens that are new, written by the model, and read from the cache: https://platform.openai.com/docs/pricing, 24 December 2026.
PRICES = {'gpt-6.3-astra': (8, 40, .4), 'gpt-6.2-astra': (8, 40, .4), 'gpt-6-astra': (10, 50, 1), 'gpt-6.2-sol': (2, 10, .1), 'gpt-6.1-sol': (2, 10, .1), 'gpt-6.1-terra': (1, 5, .05), 'gpt-6-luna': (.1, .5, .01)}


def price(name, used):
  """What a reply would cost by the list, or None. Above 272,000 tokens of input all of it costs more."""
  if name not in PRICES:
    return None
  new, out, read = PRICES[name]
  long = used['new'] + used['read'] > 272000
  return ((used['new'] * new + used['read'] * read) * (2 if long else 1) + used['out'] * out * (1.5 if long else 1)) / 1e6


def heads(held):
  return {'Authorization': 'Bearer ' + held['access'], 'chatgpt-account-id': held['account'], 'originator': 'furb', 'User-Agent': 'furb/2'}


def known(held, fresh=False):
  """The models of the account with how much each reads, as they were at most a day ago."""
  path = os.path.join(STATE, 'models.json')
  kept = load(path)
  if not fresh and kept.get('account') == held['account'] and time.time() - kept['at'] < 86400:
    return kept['models']
  with urllib.request.urlopen(urllib.request.Request(API + '/models?client_version=' + VERSION, headers=heads(held)), timeout=20) as answer:
    models = {one['slug']: (one.get('context_window') or one.get('max_context_window') or 0) * (one.get('effective_context_window_percent') or 95) // 100
      for one in json.load(answer)['models'] if one.get('visibility') == 'list'}
  tidy(lambda: save(path, {'account': held['account'], 'at': time.time(), 'models': models}))
  folder = os.path.join(STATE, 'thoughts')
  for one in os.scandir(folder) if os.path.isdir(folder) else ():  # once a day, what a month did not renew goes
    if time.time() - one.stat().st_mtime > 30 * 86400:
      os.remove(one.path)
  return models


def window(name, held):
  """How much the model reads at most. A reply that came stands without it."""
  try:
    return known(held).get(name) or None
  except (OSError, http.client.HTTPException, ValueError, KeyError):
    return None


def limits(headers):
  """Keep how much of each limit is used, which each answer says, for the window."""
  windows = {}
  for which in 'primary', 'secondary':
    used, minutes, resets, after = (headers.get('x-codex-%s-%s' % (which, key)) for key in ('used-percent', 'window-minutes', 'reset-at', 'reset-after-seconds'))
    if used and int(minutes or 0) and (resets or after):  # a plan with one limit names the other with 0 minutes
      windows[minutes] = float(used) / 100, float(resets or time.time() + float(after))
  if windows:
    save(os.path.join(STATE, 'limits.json'), {'windows': windows})


def resets(held):
  """Keep until when each free reset stands that he has not used, for the window. It is asked once an hour, after a reply."""
  path = os.path.join(STATE, 'resets.json')
  if time.time() - load(path).get('at', 0) < 3600:
    return
  with urllib.request.urlopen(urllib.request.Request((STAND_IN or 'https://chatgpt.com') + '/backend-api/wham/rate-limit-reset-credits', headers=heads(held)), timeout=20) as answer:
    credits = [one for one in json.load(answer)['credits'] if one['status'] == 'available']
  ends = [datetime.datetime.fromisoformat(one['expires_at'].replace('Z', '+00:00')).timestamp() if one.get('expires_at') else None for one in credits]
  save(path, {'at': time.time(), 'ends': sorted(ends, key=lambda at: at or 1e12)})


def refusal(status, said):
  """What an error of the API means."""
  try:
    error = json.loads(said)
    error = error.get('error') or error.get('detail') or error
  except (ValueError, AttributeError):
    error = '' if said.lstrip()[:1] == '<' else said.strip()[:300]  # a page of a host before it says nothing to a person
  error = error if isinstance(error, dict) else {'message': str(error)}
  code, why = error.get('code') or error.get('type') or '', error.get('message') or json.dumps(error)
  until = error.get('resets_at') or error.get('resets_in_seconds') and time.time() + error['resets_in_seconds'] or 0
  kind = CODES.get(code) or ('limit' if until else 'too long' if re.search('context window|context length', why) else STATUS.get(status) or ('busy' if status >= 500 else 'refused'))
  return Fault(kind, '%s (%s)' % (why, code or status), until or time.time() + 300 * (kind == 'limit'))


# A reply.

# These models are trained to act by a call. Asked for a program as text, gpt-6-luna often thought that it had called something, wrote nothing and
# waited for the result: 7 of 16 first turns gave no program, and 15 of 16 turns after such a one gave none either. As a call it was 1 and 0.
TOOL = {'type': 'custom', 'name': 'furb', 'description': 'Runs your reply: one Python program, as the instructions say. Each reply is one call of it.'}


def thoughts(name, ask):
  """For each place in the turns, the file of what this model thought when it replied there. The last is the place of the reply that comes."""
  sofar, made = hashlib.sha256(json.dumps([name, ask['system']]).encode()), []
  for turn in ask['history'] + [None]:
    made.append(os.path.join(STATE, 'thoughts', sofar.hexdigest()[:32]))
    sofar.update(json.dumps(turn).encode())
  return made


def images(texts):
  """The images that lines of texts name, by name, as the address that holds them. Past 20 MB the oldest 10 MB stay as their lines alone, and what was cached changes only then."""
  found = {}
  for name in dict.fromkeys(name for text in texts for name in IMAGE.findall(text)):
    try:
      with open(os.path.join(FURB, 'images', name), 'rb') as file:
        data = base64.b64encode(file.read()).decode()
        found[name] = 'data:image/%s;base64,%s' % (kind(name, data), data)
    except OSError:
      continue  # it was removed after its days, or stands on another machine
  while sum(map(len, found.values())) > 20 << 20:
    gone = 0
    while gone < 10 << 20:
      gone += len(found.pop(next(iter(found))))
  return found


def kind(name, data):
  """What an image is, by its first bytes. Its name is given before a picture is made smaller, so the ending can be of another kind."""
  return {'iVBO': 'png', '/9j/': 'jpeg', 'R0lG': 'gif', 'UklG': 'webp'}.get(data[:4], name.split('.')[1])


def parts(text, seen):
  """A text of a user as the content of a message: each image stands after the line that names it."""
  made, at = [], 0
  for line in IMAGE.finditer(text):
    if line[1] in seen:
      made += [{'type': 'input_text', 'text': text[at:line.end()]}, {'type': 'input_image', 'image_url': seen[line[1]]}]
      at = line.end()
  return made + [{'type': 'input_text', 'text': text[at:]}] * bool(text[at:].strip() or not made)


def speaks(name, text):
  """Whether a person says it, or somebody asks it of this agent. These models take what a call gave as data, and follow only what a user says."""
  return name.startswith('@') or bool(ASKS.search(text))


def items(ask, places):
  """The turns, with what stands together in one item: each reply is a call, after what the model thought before it, and what came then is its output.
  What somebody said meanwhile follows as a message. Nothing else does, since the server lets go of what the model thought before each message."""
  whose = lambda turn: 'assistant' if turn[0].startswith(('reply', 'first_programs')) else 'user'
  made, at, called, seen = [], 0, None, images(text for name, text in ask['history'] if whose([name]) == 'user')
  for role, history in itertools.groupby(ask['history'] + [['go on', '']] * (whose(ask['history'][-1]) == 'assistant'), whose):
    history = [*history]
    told = lambda turns: parts('\n\n'.join('#%s\n%s' % (name, HEAD.sub(' #', text)) for name, text in turns), seen)
    if role == 'assistant':
      called = 'call_%d' % at  # by its place, so the bytes stay the same
      made += (load(places[at]) if places else None) or []
      made.append({'type': 'custom_tool_call', 'call_id': called, 'name': TOOL['name'], 'input': '\n\n'.join(text.strip() and text or 'pass' for _, text in history)})
    else:
      said = [turn for turn in history if not called or speaks(*turn)]
      if called:
        made.append({'type': 'custom_tool_call_output', 'call_id': called, 'output': told([turn for turn in history if turn not in said])})
      if said:
        made.append({'type': 'message', 'role': role, 'content': told(said)})
    at += len(history)
  return made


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
  """The program as it comes, with no fence around it. It is over before what a model can only make up."""
  kept, sent, fenced, text, over = '', False, False, '', ''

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
    at, instead, self.over = ends(whole, len(self.text))
    piece = whole[len(self.text):at] + instead
    if piece:
      self.sent, self.text = True, self.text + piece
      say(text=piece)


def listen(request, quiet, stall):
  """Say one reply as it comes, and give what it used and what the model thought."""
  box, reply, heard, told, thought, beside = queue.Queue(), Reply(), time.time(), None, [], ''

  def pump():
    try:
      with urllib.request.urlopen(request, timeout=stall + 60) as answer:
        tidy(lambda: limits(answer.headers))
        for line in answer:
          line.startswith(b'data:') and box.put(line[5:].strip())
      box.put(None)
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
    if line is None or isinstance(line, Exception):
      if reply.sent or line is None:
        raise Fault('cut' if reply.sent else 'busy', 'OpenAI left before the end of the reply')
      raise line
    if line == b'[DONE]':
      continue
    heard, event = time.time(), json.loads(line)
    kind, answer = event.get('type'), event.get('response') or {}
    if kind == 'response.custom_tool_call_input.delta':
      reply.add(event['delta'])
      if reply.over:  # what it used stays unknown, since OpenAI says that at the end alone
        break
    elif kind == 'response.output_text.delta':
      beside += event['delta']  # words beside a call are no program
    elif kind == 'response.output_item.done' and event['item'].get('type') == 'reasoning' and event['item'].get('encrypted_content'):
      thought.append({key: event['item'][key] for key in ('type', 'summary', 'encrypted_content') if key in event['item']})
    elif (kind or '').startswith('response.reasoning'):
      if told != 'thinks':
        told = 'thinks'
        say(waits='The model thinks', until=None)
      words = event.get('delta') if kind.endswith('_text.delta') else '\n\n' if kind.endswith('_summary_part.added') and event.get('summary_index') else ''
      if words:  # for a person alone
        say(thinks=words)
    elif kind in ('response.failed', 'error'):
      no = refusal(500, json.dumps({'error': answer.get('error') or event.get('error') or event}))
      raise Fault('cut', no.args[1]) if reply.sent else no
    elif kind == 'response.incomplete':
      why = (answer.get('incomplete_details') or {}).get('reason')
      raise Fault('too much', 'the reply was longer than the model may write') if why == 'max_output_tokens' else Fault('refused', 'the reply stopped: %s' % why)
    elif kind in ('response.completed', 'response.done'):
      break
  reply.add('' if reply.sent or reply.kept else beside, last=True)
  used = answer.get('usage') or {}
  tokens, out, read = used.get('input_tokens') or 0, used.get('output_tokens') or 0, (used.get('input_tokens_details') or {}).get('cached_tokens') or 0
  return {'used': tokens + out, 'read': read, 'written': 0, 'new': tokens - read, 'out': out, 'version': answer.get('model'), **({'made_up': reply.over} if reply.over else {})}, thought


def attempt(ask, settings):
  """Ask once. Agents with the same instructions share one session: OpenAI looks for its cache there alone, and they begin alike."""
  name, effort = ask['model'].partition('/')[2], ask['effort']
  path, places, refused = os.path.expanduser(settings['login']['file']), thoughts(name, ask), None
  mine = places[-1]
  session = hashlib.sha256((ask['system'] or '').encode()).hexdigest()[:32]
  while True:
    held = credential(path, refused)
    # The system text is the first message, since in the field `instructions` the server keeps it out of its cache for gpt-6.3-astra: 7,530 of 10,637 tokens were new at each ask.
    body = {'model': name, 'input': [{'type': 'message', 'role': 'developer', 'content': [{'type': 'input_text', 'text': ask['system'] or 'Reply with one Python program.'}]}] + items(ask, places), 'tools': [TOOL], 'tool_choice': 'auto', 'parallel_tool_calls': False, 'store': False, 'stream': True, 'include': ['reasoning.encrypted_content'],
      'prompt_cache_key': session, 'reasoning': dict({'summary': 'auto'}, **{'effort': effort} if effort else {}), 'text': {'format': {'type': 'text'}, 'verbosity': 'low'}}
    more = {'session-id': session, 'x-client-request-id': session, 'openai-beta': 'responses=experimental', 'Accept': 'text/event-stream', 'Content-Type': 'application/json'}
    try:
      used, thought = listen(urllib.request.Request(API + '/responses', json.dumps(body).encode(), dict(heads(held), **more)), settings['quiet'], settings['stall'])
      if thought:
        tidy(lambda: save(mine, thought))
      tidy(lambda: touch(ANSWERED))
      return dict(used, window=window(name, held), keeps=None, who=PAYER, usd=price(name, used), plan=True), held
    except urllib.error.HTTPError as no:
      said = no.read().decode(errors='replace')
      tidy(lambda heads=no.headers: limits(heads))
      if no.code == 401 and not refused:
        refused = held['access']  # another process may have renewed it, or this one does
      elif places and no.code == 400 and re.search('encrypted|reasoning', said):
        places = ()  # what another account or an older model thought is no use here
      elif no.code == 401:
        raise Fault('needs a person', 'OpenAI refuses the login of Codex. ' + SIGN)
      else:
        raise refusal(no.code, said)


def touched(path):
  try:
    return os.path.getmtime(path)
  except OSError:
    return 0


def touch(path):
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'a'):
    os.utime(path)


def lifted(began, login):
  """Whether to ask again before the reset: somebody signed in since, another ask was answered, or nobody asked for a minute. Then this one alone asks."""
  if max(touched(login), touched(ANSWERED)) > began:
    return True
  try:
    with alone(TRIED):
      mine = time.time() - touched(TRIED) >= SOON
      mine and touch(TRIED)
      return mine
  except OSError:
    return time.time() - began >= SOON  # a disk that takes nothing holds nobody back


def who():
  """Say who answers for each model that stdin names, before anybody asks one, and which models the account has, with how much each reads."""
  ask = json.load(sys.stdin)
  try:
    held = credential(os.path.expanduser(ask['settings']['login']['file']))
  except Fault as no:
    return print(json.dumps(dict.fromkeys(ask['models'], {'who': None, 'why': no.args[1]})))
  except (OSError, http.client.HTTPException, ValueError):  # the login is renewed by the next reply
    held = None
  try:
    all_ = held and known(held)
  except (OSError, http.client.HTTPException, ValueError, KeyError):  # with no network what it said last stands
    all_ = None
  all_ = {'codex/' + name: reads or None for name, reads in (all_ or load(os.path.join(STATE, 'models.json')).get('models') or {}).items()}
  print(json.dumps({model: {'who': PAYER, 'why': None, 'has': {name: reads for name, reads in all_.items() if fnmatch.fnmatch(name, model)}} for model in ask['models']}))


def awaits(path, since):
  """Wait until somebody signed in after that moment, here or in another session. The time of the file says it, since a login that OpenAI refused looks like one that serves."""
  told = False
  while not os.path.exists(path) or os.path.getmtime(path) <= since:
    told = told or not print('Nobody signed in to ChatGPT yet', flush=True)
    time.sleep(1)


def silent(began):
  """Since when OpenAI gives no answer, for an ask that got none since `began`. Each ask of this machine says the same moment, so a window shows one cause once."""
  known = load(SILENT)
  since = known['since'] if time.time() - known.get('last', 0) < 120 else began  # two waits
  tidy(lambda: save(SILENT, {'since': since, 'last': time.time()}))
  return since


def for_long(until, kit):
  """A limit that ends only hours later is one cause for all that wait on it: the window shows one row for the same `down`, and who asked such an agent is told. Two answers of a host name its end a second apart."""
  if until - time.time() < 900:
    return '', {}
  return ', until %s, and another model goes on meanwhile once /config kits.%s.fallback names it' % (time.strftime('%a %H:%M', time.localtime(until)), kit), {'down': round(until / 600) * 600}


def main():
  if sys.argv[1:2] == ['who']:
    return who()
  if sys.argv[1:2] == ['first']:
    return first()
  if sys.argv[1:2] == ['login']:
    try:
      return login(os.path.expanduser(sys.argv[2]), '--device' in sys.argv)
    except (OSError, http.client.HTTPException) as no:
      raise Fault('no network', 'OpenAI cannot be reached (%s). Say /codex_login once more' % (getattr(no, 'reason', None) or no))
  if sys.argv[1:2] == ['signed']:
    return awaits(os.path.expanduser(sys.argv[2]), float(sys.argv[3]))
  ask = load('ask.json')
  settings = dict({'login': {'file': '~/.config/furb/auth/codex.json'}, 'quiet': 30, 'stall': 600}, **ask.get('settings') or {})
  failed, down = 0, None  # how often a host failed: `furb run` ends by it, and never for a limit, whose end is known
  for tries in itertools.count(1):
    try:
      done, held = attempt(ask, settings)
      say(done=done)
      return tidy(lambda: os.path.exists(SILENT) and os.remove(SILENT), lambda: resets(held))
    except Fault as no:
      kind, why, until = (*no.args, 0)[:3]
    except (OSError, http.client.HTTPException) as no:
      kind, why, until = 'no network', 'OpenAI cannot be reached (%s)' % (getattr(no, 'reason', None) or no), 0
    if kind not in AGAIN:
      sys.exit('%s: %s' % (kind, why))
    if kind == 'limit' and until - time.time() > 60 and settings.get('fallback'):
      sys.exit('limit: %s [%d %s]' % (why, until, settings['fallback']))  # the kit patience takes that model until then
    say(again=True)  # the words of a thought that broke off go
    began, place = time.time(), os.path.expanduser(settings['login']['file'])
    kind == 'limit' and tidy(lambda: touch(TRIED))
    until, failed = max(until, time.time() + min(60, 2 ** tries)), failed + (kind != 'limit')
    down = silent(down or time.time()) if kind in DOWN else None
    more, long = for_long(until if kind == 'limit' else 0, 'codex')
    say(waits='%s: %s%s. Nothing is lost: try %d comes at %s%s' % (kind, why, more, tries + 1, time.strftime('%H:%M:%S' if until < time.time() + 3600 else '%a %H:%M', time.localtime(until)), ', or a minute after the limit is lifted' * (kind == 'limit' and until > began + SOON)), until=until, **{'tries': failed} if kind != 'limit' else {}, **{'down': down} if down else long)
    while time.time() < until and not (kind == 'limit' and lifted(began, place)):  # the clock of the wall also passes while the machine sleeps
      time.sleep(min(2, max(0.05, until - time.time())))
      if os.getppid() != PARENT:
        sys.exit('who asked is gone')


def first():
  """Say which model and effort a person set in the program codex, and when he last used it, for the first start of furb. No model is one that he left to codex."""
  folder = os.path.expanduser(os.environ.get('CODEX_HOME') or '~/.codex')
  used = [os.path.getmtime(path) for path in (os.path.join(folder, name) for name in ('config.toml', 'history.jsonl')) if os.path.exists(path)]
  try:
    with open(os.path.join(folder, 'config.toml')) as file:
      text = file.read()
  except (OSError, ValueError):
    text = ''
  # Python 3.9 reads no TOML. What is asked for stands as a word in quotes, before the first table or in the one of his profile.
  parts = re.split(r'(?m)^[ \t]*\[+[ \t]*([^\]\n]*?)[ \t]*\]+.*$', text)
  said = lambda part: dict(re.findall(r'(?m)^[ \t]*(model|model_reasoning_effort|model_provider|profile)[ \t]*=[ \t]*["\']([^"\'\n]*)["\']', part))
  held, tables = said(parts[0]), dict(zip(parts[1::2], parts[2::2]))
  name = held.get('profile')
  held.update(next((said(tables[key]) for key in ('profiles.%s' % name, 'profiles."%s"' % name) if name and key in tables), {}))
  model = held.get('model') if held.get('model_provider', 'openai') == 'openai' else None  # another one is no model of his subscription
  effort = held.get('model_reasoning_effort')
  print(json.dumps({'model': model and 'codex/' + model + ('/' + effort if effort not in (None, 'none', 'minimal') else ''), 'at': max(used), 'of': 'Codex'} if used else None))


if __name__ == '__main__':
  try:
    main()
  except Fault as no:
    sys.exit('%s: %s' % no.args[:2])
