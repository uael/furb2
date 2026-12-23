#!/usr/bin/env python3
"""Turns an ask of an agent into work of another agent, through the Agent Client Protocol: Codex, Claude Code, opencode or any other that speaks it.

It reads ask.json in its folder and writes JSON lines: text, waits, and done at the end. The agent works with its own tools and its own
loop, so all that furb gets is its last message, and the reply is the program that closes the ask with it. The conversation goes on in
the session of the agent as long as the turns only grow. After a compaction it begins anew, from the turns that stay.

What fails has a class, and its words begin with it: `needs a person`, `no network`, `busy`, `hangs`, `refused` and `cut`."""
import ast, hashlib, json, os, queue, re, shlex, signal, subprocess, sys, threading, time

VERSION = 1  # of the protocol. The second is a draft
AGENTS = {
  'claude': 'npx -y @agentclientprotocol/claude-agent-acp', 'codex': 'npx -y @agentclientprotocol/codex-acp', 'copilot': 'npx -y @github/copilot --acp',
  'cursor': 'cursor-agent acp', 'gemini': 'npx -y @google/gemini-cli --acp', 'goose': 'goose acp', 'kimi': 'kimi acp', 'opencode': 'opencode acp',
  'qwen': 'npx -y @qwen-code/qwen-code --acp'}
STATE = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.expanduser('~/.local/state'), 'furb', 'acp')
TOLD = re.compile(r'@|ask\d|past$|from |bash\d|furb')  # the turns that another agent can use. The rest teaches an agent how furb works
SIGN_IN = -32000  # what the protocol says when nobody is signed in
CLASSES = [(kind, re.compile(words, re.I)) for kind, words in (
  ('limit', r'usage limit|rate.?limit|quota'), ('needs a person', r'log ?in|sign ?in|unauthori[sz]ed|authenticat|api key|credit'),
  ('no network', r'network|ENOTFOUND|ECONN|connection'), ('busy', r'overloaded|unavailable|timed? ?out|\b5\d\d\b'))]
PARTS = 'agent_message_chunk', 'agent_thought_chunk', 'tool_call', 'tool_call_update', 'plan'


def say(**line):
  print(json.dumps(line), flush=True)


class Fault(Exception):
  """What went wrong, its class first."""


def fault(said):
  return Fault('%s: %s' % (next((kind for kind, words in CLASSES if words.search(said)), 'refused'), said))


