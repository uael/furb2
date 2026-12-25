#!/usr/bin/env python3
"""Turns an ask of an agent into a reply of a model of any service that speaks as OpenAI does: it reads ask.json and writes JSON lines, text,
waits, and done at the end. A model is named <service>/<model>, and an effort can follow. OpenRouter is known, as openrouter/<maker>/<model>, and
the maker can be left out when one model alone has that name. A model of Ollama, LM Studio or llama.cpp on this machine is local/<model>, and is found at their
ports by itself. The setting `services` names each other one. The same turns always give the same
bytes, so the host of the model reads them from its cache.

A model that was trained to call tools writes a call even when it was given none, and its host then throws the whole reply away: DeepSeek V4.1
Flash gave a program in 4 of 32 replies as plain text, and in 32 of 32 as the argument of one tool. So each reply is asked as that call.

What the model thought before a program goes back to it with that program, as the host gave it. It stands in a file whose name is the digest
of the model and of all that came before. So a past that a compaction changed finds none, no other model reads it, and a lost file costs no more.

What fails has a class, and its words begin with it. A `limit` waits for its reset. `busy`, `no network` and `hangs` are asked again, later
each time, and so is a reply that was `cut` in the middle, whose text a line with `again` takes back. The others end the ask, and stderr says
why: `too long`, `too much`, `refused`, and `needs a person`.

`openai.py sign_in FILE` gets a key of OpenRouter for a person who allows it on a page of a browser."""
import base64, contextlib, fcntl, hashlib, http.client, http.server, itertools, json, os, queue, re, secrets, socketserver, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request, webbrowser

PARENT = os.getppid()  # what supervises this program: once it was killed nobody reads the answer, and one waited here for 15 hours

AGAIN = 'limit', 'busy', 'no network', 'hangs', 'cut'  # what a later try can cure
DOWN = 'busy', 'no network', 'hangs'  # then the service gives no answer at all
STATUS = {401: 'needs a person', 402: 'needs a person', 404: 'needs a person', 413: 'too long',
  **dict.fromkeys((408, 409, 425, 429, 500, 502, 503, 504, 520, 522, 524, 529), 'busy')}
# A service that began to answer says in a word what it would say by a status before.
WORDS = ('rate_limit|overload|unavailable|server_error|internal|timeout|capacity', 'busy'), ('quota|billing|credit|api_key|authentication', 'needs a person')
ASKS = re.compile(r'\n\[\S+ asks: answer with [^\n]*\]\s*\Z')  # how a question to this agent ends
LONG = re.compile('context length|context window|too long|too many tokens', re.I)
KEEPS = 300  # how long Claude keeps what it cached, in seconds. No other host says it
STATE = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'furb', 'openai')
THOUGHTS = os.path.join(STATE, 'thoughts')
PORTS = [11434, 1234, 8080, 9931]  # of Ollama, of LM Studio, and of llama.cpp in its older and its newer releases
LEAST = 16384  # tokens that an agent needs to begin its work and to go on with it
# The servers that a person runs on his own machine: where each says how much a model reads now, how that stands there, and what gives it more. A name of None is each model.
KINDS = {
  'Ollama': ('/api/ps', lambda said: {one['name']: one['context_length'] for one in said['models']}, 'Set OLLAMA_CONTEXT_LENGTH=64000 for Ollama, or the length of the context in its app, and start it again'),
  'LM Studio': ('/api/v1/models', lambda said: {one['key']: one['loaded_instances'][0]['config']['context_length'] for one in said['models'] if one['loaded_instances']}, 'Load it in LM Studio with a longer context'),
  'llama.cpp': ('/props', lambda said: {None: said['default_generation_settings']['n_ctx']}, 'Start llama.cpp with --ctx-size 64000'),
}
NONSENSE = OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError, IndexError  # what a server that is off, or none of models, comes to
ROUTER = {'name': 'openrouter', 'url': 'https://openrouter.ai/api/v1', 'key': {'env': 'OPENROUTER_API_KEY'}}
# The services that a key in the environment is enough for: the address and the variable of each, as its own page says, and where a person makes a key. kit.toml names each one too.
SERVICES = {
  'openai': ('https://api.openai.com/v1', 'OPENAI_API_KEY', 'platform.openai.com/api-keys'),  # github.com/openai/openai-python
  'gemini': ('https://generativelanguage.googleapis.com/v1beta/openai', 'GEMINI_API_KEY', 'aistudio.google.com/apikey'),  # ai.google.dev/gemini-api/docs/openai
  'groq': ('https://api.groq.com/openai/v1', 'GROQ_API_KEY', 'console.groq.com/keys'),  # console.groq.com/docs/openai
  'xai': ('https://api.grok.com/v1', 'XAI_API_KEY', 'console.x.ai/team/default/api-keys'),  # docs.x.ai/docs/guides/chat-completions
  'mistral': ('https://api.mistral.ai/v1', 'MISTRAL_API_KEY', 'console.mistral.ai/api-keys'),  # docs.mistral.ai/capabilities/completion/usage
  'deepseek': ('https://api.deepseek.com', 'DEEPSEEK_API_KEY', 'platform.deepseek.com/api_keys'),  # api-docs.deepseek.com
  'together': ('https://api.together.ai/v1', 'TOGETHER_API_KEY', 'api.together.ai/settings/api-keys'),  # docs.together.ai/docs/openai-api-compatibility
  'moonshot': ('https://api.moonshot.ai/v1', 'MOONSHOT_API_KEY', 'platform.kimi.ai/console/api-keys'),  # platform.moonshot.ai/docs/guide/start-using-kimi-api
  'zai': ('https://api.z.ai/api/paas/v4', 'ZAI_API_KEY', 'z.ai/manage-apikey/apikey-list'),  # docs.z.ai/guides/develop/openai/python
  'huggingface': ('https://router.huggingface.co/v1', 'HF_TOKEN', 'huggingface.co/settings/tokens'),  # huggingface.co/docs/inference-providers
  'xiaomi': ('https://api.xiaomimimo.com/v1', 'MIMO_API_KEY', 'platform.xiaomimimo.com/#/console/api-keys'),  # github.com/XiaomiMiMo/awesome-mimo-agent, docs/codex.md and docs/cursor.md
  'cerebras': ('https://api.cerebras.ai/v1', 'CEREBRAS_API_KEY', 'cloud.cerebras.ai'),  # inference-docs.cerebras.ai/resources/openai
  'fireworks': ('https://api.fireworks.ai/inference/v1', 'FIREWORKS_API_KEY', 'app.fireworks.ai/settings/users/api-keys'),  # docs.fireworks.ai/getting-started/quickstart
  'nvidia': ('https://integrate.api.nvidia.com/v1', 'NVIDIA_API_KEY', 'build.nvidia.com/settings/api-keys'),  # build.nvidia.com/meta/llama-3_3-70b-instruct
  'deepinfra': ('https://api.deepinfra.com/v1/openai', 'DEEPINFRA_API_KEY', 'deepinfra.com/dash/keys'),  # deepinfra.com/docs/openai_api
  'sambanova': ('https://api.sambanova.ai/v1', 'SAMBANOVA_API_KEY', 'cloud.sambanova.ai/apis'),  # docs.sambanova.ai/llms-full.txt
  'nebius': ('https://api.tokenfactory.nebius.com/v1', 'NEBIUS_API_KEY', 'tokenfactory.nebius.com'),  # docs.tokenfactory.nebius.com/quickstart
  'novita': ('https://api.novita.ai/openai/v1', 'NOVITA_API_KEY', 'novita.ai/settings/key-management'),  # novita.ai/docs/guides/quickstart
  'siliconflow': ('https://api.siliconflow.com/v1', 'SILICONFLOW_API_KEY', 'cloud.siliconflow.com/account/ak'),  # docs.siliconflow.com/llms-full.txt
  'minimax': ('https://api.minimax.io/v1', 'MINIMAX_API_KEY', 'platform.minimax.io/console/keys'),  # platform.minimax.io/docs/guides/quickstart
  'vercel': ('https://ai-gateway.vercel.sh/v1', 'AI_GATEWAY_API_KEY', 'vercel.com/d?to=/%5Bteam%5D/~/ai-gateway/api-keys'),  # vercel.com/docs/ai-gateway/openai-compat
  'baseten': ('https://inference.baseten.co/v1', 'BASETEN_API_KEY', 'app.baseten.co/settings/api_keys'),  # docs.baseten.co/development/model-apis/overview
  'cohere': ('https://api.cohere.ai/compatibility/v1', 'COHERE_API_KEY', 'dashboard.cohere.com/api-keys'),  # docs.cohere.com/docs/compatibility-api
  'perplexity': ('https://api.perplexity.ai', 'PERPLEXITY_API_KEY', 'console.perplexity.ai/project/keys'),  # docs.perplexity.ai/guides/chat-completions-guide
  'ollama-cloud': ('https://ollama.com/v1', 'OLLAMA_API_KEY', 'ollama.com/settings/keys'),  # docs.ollama.com/api/openai-compatibility
}
DEV = 'https://models.dev/api.json'  # an open list of providers, with the address, the variable, the windows and the prices of each
HEAD = re.compile(r'^#(?=@|(ask|reply)\d|(from|kit) |(turn|past|start|go on)$)', re.M)  # a line in a text that would stand there as its own turn
SIGN = '. /openrouter_login signs you in'
HINTS = {401: '%s refuses the key: ', 402: '%s has no credit left: '}
ENDS = {None: 'the host left before its end', 'length': 'the reply was longer than the model may write', 'content_filter': 'a filter of the host stopped it'}
TOOL = {'type': 'function', 'function': {'name': 'python', 'description': 'Runs your reply, which is one Python program.', 'parameters': {
  'type': 'object', 'properties': {'program': {'type': 'string', 'description': 'The whole program'}}, 'required': ['program']}}}
