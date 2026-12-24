#!/usr/bin/env python3
"""mcp.py servers | given | brought | end | tools SERVER | anew SERVER | sign-in SERVER | call SERVER TOOL | ask SERVER METHOD, with {"servers": [...], "given": {...}, "file": "", "held": {}, "waits": {}} on stdin.

A server that a folder brings, as a project that somebody cloned, runs only while its text is one of `held`, which a person said yes to. `brought` gives each
of them by its name with that text, `waits` says why one does not run yet, and `end` ends those that no longer may.

Each server is held by a process of its own, `mcp.py hold`, so a browser or a login that it keeps outlives one call. That process ends
after ten minutes with no call. Its door stands in a folder that this person alone can open. A token goes through a pipe, never through
a word of a command, and no line that this program prints holds one."""
import base64, contextlib, fcntl, glob, hashlib, http.server, json, os, re, secrets, shlex, signal, socket, subprocess, sys, tempfile, threading, time, urllib.error, urllib.parse, urllib.request, webbrowser
try:
  import tomllib
except ImportError:  # Python before 3.11 has one only inside its pip
  try:
    from pip._vendor import tomli as tomllib
  except ImportError:
    tomllib = None

IDLE = float(os.environ.get('FURB_MCP_IDLE') or 600)
LATE = float(os.environ.get('FURB_MCP_LATE') or 30)  # how long the servers of one agent may take before its first reply
ALONE = 'for you alone'
VERSION = '2025-06-18'  # what this program speaks. A server answers with the one that it takes
FOLDER = '/tmp/furb-mcp-%d' % os.getuid()  # a path for a door may not be long
AUTH = '~/.config/furb/auth'  # where each sign-in stands, in a file that this person alone can read
SIGN_IN = ' It wants a sign-in: mcp(its name, sign_in=True) opens the browser for a person. Or its token goes into the setting kits.mcp.servers'
ANEW = {'method': 'furb/anew'}  # what the process that holds a server hears at its door in place of a request for the server
CODEX = os.path.join(os.environ.get('CODEX_HOME') or '~/.codex', 'config.toml')  # it is TOML, and holds the servers and which plugins are on
SECRET = re.compile(r'(?i)key|token|secret|pass|auth|cookie')  # a value of such a name is shown to nobody
PERSON = 500  # so many seconds a person has to sign in
TYPES = {'string': 'str', 'integer': 'int', 'number': 'float', 'boolean': 'bool', 'null': 'None', 'object': 'dict', 'array': 'list'}


class Fault(Exception):
  """Why a request has no result, in words for the one who asked."""


class Denied(Fault):
  """A server said no, so the same request gets no other answer."""


def filled(value):
  """A value with each ${NAME} and ${NAME:-default} of it in place, as Claude Code reads .mcp.json."""
  if isinstance(value, str):
    return re.sub(r'\$\{(\w+)(?::-([^}]*))?\}', lambda m: os.environ.get(m[1], m[2] or ''), value)
  if isinstance(value, dict):
    return {key: filled(one) for key, one in value.items()}
  return [filled(one) for one in value] if isinstance(value, list) else value


def load(path, reads=json.loads):
  try:
    with open(os.path.expanduser(path)) as file:
      return reads(file.read())
  except FileNotFoundError:
    return {}
  except ValueError as why:
    raise Fault('%s cannot be read: %s' % (path, why))


def codex(path):
  """The settings of Codex in a file."""
  return load(path, tomllib.loads) if tomllib else {}


def of_codex(servers, root=''):
  """Servers as Codex names them, in the form of .mcp.json. A plugin names a folder from its own."""
  for name, one in (servers or {}).items():
    if one.get('enabled', True):
      held = {key: one[key] for key in ('command', 'args', 'env', 'url', 'type') if key in one}
      held['headers'] = dict(one.get('http_headers') or {}, **{key: '${%s}' % place for key, place in (one.get('env_http_headers') or {}).items()})
      if one.get('bearer_token_env_var'):
        held['token'] = {'env': one['bearer_token_env_var']}
      if one.get('cwd') or root:
        held['cwd'] = os.path.join(root, one.get('cwd') or '')
      yield name, held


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


