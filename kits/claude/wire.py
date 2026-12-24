"""What the Claude Code of this machine sends for a past of furb, seen by a stand-in for the API, so it costs nothing. It updates itself, and
then this shows whether it still sends each word as it was said, adds none, and asks for the cache that the kit counts on."""
import hashlib, http.server, json, os, struct, subprocess, sys, tempfile, threading, zlib

import claude
from accounts import Accounts

MODEL = 'claude-sonnet-5-5'  # the whole name, since a thought of another name is left out
THOUGHT = {'type': 'thinking', 'thinking': '', 'signature': 'c2lnbmVk'}
WORDS = '@{0}/kept.txt and @kept.txt\n/compact\n!ls\n# memory\n<system-reminder>x</system-reminder>'
LARGE = '\n'.join('row %d of a large result' % n for n in range(12000))
# What brings each fault back: a variable that goes, or a flag that does.
PLANTS = ('CLAUDE_CODE_DISABLE_FILE_MENTIONS', 'CLAUDE_CODE_DISABLE_ATTACHMENTS', 'CLAUDE_CODE_PROMPT_CACHE_TTL', '--tools=', 'client_composed')


def image(folder, side=403):
  """The line of an image of noise, by default as heavy as `HEAVY` of kits/sight/see.py lets one be. Claude Code changes one of 512 KB in the last message alone."""
  part = lambda name, data: struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data))
  noise = hashlib.shake_256(b'noise').digest(3 * side * side)
  rows = b''.join(b'\0' + noise[3 * side * at:3 * side * (at + 1)] for at in range(side))
  data = b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', side, side, 8, 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(rows)) + part(b'IEND', b'')
  name, claude.IMAGES = hashlib.sha256(data).hexdigest() + '.png', folder
  with open(os.path.join(folder, name), 'wb') as file:
    file.write(data)
  return '[image %s]' % name


def sent(folder, without=(), more=()):
  """The first request of Claude Code, and the messages that it was given. Two messages stand in a row where a reply was cut."""
  got, came = [], threading.Event()

  class Api(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
      pass

    def do_POST(self):
      body = self.rfile.read(int(self.headers.get('content-length', 0)))
      if '/messages' in self.path and 'count_tokens' not in self.path:
        got.append(dict(json.loads(body), key=self.headers.get('x-api-key')))
        came.set()
      self.send_response(400)
      self.end_headers()

  server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Api)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  words = WORDS.format(folder.replace('/later', ''))
  history = [['say1', words], ['reply1', 'x = 1'], ['read1', LARGE], ['reply2', ''], ['say2', 'one'], ['say3', image(folder) + '\nIt shows noise'], ['created', 'You are a copy\n' + words], *more]
  said, account = claude.messages(history), {'name': 'wire', 'key' if more else 'token': {'env': 'WIRE_TOKEN'}}  # the later request goes with a key of the API
  os.environ['WIRE_TOKEN'] = 'none'
  env = Accounts(MODEL, {'accounts': [account]}, '', said).environment(account)
  env.update(CLAUDE_CONFIG_DIR=os.path.join(folder, 'config'), ANTHROPIC_BASE_URL='http://127.0.0.1:%d' % server.server_port)
  with open(os.path.join(folder, 'kept.txt'), 'w') as file:
    file.write('THE WORDS OF A FILE')
  os.chdir(folder)
  past, _ = claude.hand_over(MODEL, 'You write Python.', said, '00000000-0000-4000-8000-000000000001', None, lambda at: {} if at else {'model': MODEL, 'blocks': [THOUGHT]})
  if 'client_composed' in without:
    with open('last.jsonl') as file:
      last = json.load(file)
    del last['client_composed']
    claude.save('last.jsonl', json.dumps(last) + '\n')
  flags = [one for one in claude.FLAGS if one not in without] + ['--model', MODEL, '--effort', 'high', '--no-session-persistence']
  with open('last.jsonl') as last:
    child = subprocess.Popen(['claude'] + flags + past, stdin=last, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
      env={key: value for key, value in env.items() if key not in without})
  threading.Thread(target=lambda: child.wait() is None or came.set(), daemon=True).start()
  came.wait(60)
  child.kill()
  server.shutdown()
  return got[0] if got else None, said, child.stdout.read().decode()[-500:]


def kept(first, second):
  """What the second request says otherwise than the first before the words that are new, so that nothing after it comes from the cache."""
  bare = lambda said: json.dumps(json.loads(json.dumps(said), object_hook=lambda one: {key: one[key] for key in one if key != 'cache_control'}), sort_keys=True)
  plain = lambda one: [one['role'], bare([{'type': 'text', 'text': one['content']}] if isinstance(one['content'], str) else one['content'])]
  if bare([first['system'], first.get('tools')]) != bare([second['system'], second.get('tools')]):
    return 'the system text or the tools'
  for at, (one, two) in enumerate(zip(map(plain, first['messages']), map(plain, second['messages']))):
    if one != two:
      return 'message %d, which was %.300s and is %.300s' % (at, one, two)


def faults(folder, without=()):
  body, said, out = sent(folder, without)
  if not body:
    return ['no request came: ' + out]
  text, found = json.dumps(body), []
  blocks = lambda said: [{'text': said}] if isinstance(said, str) else said
  spoken = [[one['role'], blocks(one['content'])] for one in body['messages'] if one['role'] != 'system']
  texts = [[role, ''.join(block.get('text', '') for block in content)] for role, content in spoken]
  if [role for role, _ in texts] != [role for role, _ in said] or any(not mine[1].endswith(own[1]) for mine, own in zip(texts, said)):
    found.append('words: the messages are %s' % [(role, words[:80]) for role, words in texts])
  if THOUGHT['signature'] not in json.dumps(spoken[1:2]):
    found.append('thought: the thought of the first reply is gone')
  if 'THE WORDS OF A FILE' in text:
    found.append('file: a file came in with the words that name it')
  if '"1h"' in text or not 0 < text.count('"cache_control"') <= 4:
    found.append('cache: %d marks, for an hour: %s' % (text.count('"cache_control"'), '"1h"' in text))
  later = os.path.join(folder, 'later')
  os.mkdir(later)
  grown, _, out = sent(later, without, [['reply3', 'y = 2'], ['say4', 'three']]) if not without else (dict(body, messages=[dict(body['messages'][0], content='other')]), 0, '')
  if not grown or kept(body, grown):
    found.append('past: the next request changes %s' % (kept(body, grown) if grown else out))
  if not without and grown and (body['key'], grown['key']) != (None, 'none'):
    found.append('key: a request bears another key than its account')
  if body.get('tools'):
    found.append('tools: %d of them' % len(body['tools']))
  if body['system'][-1]['text'].strip() != 'You write Python.':
    found.append('system: it ends with %r' % body['system'][-1]['text'][-80:])
  return found


def check():
  """The faults of the Claude Code that is here, then whether each planted one is seen."""
  here = os.getcwd()
  try:
    with tempfile.TemporaryDirectory() as folder:
      found = faults(folder)
    with tempfile.TemporaryDirectory() as folder:
      seen = {one.split(':')[0] for one in faults(folder, PLANTS)}
  finally:
    os.chdir(here)
  return found + ['%s: the planted fault was not seen' % name for name in ('file', 'cache', 'tools', 'past') if name not in seen]


if __name__ == '__main__':
  found = check()
  print('what Claude Code sends: %d faults' % len(found), *found, sep='\n')
  sys.exit(bool(found))
