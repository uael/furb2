#!/usr/bin/env python3
"""try.py: does mcp.py speak with a server as it should? This file is the server too, over a pipe and at an address. Each case has a planted fault."""
# /// script
# [tool.furb.mcp]
# when = "after"
# reads = ["kits/mcp"]
# ///
import http.server, json, os, re, shutil, signal, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = [
  {'name': 'take-shot', 'description': 'Take an image. It is small.', 'inputSchema': {'type': 'object', 'properties': {'full': {'type': 'boolean'}, 'of': {'type': 'string'}}, 'required': ['of']}},
  {'name': 'count', 'description': 'Count the calls.', 'inputSchema': {'type': 'object', 'properties': {'by': {'anyOf': [{'type': 'integer'}, {'type': 'null'}]}, 'kind': {'enum': ['a', 'b']}, 'of': {'type': 'array', 'items': {'type': 'string'}}}}}]
LINES = "take-shot(of: str, full: bool = None)  Take an image.\ncount(by: int | None = None, kind: 'a' | 'b' = None, of: list[str] = None)  Count the calls.\n"
state = {'calls': 0}


def answer(said, token):
  """What the server says to one request."""
  method, words = said['method'], said.get('params') or {}
  if method == 'initialize':
    return {'result': {'protocolVersion': words['protocolVersion'], 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'try', 'version': '1'}}}
  if method == 'tools/list':
    at = int(words.get('cursor') or 0)
    return {'result': {'tools': TOOLS[at:at + 1], **({'nextCursor': '1'} if at == 0 else {})}}
  if method == 'resources/list':
    return {'result': {'resources': [{'uri': 'x:y'}]}}
  if method != 'tools/call':
    return {'error': {'code': -32601, 'message': 'no method ' + method}}
  name, given = words['name'], words['arguments']
  if name == 'take-shot':
    return {'result': {'content': [{'type': 'text', 'text': 'of ' + given['of']}, {'type': 'image', 'mimeType': 'image/png', 'data': 'iVBORw=='}]}}
  if given.get('kind') == 'b':
    return {'result': {'isError': True, 'content': [{'type': 'text', 'text': 'b cannot be counted'}]}}
  if given.get('by') == 9:
    time.sleep(1)
  state['calls'] += 1
  return {'result': {'content': [], 'structuredContent': {'calls': state['calls'], 'token': token}}}


def serve():
  print('hello, this is no JSON', flush=True)
  for line in sys.stdin:
    said = json.loads(line)
    if said.get('params', {}).get('arguments', {}).get('kind') == 'dies':
      sys.exit('it fell over')
    if 'method' in said and 'id' in said:
      if said['method'] == 'tools/call':
        print(json.dumps({'jsonrpc': '2.0', 'id': 'q', 'method': 'ping'}), flush=True)
        if 'result' not in json.loads(sys.stdin.readline()):
          sys.exit('no answer to a ping')
      print(json.dumps(dict(answer(said, os.environ.get('TRY_TOKEN')), jsonrpc='2.0', id=said['id'])), flush=True)


class Web(http.server.BaseHTTPRequestHandler):
  def log_message(self, *_):
    pass

  def do_POST(self):
    said = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
    if self.headers.get('Authorization') != 'Bearer secret-1':
      return self.give(401, b'who are you')
    if said['method'] != 'initialize' and (self.headers.get('Mcp-Session-Id') != 's1' or not self.headers.get('MCP-Protocol-Version')):
      return self.give(400, b'no session')
    if 'id' not in said:
      return self.give(202, b'')
    got = json.dumps(dict(answer(said, 'web'), id=said['id']))
    self.give(200, ('event: message\ndata: {"method": "notifications/progress"}\n\nid: 1\ndata: %s\n\n' % got).encode(), 'text/event-stream')

  def give(self, status, body, kind='text/plain'):
    self.send_response(status)
    self.send_header('Content-Type', kind)
    self.send_header('Content-Length', str(len(body)))
    self.send_header('Mcp-Session-Id', 's1')
    self.end_headers()
    self.wfile.write(body)


