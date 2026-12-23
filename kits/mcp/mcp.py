#!/usr/bin/env python3
"""mcp.py servers | given | tools SERVER | call SERVER TOOL | ask SERVER METHOD, with {"servers": [...], "given": {...}, "file": ""} on stdin.

Each server is held by a process of its own, `mcp.py hold`, so a browser or a login that it keeps outlives one call. That process ends
after ten minutes with no call. Its door stands in a folder that this person alone can open. A token goes through a pipe, never through
a word of a command, and no line that this program prints holds one."""
import base64, fcntl, hashlib, json, os, re, shlex, socket, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request

IDLE = float(os.environ.get('FURB_MCP_IDLE') or 600)
LATE = float(os.environ.get('FURB_MCP_LATE') or 30)  # how long the servers of one agent may take before its first reply
ALONE = 'for you alone'
VERSION = '2025-06-18'  # what this program speaks. A server answers with the one that it takes
FOLDER = '/tmp/furb-mcp-%d' % os.getuid()  # a path for a door may not be long
SIGN_IN = ' It wants a sign-in. Give its token in the setting kits.mcp.servers, or give it the command: npx -y mcp-remote <its url>'
TYPES = {'string': 'str', 'integer': 'int', 'number': 'float', 'boolean': 'bool', 'null': 'None', 'object': 'dict', 'array': 'list'}


class Fault(Exception):
  """Why a request has no result, in words for the one who asked."""


def filled(value):
  """A value with each ${NAME} and ${NAME:-default} of it in place, as Claude Code reads .mcp.json."""
  if isinstance(value, str):
    return re.sub(r'\$\{(\w+)(?::-([^}]*))?\}', lambda m: os.environ.get(m[1], m[2] or ''), value)
  if isinstance(value, dict):
    return {key: filled(one) for key, one in value.items()}
  return [filled(one) for one in value] if isinstance(value, list) else value


def load(path):
  try:
    with open(os.path.expanduser(path)) as file:
      return json.load(file)
  except FileNotFoundError:
    return {}
  except ValueError as why:
    raise Fault('%s is no JSON: %s' % (path, why))


