#!/usr/bin/env python3
"""Turns an ask of a mind into a reply of a model of OpenRouter: it reads ask.json and writes JSON lines, text, waits, and done at the end.

A model is named openrouter/<maker>/<model>, and an effort can follow. The maker can be left out when one model alone has that name. The same
turns always give the same bytes, so the host of the model reads them from its cache."""
import hashlib, http.client, itertools, json, os, queue, re, subprocess, sys, threading, time, urllib.error, urllib.request

EFFORTS = 'none|minimal|low|medium|high|xhigh|max'
CURED = (408, 409, 425, 429, 500, 502, 503, 504, 520, 522, 524, 529)  # what a later try can cure
HINTS = {401: 'OpenRouter refuses the key: ', 402: 'OpenRouter has no credit left, add some at https://openrouter.ai/credits: '}
ENDS = {None: 'the reply was cut', 'length': 'the reply was longer than the model may write', 'content_filter': 'a filter of the host stopped it'}


def say(**line):
  print(json.dumps(line), flush=True)


class Fault(Exception):
  """Why a try gave no whole reply, then whether another try can cure it, then when, in seconds since the epoch."""


def refusal(status, said, headers, sent=False):
  """What an error means. A header names the end of a limit, in seconds from now or in milliseconds since the epoch."""
  after, reset = headers.get('Retry-After') or '', headers.get('X-RateLimit-Reset') or ''
  until = time.time() + int(after) if after.isdigit() else int(reset) / 1000 if reset.isdigit() else 0
  return Fault('%s%s (%s)' % (HINTS.get(status, ''), said.strip()[:500], status), status in CURED and not sent, until)


