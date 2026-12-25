#!/usr/bin/env python3
"""mcp.py states | last | given | brought | end | tools SERVER | about SERVER TOOL | anew SERVER | sign-in SERVER | sign-out SERVER | call SERVER TOOL | ask SERVER METHOD, with {"servers": [...], "given": {...}, "file": "", "held": {}, "waits": {}, "off": []} on stdin.

`states` starts each server and gives one line of JSON for each as soon as it is known, and `last` says how each stood at the last look and starts none.

A server that a folder brings, as a project that somebody cloned, runs only while its text is one of `held`, which a person said yes to. `brought` gives each
of them by its name with that text, `waits` says why one does not run yet, and `end` ends those that no longer may.

Each server is held by a process of its own, `mcp.py hold`, so a browser or a login that it keeps outlives one call. That process ends
after ten minutes with no call. Its door stands in a folder that this person alone can open. A token goes through a pipe, never through
a word of a command, and no line that this program prints holds one."""
import contextlib, fcntl, fnmatch, glob, hashlib, json, os, re, shlex, signal, socket, subprocess, sys, threading, time  # each call starts this program, so a function imports by itself what only a start, a file or a sign-in needs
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
LAST = os.path.join(os.environ.get('FURB_HOME') or '~/.furb', 'state/mcp')  # how each server stood at the last look, in a file for each folder
AUTH = '~/.config/furb/auth'  # where each sign-in stands, in a file that this person alone can read
SIGN_IN = '. It wants a sign-in: /mcp is where a person does that, and say("/mcp", about="/") opens it for him'
ANEW, ABOUT = {'method': 'furb/anew'}, 'furb/about'  # what the process that holds a server hears at its door in place of a request for the server
BOUNDS = 'only', 'deny', 'timeout'  # what the settings of a server keep from an agent
CODEX = os.path.join(os.environ.get('CODEX_HOME') or '~/.codex', 'config.toml')  # it is TOML, and holds the servers and which plugins are on
SECRET = re.compile(r'(?i)key|token|secret|pass|auth|cookie')  # a value of such a name is shown to nobody
PERSON = 500  # so many seconds a person has to sign in
TYPES = {'string': 'str', 'integer': 'int', 'number': 'float', 'boolean': 'bool', 'null': 'None', 'object': 'dict', 'array': 'list'}


class Fault(Exception):
  """Why a request has no result, in words for the one who asked."""


class Wants(Fault):
  """A server asks who a person is, so nothing but a sign-in helps."""


class Denied(Fault):
  """A server said no, so the same request gets no other answer."""


def filled(value):
  """A value with each ${NAME} and ${NAME:-default} of it in place, as Claude Code reads .mcp.json."""
  if isinstance(value, str):
    return re.sub(r'\$\{(\w+)(?::-([^}]*))?\}', lambda m: os.environ.get(m[1], m[2] or ''), value)
  if isinstance(value, dict):
    return {key: filled(one) for key, one in value.items()}
  return [filled(one) for one in value] if isinstance(value, list) else value


def lacks(value):
  """What to say of the variables that a server names and that are not set here, for one that does not work. One that works needs none of them."""
  names = sorted({found for found in re.findall(r'\$\{(\w+)\}', json.dumps(value)) if not os.environ.get(found)})
  return '. Its settings name %s, which %s not set where furb runs' % (' and '.join(names), 'is' if len(names) == 1 else 'are') if names else ''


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
      held.update({ours: one[theirs] for ours, theirs in (('only', 'enabled_tools'), ('deny', 'disabled_tools'), ('timeout', 'tool_timeout_sec')) if one.get(theirs) is not None})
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


def denied():
  """The tools that the settings of Claude Code keep from each agent, as mcp__server__tool, or mcp__server for all of one."""
  return [rule for path in ('~/.claude/settings.json', '.claude/settings.json', '.claude/settings.local.json') for rule in (load(path).get('permissions') or {}).get('deny') or [] if rule.startswith('mcp__')]