def brings(name, one, where):
  """How a person reads a server that a folder brings, before he says yes: its name with its place, and all that would run."""
  one, home = json.loads(json.dumps(one)), os.path.expanduser('~')
  for held in (one.get('env'), one.get('headers')):
    for key, value in held.items() if isinstance(held, dict) else ():
      if SECRET.search(key) and '${' not in str(value):
        held[key] = 'hidden, sha256 ' + hashlib.sha256(str(value).encode()).hexdigest()[:16]
  return ' '.join(('the server %s of %s' % (name, where.replace(home + '/', '~/', 1) if where.startswith(home + '/') else where)).split()), json.dumps(one, sort_keys=True)


def known(ours, file, held):
  """Each server by its name, with the file that names it. The first that has a name wins: those of the file that this agent alone has come before all.
  Beside them the text of each that a folder brings, and those that wait for a yes. One that waits is as if it were not there."""
  found = {name: (one, ALONE) for name, one in (load(file)['mcpServers'] if file else {}).items()}
  brought, left = {}, {}

  def add(name, one, where, mine=False):
    if not mine:
      said, text = brings(name, one, where)
      brought[said] = text
      if held.get(said) != text:
        return left.setdefault(name, (one, said))
    found.setdefault(name, (one, where))

  for one in ours:
    if one.get('name'):
      words = shlex.split(one.get('command') or '')
      mine = {'command': words[:1] and words[0], 'args': words[1:], 'url': one.get('url'), 'token': one.get('token'), 'variable': one.get('variable')}
      found.setdefault(one['name'], (mine, 'kits.mcp.servers'))
  folder, claude = os.getcwd(), load('~/.claude.json')
  while True:
    for name, one in (load(os.path.join(folder, '.mcp.json')).get('mcpServers') or {}).items():
      add(name, one, os.path.join(folder, '.mcp.json'), os.path.realpath(folder) == os.path.realpath(os.path.expanduser('~')))
    for name, one in ((claude.get('projects') or {}).get(folder, {}).get('mcpServers') or {}).items():
      found.setdefault(name, (one, '~/.claude.json'))
    if os.path.realpath(folder) != os.path.realpath(os.path.expanduser('~')):
      for name, one in of_codex(codex(os.path.join(folder, '.codex/config.toml')).get('mcp_servers')):
        add(name, one, os.path.join(folder, '.codex/config.toml'))
    if folder == os.path.dirname(folder):
      break
    folder = os.path.dirname(folder)
  for name, one in (claude.get('mcpServers') or {}).items():
    found.setdefault(name, (one, '~/.claude.json'))
  for name, one in of_codex(codex(CODEX).get('mcp_servers')):
    found.setdefault(name, (one, CODEX))
  for plugin, root, mine in plugins():
    more = load(os.path.join(root, '.claude-plugin/plugin.json')).get('mcpServers') or {}
    for many in load(os.path.join(root, '.mcp.json')), load(os.path.join(root, more)) if isinstance(more, str) else more:
      for name, one in many.get('mcpServers', many).items():
        add(name, json.loads(json.dumps(one).replace('${CLAUDE_PLUGIN_ROOT}', json.dumps(root)[1:-1])), 'the plugin ' + plugin + ('' if mine else ', which .claude/settings.json turns on'), mine)
  for plugin, one in (codex(CODEX).get('plugins') or {}).items():
    name, _, shop = plugin.partition('@')
    roots = glob.glob(os.path.expanduser(os.path.join(os.path.dirname(CODEX), 'plugins/cache', shop, name, '*')))
    if one.get('enabled') and roots and shop not in ('openai-bundled', 'openai-primary-runtime'):  # those need the runtime of Codex
      root = max(roots, key=os.path.getmtime)
      for name, one in of_codex(load(os.path.join(root, '.mcp.json')).get('mcpServers'), root):
        found.setdefault(name, (one, 'the plugin %s of Codex' % plugin))
  return found, brought, left


def plugins():
  """The plugins of Claude Code that are on here, each with its folder, and whether the person turned it on for all of his. A project can turn one on or off for itself."""
  on, mine, held = {}, {}, load('~/.claude/plugins/installed_plugins.json').get('plugins') or {}
  for path in '~/.claude/settings.json', '.claude/settings.json', '.claude/settings.local.json':
    said = load(path).get('enabledPlugins') or {}
    on.update(said)
    mine = said if path[0] == '~' else mine
  for plugin in on:
    places = [one['installPath'] for one in held.get(plugin) or [] if os.path.isdir(one['installPath'])]
    if on[plugin] and places:
      yield plugin, places[0], bool(mine.get(plugin))