class Agent:
  """The agent as a process that speaks JSON-RPC, one message in each line."""

  def __init__(self, name, command, folder, settings):
    self.name, self.settings, self.asked, self.box, self.session, self.last = name, settings, 0, queue.Queue(), None, ''
    self.parts, self.replays = [], False
    try:
      with open('agent.err', 'wb') as err:
        self.child = subprocess.Popen(shlex.split(command), cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err)
    except OSError as no:
      raise Fault('needs a person: the agent %s does not start: %s: %s' % (name, command, no.strerror))
    threading.Thread(target=self.pump, daemon=True).start()

  def pump(self):
    for line in self.child.stdout:
      try:
        self.box.put(json.loads(line))
      except ValueError:
        pass  # some agents write a greeting there
    self.box.put(None)

  def send(self, **message):
    try:
      self.child.stdin.write((json.dumps(dict(message, jsonrpc='2.0')) + '\n').encode())
      self.child.stdin.flush()
    except OSError:
      pass  # it ended, which the reader sees

  def next(self):
    """The next message. Silence is told, and a long one is a fault."""
    quiet, stall = self.settings['quiet'], self.settings['stall']
    try:
      return self.box.get(timeout=quiet)
    except queue.Empty:
      say(waits='%s has said nothing for %g seconds%s' % (self.name, quiet, self.last and ', since ' + self.last), until=time.time() + stall - quiet)
    try:
      return self.box.get(timeout=max(0.1, stall - quiet))
    except queue.Empty:
      raise Fault('hangs: %s said nothing for %g seconds' % (self.name, stall))

  def call(self, method, **params):
    """Ask the agent, and hear all that it says until its answer."""
    self.asked += 1
    self.send(id=self.asked, method=method, params=params)
    while True:
      message = self.next()
      if message is None:
        with open('agent.err', errors='replace') as err:
          raise fault('%s ended: %s' % (self.name, err.read().strip()[-500:] or 'with no word'))
      if 'method' in message:
        self.hear(message)
      elif message.get('id') == self.asked:
        no = message.get('error')
        if no:
          said = '%s: %s %s' % (method, no.get('message'), json.dumps(no['data']) if no.get('data') else '')
          raise Fault('needs a person: %s is not signed in: %s' % (self.name, said)) if no.get('code') == SIGN_IN else fault(said.strip())
        return message.get('result') or {}

  def hear(self, message):
    """What the agent says or asks between. It gets no file and no terminal of furb, since it has its own."""
    params = message.get('params') or {}
    if message['method'] == 'session/update' and params.get('sessionId') == self.session and not self.replays:
      return self.happened(params['update'])
    if 'id' not in message:
      return
    if message['method'] != 'session/request_permission':
      return self.send(id=message['id'], error={'code': -32601, 'message': 'furb offers no %s' % message['method']})
    wanted = ('allow_once', 'allow_always') if self.settings['permit'] else ('reject_once', 'reject_always')
    found = [one['optionId'] for kind in wanted for one in params.get('options') or [] if one.get('kind') == kind]
    self.send(id=message['id'], result={'outcome': {'outcome': 'selected', 'optionId': found[0]} if found else {'outcome': 'cancelled'}})

  def happened(self, update):
    kind = update.get('sessionUpdate')
    if kind not in PARTS:
      return
    if kind == 'agent_message_chunk':
      content, id = update.get('content') or {}, update.get('messageId')
      if not self.parts or self.parts[-1][0] != id:
        self.parts.append([id, ''])
      self.parts[-1][1] += content.get('text') or ''
      return
    if self.parts and self.parts[-1][1]:
      self.parts.append([None, ''])  # work came between, so what it says next is another message
    if kind == 'tool_call':
      self.last = (update.get('title') or 'a tool').strip().split('\n')[0][:200]
      say(waits='%s: %s' % (self.name, self.last), until=None)

  def end(self):
    """It ends when nobody speaks to it any more. One that does not is killed, with all that it started in its group."""
    try:
      self.child.stdin.close()
      self.child.wait(3)
    except (OSError, subprocess.TimeoutExpired):
      self.child.kill()


def digest(value):
  return hashlib.sha256(json.dumps(value).encode()).hexdigest()


def asks(history):
  """The ask that is asked now, with its answer_type. The room has none."""
  id = next((text.split(' ', 1)[0] for name, text in reversed(history) if name == 'turn'), 'room')
  answer_type = next((re.search(r'\[\S+ asks: answer with (.*)\]\s*\Z', text, re.S) for name, text in history if name == id), None)
  return id, answer_type and answer_type.group(1)


def words(history, id, answer_type, new, cut):
  """What the agent reads: the turns that are new to it, and how its answer is taken. A new session gets its earlier answers too, which it no longer remembers."""
  parts = ['#%s\n%s' % (name, re.sub(r'(?s)\A(.*?)\n?\[(\S+ asks: )answer with .*\]\s*\Z', r'\2\1', text)) for name, text in history if TOLD.match(name) or new and name.startswith(('reply', 'first_programs'))]
  end = 'Your last message is taken as your answer to %s, and nobody reads the others.' % id
  if answer_type not in (None, 'str'):
    end += ' It must hold one JSON value of this answer_type alone, given as a type of Python: %s' % answer_type
  return '\n\n'.join(['Your last turn was cut before its answer. Go on from where the work stands.'] * cut + parts + ['#furb\n' + end])


def program(said, id, answer_type):
  """The answer as a program. A text that is no value of the answer_type goes out as it stands, and answer() then says what it wants."""
  if answer_type is None:
    return 'say(%r)' % said
  if answer_type == 'str':
    return 'answer(%r)' % said
  body = re.sub(r'\A```\w*\n|\n```\s*\Z', '', said.strip())
  for parse in json.loads, ast.literal_eval:
    try:
      return 'answer(%r)' % (parse(body),)
    except (ValueError, SyntaxError):
      pass
  return 'answer(%r)' % body