def bounded(name, one, rules):
  """A server with what its settings keep from an agent: the tools that may be called and those that may not, and the seconds that a call may take."""
  heads = ['mcp__' + re.sub(r'[^\w-]', '_', its) for its in (name, (one.get('claude') or {}).get('name') or name)]
  deny = list(one.get('deny') or []) + ['*' if rule in heads else rule[len(head) + 2:] for rule in rules for head in dict.fromkeys(heads) if rule == head or rule.startswith(head + '__')]
  most = one.get('timeout')
  return dict(one, deny=deny, only=one.get('only'), timeout=most / 1000 if most and most >= 1000 else most)  # Claude Code gives them in milliseconds


def may(one, tool):
  fits = lambda names: any(fnmatch.fnmatchcase(tool, name) for name in names)
  return (one.get('only') is None or fits(one['only'])) and not fits(one.get('deny') or [])


def known(ours, file, held):
  """Each server by its name, with the file that names it. The first that has a name wins: those of the file that this agent alone has come before all.
  Beside them the text of each that a folder brings, and those that wait for a yes. One that waits is as if it were not there."""
  found = {name: (one, ALONE) for name, one in (load(file)['mcpServers'] if file else {}).items()}
  brought, left = {}, {}

  def add(name, one, where, mine=False, **more):
    if not mine:
      said, text = brings(name, one, where)
      brought[said] = text
      if held.get(said) != text:
        return left.setdefault(name, (one, said))
    found.setdefault(name, (dict(one, **more), where))

  for one in ours:
    if one.get('name'):
      words = shlex.split(one.get('command') or '')
      mine = {'command': words[:1] and words[0], 'args': words[1:], 'url': one.get('url'), 'token': one.get('token'), 'variable': one.get('variable'), 'only': one.get('only'), 'deny': one.get('deny'), 'timeout': one.get('timeout')}
      found.setdefault(one['name'], (mine, 'kits.mcp.servers'))
  folder, claude = os.getcwd(), load('~/.claude.json')
  while True:
    for name, one in (load(os.path.join(folder, '.mcp.json')).get('mcpServers') or {}).items():
      add(name, one, os.path.join(folder, '.mcp.json'), os.path.realpath(folder) == os.path.realpath(os.path.expanduser('~')))
    for name, one in ((claude.get('projects') or {}).get(folder, {}).get('mcpServers') or {}).items():
      found.setdefault(name, (dict(one, claude={'name': name}), '~/.claude.json'))
    if os.path.realpath(folder) != os.path.realpath(os.path.expanduser('~')):
      for name, one in of_codex(codex(os.path.join(folder, '.codex/config.toml')).get('mcp_servers')):
        add(name, one, os.path.join(folder, '.codex/config.toml'))
    if folder == os.path.dirname(folder):
      break
    folder = os.path.dirname(folder)
  for name, one in (claude.get('mcpServers') or {}).items():
    found.setdefault(name, (dict(one, claude={'name': name}), '~/.claude.json'))
  for plugin, root, mine in plugins():
    about = load(os.path.join(root, '.claude-plugin/plugin.json'))
    more = about.get('mcpServers') or {}
    for many in load(os.path.join(root, '.mcp.json')), load(os.path.join(root, more)) if isinstance(more, str) else more:
      for name, one in many.get('mcpServers', many).items():
        add(name, json.loads(json.dumps(one).replace('${CLAUDE_PLUGIN_ROOT}', json.dumps(root)[1:-1])), 'the plugin ' + plugin + ('' if mine else ', which .claude/settings.json turns on'), mine, claude={'name': 'plugin:%s:%s' % (about.get('name') or plugin.partition('@')[0], name), 'plugin': plugin})
  for name, one in of_codex(codex(CODEX).get('mcp_servers')):
    found.setdefault(name, (one, CODEX))
  for plugin, one in (codex(CODEX).get('plugins') or {}).items():
    name, _, shop = plugin.partition('@')
    roots = glob.glob(os.path.expanduser(os.path.join(os.path.dirname(CODEX), 'plugins/cache', shop, name, '*')))
    if one.get('enabled') and roots and shop not in ('openai-bundled', 'openai-primary-runtime'):  # those need the runtime of Codex
      root = max(roots, key=os.path.getmtime)
      for name, one in of_codex(load(os.path.join(root, '.mcp.json')).get('mcpServers'), root):
        found.setdefault(name, (one, 'the plugin %s of Codex' % plugin))
  rules = denied()
  return {name: (bounded(name, one, rules), where) for name, (one, where) in found.items()}, brought, left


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
  import urllib.error, urllib.parse, urllib.request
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