def secret(place):
  if 'env' in place:
    found = os.environ.get(place['env'], '')
  elif 'file' in place:
    with open(os.path.expanduser(place['file'])) as file:
      found = file.read()
  else:
    found = subprocess.run(['security', 'find-generic-password', '-w', '-s', place['keychain']], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode()
  if not found.strip():
    raise Fault('no token stands in %s' % json.dumps(place))
  return found.strip()


def known(ours, file):
  """Each server by its name, with the file that names it. The first that has a name wins: those of the file that this agent alone has come before all."""
  found = {name: (one, ALONE) for name, one in (load(file)['mcpServers'] if file else {}).items()}
  for one in ours:
    if one.get('name'):
      words = shlex.split(one.get('command') or '')
      held = {'command': words[:1] and words[0], 'args': words[1:], 'url': one.get('url'), 'token': one.get('token'), 'variable': one.get('variable')}
      found.setdefault(one['name'], (held, 'kits.mcp.servers'))
  folder, claude = os.getcwd(), load('~/.claude.json')
  while True:
    for name, one in (load(os.path.join(folder, '.mcp.json')).get('mcpServers') or {}).items():
      found.setdefault(name, (one, os.path.join(folder, '.mcp.json')))
    for name, one in ((claude.get('projects') or {}).get(folder, {}).get('mcpServers') or {}).items():
      found.setdefault(name, (one, '~/.claude.json'))
    if folder == os.path.dirname(folder):
      break
    folder = os.path.dirname(folder)
  for name, one in (claude.get('mcpServers') or {}).items():
    found.setdefault(name, (one, '~/.claude.json'))
  return found


# The process that holds a server.


class Pipe:
  """A server that a command starts. It speaks one JSON object to a line."""

  def __init__(self, one):
    env = dict(os.environ, **{key: str(value) for key, value in (one.get('env') or {}).items()})
    if one.get('token'):
      env[one.get('variable') or 'TOKEN'] = secret(one['token'])
    self.err = tempfile.TemporaryFile()
    self.waits, self.lock, self.ended = {}, threading.Lock(), None
    try:
      self.child = subprocess.Popen([one['command']] + list(one.get('args') or []), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err, env=env)
    except OSError as why:
      raise Fault('%s does not start: %s' % (one['command'], why.strerror))
    threading.Thread(target=self.hear, daemon=True).start()

  def hear(self):
    for line in self.child.stdout:
      try:
        said = json.loads(line)
      except ValueError:
        continue  # some servers write words of their own there
      if not isinstance(said, dict):
        continue
      if 'method' in said and 'id' in said:  # it asks us: we have nothing to offer but an answer
        self.write({'id': said['id'], **({'result': {}} if said['method'] == 'ping' else {'error': {'code': -32601, 'message': 'not here'}})})
      elif said.get('id') in self.waits:
        self.waits.pop(said['id']).append(said)
    self.child.wait()
    self.err.seek(0, 2)
    self.err.seek(max(0, self.err.tell() - 1500))
    self.ended = 'the server ended with exit %s. It wrote:\n%s' % (self.child.returncode, self.err.read().decode(errors='replace').strip())

  def write(self, said):
    with self.lock:
      try:
        self.child.stdin.write(json.dumps(dict(said, jsonrpc='2.0')).encode() + b'\n')
        self.child.stdin.flush()
      except OSError:
        pass  # hear() says that it ended, and why

  def ask(self, said):
    box = []
    if 'id' in said:
      self.waits[said['id']] = box
    self.write(said)
    while 'id' in said and not box:
      if self.ended:
        raise Fault(self.ended)
      time.sleep(0.005)
    return box[0] if box else {}

  def end(self):
    self.child.stdin.close()
    try:
      self.child.wait(2)
    except subprocess.TimeoutExpired:
      self.child.kill()


class Web:
  """A server at an address."""
  ended = None

  def __init__(self, one):
    self.url, self.heads = one['url'], {str(key): str(value) for key, value in (one.get('headers') or {}).items()}
    if one.get('token'):
      self.heads['Authorization'] = 'Bearer ' + secret(one['token'])

  def ask(self, said):
    heads = dict({'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream', 'User-Agent': 'furb'}, **self.heads)
    try:
      with urllib.request.urlopen(urllib.request.Request(self.url, json.dumps(dict(said, jsonrpc='2.0')).encode(), heads), timeout=600) as answer:
        if answer.headers.get('Mcp-Session-Id'):
          self.heads['Mcp-Session-Id'] = answer.headers['Mcp-Session-Id']
        if answer.headers.get_content_type() != 'text/event-stream':
          return json.loads(answer.read() or b'{}')
        data = []
        for line in answer:
          line = line.decode().rstrip('\r\n')
          if line.startswith('data:'):
            data.append(line[5:].lstrip())
          elif not line and data:
            got, data = json.loads('\n'.join(data)), []
            if got.get('id') == said.get('id') and 'method' not in got:
              return got
    except urllib.error.HTTPError as why:
      if why.code == 404 and self.heads.pop('Mcp-Session-Id', None):
        self.ended = 'the server forgot this session'  # the next call begins another one
      raise Fault('the server answers %s: %s%s' % (why.code, why.read(500).decode(errors='replace').strip(), SIGN_IN * (why.code in (401, 403))))
    except (OSError, ValueError) as why:
      raise Fault('no answer from %s: %s' % (self.url, getattr(why, 'reason', why)))
    if 'id' in said:
      raise Fault('the server ended its answer before the result')
    return {}

  def end(self):
    pass


def hold():
  """Start the server that stdin names, then answer at its door until nobody asks for a while."""
  one, path = json.loads(sys.stdin.readline())
  try:
    if not one.get('url') and not one.get('command'):
      raise Fault('it has no command and no url')
    if one.get('type') == 'sse':
      raise Fault('it speaks the old transport sse. Give it the command: npx -y mcp-remote <its url>')
    held = Web(one) if one.get('url') else Pipe(one)
    began = held.ask({'id': 0, 'method': 'initialize', 'params': {'protocolVersion': VERSION, 'capabilities': {}, 'clientInfo': {'name': 'furb', 'version': '2'}}})
    if 'error' in began:
      raise Fault('it does not begin: %s' % began['error'].get('message'))
    if one.get('url'):
      held.heads['MCP-Protocol-Version'] = began['result']['protocolVersion']
    held.ask({'method': 'notifications/initialized'})
  except Fault as why:
    return print('fault ' + json.dumps(str(why)), flush=True)
  door = socket.socket(socket.AF_UNIX)
  if os.path.exists(path):
    os.remove(path)
  door.bind(path)
  door.listen(64)
  print('ready', flush=True)
  null = os.open(os.devnull, os.O_RDWR)
  [os.dup2(null, one) for one in (0, 1, 2)]  # the one who started it can end
  state = {'last': time.time(), 'busy': 0, 'id': 0}
  lock = threading.Lock()

  def serve(client):
    with client, client.makefile('rwb') as file:
      with lock:
        state['id'] += 1
        state['busy'] += 1
        id = state['id']
      try:
        try:
          asked = json.loads(file.readline())
          got = held.ask(dict(asked, id=id))
        except Fault as why:
          got = {'error': {'message': str(why)}}
          if held.ended and os.path.exists(path):
            os.remove(path)  # the next one who asks begins anew
        file.write(json.dumps(got).encode() + b'\n')
        file.flush()
      except OSError:
        pass  # who asked was stopped
      finally:
        with lock:
          state['last'] = time.time()
          state['busy'] -= 1

  door.settimeout(min(1, IDLE / 4))
  while not held.ended and (state['busy'] or time.time() - state['last'] < IDLE):
    try:
      client, _ = door.accept()
    except socket.timeout:
      continue
    client.settimeout(None)
    threading.Thread(target=serve, args=(client,), daemon=True).start()
  if os.path.exists(path) and not held.ended:
    os.remove(path)
  time.sleep(0.2 if held.ended else 0)  # those who still wait hear why
  held.end()


# The process of one call.


def reach(one, path):
  """A connection to the process that holds a server. The first one who asks starts it, and the others wait for that."""
  os.makedirs(FOLDER, 0o700, exist_ok=True)
  held = os.lstat(FOLDER)
  if held.st_uid != os.getuid() or held.st_mode & 0o077:
    raise Fault('%s belongs to somebody else, or others can open it' % FOLDER)
  with open(path + '.lock', 'w') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    door = socket.socket(socket.AF_UNIX)
    try:
      door.connect(path)
      return door
    except OSError:
      door.close()
    child = subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), 'hold'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    child.stdin.write(json.dumps([one, path]).encode() + b'\n')
    child.stdin.flush()
    said = child.stdout.readline().decode()
    if not said.startswith('ready'):
      raise Fault(json.loads(said[6:]) if said else child.stderr.read().decode()[-1500:])
    door = socket.socket(socket.AF_UNIX)
    door.connect(path)
    return door


