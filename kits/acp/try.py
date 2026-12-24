#!/usr/bin/env python3
"""Plays an agent of the Agent Client Protocol, and checks what acp.py makes of it. It asks no model.

Run it with no argument. It also runs the cases on copies with a planted fault, each of which must fail.
"""
# /// script
# [tool.furb.acp]
# when = "after"
# reads = ["kits/acp"]
# ///
import json, os, re, signal, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
FAKE = r'''
"""An agent that speaks the protocol and plays one case. It writes down each message that it gets."""
import json, sys, time

case, log = sys.argv[1:3]
OPTIONS = [{'id': 'm', 'category': 'model', 'type': 'select', 'currentValue': 'big', 'options': [{'name': 'All', 'options': [{'value': 'big'}, {'value': 'small'}]}]}]


def say(**message):
  print(json.dumps(dict(message, jsonrpc='2.0')), flush=True)


def update(kind, **more):
  say(method='session/update', params={'sessionId': 's1', 'update': dict(more, sessionUpdate=kind)})


def words(text, kind='agent_message_chunk'):
  update(kind, content={'type': 'text', 'text': text})


def hears():
  line = sys.stdin.readline()
  if line:
    with open(log, 'a') as file:
      file.write(line)
  return json.loads(line) if line else None


print('Welcome to the fake agent', flush=True)
while True:
  message = hears()
  if message is None:
    time.sleep(60 if case == 'deaf' else 0)
    break
  method, id, result = message.get('method'), message.get('id'), {}
  if method == 'initialize':
    can = {'loadSession': True} if case == 'load' else {'sessionCapabilities': {'resume': {}}}
    result = {'protocolVersion': 2 if case == 'draft' else 1, 'agentCapabilities': {} if case == 'forgets' else can}
  elif method == 'session/new':
    if case == 'signed out':
      say(id=id, error={'code': -32000, 'message': 'Not now'})
      continue
    result = {'sessionId': 's1', 'configOptions': OPTIONS}
  elif method in ('session/resume', 'session/load'):
    if case == 'lost':
      say(id=id, error={'code': -32603, 'message': 'no such session'})
      continue
    if case == 'load':
      words('An old answer')
    result = {'configOptions': OPTIONS}
  elif method == 'session/prompt':
    result = {'stopReason': 'end_turn', 'usage': {'inputTokens': 20, 'outputTokens': 7, 'cachedReadTokens': 80, 'cachedWriteTokens': 3}}
    if case == 'dies':
      sys.exit('Error: usage limit reached')
    if case in ('silent', 'open'):
      update('tool_call', toolCallId='t', title='sleep 9')
      if case == 'open':
        hears()
      time.sleep(60)
    if case in ('refusal', 'max_tokens'):
      result['stopReason'] = case
    elif case.startswith('json '):
      words(case[5:])
    elif case not in ('load', 'mute'):
      words('I think', 'agent_thought_chunk')
      words('I look first.')
      update('tool_call', toolCallId='t', title='cat a.txt\nand more')
      if case == 'asks':
        say(id='p', method='session/request_permission', params={'sessionId': 's1', 'options': [
          {'optionId': 'no', 'kind': 'reject_once'}, {'optionId': 'always', 'kind': 'allow_always'}, {'optionId': 'yes', 'kind': 'allow_once'}]})
        hears()
        say(id='f', method='fs/read_text_file', params={'sessionId': 's1', 'path': '/a'})
        hears()
      update('tool_call_update', toolCallId='t', status='completed')
      words('The ans')
      update('available_commands_update', availableCommands=[])
      words('wer')
  if id is not None:
    say(id=id, result=result)
'''
# The engine says how an ask reads: with a copy of its words here, all cases held while acp.py no longer knew an ask.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../crates/furb-agent/text/engine.py'), encoding='utf-8') as file:
  ASKED = re.search(r'f"(\{text\}.*?\{answer_type\}\])"', file.read())[1].replace('\\n', '\n')
FIRST = [['start', 'How furb works'], ['ask1', ASKED.format(text='Do it', who='@you', answer_type='str')], ['turn', 'ask1 is asked']]
MORE = FIRST + [['first_programs1', "answer('The answer')"], ['ask2', ASKED.format(text='Again', who='@you', answer_type='str')], ['turn', 'ask2 is asked']]