def through(one):
  """The name by which Claude Code knows a server at an address, when it is one of its own and that program is here. Else nothing."""
  import shutil
  return one.get('claude') and one.get('url') and shutil.which('claude') and one['claude']['name']


def plain():
  """The environment for Claude Code: that of a person who starts it by hand, though furb or another program of it began this one."""
  return {key: value for key, value in os.environ.items() if key == 'CLAUDE_CONFIG_DIR' or not key.startswith(('CLAUDE', 'ANTHROPIC'))}


def stranger(one, why):
  """A server that takes only programs that it knows. Claude Code is one of them for its own servers, so it signs the person in, under its own name, and keeps what it gets."""
  if not through(one):
    raise Fault('it lets only programs that it knows sign people in, and furb is none of them (%s). A token of yours goes into the setting kits.mcp.servers, or turn on its plugin in Claude Code, whose sign-in furb uses' % why)
  print('Claude Code signs you in, since this server takes only programs that it knows.', flush=True)
  try:
    done = subprocess.run(['claude', 'mcp', 'login', through(one)], env=plain(), stdin=subprocess.DEVNULL, stderr=subprocess.STDOUT, timeout=PERSON)
  except subprocess.TimeoutExpired:
    raise Fault('nobody signed in within %d s' % PERSON)
  if done.returncode:
    raise Fault('Claude Code did not sign you in. In a terminal of yours claude mcp login %s says more' % through(one))


def sign_out(one):
  """Forget a sign-in that furb holds."""
  end(one)
  if one.get('url') and os.path.exists(kept(one['url'])):
    os.remove(kept(one['url']))
    return 'You are signed out of it here'
  raise Fault('Claude Code holds the sign-in: claude mcp logout %s ends it there' % through(one) if through(one) else 'furb holds no sign-in for it')


def listens(port, answers):
  """A server at a port of this machine. HTTPServer asks DNS for the name of this machine, 30 s on a Mac that has none."""
  import socketserver
  class Door(socketserver.ThreadingTCPServer): allow_reuse_address = daemon_threads = True
  return Door(('127.0.0.1', port), answers)

def sign_in(one):
  """Bring a person to the page where he signs in, and keep what it gives. Whether the server takes furb at all is asked before a page opens."""
  import base64, http.server, secrets, urllib.error, urllib.parse, urllib.request, webbrowser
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
    server = listens(own.get('callbackPort') or 0, Back)
  except OSError as why:
    raise Fault('port %s is taken, so another sign-in may still wait there: %s' % (own.get('callbackPort'), why.strerror))
  threading.Thread(target=server.serve_forever, daemon=True).start()
  back = 'http://localhost:%d/callback' % server.server_address[1]
  if own.get('clientId'):
    client = {'client_id': own['clientId']}
  elif door.get('registration_endpoint'):
    way = 'none' if 'none' in (door.get('token_endpoint_auth_methods_supported') or ['none']) else 'client_secret_post'
    try:
      client = fetched(door['registration_endpoint'], {'client_name': 'furb', 'redirect_uris': [back], 'grant_types': ['authorization_code', 'refresh_token'], 'response_types': ['code'], 'token_endpoint_auth_method': way}, form=False)
    except Denied as why:
      return stranger(one, why)
  else:
    return stranger(one, 'it has no address where a program registers')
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


def halted(child, how):
  """End a program with all that it started. macOS answers for one that ended already as for one of somebody else."""
  with contextlib.suppress(ProcessLookupError, PermissionError):
    os.killpg(child.pid, how)