def asked(one, method, params):
  key = hashlib.sha256(json.dumps([one, os.getcwd()], sort_keys=True).encode()).hexdigest()[:16]
  with reach(one, '%s/%s' % (FOLDER, key)) as door, door.makefile('rwb') as file:
    file.write(json.dumps({'method': method, 'params': params}).encode() + b'\n')
    file.flush()
    got = json.loads(file.readline() or b'{"error": {"message": "the process that holds the server was killed"}}')
  if 'error' in got:
    raise Fault(str(got['error'].get('message') or got['error']))
  return got.get('result') or {}


def typed(schema):
  if not isinstance(schema, dict):
    return 'any'
  if 'enum' in schema:
    return ' | '.join(repr(one) for one in schema['enum'][:12]) + ' | ...' * (len(schema['enum']) > 12)
  some = schema.get('anyOf') or schema.get('oneOf')
  if some:
    return ' | '.join(dict.fromkeys(map(typed, some)))
  kind = schema.get('type')
  if isinstance(kind, list):
    return ' | '.join(TYPES.get(one, 'any') for one in kind)
  if kind == 'array':
    return 'list[%s]' % typed(schema.get('items'))
  if kind == 'object' and schema.get('properties'):
    return '{%s}' % ', '.join('%s: %s' % (name, typed(one)) for name, one in schema['properties'].items())
  return TYPES.get(kind, 'any')