class Place:
  """A folder with the fake agent, where the state of its sessions stays between asks."""

  def __init__(self, program, home):
    self.program, self.home, self.count = program, home, 0
    with open(os.path.join(home, 'fake.py'), 'w') as file:
      file.write(FAKE)

  def start(self, case, history=FIRST, model='acp/fake', command=None, **settings):
    self.count += 1
    folder, self.log = os.path.join(self.home, 'jobs', 'main.%d' % self.count), os.path.join(self.home, 'log%d' % self.count)
    os.makedirs(folder)
    agents = [{'name': 'fake', 'command': command or "'%s' '%s' '%s' '%s'" % (sys.executable, os.path.join(self.home, 'fake.py'), case, self.log)}]
    with open(os.path.join(folder, 'ask.json'), 'w') as file:
      json.dump({'model': model, 'system': 'You are furb.', 'history': history, 'same': 0, 'agent': 'main', 'folder': self.home,
        'settings': dict({'agents': agents, 'permit': True, 'quiet': 20, 'stall': 40}, **settings)}, file)
    return subprocess.Popen([sys.executable, self.program], cwd=folder, env=dict(os.environ, XDG_STATE_HOME=self.home), stdout=subprocess.PIPE,
      stderr=subprocess.PIPE, start_new_session=True)

  def ask(self, case, *given, **settings):
    """Give the reply, what was told while it ran, how it was counted, and why it failed."""
    child = self.start(case, *given, **settings)
    try:
      out, err = child.communicate(timeout=30)
    except subprocess.TimeoutExpired:
      os.killpg(child.pid, signal.SIGKILL)
      raise AssertionError('%s has no end' % case)
    lines = [json.loads(line) for line in out.decode().splitlines()]
    return ''.join(line.get('text', '') for line in lines), [line['waits'] for line in lines if 'waits' in line], next(
      (line['done'] for line in lines if 'done' in line), None), err.decode().strip() if child.returncode else ''

  def got(self, method=None):
    """What the agent got in the last ask: the messages of a method, or the names of all."""
    with open(self.log) as file:
      messages = [json.loads(line) for line in file]
    return [one for one in messages if one.get('method') == method] if method else [one.get('method') for one in messages]

  def read(self):
    return self.got('session/prompt')[-1]['params']['prompt'][0]['text']


def answer(place):
  text, waits, done, why = place.ask('plain')
  assert text == "answer('The answer')" and not why, (text, why)
  assert waits == ['fake: cat a.txt'], waits
  assert done == {'used': 0, 'read': 80, 'written': 3, 'new': 20, 'out': 7, 'window': None}, done
  said = place.read()
  assert '@you asks: Do it' in said and 'answer to ask1' in said and 'How furb works' not in said and 'answer with' not in said, said


def goes_on(place):
  place.ask('plain')
  text, _, _, why = place.ask('plain', MORE)
  assert text and place.got() == ['initialize', 'session/resume', 'session/prompt'], (place.got(), why)
  said = place.read()
  assert 'Again' in said and 'Do it' not in said and 'answer to ask2' in said and 'was cut' not in said, said


def changed(place):
  place.ask('plain')
  place.ask('plain', [['past', 'They did it']] + MORE[3:])
  said = place.read()
  assert 'session/new' in place.got() and 'They did it' in said and "answer('The answer')" in said, (place.got(), said)


def forgets(place):
  for case in 'forgets', 'lost':
    place.ask('plain')
    text, _, _, why = place.ask(case, MORE)
    assert text and 'session/new' in place.got() and 'Do it' in place.read() and 'Again' in place.read(), (case, place.got(), why)


def old_words(place):
  place.ask('plain')
  text, _, _, why = place.ask('load', MORE)
  assert not text and why.startswith('cut: ') and 'session/load' in place.got(), (text, why)


def stopped(place):
  child = place.start('open')
  child.stdout.readline()
  child.send_signal(signal.SIGTERM)
  child.wait(10)
  deadline = time.time() + 5
  while 'session/cancel' not in place.got() and time.time() < deadline:
    time.sleep(0.05)
  assert place.got()[-1] == 'session/cancel', place.got()
  os.killpg(child.pid, signal.SIGKILL)
  child.communicate()
  text, _, _, why = place.ask('plain')
  assert text and 'was cut' in place.read() and 'session/resume' in place.got() and 'Do it' in place.read(), (place.got(), why)


def leave(place):
  for permit, id in (True, 'yes'), (False, 'no'):
    text, _, _, why = place.ask('asks', permit=permit)
    with open(place.log) as file:
      heard = {one.get('id'): one for one in map(json.loads, file) if 'method' not in one}
    assert heard['p']['result']['outcome'] == {'outcome': 'selected', 'optionId': id} and heard['f']['error']['code'] == -32601 and text, (heard, why)


def silent(place):
  _, waits, _, why = place.ask('silent', quiet=1, stall=5)
  since = waits[waits.index('fake: sleep 9'):]  # on a busy machine its start is silent too
  assert len(since) == 2 and 'nothing for 1 seconds, since sleep 9' in since[1] and why.startswith('hangs: '), (waits, why)


def faults(place):
  for case, start in (('signed out', 'needs a person: '), ('draft', 'needs a person: '), ('dies', 'limit: '), ('refusal', 'refused: '), ('max_tokens', 'cut: '), ('mute', 'cut: ')):
    text, _, done, why = place.ask(case)
    assert why.startswith(start) and not text and not done and 'Traceback' not in why, (case, text, why)
  assert 'usage limit reached' in place.ask('dies')[3]
  for why in place.ask('plain', command='/no/such/program acp')[3], place.ask('plain', model='acp/other')[3]:
    assert why.startswith('needs a person: ') and 'Traceback' not in why, why