class Pipe:
  """A server that a command starts. It speaks one JSON object to a line."""

  def __init__(self, one):
    import tempfile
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
    self.ended = self.ended or 'the server ended with exit %s. It wrote:\n%s' % (self.child.returncode, self.wrote())

  def wrote(self):
    """Its last words, which often say why it ended."""
    self.err.seek(0, 2)
    self.err.seek(max(0, self.err.tell() - 1500))
    return self.err.read().decode(errors='replace').strip()

  def write(self, said):
    self.put(json.dumps(dict(said, jsonrpc='2.0')))

  def put(self, line):
    with self.lock:
      try:
        self.child.stdin.write(line.encode() + b'\n')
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
    with contextlib.suppress(OSError):
      self.child.stdin.close()
    try:
      self.child.wait(2)
    except subprocess.TimeoutExpired:
      halted(self.child, signal.SIGKILL)  # with what it started, since a server often runs below npx or a shell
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
    import urllib.error, urllib.request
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
      raise (Wants if why.code in (401, 403) else Fault)('the server answers %s: %s%s' % (why.code, why.read(500).decode(errors='replace').strip(), SIGN_IN * (why.code in (401, 403))))
    except (OSError, ValueError) as why:
      raise Fault('no answer from %s: %s' % (self.url, getattr(why, 'reason', why)))
    if 'id' in said:
      raise Fault('the server ended its answer before the result')
    return {}

  def end(self):
    pass


class Claude:
  """A server of Claude Code to which furb is not signed in. Claude Code holds the sign-in, so it is the client here: it runs each call by a control, with no model.
  It gets a key that is none and an address of this process as its API, so it can spend nothing, and no token of it comes here. Its one request to that address holds what the tools take, which no control gives."""
  ended = None

  def __init__(self, one):
    import http.server, tempfile
    prefix, tools, heard = 'mcp__%s__' % re.sub(r'[^\w-]', '_', through(one)), [], threading.Event()

    class Api(http.server.BaseHTTPRequestHandler):
      def log_message(self, *_):
        pass

      def do_POST(self):
        with contextlib.suppress(ValueError):
          found = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0))).get('tools')
          its = [{'name': tool['name'][len(prefix):], 'description': tool.get('description'), 'inputSchema': tool.get('input_schema')} for tool in found or [] if tool['name'].startswith(prefix)]
          if its and not tools:
            tools.extend(its)
            heard.set()
        said = b'{"type": "error", "error": {"type": "invalid_request_error", "message": "no model is here"}}'
        self.send_response(400)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(said)))
        self.end_headers()
        self.wfile.write(said)

    self.api = listens(0, Api)
    threading.Thread(target=self.api.serve_forever, daemon=True).start()
    env = dict(plain(), ANTHROPIC_API_KEY='none', ANTHROPIC_BASE_URL='http://127.0.0.1:%d' % self.api.server_address[1], CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1',
      CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH='1000000', ENABLE_TOOL_SEARCH='false')  # with that search the request does not name the tools
    own = {key: value for key, value in one.items() if key not in ('claude', *BOUNDS)}
    its = ['--settings=' + json.dumps({'enabledPlugins': {one['claude']['plugin']: True}})] if 'plugin' in one['claude'] else ['--strict-mcp-config', '--mcp-config=' + json.dumps({'mcpServers': {through(one): own}})]
    words = ['claude', '-p', '--input-format=stream-json', '--output-format=stream-json', '--verbose', '--tools=', '--setting-sources='] + its + ['--no-session-persistence', '--model=haiku']
    self.name, self.prefix, self.tools, self.waits, self.lock, self.how = through(one), prefix, tools, {}, threading.Lock(), ''
    self.err = tempfile.TemporaryFile()
    self.child = subprocess.Popen(words, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err, env=env, cwd=FOLDER, start_new_session=True)
    threading.Thread(target=self.hear, args=(heard,), daemon=True).start()
    self.asks_all()
    if not heard.wait(60) or not tools:
      self.end()
      if self.how == 'needs-auth':
        raise Wants('Claude Code knows this server and is not signed in to it' + SIGN_IN)
      raise Fault(self.ended or 'Claude Code does not reach this server either: it says %s' % (self.how or 'nothing of it'))

  def asks_all(self):
    self.write({'type': 'user', 'message': {'role': 'user', 'content': 'tools'}})

  def hear(self, heard):
    for line in self.child.stdout:
      try:
        said = json.loads(line)
      except ValueError:
        continue
      if said.get('type') == 'system' and said.get('subtype') == 'init':
        self.how = next((one.get('status') for one in said.get('mcp_servers') or [] if one.get('name') == self.name), '')
      elif said.get('type') == 'result' and not heard.is_set():
        if self.how != 'pending':
          heard.set()  # it asked its model with no tool of this server
        else:  # it had not reached the server yet
          time.sleep(1)
          self.asks_all()
      elif said.get('type') == 'control_response' and said['response'].get('request_id') in self.waits:
        self.waits.pop(said['response']['request_id']).append(said['response'])
    self.child.wait()
    self.ended = self.ended or 'Claude Code ended, through which this server is reached. It wrote:\n%s' % (self.wrote() or 'nothing')
    heard.set()

  write, wrote = lambda self, said: Pipe.put(self, json.dumps(said)), Pipe.wrote

  def ask(self, said):
    if said['method'] == 'initialize':
      return {'result': {'protocolVersion': VERSION}}
    if said['method'] == 'tools/list':
      return {'result': {'tools': self.tools, 'by': 'Claude Code'}}
    if 'id' not in said:
      return {}
    if said['method'] != 'tools/call':
      return {'error': {'message': 'Claude Code, through which this server is reached, gives its tools alone'}}
    id, box = str(said['id']), []
    self.waits[id] = box
    self.write({'type': 'control_request', 'request_id': id, 'request': {'subtype': 'mcp_call', 'tool': self.prefix + said['params']['name'], 'arguments': said['params']['arguments'], 'result_not_for_model': True, 'soft_error_result': True}})
    while not box:
      if self.ended:
        raise Fault(self.ended)
      time.sleep(0.005)
    return {'result': box[0].get('response') or {}} if box[0].get('subtype') == 'success' else {'error': {'message': box[0].get('error')}}

  def end(self):
    self.api.shutdown()
    halted(self.child, signal.SIGTERM)