# The part of a JSON string that can be decoded before the rest arrives: it ends before its quote, a cut escape or half of a pair.
WHOLE = re.compile(r'(?:[^"\\]|\\[^u]|\\u(?![dD][89abAB])[0-9a-fA-F]{4}|\\u[dD][89abAB]..\\u[0-9a-fA-F]{4})*')

# A line that names an image which the program see.py of the kit sight kept. The image goes to the model after its line.
IMAGE = re.compile(r'(?:^\[image |!\[[^\n]{0,300}?\]\([^)\n]*/furb/images/)([0-9a-f]{64}\.(?:png|jpeg|gif|webp))(?:\.png)?(?:\)|\]$)', re.M)
IMAGES = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'furb', 'images')


def to_inbox(**line):
  print(json.dumps(line), flush=True)


class Door(socketserver.ThreadingTCPServer): allow_reuse_address = daemon_threads = True  # HTTPServer asks DNS for the name of this machine, 30 s on a Mac that has none

class Fault(Exception):
  """The class of what went wrong, then why, then when a limit ends, in seconds since the epoch."""


class Stays(urllib.request.HTTPRedirectHandler):
  def redirect_request(self, *_):
    return None


DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}), Stays)


def opened(request, timeout):
  """An answer. What this machine is asked goes through no proxy and follows no way out of it."""
  near = urllib.parse.urlsplit(request.full_url).hostname in ('127.0.0.1', 'localhost', '::1')
  return (DIRECT.open if near else urllib.request.urlopen)(request, timeout=timeout)


def tidy(*calls):
  """Do what follows a whole reply, or stands beside one. It was paid, so nothing that fails here may lose it: that is noted alone."""
  for call in calls:
    try:
      call()
    except Exception as no:
      print('note: %s: %s' % (type(no).__name__, no), file=sys.stderr)


def serves(model, settings):
  """The service that a model names first."""
  name = model.partition('/')[0]
  given = next((one for one in settings['services'] if one.get('name') == name), {})
  url, variable, page = SERVICES.get(name, ('', '', '')) if not given.get('url') else ('', '', '')  # the key of a variable goes to its own service alone
  one = dict(ROUTER if name == 'openrouter' else {'name': name, 'url': url, 'key': {'env': variable}} if url else {'name': name}, **given)
  if not one.get('url'):
    raise Fault('needs a person', 'the service %s has no url in kits.openai.services. /add_provider %s looks for it at models.dev' % (name, name))
  return dict(one, url=one['url'].rstrip('/'), called='OpenRouter' if name == 'openrouter' else name, make=page and 'at https://' + page)


def words(said):
  """What a person reads of an error: its message and that of the host behind it, and never the JSON or the page around them."""
  try:
    error = json.loads(said)
    error = error[0] if isinstance(error, list) else error
    error = error.get('error') or error.get('detail') or error
    if isinstance(error, dict):
      host = error.get('metadata') if isinstance(error.get('metadata'), dict) else {}
      behind = words(str(host.get('raw') or ''))
      return ': '.join(filter(None, [error.get('message') or json.dumps(error)[:300], ' says '.join(filter(None, [host.get('provider_name'), behind])) if behind else '']))
    return str(error)[:500]
  except (ValueError, AttributeError, IndexError):
    return '' if said.lstrip()[:1] == '<' else said.strip()[:500]