def answer_types(place):
  for answer_type, said, want in (('list[str]', '```json\n["a"]\n```', "answer(['a'])"), ('bool', 'true', 'answer(True)'), ('bool | None', 'None', 'answer(None)'),
      ("Literal['a', 'b']", 'a', "answer('a')"), ('int', 'I cannot say', "answer('I cannot say')")):
    text, _, _, why = place.ask('json ' + said, [['ask1', ASKED.format(text='Say', who='@you', answer_type=answer_type)], ['turn', 'ask1 is asked']])
    assert text == want and ' %s' % answer_type in place.read(), (answer_type, text, why)
  assert place.ask('plain', [['from @you', 'Hello']])[0] == "say('The answer')"


def models(place):
  text, _, _, why = place.ask('plain', model='acp/fake/small')
  assert text and place.got('session/set_config_option')[0]['params'] == {'sessionId': 's1', 'configId': 'm', 'value': 'small'}, (place.got(), why)
  place.ask('plain', model='acp/fake/big')
  assert not place.got('session/set_config_option')
  why = place.ask('plain', model='acp/fake/none')[3]
  assert why.startswith('needs a person: ') and 'big, small' in why, why


def deaf(place):
  begun = time.time()
  text, _, _, why = place.ask('deaf')
  assert text and time.time() - begun < 10, (text, why, time.time() - begun)


CASES = answer, goes_on, changed, forgets, old_words, stopped, leave, silent, faults, answer_types, models, deaf
PLANTED = [  # the case that sees it, what stands in acp.py, and what stands there instead
  (answer, "self.parts.append([None, ''])", 'pass'), (answer, 'if TOLD.match(name)', 'if True'), (answer, "'read': used.get('cachedReadTokens') or 0", "'read': 0"),
  (goes_on, 'history[since:]', 'history'), (goes_on, 'if known and method:', 'if False:'), (goes_on, 'keep(len(history), False)', 'keep(len(history), True)'),
  (changed, "!= known['digest']", '== 0'), (changed, " or new and name.startswith(('reply', 'first_programs'))", ''), (forgets, "    except Fault as no:\n      if str(no)", "    except OSError as no:\n      if str(no)"),
  (forgets, '0 if new else', '0 + bool(known) and'), (old_words, 'and not self.replays', ''), (stopped, "agent.send(method='session/cancel'", "dict(method='session/cancel'"),
  (stopped, 'keep(since, True)', 'pass'), (leave, "if self.settings['permit'] else", 'if True else'), (leave, 'allow_once', 'reject_once'), (leave, "return self.send(id=message['id'], error", "dict(error"),
  (silent, "say(waits='%s has said", "dict(waits='%s has said"), (silent, "raise Fault('hangs", "raise Fault('stops"), (faults, "no.get('code') == SIGN_IN", 'False and 0'),
  (faults, 'usage limit|', ''), (faults, "why != 'end_turn'", 'False'), (faults, 'if not said:', 'if False:'), (faults, 'except OSError as no:\n      raise', 'except KeyError as no:\n      raise'),
  (faults, "hello.get('protocolVersion') != VERSION", 'False'), (answer_types, "re.sub(r'\\A```\\w*\\n|\\n```\\s*\\Z', '', said.strip())", 'said'), (answer_types, 'json.loads, ast', 'ast.literal_eval, ast'),
  (answer_types, 'if answer_type is None:', 'if False:'), (models, "found.get('currentValue') != model", 'True'), (models, 'value=model)', "value='big')"), (models, "one.get('options') or [one]", '[one]'),
  (deaf, 'self.child.kill()', 'self.child.wait()')]


def fails(case, program):
  with tempfile.TemporaryDirectory() as home:
    try:
      case(Place(program, os.path.realpath(home)))
    except Exception as no:
      return '%s: %s' % (type(no).__name__, no)


def planted(case, old, new):
  """Whether a case sees a fault in a copy of the program."""
  with tempfile.TemporaryDirectory() as folder:
    copy = os.path.join(folder, 'acp.py')
    with open(os.path.join(HERE, 'acp.py')) as source, open(copy, 'w') as file:
      text = source.read()
      file.write(text.replace(old, new))
    return old in text and fails(case, copy)


def main():
  with ThreadPoolExecutor(12) as pool:
    right = pool.map(lambda case: fails(case, os.path.join(HERE, 'acp.py')), CASES)
    seen = pool.map(lambda one: planted(*one), PLANTED)
    bad = ['%s: %s' % (case.__name__, why) for case, why in zip(CASES, right) if why]
    bad += ['%s sees no fault when %r is %r' % (case.__name__, old, new) for (case, old, new), one in zip(PLANTED, seen) if not one]
  print('%d cases, %d planted faults, %d bad' % (len(CASES), len(PLANTED), len(bad)), *bad, sep='\n')
  return bool(bad)


if __name__ == '__main__':
  sys.exit(main())
