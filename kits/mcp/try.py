#!/usr/bin/env python3
"""try.py: does mcp.py speak with a server as it should? This file is the server too, over a pipe and at an address. Each case has a planted fault."""
# /// script
# [tool.furb.mcp]
# when = "after"
# reads = ["kits/mcp"]
# ///
import base64, glob, hashlib, http.server, json, os, re, shlex, shutil, signal, subprocess, sys, tempfile, threading, time, urllib.parse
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
  if given.get('by') == 10:  # it hangs, and does not hear that its stdin closed
    with open(os.path.join(sys.argv[2], 'hangs'), 'w') as file:
      file.write(str(os.getpid()))
    time.sleep(12)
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

  def at(self, path):
    return 'http://%s%s' % (self.headers['Host'], path)

  def do_GET(self):
    """The addresses of a sign-in, and the page where a person says yes, which this one does at once."""
    path, _, query = self.path.partition('?')
    if path == '/about':
      return self.give(200, json.dumps({'resource': self.at('/signed'), 'authorization_servers': [self.at('/who')], 'scopes_supported': ['read']}).encode())
    if path == '/.well-known/oauth-authorization-server/who':
      return self.give(200, json.dumps({'authorization_endpoint': self.at('/yes'), 'token_endpoint': self.at('/token'), 'registration_endpoint': self.at('/register')}).encode())
    words = dict(urllib.parse.parse_qsl(query))
    if path != '/yes' or [words[key] for key in ('client_id', 'scope', 'resource')] != ['c1', 'read', self.at('/signed')]:
      return self.give(404, b'nothing here')
    self.send_response(302)
    self.send_header('Location', words['redirect_uri'] + '?' + urllib.parse.urlencode({'code': words['code_challenge'], 'state': words['state']}))
    self.end_headers()

  def sign(self, body):
    """A token of a sign-in. The first is good for a look at the tools alone, so a call needs the next one."""
    if self.path == '/register':
      return self.give(201, json.dumps({'client_id': 'c1' if json.loads(body)['redirect_uris'][0].startswith('http://localhost:') else 'none'}).encode())
    words = dict(urllib.parse.parse_qsl(body.decode()))
    proved = base64.urlsafe_b64encode(hashlib.sha256(words.get('code_verifier', '').encode()).digest()).rstrip(b'=').decode()
    if words['client_id'] != 'c1' or words.get('refresh_token') != 'secret-1r' and words.get('code') != proved:
      return self.give(400, b'{"error": "invalid_grant"}')
    self.give(200, json.dumps({'access_token': 'secret-1b' if 'refresh_token' in words else 'secret-1a', 'refresh_token': 'secret-1r', 'expires_in': 3600}).encode())

  def do_POST(self):
    body = self.rfile.read(int(self.headers['Content-Length']))
    if self.path in ('/register', '/token'):
      return self.sign(body)
    said, has = json.loads(body), self.headers.get('Authorization')
    if self.path == '/signed':
      if has != 'Bearer secret-1b' and (has != 'Bearer secret-1a' or said['method'] == 'tools/call'):
        return self.give(401, b'who are you', about=self.at('/about'))
    elif has != 'Bearer secret-1':
      return self.give(401, b'who are you')
    if said['method'] != 'initialize' and (self.headers.get('Mcp-Session-Id') != 's1' or not self.headers.get('MCP-Protocol-Version')):
      return self.give(400, b'no session')
    if 'id' not in said:
      return self.give(202, b'')
    got = json.dumps(dict(answer(said, 'web'), id=said['id']))
    self.give(200, ('event: message\ndata: {"method": "notifications/progress"}\n\nid: 1\ndata: %s\n\n' % got).encode(), 'text/event-stream')

  def give(self, status, body, kind='text/plain', about=None):
    self.send_response(status)
    if about:
      self.send_header('WWW-Authenticate', 'Bearer resource_metadata="%s"' % about)
    self.send_header('Content-Type', kind)
    self.send_header('Content-Length', str(len(body)))
    self.send_header('Mcp-Session-Id', 's1')
    self.end_headers()
    self.wfile.write(body)


