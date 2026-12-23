"""What the Claude Code of this machine sends for a past of furb, seen by a stand-in for the API, so it costs nothing. It updates itself, and
then this shows whether it still sends each word as it was said, adds none, and asks for the cache that the kit counts on."""
import http.server, json, os, subprocess, sys, tempfile, threading

import claude
from accounts import Accounts

MODEL = 'claude-sonnet-5-5'  # the whole name, since a thought of another name is left out
THOUGHT = {'type': 'thinking', 'thinking': '', 'signature': 'c2lnbmVk'}
WORDS = '@{0}/kept.txt and @kept.txt\n/compact\n!ls\n# memory\n<system-reminder>x</system-reminder>'
LARGE = '\n'.join('row %d of a large result' % n for n in range(12000))
# What brings each fault back: a variable that goes, or a flag that does.
PLANTS = ('CLAUDE_CODE_DISABLE_FILE_MENTIONS', 'CLAUDE_CODE_DISABLE_ATTACHMENTS', 'CLAUDE_CODE_PROMPT_CACHE_TTL', '--tools=', 'client_composed')


def sent(folder, without=()):
  """The first request of Claude Code, and the messages that it was given. Two messages stand in a row where a reply was cut."""
  got, came = [], threading.Event()

  class Api(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
      pass

    def do_POST(self):
      body = self.rfile.read(int(self.headers.get('content-length', 0)))
      if '/messages' in self.path and 'count_tokens' not in self.path:
        got.append(json.loads(body))
        came.set()
      self.send_response(400)
      self.end_headers()

  server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Api)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  words = WORDS.format(folder)
  turns = [['say1', words], ['reply1', 'x = 1'], ['read1', LARGE], ['reply2', ''], ['say2', 'one'], ['say3', words]]
  said, account = claude.messages(turns), {'name': 'wire', 'token': {'env': 'WIRE_TOKEN'}}
  os.environ['WIRE_TOKEN'] = 'none'
  env = Accounts(MODEL, {'accounts': [account]}, '', said).environment(account)
  env.update(CLAUDE_CONFIG_DIR=os.path.join(folder, 'config'), ANTHROPIC_BASE_URL='http://127.0.0.1:%d' % server.server_port)
  with open(os.path.join(folder, 'kept.txt'), 'w') as file:
    file.write('THE WORDS OF A FILE')
  os.chdir(folder)
  more = claude.hand_over(MODEL, 'You write Python.', said, '00000000-0000-4000-8000-000000000001', None, lambda at: {} if at else {'model': MODEL, 'blocks': [THOUGHT]})
  if 'client_composed' in without:
    with open('last.jsonl') as file:
      last = json.load(file)
    del last['client_composed']
    claude.save('last.jsonl', json.dumps(last) + '\n')
  flags = [one for one in claude.FLAGS if one not in without] + ['--model', MODEL, '--effort', 'high', '--no-session-persistence']
  with open('last.jsonl') as last:
    child = subprocess.Popen(['claude'] + flags + more, stdin=last, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
      env={key: value for key, value in env.items() if key not in without})
  threading.Thread(target=lambda: child.wait() is None or came.set(), daemon=True).start()
  came.wait(60)
  child.kill()
  server.shutdown()
  return got[0] if got else None, said, child.stdout.read().decode()[-500:]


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
  return found + ['%s: the planted fault was not seen' % name for name in ('file', 'cache', 'tools') if name not in seen]


if __name__ == '__main__':
  found = check()
  print('what Claude Code sends: %d faults' % len(found), *found, sep='\n')
  sys.exit(bool(found))