def begun(one):
  """A server that said hello, with what it said."""
  held = Web(one) if one.get('url') else Pipe(one)
  hello = {'id': 0, 'method': 'initialize', 'params': {'protocolVersion': VERSION, 'capabilities': {}, 'clientInfo': {'name': 'furb', 'version': '2'}}}
  try:
    return held, held.ask(hello)
  except Wants:
    if not through(one):
      raise
  held = Claude(one)
  return held, held.ask(hello)


def hold():
  """Start the server that stdin names, then answer at its door until nobody asks for a while."""
  one, path = json.loads(sys.stdin.readline())
  try:
    if not one.get('url') and not one.get('command'):
      raise Fault('it has no command and no url')
    if one.get('type') == 'sse':
      raise Fault('it speaks the old transport sse. Give it the command: npx -y mcp-remote <its url>')
    held, began = begun(one)
    if 'error' in began:
      raise Fault('it does not begin: %s' % began['error'].get('message'))
    if isinstance(held, Web):
      held.heads['MCP-Protocol-Version'] = began['result']['protocolVersion']
    held.ask({'method': 'notifications/initialized'})
  except Fault as why:
    return print('fault ' + json.dumps([str(why), isinstance(why, Wants)]), flush=True)
  door, doors, process = socket.socket(socket.AF_UNIX), [path], os.urandom(8).hex()
  if os.path.exists(path):
    os.remove(path)
  door.bind(path)
  door.listen(64)
  print('ready', flush=True)
  null = os.open(os.devnull, os.O_RDWR)
  [os.dup2(null, one) for one in (0, 1, 2)]  # the one who started it can end
  state = {'last': time.time(), 'busy': 0, 'id': 0, 'told': False}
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
            got, state['told'] = {}, True  # before its end, which another thread sees at once: it left a word for the next call, though nobody missed anything
            held.end()
          elif asked.get('method') == ABOUT:
            got = {'result': {'process': process, 'says': began['result'].get('instructions') or '', 'has': list(began['result'].get('capabilities') or {})}}
          else:
            got = held.ask(dict(asked, id=id))
        except Fault as why:
          got = {'error': {'message': str(why), 'wants': isinstance(why, Wants)}}
          if held.ended:
            state['told'] = True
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
  if held.ended and not state['told']:
    with open(path + '.ended', 'w') as file:
      file.write(held.ended)
  held.end()