US = '%s %s serve' % (sys.executable, os.path.abspath(__file__))
PIPE = {'name': 'pipe', 'command': US, 'token': {'env': 'HELD'}, 'variable': 'TRY_TOKEN'}
AT = {'name': 'at', 'url': '{at}', 'token': {'env': 'HELD'}}
# Each case: its calls as (words, given, exit, what stdout is or stderr holds), and a fault as (old, new).
CASES = {
  'servers': ([(['servers'], {}, 0, r'^pipe: .*serve \S+ \(kits.mcp.servers\)\nat: http.*\nfile: \S+ .*mcp.json\)\n$')], ("found.setdefault(name, (one, os.path", "found.get(name, (one, os.path")),
  'tools': ([(['tools', 'pipe'], {}, 0, '^' + re.escape(LINES) + '$')], ("name not in must)", "0)")),
  'pages of tools': ([(['tools', 'at'], {}, 0, r'\ncount\(')], ("if not got.get('nextCursor'):", "if True:")),
  'image': ([(['call', 'pipe', 'take-shot'], {'of': 'it'}, 0, r'^of it\n\[image/png: (\S+\.png)\]\n$')], ("raw = base64.b64decode(data)", "raw = data")),
  'one process': ([(['call', 'pipe', 'count'], {}, 0, '"calls": 1,'), (['call', 'pipe', 'count'], {}, 0, '"calls": 2,')], ("      door.connect(path)\n      return door\n    except", "      raise OSError\n    except")),
  'a token': ([(['call', 'pipe', 'count'], {}, 0, '"token": "secret-1"')], ("env[one.get('variable') or 'TOKEN'] =", "env['OTHER'] =")),
  'an address': ([(['call', 'at', 'count'], {}, 0, '"token": "web"'), (['ask', 'at', 'resources/list'], {}, 0, '"x:y"')], ("self.heads['Mcp-Session-Id'] = ", "self.last = ")),
  'no sign-in': ([(['tools', 'closed'], {}, 1, '401: who are you It wants a sign-in')], ("SIGN_IN * (why.code in (401, 403))", "''")),
  'an error': ([(['call', 'pipe', 'count'], {'kind': 'b'}, 1, 'pipe: b cannot be counted')], ("if got.get('isError'):", "if False:")),
  'no method': ([(['ask', 'pipe', 'none'], {}, 1, 'pipe: no method none')], ("  if 'error' in got:\n    raise", "  if False:\n    raise")),
  'it dies': ([(['call', 'pipe', 'count'], {'kind': 'dies'}, 1, 'exit 1. It wrote:\nit fell over'), (['call', 'pipe', 'count'], {}, 0, '"calls": 1,')], ("raise Fault(self.ended)", "raise Fault('it ended')")),
  'no program': ([(['tools', 'gone'], {}, 1, 'gone: none-such does not start: No such file')], ("raise Fault('%s does not start", "raise OSError('%s does not start")),
  'no name': ([(['tools', 'none'], {}, 1, 'no server is named none. There are pipe, at, ')], ("raise Fault('no server is named", "raise KeyError('no server is named")),
  'given': ([(['given'], {}, 0, r'^pipe: 2 tools\ngone: it cannot be reached: none-such does not start: No such file or directory\n$'), (['servers'], {}, 0, r'^pipe: \S+ .*\(for you alone\)\ngone: none-such \(for you alone\)\nat: ')], ("if file else {}", "if False else {}")),
  'given as it is': ([(['call', 'pipe', 'count'], {}, 0, r'"token": "\$\{NONE:-x\}"')], ("one if where == ALONE else filled(one)", "filled(one)")),
  'given late': ([(['given'], {}, 0, '^late: no answer in 1 s')], ("one.join(max(0, until - time.time()))", "one.join()")),
  'idle': ([(['call', 'pipe', 'count'], {'by': 9}, 0, '"calls": 1,'), (['call', 'pipe', 'count'], {}, 0, '"calls": 1,')], ("time.time() - state['last'] < IDLE", "True")),
}