US = '%s %s serve' % (sys.executable, os.path.abspath(__file__))
PIPE = {'name': 'pipe', 'command': US, 'token': {'env': 'HELD'}, 'variable': 'TRY_TOKEN'}
AT = {'name': 'at', 'url': '{at}', 'token': {'env': 'HELD'}}
# One call hangs, and another one starts the server anew. & means that the next call does not wait for this one.
HANGS = [(['&', 'call', 'pipe', 'count'], {'by': 10}, 1, 'pipe: the server was started anew, so this call has no result'), (['anew', 'pipe'], {}, 0, '^' + re.escape(LINES) + '$'), (['call', 'pipe', 'count'], {}, 0, '"calls": 1,')]
# Each case: its calls as (words, given, exit, what stdout is or stderr holds), and a fault as (old, new).
CASES = {
  'servers': ([(['servers'], {}, 0, r'^pipe: .*serve \S+ \(kits.mcp.servers\)\nat: http.*\nfile: \S+ .*mcp.json\)\n$')], ("    found.setdefault(name, (one, where))", "    found.get(name, (one, where))")),
  'tools': ([(['tools', 'pipe'], {}, 0, '^' + re.escape(LINES) + '$')], ("name not in must)", "0)")),
  'pages of tools': ([(['tools', 'at'], {}, 0, r'\ncount\(')], ("if not got.get('nextCursor'):", "if True:")),
  'image': ([(['call', 'pipe', 'take-shot'], {'of': 'it'}, 0, r'^of it\n\[image/png: (\S+\.png)\]\n$')], ("raw = base64.b64decode(data)", "raw = data")),
  'one process': ([(['call', 'pipe', 'count'], {}, 0, '"calls": 1,'), (['call', 'pipe', 'count'], {}, 0, '"calls": 2,')], ("      if not anew:\n        return door\n", "")),
  'a token': ([(['call', 'pipe', 'count'], {}, 0, '"token": "secret-1"')], ("env[one.get('variable') or 'TOKEN'] =", "env['OTHER'] =")),
  'an address': ([(['call', 'at', 'count'], {}, 0, '"token": "web"'), (['ask', 'at', 'resources/list'], {}, 0, '"x:y"')], ("self.heads['Mcp-Session-Id'] = ", "self.last = ")),
  'no sign-in': ([(['tools', 'closed'], {}, 1, '401: who are you It wants a sign-in')], ("SIGN_IN * (why.code in (401, 403))", "''")),
  'signs in': ([(['tools', 'signed'], {}, 1, r'401: who are you It wants a sign-in: mcp\('), (['sign-in', 'signed'], {}, 0, r'^Sign in in the browser[^\n]*\nhttp\S+\n' + re.escape(LINES) + '$'), (['tools', 'signed'], {}, 0, r'\ncount\(')], ("code_verifier=proof", "code_verifier=state")),
  'a new token': ([(['sign-in', 'signed'], {}, 0, r'\ncount\('), (['call', 'signed', 'count'], {}, 0, '"token": "web"')], ("if why.code == 401 and token and not refused:", "if False:")),
  'brought': ([(['!', 'servers'], {}, 0, r'\nfile: the server file of \S+/w/.mcp.json changed or came just now[^\n]+\nours: '), (['brought'], {}, 0, r'"the server ours of \S+/w/.mcp.json": .*hidden, sha256 (?!.*mine-1)'), (['!', 'call', 'ours', 'count'], {}, 1, 'ours: the server ours of .* until a person says yes to it'), (['call', 'ours', 'count'], {}, 0, '"calls": 1,')], ("if held.get(said) != text:", "if False:")),
  'brought and changed': ([(['~', 'call', 'ours', 'count'], {}, 1, 'until a person says yes to it')], ("if held.get(said) != text:", "if said not in held:")),
  'brought and hidden': ([(['brought'], {}, 0, r'^(?!.*mine-1).*hidden, sha256')], ("if SECRET.search(key) and", "if False and")),
  'brought and taken back': ([(['call', 'ours', 'count'], {}, 0, '"calls": 1,'), (['!', 'end'], {}, 0, '^$'), (['call', 'ours', 'count'], {}, 0, '"calls": 1,')], ("    door.sendall(json.dumps(ANEW).encode() + b'\\n')\n    door.makefile().readline()\n\n\ndef asked", "    pass\n\n\ndef asked")),
  'brought by a plugin': ([(['!', 'servers'], {}, 0, r'\nturned: the server turned of the plugin more@b, which .claude/settings.json turns on changed or came'), (['servers'], {}, 0, r'\nturned: \S+ ')], ("bool(mine.get(plugin))", "True")),
  'plugins': ([(['servers'], {}, 0, r'\ninside: \S+/plug/run \(the plugin a@b\)\nsaid: \S+ .*\(the plugin a@b\)\n$')], ("if on[plugin] and places:", "if places:")),
  'codex': ([(['servers'], {}, 0, r'\nfile: [^\n]+\nnear: \S+ \(\S+/w/.codex/config.toml\)\ncoded: http\S+ \(~/.codex/config.toml\)\nplugged: http\S+ \(the plugin a@shop of Codex\)\n$'), (['call', 'coded', 'count'], {}, 0, '"token": "web"'), (['call', 'near', 'count'], {}, 0, '"token": "' + 'x' * 5 + '"')], ("one.get('enabled', True)", "True")),
  'plugins of codex': ([(['servers'], {}, 0, r'\nplugged: [^\n]+\n$')], ("if one.get('enabled') and roots", "if roots")),
  'a header of codex': ([(['call', 'coded', 'count'], {}, 0, '"token": "web"')], ("'${%s}' % place", "place")),
  'an error': ([(['call', 'pipe', 'count'], {'kind': 'b'}, 1, 'pipe: b cannot be counted')], ("if got.get('isError'):", "if False:")),
  'no method': ([(['ask', 'pipe', 'none'], {}, 1, 'pipe: no method none')], ("  if 'error' in got:\n    raise", "  if False:\n    raise")),
  'it dies': ([(['call', 'pipe', 'count'], {'kind': 'dies'}, 1, 'exit 1. It wrote:\nit fell over'), (['call', 'pipe', 'count'], {}, 0, '"calls": 1,')], ("raise Fault(self.ended)", "raise Fault('it ended')")),
  'no program': ([(['tools', 'gone'], {}, 1, 'gone: none-such does not start: No such file')], ("raise Fault('%s does not start", "raise OSError('%s does not start")),
  'no name': ([(['tools', 'none'], {}, 1, 'no server is named none. There are pipe, at, ')], ("raise Fault('no server is named", "raise KeyError('no server is named")),
  'given': ([(['given'], {}, 0, r'^pipe: 2 tools\ngone: it cannot be reached: none-such does not start: No such file or directory\n$'), (['servers'], {}, 0, r'^pipe: \S+ .*\(for you alone\)\ngone: none-such \(for you alone\)\nat: ')], ("if file else {}", "if False else {}")),
  'given as it is': ([(['call', 'pipe', 'count'], {}, 0, r'"token": "\$\{NONE:-x\}"')], ("one if where == ALONE else filled(one)", "filled(one)")),
  'given late': ([(['given'], {}, 0, '^late: no answer in 1 s')], ("one.join(max(0, until - time.time()))", "one.join()")),
  'anew': ([(['call', 'pipe', 'count'], {}, 0, '"calls": 1,'), (['anew', 'pipe'], {}, 0, '^' + re.escape(LINES) + '$'), (['call', 'pipe', 'count'], {}, 0, '"calls": 1,')], ("listed(one, what == 'anew')", "listed(one)")),
  'anew while it hangs': (HANGS, ("os.killpg(self.child.pid, signal.SIGKILL)", "self.child.kill()")),
  'anew tells who waits': (HANGS, ("held.ended = 'the server was started anew, so this call has no result'", "pass")),
  'anew with none held': ([(['anew', 'pipe'], {}, 0, '^' + re.escape(LINES) + '$'), (['anew', 'gone'], {}, 1, 'gone: none-such does not start')], ("    except OSError:\n      pass\n    door.close()", "    except ValueError:\n      pass\n    door.close()")),
  'idle': ([(['call', 'pipe', 'count'], {'by': 9}, 0, '"calls": 1,'), (['call', 'pipe', 'count'], {}, 0, '"calls": 1,')], ("time.time() - state['last'] < IDLE", "True")),
}