# The process of one call.


ENDED = []  # why the server that this call began had ended since the last call, which nobody heard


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
    with contextlib.suppress(FileNotFoundError):
      with open(path + '.ended') as file:
        ENDED.append(file.read())
      os.remove(path + '.ended')
    child = subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), 'hold'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    child.stdin.write(json.dumps([one, path]).encode() + b'\n')
    child.stdin.flush()
    said = child.stdout.readline().decode()
    if not said.startswith('ready'):
      why, wants = json.loads(said[6:]) if said else (child.stderr.read().decode()[-1500:], False)
      raise (Wants if wants else Fault)(why)
    door = socket.socket(socket.AF_UNIX)
    door.connect(path)
    return door


def door_of(one):
  one = {key: value for key, value in one.items() if key not in BOUNDS}  # a change of these needs no new server
  return '%s/%s' % (FOLDER, hashlib.sha256(json.dumps([one, os.getcwd()], sort_keys=True).encode()).hexdigest()[:16])


def end(one):
  """End the process that holds a server here, when one does."""
  with contextlib.suppress(OSError), socket.socket(socket.AF_UNIX) as door:
    door.connect(door_of(one))
    door.sendall(json.dumps(ANEW).encode() + b'\n')
    door.makefile().readline()


def asked(one, method, params, anew=False):
  if method == 'tools/call' and not may(one, params.get('name', '')):
    raise Fault('the settings of the person keep %s from each agent' % params.get('name'))
  with reach(one, door_of(one), anew) as door:
    door.settimeout(one.get('timeout'))
    with door.makefile('rwb') as file:
      file.write(json.dumps({'method': method, 'params': params}).encode() + b'\n')
      file.flush()
      try:
        got = json.loads(file.readline() or b'{"error": {"message": "the process that holds the server was killed"}}')
      except socket.timeout:
        raise Fault('no answer within %g s, the limit in its settings. What it does may still go on' % one['timeout'])
  if 'error' in got:
    raise (Wants if got['error'].get('wants') else Fault)(str(got['error'].get('message') or got['error']))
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
  """One line for a tool: what it takes, whether it says that it changes nothing or can destroy, and what it is for. A long text is cut after its first sentence, with a sign."""
  schema = tool.get('inputSchema') or {}
  must, takes = schema.get('required') or [], schema.get('properties') or {}
  words = ['%s: %s%s' % (name, typed(takes[name]), '' if name in must else ' = None') for name in sorted(takes, key=lambda name: name not in must)]
  about = ' '.join((tool.get('description') or tool.get('title') or '').split())
  marks = tool.get('annotations') or {}
  mark = '[only reads] ' if marks.get('readOnlyHint') else '[can destroy] ' if marks.get('destructiveHint') else ''
  return '%s(%s)  %s%s' % (tool['name'], ', '.join(words), mark, about if len(about) <= 240 else re.split(r'(?<=[.!?]) ', about)[0][:240] + ' ' + CUT)


CUT = '[more by about()]'