def wrong(program, case, at, place):
  """What is wrong in a case, or nothing. No line may hold the token but the one with which the server says it."""
  folder = os.path.join(place, 'w')
  os.makedirs(folder)
  with open(os.path.join(folder, '.mcp.json'), 'w') as file:
    json.dump({'mcpServers': {'file': {'command': sys.executable, 'args': ['${NONE:-x}']}, 'pipe': {'command': 'hidden'}}}, file)
  pipe = dict(PIPE, command='%s %s' % (US, place))  # the place tells whose server it is
  servers = [pipe, dict(AT, url=at), {'name': 'closed', 'url': at}, {'name': 'gone', 'command': 'none-such'}] if case != 'servers' else [pipe, dict(AT, url=at)]
  alone = os.path.join(place, 'alone.json') if case.startswith('given') else ''
  if alone:
    with open(alone, 'w') as file:
      mine = {'pipe': {'command': sys.executable, 'args': [os.path.abspath(__file__), 'serve', place, 'alone'], 'env': {'TRY_TOKEN': '${NONE:-x}'}}, 'gone': {'command': 'none-such', 'args': []}}
      json.dump({'mcpServers': {'late': {'command': 'sleep', 'args': ['8']}} if case == 'given late' else mine}, file)
  env = dict(os.environ, HELD='secret-1', HOME=place, TMPDIR=place, FURB_MCP_IDLE='0.4' if case == 'idle' else '4', FURB_MCP_LATE='1' if case == 'given late' else '20')
  for at_, (words, given, code, want) in enumerate(CASES[case][0]):
    if at_ and case == 'idle':
      time.sleep(1.5)
    try:
      got = subprocess.run([sys.executable, '-B', program] + words, input=json.dumps({'servers': servers, 'given': given, 'file': alone}).encode(), cwd=folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    except subprocess.TimeoutExpired:
      return '%s never ends' % words
    out, err = got.stdout.decode(), got.stderr.decode()
    found = re.search(want, out if code == 0 else err)
    if got.returncode != code or not found or 'Traceback' in err or case != 'a token' and 'pipe' not in words and 'secret-1' in out + err:
      return '%s: exit %s, %r, %r' % (words, got.returncode, out[-600:], err[-600:])
    if case == 'image' and open(found[1], 'rb').read() != b'\x89PNG':
      return 'the file of the image holds something else'


def main():
  server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Web)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  at, failed, base = 'http://127.0.0.1:%d/' % server.server_port, [], tempfile.mkdtemp()
  running = lambda what: [int(pid) for pid in subprocess.run(['pgrep', '-f', '%s.*%s' % (re.escape(base), what)], stdout=subprocess.PIPE).stdout.split()]
  with open(os.path.join(HERE, 'mcp.py')) as file:
    source = file.read()

  def both(case):
    old, new = CASES[case][1]
    folder = tempfile.mkdtemp(dir=base)
    right, fault = os.path.join(folder, 'right.py'), os.path.join(folder, 'fault.py')
    for path, text in ((right, source), (fault, source.replace(old, new))):
      with open(path, 'w') as file:
        file.write(text)
    return case, wrong(right, case, at, os.path.join(folder, 'r')), old in source and wrong(fault, case, at, os.path.join(folder, 'f'))

  with ThreadPoolExecutor(14) as pool:
    for case, bad, seen in pool.map(both, CASES):
      bad and failed.append('%s: %s' % (case, bad))
      seen or failed.append('%s: the planted fault was not seen' % case)
  # What a planted fault leaves is ended here, and it shows that this look finds what still runs. All else ends by itself.
  endless, until = running('fault.py hold'), time.time() + 15
  endless or failed.append('no process of a planted fault was found, so nothing is known of what still runs')
  for pid in endless:
    os.kill(pid, signal.SIGKILL)
  while running('') and time.time() < until:
    time.sleep(0.1)
  left = running('')
  left and failed.append('%d processes still run once nobody asks' % len(left))
  for pid in left:
    os.kill(pid, signal.SIGKILL)
  shutil.rmtree(base)
  print('%d cases, each with a planted fault, %d wrong' % (len(CASES), len(failed)), *failed, sep='\n')
  sys.exit(bool(failed))


if __name__ == '__main__':
  serve() if sys.argv[1:2] == ['serve'] else main()