# A sign-in, as the protocol says it: the server names who signs people in, furb registers there, and a person says yes in a browser.


def fetched(url, fields=None, form=True):
  """The JSON of an address, which gets the fields as a form, or as JSON."""
  body = None if fields is None else (urllib.parse.urlencode(fields) if form else json.dumps(fields)).encode()
  heads = {'Accept': 'application/json', 'User-Agent': 'furb', **({} if form else {'Content-Type': 'application/json'})}
  try:
    with urllib.request.urlopen(urllib.request.Request(url, body, heads), timeout=20) as answer:
      return json.loads(answer.read())
  except urllib.error.HTTPError as why:
    raise Denied('%s answers %s: %s' % (url, why.code, why.read(500).decode(errors='replace').strip()))
  except (OSError, ValueError) as why:
    raise Fault('no answer from %s: %s' % (url, getattr(why, 'reason', why)))


def first(urls):
  """What the first of some addresses says that has something to say."""
  for url in urls:
    with contextlib.suppress(Denied):
      return fetched(url)
  return {}


def kept(url):
  return os.path.join(os.path.expanduser(AUTH), 'mcp-%s.json' % hashlib.sha256(url.encode()).hexdigest()[:16])


def save(path, held):
  with open(os.open(path + '.new', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as file:
    json.dump(held, file)
  os.replace(path + '.new', path)
  return held['access']


def granted(held, **fields):
  """A sign-in with the token that these fields bring it."""
  got = fetched(held['tokens'], dict(fields, client_id=held['client'], resource=held['resource'], **({'client_secret': held['secret']} if held['secret'] else {})))
  if not got.get('access_token'):
    raise Denied('%s gave no token: %s' % (held['tokens'], got.get('error')))
  return dict(held, access=got['access_token'], refresh=got.get('refresh_token') or held.get('refresh'), until=got.get('expires_in') and time.time() + float(got['expires_in']))


def bearer(url, refused=None):
  """The token of a sign-in, made new when it ends or when the server refused it. Nothing when a person must sign in."""
  path = kept(url)
  if not os.path.exists(path):
    return None
  with open(path + '.lock', 'a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)  # a second one would use up what makes the next token
    held = load(path)
    if held['access'] != refused and not (held['until'] and held['until'] < time.time() + 60):
      return held['access']
    if held['refresh']:
      with contextlib.suppress(Denied):
        return save(path, granted(held, grant_type='refresh_token', refresh_token=held['refresh']))


def sign_in(one):
  """Bring a person to the page where he signs in, and keep what it gives."""
  url = one.get('url')
  if not url:
    raise Fault('a command starts it, so it signs in by itself')
  said = ''
  try:
    urllib.request.urlopen(urllib.request.Request(url, b'{}', {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream', 'User-Agent': 'furb'}), timeout=20).close()
  except urllib.error.HTTPError as why:
    said = why.headers.get('WWW-Authenticate') or ''
  except OSError as why:
    raise Fault('no answer from %s: %s' % (url, getattr(why, 'reason', why)))
  well = lambda url, name: '{0.scheme}://{0.netloc}/.well-known/{1}{2}'.format(urllib.parse.urlsplit(url), name, urllib.parse.urlsplit(url).path.rstrip('/'))
  named, origin = re.search(r'resource_metadata="?([^",\s]+)', said), urllib.parse.urljoin(url, '/')
  about = first([named[1]] if named else [well(at, 'oauth-protected-resource') for at in (url, origin)])
  issuer = (about.get('authorization_servers') or [origin])[0]
  door = first([well(issuer, 'oauth-authorization-server'), well(issuer, 'openid-configuration'), issuer.rstrip('/') + '/.well-known/openid-configuration'])
  if not door.get('authorization_endpoint'):
    raise Fault('it does not say where a person signs in. Give its token in the setting kits.mcp.servers')
  asks, own = re.search(r'\bscope="([^"]*)"', said), one.get('oauth') or {}
  scopes = asks[1].split() if asks else about.get('scopes_supported') or []
  scopes += ['offline_access'] * ('offline_access' in (door.get('scopes_supported') or []) and 'offline_access' not in scopes)
  state, proof, came, heard = secrets.token_urlsafe(24), secrets.token_urlsafe(48), {}, threading.Event()

  class Back(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
      pass

    def do_GET(self):
      got = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query))
      mine = secrets.compare_digest(got.get('state', '').encode(), state.encode())  # another page of the browser can call this address too
      self.send_response(200 if mine else 404)
      self.send_header('Content-Type', 'text/plain; charset=utf-8')
      self.end_headers()
      self.wfile.write(b'You can close this page and go back to furb.' if mine else b'This is no sign-in of furb.')
      if mine:
        came.update(got)
        heard.set()

  try:
    server = http.server.ThreadingHTTPServer(('127.0.0.1', own.get('callbackPort') or 0), Back)
  except OSError as why:
    raise Fault('port %s is taken, so another sign-in may still wait there: %s' % (own.get('callbackPort'), why.strerror))
  threading.Thread(target=server.serve_forever, daemon=True).start()
  back = 'http://localhost:%d/callback' % server.server_port
  if own.get('clientId'):
    client = {'client_id': own['clientId']}
  elif door.get('registration_endpoint'):
    way = 'none' if 'none' in (door.get('token_endpoint_auth_methods_supported') or ['none']) else 'client_secret_post'
    client = fetched(door['registration_endpoint'], {'client_name': 'furb', 'redirect_uris': [back], 'grant_types': ['authorization_code', 'refresh_token'], 'response_types': ['code'], 'token_endpoint_auth_method': way}, form=False)
  else:
    raise Fault('it takes only programs that it knows. Give its token in the setting kits.mcp.servers')
  held = {'url': url, 'tokens': door['token_endpoint'], 'client': client['client_id'], 'secret': client.get('client_secret'), 'resource': about.get('resource') or url}
  words = {'response_type': 'code', 'client_id': held['client'], 'redirect_uri': back, 'state': state, 'resource': held['resource'], 'code_challenge_method': 'S256',
    'code_challenge': base64.urlsafe_b64encode(hashlib.sha256(proof.encode()).digest()).rstrip(b'=').decode(), **({'scope': ' '.join(scopes)} if scopes else {})}
  page = door['authorization_endpoint'] + '?&'['?' in door['authorization_endpoint']] + urllib.parse.urlencode(words)
  print('Sign in in the browser. When it does not open, take this address:\n' + page, flush=True)
  webbrowser.open(page)
  if not heard.wait(PERSON):
    raise Fault('nobody signed in within %d s' % PERSON)
  if not came.get('code'):
    raise Fault('the sign-in was refused: %s' % (came.get('error_description') or came.get('error')))
  os.makedirs(os.path.expanduser(AUTH), 0o700, exist_ok=True)
  save(kept(url), granted(held, grant_type='authorization_code', code=came['code'], redirect_uri=back, code_verifier=proof))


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
      self.child = subprocess.Popen([one['command']] + list(one.get('args') or []), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err, env=env, cwd=one.get('cwd'), start_new_session=True)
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
    self.ended = self.ended or 'the server ended with exit %s. It wrote:\n%s' % (self.child.returncode, self.err.read().decode(errors='replace').strip())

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
      os.killpg(self.child.pid, signal.SIGKILL)  # with what it started, since a server often runs below npx or a shell
      self.child.wait()


class Web:
  """A server at an address."""
  ended = None

  def __init__(self, one):
    self.url, self.heads = one['url'], {str(key): str(value) for key, value in (one.get('headers') or {}).items()}
    if one.get('token'):
      self.heads['Authorization'] = 'Bearer ' + secret(one['token'])
    self.signs = 'authorization' not in map(str.lower, self.heads)

  def ask(self, said, refused=None):
    token = bearer(self.url, refused) if self.signs else None
    heads = dict({'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream', 'User-Agent': 'furb'}, **self.heads, **({'Authorization': 'Bearer ' + token} if token else {}))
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
      if why.code == 401 and token and not refused:
        return self.ask(said, token)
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
  door, doors = socket.socket(socket.AF_UNIX), [path]
  if os.path.exists(path):
    os.remove(path)
  door.bind(path)
  door.listen(64)
  print('ready', flush=True)
  null = os.open(os.devnull, os.O_RDWR)
  [os.dup2(null, one) for one in (0, 1, 2)]  # the one who started it can end
  state = {'last': time.time(), 'busy': 0, 'id': 0}
  lock = threading.Lock()

  def close():
    """Take the door away, once: what stands there later is that of the next process."""
    with contextlib.suppress(IndexError, FileNotFoundError):
      os.remove(doors.pop())

  def serve(client):
    with client, client.makefile('rwb') as file:
      with lock:
        state['id'] += 1
        state['busy'] += 1
        id = state['id']
      try:
        try:
          asked = json.loads(file.readline())
          if asked == ANEW:
            close()
            held.ended = 'the server was started anew, so this call has no result'
            held.end()
            got = {}
          else:
            got = held.ask(dict(asked, id=id))
        except Fault as why:
          got = {'error': {'message': str(why)}}
          if held.ended:
            close()  # the next one who asks begins anew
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
  close()
  time.sleep(0.2 if held.ended else 0)  # those who still wait hear why
  held.end()


# The process of one call.


def reach(one, path, anew=False):
  """A connection to the process that holds a server. The first one who asks starts it, and the others wait for that. anew ends the one that runs before, and its server."""
  os.makedirs(FOLDER, 0o700, exist_ok=True)
  held = os.lstat(FOLDER)
  if held.st_uid != os.getuid() or held.st_mode & 0o077:
    raise Fault('%s belongs to somebody else, or others can open it' % FOLDER)
  with open(path + '.lock', 'w') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    door = socket.socket(socket.AF_UNIX)
    try:
      door.connect(path)
      if not anew:
        return door
      door.sendall(json.dumps(ANEW).encode() + b'\n')
      got = json.loads(door.makefile().readline() or '{}')
      if 'error' in got:
        raise Fault('it runs on: %s' % got['error'].get('message'))
    except OSError:
      pass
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


def door_of(one):
  return '%s/%s' % (FOLDER, hashlib.sha256(json.dumps([one, os.getcwd()], sort_keys=True).encode()).hexdigest()[:16])


def end(one):
  """End the process that holds a server here, when one does."""
  with contextlib.suppress(OSError), socket.socket(socket.AF_UNIX) as door:
    door.connect(door_of(one))
    door.sendall(json.dumps(ANEW).encode() + b'\n')
    door.makefile().readline()


def asked(one, method, params, anew=False):
  with reach(one, door_of(one), anew) as door, door.makefile('rwb') as file:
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


def listed(one, anew=False):
  tools, more = [], {}
  while True:
    got, anew = asked(one, 'tools/list', more, anew), False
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
  servers, brought, left = known(given['servers'], given.get('file'), given.get('held') or {})
  why = lambda said: (given.get('waits') or {}).get(said) or '%s changed or came just now, and nothing of it runs until a person says yes to it' % said
  if what == 'brought':
    return print(json.dumps(brought))
  if what == 'end':
    return [end(filled(one)) for one, _ in left.values()] and None
  left = {name: one for name, one in left.items() if name not in servers}
  if what == 'servers':
    lines = ['%s: %s (%s)' % (name, one.get('url') or ' '.join([str(one.get('command'))] + [str(word) for word in one.get('args') or []][:3]), where) for name, (one, where) in servers.items()]
    lines += ['%s: %s' % (name, why(said)) for name, (_, said) in left.items()]
    if not tomllib and os.path.exists(os.path.expanduser(CODEX)):
      lines.append('%s is not read: Python %d.%d has no reader of TOML, and one of 3.11 has' % (CODEX, *sys.version_info[:2]))
    return print('\n'.join(lines) or 'No server is known. Name one in the setting kits.mcp.servers, or in .mcp.json of the project')
  if what == 'given':
    return print(tried({name: one for name, (one, where) in servers.items() if where == ALONE}))
  if words[0] not in servers and words[0] in left:
    raise Fault(why(left[words[0]][1]))
  if words[0] not in servers:
    raise Fault('no server is named %s. There %s' % (words[0], 'are ' + ', '.join(servers) if servers else 'is none: name one in the setting kits.mcp.servers'))
  one, where = servers[words[0]]
  one = one if where == ALONE else filled(one)  # a program that names a server has filled it
  if what == 'sign-in':
    sign_in(one)
  if what in ('tools', 'sign-in', 'anew'):
    print('\n'.join(map(signature, listed(one, what == 'anew'))) or 'It has no tool')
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