def signature(tool):
  """One line for a tool: what it takes, and the first sentence of what it is for."""
  schema = tool.get('inputSchema') or {}
  must, takes = schema.get('required') or [], schema.get('properties') or {}
  words = ['%s: %s%s' % (name, typed(takes[name]), '' if name in must else ' = None') for name in sorted(takes, key=lambda name: name not in must)]
  about = ' '.join((tool.get('description') or tool.get('title') or '').split())
  return '%s(%s)  %s' % (tool['name'], ', '.join(words), re.split(r'(?<=[.!?]) ', about)[0][:240])


def listed(one):
  tools, more = [], {}
  while True:
    got = asked(one, 'tools/list', more)
    tools += got.get('tools') or []
    if not got.get('nextCursor'):
      return tools
    more = {'cursor': got['nextCursor']}


def tried(servers):
  """How many tools each server has, or why it cannot be reached. One that takes long holds nobody up: the next call tries it again."""
  said = {name: 'no answer in %g s. The next call tries again' % LATE for name in servers}
  def look(name):
    try:
      count = len(listed(servers[name]))
      said[name] = '%d tool%s' % (count, 's' * (count != 1))
    except Exception as why:
      said[name] = 'it cannot be reached: %s' % why
  looks, until = [threading.Thread(target=look, args=(name,), daemon=True) for name in servers], time.time() + LATE
  for one in looks:
    one.start()
  for one in looks:
    one.join(max(0, until - time.time()))
  return '\n'.join('%s: %s' % one for one in list(said.items()))


def shown(part):
  """A part of a result as text. An image or a sound becomes a file."""
  kind = part.get('type')
  held = part.get('resource') or {} if kind == 'resource' else part
  if held.get('text') is not None:
    return held['text']
  data = held.get('data') or held.get('blob')
  if data:
    mime = held.get('mimeType') or 'application/octet-stream'
    raw = base64.b64decode(data)
    path = os.path.join(tempfile.gettempdir(), 'mcp-%s.%s' % (hashlib.sha256(raw).hexdigest()[:12], re.sub(r'\W.*', '', mime.split('/')[-1])))
    with open(path, 'wb') as file:
      file.write(raw)
    return '[%s: %s]' % (mime, path)
  return '[%s: %s]' % (part.get('name') or kind, part.get('uri') or held.get('uri'))


def main():
  what, words = sys.argv[1], sys.argv[2:]
  if what == 'hold':
    return hold()
  sys.stdout.reconfigure(encoding='utf-8')
  given = json.load(sys.stdin)
  servers = known(given['servers'], given.get('file'))
  if what == 'servers':
    lines = ['%s: %s (%s)' % (name, one.get('url') or ' '.join([str(one.get('command'))] + [str(word) for word in one.get('args') or []][:3]), where) for name, (one, where) in servers.items()]
    return print('\n'.join(lines) or 'No server is known. Name one in the setting kits.mcp.servers, or in .mcp.json of the project')
  if what == 'given':
    return print(tried({name: one for name, (one, where) in servers.items() if where == ALONE}))
  if words[0] not in servers:
    raise Fault('no server is named %s. There %s' % (words[0], 'are ' + ', '.join(servers) if servers else 'is none: name one in the setting kits.mcp.servers'))
  one, where = servers[words[0]]
  one = one if where == ALONE else filled(one)  # a program that names a server has filled it
  if what == 'tools':
    print('\n'.join(map(signature, listed(one))) or 'It has no tool')
  elif what == 'ask':
    print(json.dumps(asked(one, words[1], given['given']), ensure_ascii=False, indent=1))
  else:
    got = asked(one, 'tools/call', {'name': words[1], 'arguments': given['given']})
    text = '\n'.join(map(shown, got.get('content') or [])) or json.dumps(got.get('structuredContent'), ensure_ascii=False)
    if got.get('isError'):
      raise Fault(text)
    print(text)


if __name__ == '__main__':
  try:
    main()
  except Fault as why:
    sys.exit('%s: %s' % (sys.argv[2] if sys.argv[2:] else 'mcp', why))