def offers(one):
  """What a server says of itself, and what it has beside its tools, for the text that an agent reads first."""
  head, tail = [], []
  about = asked(one, ABOUT, {})
  if about.get('says'):
    head = ['It says of itself:'] + ['  ' + line for line in about['says'][:6000].strip().splitlines()]
  with contextlib.suppress(Fault):
    if 'prompts' in about['has'] and (found := asked(one, 'prompts/list', {}).get('prompts')):
      tail += ['Its prompts, each by ask("prompts/get", name="..", arguments={..}):'] + ['  %s(%s)  %s' % (its['name'], ', '.join(word['name'] + ('' if word.get('required') else '?') for word in its.get('arguments') or []), ' '.join((its.get('description') or '').split())[:240]) for its in found[:40]]
  with contextlib.suppress(Fault):
    if 'resources' in about['has'] and (found := asked(one, 'resources/list', {}).get('resources')):
      tail += ['Its resources, each by ask("resources/read", uri=".."):'] + ['  %s  %s' % (its['uri'], its.get('name') or '') for its in found[:20]] + ['  and %d more, by ask("resources/list")' % (len(found) - 20)] * (len(found) > 20)
  return head, tail


def listed(one, anew=False, by=None):
  """The tools of a server. by takes the program through which it is reached, when there is one."""
  tools, more = [], {}
  while True:
    got, anew = asked(one, 'tools/list', more, anew), False
    if by is not None:
      by.update(by=got.get('by', ''))
    tools += got.get('tools') or []
    if not got.get('nextCursor'):
      return [tool for tool in tools if may(one, tool['name'])]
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


def noted(names, **stands):
  """Keep how servers stand, for the first words that the next agent reads. The names alone are given by one who looked at all, and drop each other one."""
  path = os.path.join(os.path.expanduser(LAST), hashlib.sha256(os.getcwd().encode()).hexdigest()[:16] + '.json')
  try:
    held = load(path)
  except Fault:
    held = {}
  if stands or names is not None:
    held = {name: one for name, one in dict(held, **stands).items() if names is None or name in names}
    os.makedirs(os.path.dirname(path), 0o700, exist_ok=True)
    with open('%s.%d' % (path, os.getpid()), 'w') as file:
      json.dump(held, file)
    os.replace(file.name, path)
  return held


def stand(one, anew=False):
  """How a server stands after a try: its state, its tools, through whom, or why not."""
  by = {}
  try:
    return dict(state='ready', tools=[tool['name'] for tool in listed(one, anew, by)], signed=bool(one.get('url') and os.path.exists(kept(one['url']))), **by)
  except Wants as why:
    return {'state': 'sign-in', 'why': str(why).replace(SIGN_IN, '')}
  except Exception as why:
    return {'state': 'failed', 'why': str(why) or repr(why)}


def states(servers, left, off):
  """Tell how each server stands, each as soon as it is known. What a person turned off and what waits for his yes is not started."""
  lock, told = threading.Lock(), {}
  def tell(name, **how):
    with lock:
      told[name] = how
      print(json.dumps(dict(name=name, **how), ensure_ascii=False), flush=True)
  def look(name, one, where):
    how, more = stand(one if where == ALONE else filled(one)), '' if where == ALONE else lacks(one)
    if more and how['state'] != 'ready':
      how = {'state': 'failed', 'why': how['why'] + more}  # a sign-in brings no variable
    tell(name, where=where, **how)
  looks = []
  for name, (one, where) in servers.items():
    tell(name, where=where, state='off' if name in off else 'looks')
    if name not in off:
      looks.append(threading.Thread(target=look, args=(name, one, where), daemon=True))
  for name, (one, said) in left.items():
    tell(name, where=said, state='waits', why=' '.join([str(one.get('url') or one.get('command'))] + [str(word) for word in one.get('args') or []]))
  for one in looks:
    one.start()
  until = time.time() + 3 * LATE
  for one in looks:
    one.join(max(0, until - time.time()))
  for name, how in list(told.items()):
    if how['state'] == 'looks':
      tell(name, where=how['where'], state='failed', why='no answer within %g s. It may still start, so look again' % (3 * LATE))
  noted(list(told), **{name: [how['state'], len(how.get('tools') or [])] for name, how in told.items()})