def choose(agent, options, model):
  """Take the model that the name asks for, when the agent offers it."""
  found = next((one for one in options or [] if one.get('category') == 'model' or one.get('id') == 'model'), None)
  offered = [value for one in (found or {}).get('options') or [] for value in one.get('options') or [one]]
  if model not in [one.get('value') for one in offered]:
    raise Fault('needs a person: %s offers no model %s. It offers %s' % (agent.name, model, ', '.join(str(one.get('value')) for one in offered)[:1500] or 'none to choose'))
  if found.get('currentValue') != model:
    agent.call('session/set_config_option', sessionId=agent.session, configId=found['id'], value=model)


def begin(agent, can, known, folder):
  """Go on in the session that the agent had for this agent, or begin one. Say whether it is new, and what it offers."""
  more = can.get('sessionCapabilities') or {}
  method = 'session/resume' if more.get('resume') is not None else 'session/load' if can.get('loadSession') else None
  if known and method:
    agent.session, agent.replays = known['session'], True
    try:
      return False, agent.call(method, sessionId=agent.session, cwd=folder, mcpServers=[])
    except Fault as no:
      if str(no).startswith(('needs a person', 'hangs')):
        raise
      say(waits='%s lost its session, so it begins anew' % agent.name, until=None)
    finally:
      agent.replays = False
  got = agent.call('session/new', cwd=folder, mcpServers=[])
  agent.session = got['sessionId']
  return True, got


def main():
  with open('ask.json') as file:
    ask = json.load(file)
  settings, history, folder = ask['settings'], ask['history'], ask['folder']
  name, _, model = ask['model'].partition('/')[2].partition('/')
  commands = dict(AGENTS, **{one['name']: one['command'] for one in settings['agents']})
  if name not in commands:
    raise Fault('needs a person: no agent is named %s. There are %s, and kits.acp.agents takes more' % (name, ', '.join(sorted(commands))))
  place = os.path.join(STATE, digest([os.path.dirname(os.path.dirname(os.getcwd())), ask['agent'], name])[:32] + '.json')
  try:
    with open(place) as file:
      known = json.load(file)
  except (OSError, ValueError):
    known = None
  if known and digest(history[:known['history']]) != known['digest']:
    known = None  # the past changed, so what the agent remembers is no longer what this agent knows
  agent = Agent(name, commands[name], folder, settings)

  def stopped(*_):
    if agent.session:
      agent.send(method='session/cancel', params={'sessionId': agent.session})
    os._exit(1)
  signal.signal(signal.SIGTERM, stopped)

  def keep(upto, open_):
    os.makedirs(STATE, mode=0o700, exist_ok=True)
    part = '%s.%d' % (place, os.getpid())
    with open(part, 'w') as file:
      json.dump({'session': agent.session, 'history': upto, 'digest': digest(history[:upto]), 'open': open_}, file)
    os.replace(part, place)
  try:
    hello = agent.call('initialize', protocolVersion=VERSION, clientCapabilities={}, clientInfo={'name': 'furb', 'version': '2'})
    if hello.get('protocolVersion') != VERSION:
      raise Fault('needs a person: %s speaks version %s of the protocol, and furb %s' % (name, hello.get('protocolVersion'), VERSION))
    new, got = begin(agent, hello.get('agentCapabilities') or {}, known, folder)
    if model:
      choose(agent, got.get('configOptions'), model)
    since, (id, answer_type) = 0 if new else known['history'], asks(history)
    keep(since, True)
    text = words(history[since:], id, answer_type, new, not new and known['open'])
    end = agent.call('session/prompt', sessionId=agent.session, prompt=[{'type': 'text', 'text': text}])
    said, why = next((text for _, text in reversed(agent.parts) if text.strip()), '').strip(), end.get('stopReason')
    if why != 'end_turn':
      raise Fault('%s: %s stopped before its answer: %s' % ('refused' if why == 'refusal' else 'cut', name, why))
    if not said:
      raise Fault('cut: %s ended its turn and said nothing' % name)
    keep(len(history), False)
    used = end.get('usage') or {}
    say(text=program(said, id, answer_type))
    # `used` says how full the past of this agent is. The agent has a past of its own and shortens it itself, so furb has nothing to do there.
    say(done={'used': 0, 'read': used.get('cachedReadTokens') or 0, 'written': used.get('cachedWriteTokens') or 0, 'new': used.get('inputTokens') or 0,
      'out': used.get('outputTokens') or 0, 'window': None})
  finally:
    agent.end()


if __name__ == '__main__':
  try:
    main()
  except Fault as no:
    sys.exit(str(no))