def wrong(program, case, at, place):
  """What is wrong in a case, or nothing. No line may hold the token but the one with which the server says it."""
  folder = os.path.join(place, 'w')
  os.makedirs(folder)
  with open(os.path.join(folder, '.mcp.json'), 'w') as file:
    json.dump({'mcpServers': {'file': {'command': sys.executable, 'args': ['${NONE:-x}']}, 'pipe': {'command': 'hidden'}}}, file)
  pipe = dict(PIPE, command='%s %s' % (US, place))  # the place tells whose server it is
  if case.startswith('anew'):
    pipe['command'] = shlex.join(['sh', '-c', '%s %s; true' % (US, place)])  # as npx, which runs the server below itself
  servers = [pipe, dict(AT, url=at), {'name': 'closed', 'url': at}, {'name': 'gone', 'command': 'none-such'}] if case != 'servers' else [pipe, dict(AT, url=at)]
  alone = os.path.join(place, 'alone.json') if case.startswith('given') else ''
  if alone:
    with open(alone, 'w') as file:
      mine = {'pipe': {'command': sys.executable, 'args': [os.path.abspath(__file__), 'serve', place, 'alone'], 'env': {'TRY_TOKEN': '${NONE:-x}'}}, 'gone': {'command': 'none-such', 'args': []}}
      json.dump({'mcpServers': {'late': {'command': 'sleep', 'args': ['8']}} if case == 'given late' else mine}, file)
  if case in ('signs in', 'a new token'):
    servers = [{'name': 'signed', 'url': at + 'signed'}]
  if case.startswith('brought'):
    with open(os.path.join(folder, '.mcp.json'), 'w') as file:
      json.dump({'mcpServers': {'file': {'command': sys.executable}, 'ours': {'command': sys.executable, 'args': [os.path.abspath(__file__), 'serve', place], 'env': {'TRY_TOKEN': 'mine-1'}}}}, file)
  if case in ('plugins', 'brought by a plugin'):
    held = {name: [{'installPath': os.path.join(place, 'gone')}, {'installPath': os.path.join(place, 'plug' if name == 'a@b' else 'off')}] for name in ('a@b', 'off@b', 'here@b')}
    held['more@b'] = [{'installPath': os.path.join(place, 'more')}]
    texts = {'.claude/plugins/installed_plugins.json': {'plugins': held}, '.claude/settings.json': {'enabledPlugins': {'a@b': True, 'off@b': False, 'here@b': True}}, 'w/.claude/settings.json': {'enabledPlugins': {'here@b': False, **({'more@b': True} if case != 'plugins' else {})}}, 'more/.mcp.json': {'turned': {'command': 'turns'}},
      'plug/.mcp.json': {'mcpServers': {'inside': {'command': '${CLAUDE_PLUGIN_ROOT}/run'}, 'pipe': {'command': 'hidden'}}}, 'plug/.claude-plugin/plugin.json': {'mcpServers': {'said': {'url': at}}}, 'off/.mcp.json': {'wrong': {'command': 'wrong'}}}
    for path, text in texts.items():
      os.makedirs(os.path.dirname(os.path.join(place, path)), exist_ok=True)
      with open(os.path.join(place, path), 'w') as file:
        json.dump(text, file)
  if case.endswith('codex'):
    near = '[mcp_servers.near]\ncommand = "./run"\ncwd = "%s"\n\n[mcp_servers.near.env]\nTRY_TOKEN = "xxxxx"\n' % place
    by = 'env_http_headers = { Authorization = "HEAD" }' if case.startswith('a header') else 'bearer_token_env_var = "HELD"'
    texts = {'.codex/config.toml': '[mcp_servers.off]\ncommand = "wrong"\nenabled = false\n\n[mcp_servers.coded]\nurl = "%s"\n%s\n' % (at, by) + '\n'.join('[plugins."%s"]\nenabled = %s\n' % one for one in (('a@shop', 'true'), ('b@shop', 'false'), ('c@openai-bundled', 'true'))), 'w/.codex/config.toml': near, 'run': '#!/bin/sh\nexec %s %s\n' % (US, place)}
    texts.update({'.codex/plugins/cache/%s/1/.mcp.json' % one: json.dumps({'mcpServers': {name: {'type': 'http', 'url': at}}}) for one, name in (('shop/a', 'plugged'), ('shop/b', 'wrong'), ('openai-bundled/c', 'wrong'))})
    for path, text in texts.items():
      os.makedirs(os.path.dirname(os.path.join(place, path)), exist_ok=True)
      with open(os.path.join(place, path), 'w') as file:
        file.write(text)
    os.chmod(os.path.join(place, 'run'), 0o755)
  env = dict(os.environ, HEAD='Bearer secret-1', HELD='secret-1', BROWSER='curl -sL -o /dev/null %s &', HOME=place, TMPDIR=place, FURB_MCP_IDLE='0.4' if case == 'idle' else '4', FURB_MCP_LATE='1' if case == 'given late' else '20')
  asks = json.dumps({'servers': servers, 'given': {}, 'file': alone}).encode()
  brought = json.loads(subprocess.run([sys.executable, '-B', program, 'brought'], input=asks, cwd=folder, env=env, stdout=subprocess.PIPE, timeout=30).stdout or b'{}')
  hung = None
  for at_, (words, given, code, want) in enumerate(CASES[case][0]):
    if at_ and case == 'idle':
      time.sleep(1.5)
    held = {} if words[0] == '!' else {name: text + ' ' for name, text in brought.items()} if words[0] == '~' else brought  # ! is before a person said yes, and ~ after what he took had changed
    words = words[words[0] in '!~':]
    said = json.dumps({'servers': servers, 'given': given, 'file': alone, 'held': held}).encode()
    if words[0] == '&':
      hung = (subprocess.Popen([sys.executable, '-B', program] + words[1:], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=folder, env=env), code, want)
      hung[0].stdin.write(said)
      hung[0].stdin.close()
      hung[0].stdin, until, mark = None, time.time() + 20, os.path.join(place, 'hangs')
      while not (os.path.exists(mark) and open(mark).read()):
        if time.time() > until:
          return 'the call that hangs never began'
        time.sleep(0.02)
      continue
    try:
      got = subprocess.run([sys.executable, '-B', program] + words, input=said, cwd=folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    except subprocess.TimeoutExpired:
      return '%s never ends' % words
    out, err = got.stdout.decode(), got.stderr.decode()
    found = re.search(want, out if code == 0 else err)
    if got.returncode != code or not found or 'Traceback' in err or case != 'a token' and 'pipe' not in words and 'secret-1' in out + err:
      return '%s: exit %s, %r, %r' % (words, got.returncode, out[-600:], err[-600:])
    if words[0] == 'sign-in' and [os.stat(path).st_mode & 0o777 for path in glob.glob(place + '/.config/furb/auth/*.json')] != [0o600]:
      return 'others can read the sign-in'
    if hung and words[0] == 'anew':
      out, err = [part.decode() for part in hung[0].communicate(timeout=30)]
      if hung[0].returncode != hung[1] or not re.search(hung[2], err):
        return 'who waited hears exit %s, %r, %r' % (hung[0].returncode, out[-600:], err[-600:])
      try:
        os.kill(int(open(os.path.join(place, 'hangs')).read()), 0)
        return 'the server of before still runs'
      except ProcessLookupError:
        pass
    if case == 'image' and open(found[1], 'rb').read() != b'\x89PNG':
      return 'the file of the image holds something else'


def main():
  server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Web)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  at, failed, base = 'http://127.0.0.1:%d/' % server.server_port, [], tempfile.mkdtemp(dir='/tmp')  # not below a home, whose files the program would find on its way up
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