def shown(part):
  """A part of a result as text. An image or a sound becomes a file."""
  import base64, tempfile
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
    return '[%s: %s]%s' % (mime, path, ' view_image() of this path puts it into your next turn' * mime.startswith('image/'))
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
  left, off = {name: one for name, one in left.items() if name not in servers}, given.get('off') or []
  if what == 'last':
    held = noted(None)
    return print(json.dumps({name: held.get(name) or ['', 0] for name in [*servers, *left] if name not in off}))
  if what == 'states':
    states(servers, left, off)
    if not tomllib and os.path.exists(os.path.expanduser(CODEX)):
      print(json.dumps({'note': '%s is not read: Python %d.%d has no reader of TOML, and one of 3.11 has' % (CODEX, *sys.version_info[:2])}))
    return
  if what == 'given':
    return print(tried({name: one for name, (one, where) in servers.items() if where == ALONE}))
  if words[0] not in servers and words[0] in left:
    raise Fault(why(left[words[0]][1]))
  if words[0] not in servers:
    raise Fault('no server is named %s. There %s' % (words[0], 'are ' + ', '.join(servers) if servers else 'is none: name one in the setting kits.mcp.servers'))
  if words[0] in off:
    raise Fault('a person turned it off in the setting kits.mcp.off, and turns it on again there or by /mcp')
  one, where = servers[words[0]]
  more = '' if where == ALONE else lacks(one)
  try:
    does(what, words, one if where == ALONE else filled(one), given['given'], given.get('process', ''))  # a program that names a server has filled it
  except Fault as why:
    raise Fault(str(why).replace(SIGN_IN, '') + more) if more else why
  if ENDED:
    print('[Since the last call %s\nIt was started again, so what it held is gone]' % ENDED[0][-600:])


def does(what, words, one, given, process=''):
  """What a person or an agent asks of one server. A call can name the process that must still hold it, or ask by `?` which one does."""
  if what == 'sign-out':
    print(sign_out(one))
    return noted(None, **{words[0]: ['sign-in', 0]}) and None
  if what == 'sign-in':
    sign_in(one)
  if what in ('tools', 'sign-in', 'anew'):
    try:
      tools = listed(one, what != 'tools')
    except Fault as why:
      noted(None, **{words[0]: ['sign-in' if isinstance(why, Wants) else 'failed', 0]})
      raise
    noted(None, **{words[0]: ['ready', len(tools)]})
    head, tail = offers(one)
    print('\n'.join(head + (list(map(signature, tools)) or ['It has no tool']) + tail))
  elif what == 'about':
    tool = next((tool for tool in listed(one) if tool['name'] == words[1]), None)
    if not tool:
      raise Fault('it has no tool %s' % words[1])
    print('\n'.join([signature(dict(tool, description='')).strip(), '', (tool.get('description') or '').strip(), '', json.dumps({key: value for key, value in tool.items() if key not in ('name', 'description')}, ensure_ascii=False, indent=1)]))
  elif what == 'ask':
    got = asked(one, words[1], given)
    if 'contents' in got:
      print('\n'.join(shown({'type': 'resource', 'resource': part}) for part in got['contents']))
    elif 'messages' in got:
      print('\n'.join('%s: %s' % (part.get('role'), shown(part.get('content') or {})) for part in got['messages']))
    else:
      print(json.dumps(got, ensure_ascii=False, indent=1))
  else:
    now = process and asked(one, ABOUT, {}).get('process', '')
    if process not in ('?', now):
      raise Fault('the server ended and began again, so what this call names is gone')
    got = asked(one, 'tools/call', {'name': words[1], 'arguments': given})
    text, fields = '\n'.join(map(shown, got.get('content') or [])), got.get('structuredContent')
    if got.get('isError'):
      raise Fault(text or json.dumps(fields, ensure_ascii=False))
    print('\n'.join([text] * bool(text) + [json.dumps(fields, ensure_ascii=False)] * (fields is not None and not same(text, fields)) + ['[process %s]' % now] * bool(now)))


def same(text, fields):
  """Whether the text of a result says its fields already, as most servers do for older programs."""
  try:
    return json.loads(text) == fields
  except ValueError:
    return False

if __name__ == '__main__':
  try:
    main()
  except Fault as why:
    sys.exit('%s: %s' % (sys.argv[2] if sys.argv[2:] else 'mcp', why))