def refusal(called, status, said, headers):
  """What an error means. A header names the end of a limit, in seconds from now or in milliseconds since the epoch."""
  after, reset = headers.get('Retry-After') or '', headers.get('X-RateLimit-Reset') or ''
  until = time.time() + int(after) if after.isdigit() else int(reset) / 1000 if reset.isdigit() else 0
  if status == 400 and re.search(r'(invalid|incorrect|pass a valid) api key', said, re.I):
    status = 401  # some services say it so
  if status == 429 and 'insufficient_quota' in said:  # by this code alone: Gemini says of a limit of a minute too that the quota is over
    status, until = 402, 0
  kind = 'too long' if LONG.search(said) else 'limit' if until else STATUS.get(status) or next((kind for known, kind in WORDS if re.search(known, str(status))), 'refused')
  why = words(said)
  if kind in AGAIN and status not in HINTS:
    why = '%s does not answer now%s' % (called[:1].upper() + called[1:], why and ': ' + why)
  return Fault(kind, '%s%s (%s)%s' % (HINTS.get(status, '%s') % (called if status in HINTS else ''), why, status, SIGN * (status == 401 and called == 'OpenRouter')), until)


def keychain(name, say=None):
  """What the keychain holds under a name. It can ask the person first, so that is told, and it is given up after a minute."""
  child = subprocess.Popen(['security', 'find-generic-password', '-w', '-s', name], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
  for most in (1, 60) if say else (5,):
    try:
      return child.communicate(timeout=most)[0].decode()
    except subprocess.TimeoutExpired:
      if most == 1:
        to_inbox(waits='The keychain of this machine asks you whether the key %s may be read' % name, until=time.time() + 60)
  child.kill()
  raise Fault('needs a person', 'the keychain did not give %s. Allow `security` to read it' % name)


def secret(service, say=None):
  """The key of a service, or none for one that takes none. A failure names its place and never the key."""
  place = service.get('key')
  if not place:
    return ''
  found = os.environ.get(place.get('env', ''), '')
  if 'env' not in place:
    found = keychain(place['keychain'], say) if 'keychain' in place else ''
    if 'file' in place and os.path.exists(os.path.expanduser(place['file'])):
      with open(os.path.expanduser(place['file'])) as file:
        found = file.read()
  if not found.strip():
    where = '' if place is ROUTER['key'] else ' in the variable ' + place['env'] if 'env' in place else ' in ' + json.dumps(place)
    make, named = service.get('make'), 'env' in place and (service['name'] in SERVICES or 'adds' in service)
    path = '~/%s.key' % service['name']  # a file, since a variable that is set now reaches no furb that runs already
    todo = ['Make a key %s' % make] * bool(make) + ['Save %s alone in a file, such as %s' % ('it' if make else 'your key', path), 'Name that file: /add_provider %s key=%s' % (service['name'], path)]
    steps = '. ' + ' '.join('%d. %s' % one for one in enumerate(todo, 1)) if named else '. Make one %s and put it there' % make if make else ''  # the window gives each step a row
    raise Fault('needs a person', 'no key of %s%s%s' % (service['called'], where, SIGN if service['name'] == 'openrouter' else steps))
  return found.strip()


def thoughts(name, ask):
  """For each place in the turns, the file of what this model thought when it replied there. The last is the place of the reply that comes."""
  sofar, made = hashlib.sha256(json.dumps([name, ask['system']]).encode()), []
  for turn in ask['history'] + [None]:
    made.append(os.path.join(THOUGHTS, sofar.hexdigest()[:32]))
    sofar.update(json.dumps(turn).encode())
  return made


def load(path):
  """What was kept, or nothing when it cannot be read or has another form."""
  try:
    with open(path) as file:
      kept = json.load(file)
      return kept if isinstance(kept, dict) else {}
  except (OSError, ValueError):
    return {}


def save(path, value):
  os.makedirs(os.path.dirname(path), exist_ok=True)
  part = '%s.%d' % (path, os.getpid())
  with open(part, 'w') as file:
    json.dump(value, file)
  os.replace(part, path)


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


def speaks(name, text):
  """Whether a person says it, or somebody asks it of this agent. A model takes what a tool gave as data, and follows only what a user says: kits/codex/AGENTS.md has the numbers."""
  return name.startswith('@') or bool(ASKS.search(text))


def begins(history):
  """How many messages of the user stand in the beginning that each agent gets alike, before the last program of its setup. A compaction leaves them at their place."""
  at = 0
  for n, (name, _) in enumerate(history if history[:1] and history[0][0] == 'setup' else ()):
    if name.startswith('first_programs'):
      at = n + 1
    elif re.match(r'past$|created$|@|(ask|reply)\d', name):
      break
  return sum(not crafted for crafted, _ in itertools.groupby(history[:at], lambda turn: turn[0].startswith('first_programs')))


def messages(ask, calls, places=(), sight=True):
  """The system text, then the turns, with what stands together in one message. A reply or a crafted one is of the model, as text or as a call,
  with what it thought before it. What came after a call is its result, but for what somebody said, which follows as a message. An image stands after the text that names it, and in a message of its own after a result, which takes text alone."""
  whose = lambda turn: 'assistant' if turn[0].startswith(('reply', 'first_programs')) else 'user'
  made, more = [{'role': 'system', 'content': ask['system']}] * bool(ask['system']), whose(ask['history'][-1]) == 'assistant'
  at, seen = 0, images(text for name, text in ask['history'] if whose([name]) == 'user') if sight else {}
  told = lambda turns: '\n\n'.join('#%s\n%s' % (name, HEAD.sub(' #', text)) for name, text in turns)
  for role, history in itertools.groupby(ask['history'] + [['go on', '']] * more, whose):
    history = [*history]
    text = '\n\n'.join(text.strip() and text or 'pass' for _, text in history) if role == 'assistant' else told(history)
    looks = [one for name in IMAGE.findall(text) * (role == 'user') if name in seen for one in (
      {'type': 'text', 'text': '[image %s]' % name}, {'type': 'image_url', 'image_url': {'url': 'data:image/%s;base64,%s' % (kind(name, seen[name]), seen[name])}})]
    kept, at = load(places[at]) if places and role == 'assistant' else {}, at + len(history)
    if calls and role == 'assistant':
      call = {'id': kept.get('id') or 'call_%d' % len(made), 'type': 'function', 'function': {'name': 'python', 'arguments': json.dumps({'program': text})}}
      made.append({'role': role, 'content': None, 'tool_calls': [call]})
    elif calls and made and made[-1]['role'] == 'assistant':
      said = [turn for turn in history if speaks(*turn)]
      made.append({'role': 'tool', 'tool_call_id': made[-1]['tool_calls'][0]['id'], 'content': told([turn for turn in history if turn not in said])})
      if said or looks:
        made.append({'role': role, 'content': [{'type': 'text', 'text': told(said)}] * bool(said) + looks})
    else:
      made.append({'role': role, 'content': [{'type': 'text', 'text': text}] + looks if looks else text})
    if kept.get('details'):
      made[-1]['reasoning_details'] = kept['details']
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
  kept, sent, fenced, text, over, index, raw, opened = '', False, False, '', '', 0, '', False

  def call(self, index, piece):
    """Take a piece of the argument of a call. A second call goes on in the same program."""
    if index != self.index:
      self.index, self.raw, self.opened = index, '', False
      self.add('\n')
    self.raw += piece
    if not self.opened:
      self.raw, self.opened = re.subn(r'\A\s*\{\s*"program"\s*:\s*"', '', self.raw)
    part = WHOLE.match(self.raw).group() if self.opened else ''
    self.raw = self.raw[len(part):]
    self.add(json.loads('"%s"' % part, strict=False))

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
      to_inbox(text=piece)


def joined(blocks, piece):
  """Take a piece of what the model thought. A stream cuts a text, and its signature comes with the last piece."""
  last, key = blocks[-1] if blocks else {}, {'reasoning.text': 'text', 'reasoning.summary': 'summary'}.get(piece.get('type'))
  if not key or (last.get('type'), last.get('index')) != (piece['type'], piece.get('index')) or last.get('signature'):
    return blocks.append(dict(piece))
  last.update({one: value for one, value in piece.items() if value is not None}, **{key: (last.get(key) or '') + (piece.get(key) or '')})


def parsed(line):
  """A line of the stream as an event, or nothing when it is none. One that was torn within the program would leave a hole in it."""
  try:
    event = json.loads(line)
    if isinstance(event, dict):
      return event
  except ValueError:
    if re.search(rb'"(content|arguments)"', line):
      raise Fault('cut', 'a line of the reply came torn')
  print('note: the host sent a line that is no event: %.200s' % line.decode(errors='replace'), file=sys.stderr)


def listen(called, request, calls, quiet, stall):
  """Say one reply as it comes, and give what it used and what the model thought. A comment in the stream only says that the host has not begun."""
  box, reply, used, why, heard, told, beside, thought = queue.Queue(), Reply(), {}, None, time.time(), None, '', {'details': []}

  def pump():
    try:
      for line in opened(request, stall + 60):
        line.startswith(b'data:') and box.put(line[5:].strip())
      box.put(b'[DONE]')
    except Exception as no:
      box.put(no)
  threading.Thread(target=pump, daemon=True).start()
  while True:
    try:
      line = box.get(timeout=max(0.01, heard + (stall if told == 'quiet' else min(quiet, stall)) - time.time()))
    except queue.Empty:
      if told == 'quiet':
        raise Fault('cut' if reply.sent else 'hangs', 'the model said nothing for %d seconds' % stall)
      told = 'quiet'
      to_inbox(waits='The model has said nothing for %d seconds. It is asked again then' % quiet, until=heard + stall)
      continue
    if isinstance(line, Exception):
      raise Fault('cut', ENDS[None]) if reply.sent else line
    if line == b'[DONE]':
      break
    heard, event = time.time(), parsed(line) or {}
    if event.get('error'):
      error = event['error'] if isinstance(event['error'], dict) else {'message': event['error']}
      code = str(error.get('code') or error.get('type') or '')
      no = refusal(called, int(code) if code.isdigit() else code or None, str(error.get('message')), {})
      raise Fault('cut', no.args[1]) if reply.sent else no
    used, thought['by'] = event.get('usage') or used, event.get('model') or thought.get('by')
    for choice in event.get('choices') or []:
      delta, why = choice.get('delta') or {}, choice.get('finish_reason') or why
      for one in delta.get('reasoning_details') or []:
        joined(thought['details'], one)
      for call in delta.get('tool_calls') or []:
        thought.setdefault('id', call.get('id'))
        reply.call(call.get('index') or 0, (call.get('function') or {}).get('arguments') or '')
      if calls:
        beside += delta.get('content') or ''  # what stands beside a call is no program, and it is one when no call comes
      else:
        reply.add(delta.get('content') or '')
      if any(delta.get(one) for one in ('reasoning', 'reasoning_content', 'reasoning_details')):
        if told != 'thinks':
          told = 'thinks'
          to_inbox(waits='The model thinks', until=None)
        words = delta.get('reasoning') or delta.get('reasoning_content') or ''.join(one.get('text') or one.get('summary') or '' for one in delta['reasoning_details'])  # OpenRouter says the same words in two fields
        if words:  # for a person alone
          to_inbox(thinks=words)
    if reply.over:  # what it used stays unknown, since OpenRouter says that at the end alone
      why = 'stop'
      break
  reply.add('' if reply.sent else beside, last=True)
  if why not in ('stop', 'tool_calls'):
    raise Fault('too much' if why == 'length' else 'refused' if why not in (None, 'error') else 'cut' if reply.sent else 'busy', ENDS.get(why, 'the reply stopped: %s' % why))
  tokens, out, parts = used.get('prompt_tokens') or 0, used.get('completion_tokens') or 0, used.get('prompt_tokens_details') or {}
  read, written = parts.get('cached_tokens') or 0, parts.get('cache_write_tokens') or 0
  return dict({'used': tokens + out, 'read': read, 'written': written, 'new': tokens - read - written, 'out': out, 'usd': used.get('cost'), 'plan': False}, **{'made_up': reply.over} if reply.over else {}), thought


def kept_in(service):
  return os.path.join(STATE, re.sub(r'\W', '_', service['name']) + '.json')


def most_of(one):
  """How much a model reads, by the word that its service has for it. Hugging Face names several hosts, and any of them can answer."""
  hosts = [host['context_length'] for host in one.get('providers') or [] if isinstance(host, dict) and host.get('context_length')]
  words = 'context_length', 'max_model_len', 'context_window', 'max_context_length', 'context_size'
  return next((one[word] for word in words if one.get(word)), None) or (one.get('meta') or {}).get('n_ctx') or min(hosts, default=None)


def dev(most=60):
  """What models.dev lists of each provider, as it was at most a day ago: its address, its variables, whether it speaks as OpenAI does, and of each model
  how much it reads and what a million tokens cost: new, written by it, read from the cache and written there."""
  path = os.path.join(STATE, 'dev', 'providers.json')
  if os.path.exists(path) and time.time() - os.path.getmtime(path) < 86400 and load(path):
    return load(path)
  with opened(urllib.request.Request(DEV, headers={'User-Agent': 'furb'}), most) as answer:
    said = json.load(answer)
  kept = {name: {'url': (one.get('api') or '').rstrip('/'), 'env': one.get('env') or [], 'doc': one.get('doc'), 'form': one.get('npm') == '@ai-sdk/openai-compatible', 'models': {
    model: [(at.get('limit') or {}).get('context')] + [(at.get('cost') or {}).get(word) for word in ('input', 'output', 'cache_read', 'cache_write')] for model, at in (one.get('models') or {}).items()}} for name, one in said.items()}
  tidy(lambda: save(path, kept))
  return kept


def in_dev(service):
  """The models of a service as models.dev lists them, from what was read of it before: the one with its address, else with its variable."""
  all_, variable = (load(os.path.join(STATE, 'dev', 'providers.json')) or {}).values(), (service.get('key') or {}).get('env') or SERVICES.get(service['name'], ('', ''))[1]
  return next((one['models'] for same in (lambda one: one['url'] == service['url'], lambda one: variable in one['env']) for one in all_ if same(one)), {})


def priced(service, name, used):
  """What a reply cost by the prices of models.dev, for a service that does not say it, or None."""
  _, new, out, read, written = in_dev(service).get(name) or [None] * 5
  if None in (new, out):
    return None
  return (used['new'] * new + used['out'] * out + used['read'] * (new if read is None else read) + used['written'] * (new if written is None else written)) / 1e6


def adds(one):
  """Whether a provider of models.dev comes by its name alone: it speaks as OpenAI does, at an address with no name of the person in it."""
  return one['form'] and bool(re.fullmatch(r'https://[^${}\s]+', one['url']))


def provider(name, key=''):
  """Print where a provider of models.dev answers, which place holds its key, and what to do when none stands there."""
  def tell(name, env, make, **more):
    place = {'env' if re.fullmatch('[A-Z][A-Z0-9_]*', key or env) else 'file': key or env}
    try:
      lacks = secret({'name': name, 'called': name, 'key': place, 'adds': True, 'make': make}) and ''
    except Fault as no:
      lacks = no.args[1]
    print(json.dumps(dict(more, name=name, key=place, lacks=lacks)))
  all_ = dev()
  one, near = all_.get(name), [other for other in all_ if adds(all_[other]) and (name in other or other in name)]
  if not one or not adds(one):  # models.dev names some that furb knows by another name, such as google, and says of others that they need a program of their own
    for known, (url, variable, page) in {**SERVICES, 'openrouter': (ROUTER['url'], ROUTER['key']['env'], '')}.items():
      if known == name or one and variable in one['env']:
        return tell(known, variable, 'at https://' + page, url=url, models=list(in_dev({'name': known, 'url': url})))
    why = 'models.dev lists no provider %s' % name if not one else '%s does not speak as OpenAI does' % name if not one['form'] else 'the address of %s holds a name of your own: %s' % (name, one['url'])
    sys.exit(why + ('. There are: ' + ', '.join(near[:9]) if near and not one else '') + '. Any service that speaks as OpenAI does goes into kits.openai.services with its url' * (not one or one['form']))
  tell(name, next(iter(one['env']), ''), one.get('doc') and 'by the guide at ' + one['doc'], url=one['url'], models=list(one['models']))


def known(service, heads, most=60):
  """The models of a service with the window of each, as they were at most a day ago."""
  path, url = kept_in(service), service['url']
  if os.path.exists(path) and time.time() - os.path.getmtime(path) < 86400 and load(path):
    return load(path)
  with opened(urllib.request.Request(url + '/models', headers=heads), most) as answer:
    said = json.load(answer)
  models = {re.sub('^models/', '', one['id']): most_of(one) for one in (said if isinstance(said, list) else said['data'] or [])}
  if service['url'].startswith('https://') and service['name'] != 'openrouter':
    tidy(lambda: dev(most))
    more = in_dev(service)
    models = {name: reads or (more.get(name) or [None])[0] for name, reads in models.items()}
  tidy(lambda: save(path, models))
  for one in os.scandir(THOUGHTS) if os.path.isdir(THOUGHTS) else ():  # once a day, what a month did not renew goes
    if time.time() - one.stat().st_mtime > 30 * 86400:
      tidy(lambda: os.remove(one.path))
  return models


def is_here(model, settings):
  """Whether a model is one of this machine, and of no service that a person named local himself."""
  return model.startswith('local/') and not any(one.get('name') == 'local' and one.get('url') for one in settings['services'])


def said_here(url, body=None, most=1):
  with opened(urllib.request.Request(url, body and json.dumps(body).encode(), {'Content-Type': 'application/json'}), most) as answer:
    return json.load(answer)


def here(settings):
  """The models of this machine, by name, each with the address and the kind of its server and what it reads now, if that is known: those that answer now, then
  those of a server that is off, as it was last seen, then each kind of server that has none. It looks at all ports at once, for a second at most. The first port that has a name is the one that is asked.
  A server that names its models in that second and no more is there: what it reads stands as it was last seen."""
  paths = {'http://127.0.0.1:%d' % port: os.path.join(STATE, 'here', '%d.json' % port) for port in settings.get('local', PORTS)}  # one for each port, since another project can look at others at the same moment
  kept, heard = {url: load(path) for url, path in paths.items()}, {}

  def look(url):
    try:
      names = [one['id'] for one in said_here(url + '/v1/models')['data'] or [] if 'embed' not in one['id'].lower()]  # an embedding writes no text
      kind, reads, seen = 'A server', {}, kept[url]
      heard[url] = kind, {name: seen.get(name) or {'url': url, 'kind': kind, 'reads': None} for name in names}
      for name, (path, how, _) in KINDS.items():
        try:
          kind, reads = name, how(said_here(url + path))
          break
        except NONSENSE:
          pass  # another kind of server
      heard[url] = kind, {name: {'url': url, 'kind': kind, 'reads': reads.get(name, reads.get(None))} for name in names}
    except NONSENSE:
      pass  # nobody is there, or no server of models
  work, until = [threading.Thread(target=look, args=(url,), daemon=True) for url in paths], time.time() + 1
  for one in work:
    one.start()
  for one in work:
    one.join(max(0, until - time.time()))
  answered, now, off = dict(heard), {}, {}
  for url, path in paths.items():
    for name, one in (answered[url][1] if url in answered else kept[url]).items():
      (now if url in answered else off).setdefault(name, one)
    if url in answered and kept[url] != answered[url][1]:
      tidy(lambda path=path, names=answered[url][1]: save(path, names))
  return now, {name: one for name, one in off.items() if name not in now}, [kind for kind, names in answered.values() if not names]


def listed(words):
  return ' and '.join([', '.join(words[:-1])] * (len(words) > 1) + words[-1:])


def nobody(settings, bare):
  ports = ', '.join(map(str, settings.get('local', PORTS)))
  return '%s on this machine has no model yet, so get one there' % listed(bare) if bare else 'no server answers on this machine. Start Ollama, LM Studio or llama.cpp. Looked for at %s, as kits.openai.local says' % ports if ports else 'kits.openai.local names no port to look at'


def ready(name, settings):
  """The service of a model of this machine, once it can be asked. Ollama loads a model first, since only then it says how much it reads."""
  now, off, bare = here(settings)
  one = now.get(name) or off.get(name)  # one that is off or slow is asked all the same, and that says why
  if not one:
    raise Fault('needs a person', '%s is no model of this machine. There are: %s' % (name, ', '.join(now))) if now else Fault('needs a person' if bare or not settings.get('local', PORTS) else 'no network', nobody(settings, bare))
  if one['kind'] == 'Ollama' and name in now and not one['reads']:
    to_inbox(waits='Ollama loads %s' % name, until=None)
    said_here(one['url'] + '/api/generate', {'model': name}, settings['stall'])
    one['reads'] = KINDS['Ollama'][1](said_here(one['url'] + '/api/ps', None, 9)).get(name)
  if one['reads'] and one['reads'] < LEAST:
    raise Fault('needs a person', '%s reads only %d tokens at a time there, and an agent needs %d. %s' % (name, one['reads'], LEAST, KINDS[one['kind']][2]))
  return {'name': 'local', 'url': one['url'] + '/v1', 'called': one['kind'], 'here': True, 'window': one['reads']}


def window(name, service, heads):
  """Ask how much the model reads at most, beside its reply. Give what says it, which waits a second for it at most."""
  found = []
  work = threading.Thread(target=lambda: tidy(lambda: found.append(known(service, heads))), daemon=True)
  service.get('window') or work.start()

  def told():
    if service.get('window'):
      return service['window']
    work.join(1)
    models = found[0] if found else load(kept_in(service))
    return models.get(name) or models.get(name.partition(':')[0])
  return told


@contextlib.contextmanager
def turn(service, most):
  """One of the requests that a server takes at once, for the agents of all sessions on this machine, the first come first. Each has a file of its own that it holds
  until its reply ended, so one that was killed leaves the row by itself. The file `row` is held while the row is looked at or grows, or two could be the last one."""
  if not most > 0:
    yield
    return
  folder = os.path.join(STATE, 'row', hashlib.sha256(service['url'].encode()).hexdigest()[:16])
  os.makedirs(folder, exist_ok=True)

  @contextlib.contextmanager
  def alone():
    with open(os.path.join(folder, 'row'), 'a') as row:
      fcntl.flock(row, fcntl.LOCK_EX)
      yield sorted(int(name) for name in os.listdir(folder) if name.isdigit())

  def before(mine):
    """How many that came first are still there."""
    count = 0
    with alone() as numbers:
      for number in numbers[:numbers.index(mine)]:
        path = os.path.join(folder, str(number))
        with open(path) as other:
          try:
            fcntl.flock(other, fcntl.LOCK_SH | fcntl.LOCK_NB)
            os.remove(path)
          except BlockingIOError:
            count += 1
    return count
  with alone() as numbers:
    mine = max(numbers, default=0) + 1
    path = os.path.join(folder, str(mine))
    held = open(path, 'w')
    fcntl.flock(held, fcntl.LOCK_EX)
  told = None
  with held:
    while (ahead := before(mine)) >= most:
      if ahead != told:
        to_inbox(waits='%s takes %d at once, and %d came first' % (service['called'], most, ahead), until=None)
      told = ahead
      time.sleep(0.2)
    try:
      yield
    finally:
      with alone():
        os.remove(path)


def attempt(ask, settings):
  """Ask once, and give the end of the reply with what its thought is kept by. The name of the agent and its first turn keep a conversation on
  the host that holds its cache."""
  near = is_here(ask['model'], settings)
  service = ready(ask['model'].partition('/')[2], settings) if near else serves(ask['model'], settings)
  key, url, router = secret(service, to_inbox), service['url'], service['name'] == 'openrouter'
  heads = dict({'Content-Type': 'application/json', 'X-Title': 'furb'}, **{'Authorization': 'Bearer ' + key} if key else {})
  name, effort = ask['model'].partition('/')[2], ask['effort']
  if router and '/' not in name:
    found = [one for one in known(service, heads) if one.split('/')[-1] == name]
    if len(found) != 1:
      raise Fault('needs a person', '%s names %s of OpenRouter. Write openrouter/<maker>/<model>' % (name, ', '.join(found) or 'no model'))
    name = found[0]
  claude = router and name.startswith('anthropic/')  # it writes a program as text, and refuses a forced call while it thinks
  calls, places, sight = not claude, thoughts(service['name'] + '/' + name, ask), True
  mine = places[-1]
  reads = (lambda: service['window'] or here(settings)[0].get(name, {}).get('reads')) if near else window(name, service, heads)  # LM Studio loads it at the ask
  while True:
    said = messages(ask, calls, places, sight)
    users = [one for one in said if one['role'] == 'user']
    for one in [*said[:1], *users[:begins(ask['history'])][-1:], *users[-2:-1]] * claude:  # beside the mark at the end: agents that begin alike differ only after these, also behind a compaction
      one['content'] = one['content'] if isinstance(one['content'], list) else [{'type': 'text', 'text': one['content']}]
      one['content'][-1]['cache_control'] = {'type': 'ephemeral'}
    body = {'model': name, 'messages': said, 'stream': True,
      'tools': calls and [TOOL], 'tool_choice': calls and {'type': 'function', 'function': {'name': 'python'}}}
    body.update({'usage': {'include': True}, 'reasoning': effort and {'effort': effort}, 'provider': settings['hosts'] and {'order': settings['hosts'], 'allow_fallbacks': False}, 'cache_control': claude and {'type': 'ephemeral'},
      'session_id': hashlib.sha256(json.dumps([ask.get('agent'), ask['system'], ask['history'][:1]]).encode()).hexdigest()} if router else {'stream_options': {'include_usage': True}, 'reasoning_effort': effort})
    body = json.dumps({key: value for key, value in body.items() if value}).encode()
    try:
      with turn(service, settings['at_once'] if near else service.get('at_once') or 0):
        used, thought = listen(service['called'], urllib.request.Request(url + '/chat/completions', body, heads), calls, settings['quiet'], settings['stall'])
      return dict(used, usd=0 if near else priced(service, name, used) if used['usd'] is None else used['usd'], window=reads(), keeps=KEEPS if claude else None, who=payer(service), version=thought.pop('by', None)), lambda: thought['details'] and save(mine, thought)
    except urllib.error.HTTPError as no:
      said = no.read().decode(errors='replace')
      if effort and not router and no.code in (400, 422) and re.search('reasoning_effort|reasoning value|support thinking', said):
        effort = None  # the service or the model knows no such effort
      elif places and no.code == 400 and re.search('reasoning|thinking|signature|thought', said):
        places = ()  # a host that does not take back what it gave is asked without it
      elif sight and no.code in (400, 404, 422) and 'image' in said:
        sight = False  # the model takes no image, and it reads the name and the size of each
      elif calls and no.code in (400, 404, 422) and 'tool' in said:
        calls = False  # the model takes no tool, and it is asked for text
      else:
        raise refusal(service['called'], no.code, said, no.headers)


def payer(service):
  """Who answers and what pays for it."""
  if service.get('here'):
    return '%s on this machine' % service['called']
  return 'your key of ' + service['called'] if service.get('key') else '%s at %s' % (service['called'], service['url'])


def who():
  """Say who answers for each model that stdin names, before anybody asks one, and which models a service has, with how much each reads."""
  ask, told = json.load(sys.stdin), {}
  near = [model for model in ask['models'] if is_here(model, ask['settings'])]
  now, off, bare = here(ask['settings']) if near else ({}, {}, [])
  for model in near:
    name = model[len('local/'):]
    mine = now if name == '*' else {name: now[name]} if name in now else {}
    told[model] = {'who': '%s on this machine' % listed([*dict.fromkeys(one['kind'] for one in mine.values())]), 'why': None, 'has': {'local/' + one: at['reads'] for one, at in mine.items()} if name == '*' else {}} if mine else {
      'who': None, 'why': '%s, which has %s, does not answer now' % (off[name]['kind'], name) if name in off else '%s is no model of this machine. There are: %s' % (name, ', '.join(now)) if now and name != '*' else nobody(ask['settings'], bare)}

  def says(model):
    try:
      service = serves(model, ask['settings'])
      key, all_ = secret(service), {}
      try:
        all_ = known(service, {'Authorization': 'Bearer ' + key} if key else {}, 5)
      except (OSError, http.client.HTTPException, ValueError, KeyError):  # a machine that is off, or no network: what it said last stands
        all_ = load(kept_in(service)) or {}
      start = model.partition('/')[0] + '/'
      told[model] = {'who': payer(service), 'why': None, 'has': {start + one: reads for one, reads in all_.items()} if model.endswith('*') else {}}
    except Fault as no:
      told[model] = {'who': None, 'why': no.args[1]}
  work = [threading.Thread(target=says, args=(model,)) for model in ask['models'] if model not in told]
  for one in work:
    one.start()
  for one in work:
    one.join()
  print(json.dumps(told))


PAGE = '<!doctype html><meta charset="utf-8"><title>furb</title><style>:root{color-scheme:light dark;font:17px system-ui}body{display:grid;place-items:center;height:90vh}</style><p>%s</p>'


def untaken(no):
  """Why OpenRouter gave no key for a code."""
  said = no.read().decode(errors='replace')
  tidied = re.search(r'"message"\s*:\s*"([^"]*)"', said)
  return 'OpenRouter does not take the code: %s (%d)' % (tidied[1] if tidied else said.strip()[:200] or no.reason, no.code)


def allowed(given, site, proof, trade):
  """The key that `trade` gives for the code of OpenRouter, once the person allows it. The code comes to a port of this machine, or in the file `given` when he copied it from a page elsewhere.
  Both pages take one proof, so he can change from one to the other half way. A wrong code that he wrote ends nothing: why stands in `given`.no, and the next one is waited for."""
  found, back = queue.Queue(), '/' + secrets.token_urlsafe(16)

  class Back(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
      pass

    def do_GET(self):
      path, _, words = self.path.partition('?')
      words = dict(urllib.parse.parse_qsl(words))
      right = path == back and ('code' in words or 'error' in words)
      self.send_response(200 if right else 404)
      self.send_header('Content-Type', 'text/html')
      self.end_headers()
      self.wfile.write((PAGE % ('This is no answer to the sign-in that furb began.' if not right else 'furb has its answer. You can close this page.')).encode())
      right and found.put(words)

  server = Door(('127.0.0.1', 0), Back)  # a browser opens connections on which it says nothing
  threading.Thread(target=server.serve_forever, daemon=True).start()
  asks = urllib.parse.urlencode({'code_challenge': base64.urlsafe_b64encode(hashlib.sha256(proof.encode()).digest()).rstrip(b'=').decode(), 'code_challenge_method': 'S256', 'key_label': 'furb'})
  here = '%s/auth?%s&%s' % (site, urllib.parse.urlencode({'callback_url': 'http://localhost:%d%s' % (server.server_address[1], back)}), asks)
  print('%s\n%s/auth?%s' % (here, site, asks), flush=True)
  sys.stdout = sys.stderr = os.fdopen(os.dup(1), 'w')
  for one in 1, 2:  # a browser that goes on holds these open, and what it says is not for him
    os.dup2(os.open(os.devnull, os.O_WRONLY), one)
  if sys.platform != 'linux' or any(os.environ.get(one) for one in ('DISPLAY', 'WAYLAND_DISPLAY', 'BROWSER')):  # else a browser of the terminal would take it
    threading.Thread(target=webbrowser.open, args=(here,), daemon=True).start()
  until = time.time() + 600  # a code of OpenRouter holds as long
  while time.time() < until:
    if os.path.exists(given):
      with open(given) as file:
        code = file.read().strip()
      os.remove(given)
      one = re.search(r'[?&]code=([^&\s]+)', code)  # the address of a page that did not find this machine holds it too
      try:
        return trade(urllib.parse.unquote(one[1]) if one else code)
      except urllib.error.HTTPError as no:
        with open(given + '.part', 'w') as file:
          file.write(untaken(no))
        os.replace(given + '.part', given + '.no')
        continue
    try:
      words = found.get(timeout=0.2)
    except queue.Empty:
      continue
    if 'code' not in words:
      sys.exit('the page gave no key, since it was not allowed there' if words['error'] == 'access_denied' else 'OpenRouter gave no key: %s' % (words.get('error_description') or words['error']))
    return trade(words['code'])
  sys.exit('nobody allowed it on the page within 10 minutes')


def sign_in(given):
  """Get a key of OpenRouter by its page, and keep it where he alone can read it. It prints the address of the page, that of one which shows a code
  in place of coming back here, then when and where the key was kept, and at last how it went. No line says the key. Who has a key already gets no page, unless he wants another one."""
  ask = json.load(sys.stdin)
  service = serves('openrouter/', ask)
  url = service['url']
  if not ask.get('anew'):
    try:
      secret(service)
      place = service['key']
      return print('Your key is in %s. /openrouter_login anew=yes signs in for another one' % (place.get('file') or ('the variable ' + place['env'] if 'env' in place else 'the keychain, as %s' % place.get('keychain'))))
    except (Fault, OSError):
      pass  # none stands there, so he signs in
  site = (url if url.endswith('/api/v1') else ROUTER['url'])[:-len('/api/v1')]
  path = os.path.join(os.environ.get('FURB_HOME') or os.path.expanduser('~/.config/furb'), 'openrouter.key')
  os.path.exists(given) and os.remove(given)  # a code of an older try
  def trade(code):
    body = json.dumps({'code': code, 'code_verifier': proof, 'code_challenge_method': 'S256'}).encode()
    with urllib.request.urlopen(urllib.request.Request(site + '/api/v1/auth/keys', body, {'Content-Type': 'application/json'}), timeout=30) as answer:
      return json.load(answer)['key']

  try:
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    part, proof = '%s.%d' % (path, os.getpid()), secrets.token_urlsafe(48)
    with os.fdopen(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as file:  # before anybody is asked, so a disk that takes nothing costs no key
      try:
        key = allowed(given, site, proof, trade)
        file.write(key)
        file.close()
        os.replace(part, path)
      finally:
        os.path.exists(part) and os.remove(part)
  except urllib.error.HTTPError as no:
    sys.exit(untaken(no))
  except (urllib.error.URLError, http.client.HTTPException, TimeoutError) as no:
    sys.exit('OpenRouter cannot be reached (%s)' % (getattr(no, 'reason', None) or no))
  except OSError as no:
    sys.exit('the key cannot be kept in %s: %s' % (path, no.strerror or no))
  except (ValueError, KeyError, TypeError):
    sys.exit('OpenRouter answered with no key')
  free = False
  try:
    with urllib.request.urlopen(urllib.request.Request(site + '/api/v1/key', headers={'Authorization': 'Bearer ' + key}), timeout=5) as answer:
      free = json.load(answer)['data'].get('is_free_tier')
  except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError):
    pass  # the key holds all the same
  home = os.path.expanduser('~') + '/'
  print('%s %s' % (time.strftime('%Y-%m-%d %H:%M:%S'), '~/' + path[len(home):] if path.startswith(home) else path))
  print('Signed in to OpenRouter' + '. No credit was bought there yet, so only its free models answer' * bool(free))


def silent(path, began):
  """Since when a service gives no answer, for an ask that got none since `began`. Each ask of this machine says the same moment, so a window shows one cause once."""
  known = load(path)
  since = known['since'] if time.time() - known.get('last', 0) < 120 else began  # two waits
  tidy(lambda: save(path, {'since': since, 'last': time.time()}))
  return since


def for_long(until, kit):
  """A limit that ends only hours later is one cause for all that wait on it: the window shows one row for the same `down`, and who asked such an agent is told. Two answers of a host name its end a second apart."""
  if until - time.time() < 900:
    return '', {}
  return ', until %s, and another model goes on meanwhile once /config kits.%s.fallback names it' % (time.strftime('%a %H:%M', time.localtime(until)), kit), {'down': round(until / 600) * 600}


def main():
  ask = json.load(open('ask.json'))
  given, called = {'services': [], 'hosts': [], 'quiet': 30, 'stall': 600, 'at_once': 0}, 'OpenRouter' if ask['model'].startswith('openrouter/') else 'the server of ' + ask['model']
  failed = 0  # how often a host failed: `furb run` ends by it, and never for a limit, whose end is known
  down, path = None, os.path.join(STATE, 'silent', re.sub(r'\W', '_', ask['model'].partition('/')[0]) + '.json')
  for tries in itertools.count(1):
    try:
      done, keep = attempt(ask, dict(given, **ask.get('settings') or {}))
      break
    except urllib.error.HTTPError as no:
      kind, why, until = refusal(called, no.code, no.read().decode(errors='replace'), no.headers).args
    except (OSError, http.client.HTTPException) as no:
      no = getattr(no, 'reason', None) or no
      kind, why, until = 'no network', '%s cannot be reached (%s)' % (called, getattr(no, 'strerror', None) or no), 0
    except Fault as no:
      kind, why, until = (*no.args, 0)[:3]
    if kind not in AGAIN:
      sys.exit('%s: %s' % (kind, why))
    if kind == 'limit' and until > time.time() + 60 and (ask.get('settings') or {}).get('fallback'):
      sys.exit('limit: %s [%d %s]' % (why, until, (ask.get('settings') or {})['fallback']))  # the kit agents takes that model until then
    to_inbox(again=True)  # what came goes, also of a thought
    until, failed = max(until, time.time() + min(60, 2 ** tries)), failed + (kind != 'limit')
    more, long = for_long(until if kind == 'limit' else 0, 'openai')
    until = min(until, time.time() + 1800)  # a limit can be lifted before its reset
    down = silent(path, down or time.time()) if kind in DOWN else None
    to_inbox(waits='%s: %s%s. Nothing is lost: try %d comes at %s' % (kind, why, more, tries + 1, time.strftime('%H:%M:%S', time.localtime(until))), until=until, **{'tries': failed} if kind != 'limit' else {}, **{'down': down} if down else long)
    while time.time() < until:  # the clock of the wall also passes while the machine sleeps
      time.sleep(min(2, max(0.05, until - time.time())))
      if os.getppid() != PARENT:
        sys.exit('who asked is gone')
  to_inbox(done=done)
  tidy(keep, lambda: os.path.exists(path) and os.remove(path))


if __name__ == '__main__':
  {'who': who, 'sign_in': sign_in, 'provider': provider}[sys.argv[1]](*sys.argv[2:]) if sys.argv[1:] else main()