def secret(place):
  """The secret that a setting names. A failure names the place and never the secret."""
  found = os.environ.get(place.get('env', ''), '')
  if 'env' not in place:
    keychain = ['security', 'find-generic-password', '-w', '-s', place.get('keychain', '')]
    words = ['cat', os.path.expanduser(place['file'])] if 'file' in place else keychain
    found = subprocess.run(words, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode()
  if not found.strip():
    raise Fault('No key of OpenRouter in %s. Make one at https://openrouter.ai/keys' % json.dumps(place))
  return found.strip()


def messages(ask):
  """The system text, then the turns, with what stands together in one message. A reply or a crafted one is of the model."""
  whose = lambda turn: 'assistant' if turn[0].startswith(('reply', 'craft')) else 'user'
  made, more = [{'role': 'system', 'content': ask['system']}] * bool(ask['system']), whose(ask['turns'][-1]) == 'assistant'
  for role, turns in itertools.groupby(ask['turns'] + [['go on', '']] * more, whose):
    texts = [(text.strip() and text or 'pass') if role == 'assistant' else '#%s\n%s' % (name, text) for name, text in turns]
    made.append({'role': role, 'content': '\n\n'.join(texts)})
  return made


class Reply:
  """The text of the reply as it comes, with no fence around it."""
  kept, sent, fenced = '', False, False

  def add(self, text, last=False):
    self.kept += text
    if not self.sent and not self.fenced:
      if not last and re.fullmatch(r'\s*(`{0,2}|```[^\n]*)', self.kept):
        return  # it may still become the line that opens a fence
      self.kept, self.fenced = re.subn(r'\A\s*```[^\n]*\n', '', self.kept)
    end = re.search(r'\n?`{0,3}\s*\Z', self.kept).start() if self.fenced else len(self.kept)
    piece, self.kept = self.kept[:end], self.kept[end:]
    piece += self.kept * (last and self.kept.strip() != '```')
    self.sent = self.sent or bool(piece)
    piece and say(text=piece)


def listen(request, quiet, stall):
  """Say one reply as it comes, and give what it used. A comment of OpenRouter only says that the host has not begun."""
  box, reply, used, why, heard, told = queue.Queue(), Reply(), {}, None, time.time(), None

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
        raise Fault('the model said nothing for %d seconds' % stall, not reply.sent)
      told = 'quiet'
      say(waits='The model has said nothing for %d seconds. It is asked again then' % quiet, until=heard + stall)
      continue
    if isinstance(line, Exception):
      raise Fault(ENDS[None]) if reply.sent else line
    if line == b'[DONE]':
      break
    heard, event = time.time(), json.loads(line)
    if event.get('error'):
      raise refusal(event['error'].get('code'), str(event['error'].get('message')), {}, reply.sent)
    used = event.get('usage') or used
    for choice in event.get('choices') or []:
      delta, why = choice.get('delta') or {}, choice.get('finish_reason') or why
      reply.add(delta.get('content') or '')
      if delta.get('reasoning') and told != 'thinks':
        told = 'thinks'
        say(waits='The model thinks', until=None)
  reply.add('', last=True)
  if why != 'stop':
    raise Fault(ENDS.get(why, 'the reply stopped: %s' % why), why in (None, 'error') and not reply.sent)
  tokens, out, parts = used.get('prompt_tokens') or 0, used.get('completion_tokens') or 0, used.get('prompt_tokens_details') or {}
  read, written = parts.get('cached_tokens') or 0, parts.get('cache_write_tokens') or 0
  return {'used': tokens + out, 'read': read, 'written': written, 'new': tokens - read - written, 'out': out}


def attempt(ask, settings):
  """Ask once. The name of the mind and its first turn keep a conversation on the host that holds its cache."""
  url = (os.environ.get('OPENROUTER_BASE_URL') or settings['url']).rstrip('/')
  heads = {'Authorization': 'Bearer ' + secret(settings['key']), 'Content-Type': 'application/json', 'X-Title': 'furb'}
  name, effort = re.fullmatch(r'[^/]+/(.+?)(?:/(%s))?' % EFFORTS, ask['model']).groups()
  if '/' not in name:
    with urllib.request.urlopen(urllib.request.Request(url + '/models', headers=heads), timeout=60) as answer:
      found = [one['id'] for one in json.load(answer)['data'] if one['id'].split('/')[-1] == name]
    if len(found) != 1:
      raise Fault('%s names %s of OpenRouter. Write openrouter/<maker>/<model>' % (name, ', '.join(found) or 'no model'))
    name = found[0]
  body = {'model': name, 'messages': messages(ask), 'stream': True, 'usage': {'include': True}, 'reasoning': effort and {'effort': effort},
    'provider': settings['hosts'] and {'order': settings['hosts'], 'allow_fallbacks': False},
    'cache_control': name.startswith('anthropic/') and {'type': 'ephemeral'},
    'session_id': hashlib.sha256(json.dumps([ask.get('mind'), ask['system'], ask['turns'][:1]]).encode()).hexdigest()}
  body = json.dumps({key: value for key, value in body.items() if value}).encode()
  return listen(urllib.request.Request(url + '/chat/completions', body, heads), settings['quiet'], settings['stall'])


def main():
  ask = json.load(open('ask.json'))
  given = {'key': {'env': 'OPENROUTER_API_KEY'}, 'url': 'https://openrouter.ai/api/v1', 'hosts': [], 'quiet': 30, 'stall': 600}
  for tries in itertools.count(1):
    try:
      return say(done=attempt(ask, dict(given, **ask.get('settings') or {})))
    except urllib.error.HTTPError as no:
      why, cured, until = refusal(no.code, no.read().decode(errors='replace'), no.headers).args
    except (OSError, http.client.HTTPException) as no:
      why, cured, until = 'OpenRouter cannot be reached (%s)' % (getattr(no, 'reason', None) or no), True, 0
    except Fault as no:
      why, cured, until = (*no.args, False, 0)[:3]
    if not cured:
      sys.exit(why)
    until = max(until, time.time() + min(60, 2 ** tries))
    say(waits='%s. It is asked again then' % why, until=until)
    while time.time() < until:  # the clock of the wall also passes while the machine sleeps
      time.sleep(min(20, max(0.05, until - time.time())))


main()
