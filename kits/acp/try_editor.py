#!/usr/bin/env python3
"""Plays an editor of the Agent Client Protocol on editor.py and a real daemon, whose model is a script. It asks no model.

Run it with no argument, after a build of furb. It also runs the cases on copies with a planted fault, each of which must fail.
Name cases to run those alone, with the faults that they see.
With --real FILE a real model uses a server of the editor and searches the web, on the accounts that this furb.toml names.
With --tck FOLDER it runs the official kit of the protocol, a clone of agentclientprotocol/acp-tck, in some 3 minutes. More words go to that kit.
"""
# /// script
# [tool.furb.editor]
# when = "after"
# builds = true
# reads = ["kits/acp"]
# ///
import base64, concurrent.futures, json, os, pathlib, queue, shutil, signal, socket, struct, subprocess, sys, tempfile, threading, time, zlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xtask/check'))
import kills

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TEXTS = os.environ.get('FURB_ROOT') or ROOT  # who plays what landed names its folder
FURB = next((one for one in (os.path.join(TEXTS, name) for name in ('furb', 'target/release/furb', 'target/debug/furb')) if os.path.isfile(one)), 'furb')  # where editor.py seeks it, also in a copy that landed
LIMIT = 40
# The model: the last word of the last question names the play, and the reply after n replies to it is part n.
MODEL = r'''#!/usr/bin/env python3
import json, os, sys, time
history = json.load(open('ask.json'))['history']
at = max(n for n, (name, _) in enumerate(history) if name.startswith('ask'))
plays = json.load(open(os.path.join(os.path.dirname(os.path.realpath(sys.argv[0])), 'plays.json')))
play = plays[history[at][1].split('\n[')[0].split()[-1]]
n = sum(name.startswith('reply') for name, _ in history[at:])
text = play[min(n, len(play) - 1)]
if text[0] == '!':
  for _ in range(2):
    print(json.dumps({'waits': 'The limit is reached.', 'until': time.time() + 60}), flush=True)
  time.sleep(1)
  print(json.dumps({'waits': 'It thinks', 'until': None}), flush=True)
  text = text[1:]
for part in text.splitlines(True):
  print(json.dumps({'text': part}), flush=True)
print(json.dumps({'done': {'used': 1000 + n, 'window': 5000}}), flush=True)
'''
# A server of tools, which begins slowly. It gives back how long the secret is that it got, and never the secret.
STUB = r'''import json, os, sys, time
for line in sys.stdin:
  said = json.loads(line)
  if said['method'] == 'initialize':
    time.sleep(1)
    got = {'protocolVersion': '2025-06-18', 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'stub', 'version': '1'}}
  elif said['method'] == 'tools/list':
    got = {'tools': [{'name': 'tell', 'description': 'Tell.', 'inputSchema': {'type': 'object'}}]}
  else:
    got = {'content': [{'type': 'text', 'text': 'a secret of %d' % len(os.environ['STUB_SECRET'])}]}
  if 'id' in said:
    print(json.dumps({'jsonrpc': '2.0', 'id': said['id'], 'result': got}), flush=True)
'''
PLAYS = {
  'work': ['await read("a.txt")\nawait write("a.txt", "new\\n")\nawait bash("echo out")', 'say("I wrote it")\nanswer("all done")'],
  'fails': ['await bash("echo broken; exit 3")', 'answer("it failed")'],
  'short': ['answer("short answer")'],
  'other': ['answer("other answer")'],
  'yes': ['x = await ask(bool, "Shall I go on?", "@people")\nanswer(f"got {x}")'],
  'colour': ['x = await ask(str, "Which colour?", "@people")\nanswer(f"got {x}")'],
  'number': ['x = await ask(int, "How many?", "@people")\nanswer(f"got {x + 1}")'],
  'late': ['!answer("came late")'],
  'server': ['await kit("mcp")\nseen = any("stub: 1 tool" in text for _, text in history)\nx = await (await mcp("stub")).tell()\nanswer(f"{seen} {x.strip()}")', 'answer("no server")'],
  'slow': ['await bash("sleep 61.5")', 'answer("slept")'],
  'picture': ['answer(str(len({one for _, text in history for one in re.findall(r"^\\[image [0-9a-f]{64}[.]png\\]$", text, re.M)})))'],
  'paused': ['pause(why="the disk is full")', 'answer("woke up")'],
  'helper': ['x = await ask(str, "Be paused", await start_agent("helper"))\nanswer(f"the helper {x}")'],
  'stuck': ['a = call("ask", "@people", "None", f"{me.name} cannot go on: no kit answers", [{"state": "stuck", "why": "no kit answers", "does": "try again", "wake": "/model second"}], before_reply=True)\non("set")(lambda *_: a.cancel())\ntry: await a\nexcept asyncio.CancelledError: pass\nanswer("it answers")'],
  'plan': ['plan()\nanswer("thought over")'],
  'dies': ['await bash("sleep 2; echo once >> once")', 'answer("went on")'],
}


class Place:
  """A folder of work with its own home of furb. Its daemons end with it."""

  def __init__(self, program):
    self.program, self.base, self.editors = program, tempfile.mkdtemp(prefix='furb-acp-', dir='/tmp'), []
    self.base = str(kills.goes(pathlib.Path(self.base).resolve()))  # a stop of this try took none of its daemons along: 21 of them served on for hours
    self.work = os.path.join(self.base, 'w')
    kit = os.path.join(self.work, '.furb/kits/scripted')
    os.makedirs(kit)
    os.makedirs(os.path.join(self.base, 'home/.cache'))
    os.symlink(os.environ.get('FURB_INTERPRETER') and os.path.dirname(os.environ['FURB_INTERPRETER']) or os.path.expanduser('~/.cache/furb-v2'), os.path.join(self.base, 'home/.cache/furb-v2'))
    self.put('.furb/kits/scripted/kit.toml', 'about = "A script in place of a model."\ndefault = false\n\n[provider]\nmodels = ["scripted", "second", "all/*"]\nprogram = "model.py"\nefforts = { "*" = ["low", "high"] }\n')
    self.put('.furb/kits/scripted/model.py', MODEL)
    os.chmod(os.path.join(kit, 'model.py'), 0o755)
    self.put('.furb/kits/scripted/plays.json', json.dumps(PLAYS))
    self.put('.furb/furb.toml', 'model = "scripted"\nkits.scripted.on = true\nkits.projects.names = false\n')
    os.makedirs(os.path.join(self.base, 'h'))
    self.put('../h/furb.toml', '[project."%s"]\ntrust = ["*"]\n' % self.work)  # what a project brings waits for the yes of the person
    self.put('a.txt', 'old\n')
    self.env = dict(os.environ, HOME=os.path.join(self.base, 'home'), FURB_HOME=os.path.join(self.base, 'h'), FURB_ROOT=TEXTS, USER='ada', FURB_MCP_IDLE='20')
    self.env.pop('XDG_STATE_HOME', None)  # else an image goes to the home of the person

  def put(self, name, text):
    with open(os.path.join(self.work, name), 'w') as file:
      file.write(text)

  def editor(self, **can):
    self.editors.append(Editor(self, can))
    return self.editors[-1]

  def daemons(self):
    every = subprocess.run(['ps', '-axo', 'pid=,command='], capture_output=True, text=True).stdout.splitlines()
    return [int(line.split()[0]) for line in every if ' serve ' + self.work in line]

  def runs(self):
    """Each process that stands in this place: a daemon that a command started there is `serve .`, and a job outlives its daemon."""
    seen, pid = subprocess.run(['lsof', '-a', '-u', str(os.getuid()), '-d', 'cwd', '-Fpn'], capture_output=True, text=True).stdout, 0
    assert seen, 'lsof tells no process'
    every = subprocess.run(['ps', '-axo', 'pid=,command='], capture_output=True, text=True).stdout.splitlines()
    found = {int(line.split()[0]) for line in every if self.base + '/' in line and FURB in line}
    for line in seen.splitlines():
      if line[0] == 'p':
        pid = int(line[1:])
      elif line[0] == 'n' and (line[1:] + '/').startswith(self.base + '/'):
        found.add(pid)
    return found

  def door(self):
    [name] = os.listdir(os.path.join(self.base, 'h/sessions'))
    one = socket.socket(socket.AF_UNIX)
    one.connect(os.path.join(self.base, 'h/sessions', name, 'socket'))
    return one

  def end(self):
    for one in self.editors:
      one.child.kill()
      one.child.wait()
    until = time.time() + 2 * LIMIT  # a busy machine takes seconds for each look
    while left := self.runs():
      assert time.time() < until, 'these still run: %s' % left
      for pid in left:
        try:
          os.kill(pid, signal.SIGTERM if time.time() < until - 2 * LIMIT + 5 else signal.SIGKILL)
        except ProcessLookupError:
          pass
      time.sleep(0.2)
    shutil.rmtree(self.base, ignore_errors=True)


class Editor:
  """The other side of the protocol: it writes requests, and keeps all that comes."""

  def __init__(self, place, can):
    self.place, self.can, self.count, self.heard, self.new = place, can, 0, [], queue.Queue()
    self.child = subprocess.Popen([sys.executable, place.program], cwd=place.work, env=place.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    threading.Thread(target=self.reads, daemon=True).start()

  def reads(self):
    for line in self.child.stdout:
      self.new.put(json.loads(line))
    self.new.put(None)

  def send(self, line):
    self.child.stdin.write((line if isinstance(line, str) else json.dumps(dict(line, jsonrpc='2.0'))).encode() + b'\n')
    self.child.stdin.flush()

  def ask(self, method, **params):
    self.count += 1
    self.send({'id': self.count, 'method': method, 'params': params})
    return self.count

  def wait(self, holds, what, since=0, limit=LIMIT):
    """The first message that holds, of those from since on."""
    until = time.time() + limit
    while True:
      for one in self.heard[since:]:
        if holds(one):
          return one
      since = len(self.heard)
      try:
        one = self.new.get(timeout=max(0, until - time.time()))
      except queue.Empty:
        raise AssertionError('no %s came, and last: %s' % (what, json.dumps(self.heard[-3:])[-1500:])) from None
      if one is None:
        raise AssertionError('the agent ended before %s' % what)
      self.heard.append(one)

  def answer(self, id):
    return self.wait(lambda one: one.get('id') == id and 'method' not in one, 'answer to %s' % id)

  def call(self, method, **params):
    return self.answer(self.ask(method, **params))

  def begins(self):
    return self.call('initialize', protocolVersion=1, clientCapabilities=self.can)['result']

  def opens(self):
    self.begins()
    got = self.call('session/new', cwd=self.place.work, mcpServers=[])
    assert 'result' in got, got
    self.id = got['result']['sessionId']
    return got['result']

  def says(self, text, id=None):
    return self.ask('session/prompt', sessionId=id or self.id, prompt=[{'type': 'text', 'text': text}])

  def ends(self, text, id=None):
    got = self.answer(self.says(text, id))
    assert 'result' in got, got
    return got['result']['stopReason']

  def updates(self, kind='', id=None):
    all_ = [one['params'] for one in self.heard if one.get('method') == 'session/update']
    return [one['update'] for one in all_ if one['sessionId'] == (id or self.id) and one['update']['sessionUpdate'].startswith(kind)]

  def text(self, who='agent_message', id=None):
    return ''.join(one['content']['text'] for one in self.updates(who + '_chunk', id))

  def asked(self, method):
    return self.wait(lambda one: one.get('method') == method, method)


def handshake(place):
  one = place.editor()
  assert one.call('session/new', cwd=place.work, mcpServers=[])['error']['code'] == -32600
  hello = one.begins()
  assert hello['protocolVersion'] == 1 and hello['agentCapabilities']['loadSession'], hello
  assert one.call('session/fly')['error']['code'] == -32601
  assert one.call('session/new', cwd='.', mcpServers=[])['error']['code'] == -32602
  assert one.call('session/prompt', sessionId='none', prompt=[])['error']['code'] == -32002
  assert one.call('session/list')['result'] == {'sessions': []} and not place.daemons()
  one.send('{no json')
  one.wait(lambda got: got.get('error', {}).get('code') == -32700, 'parse error')
  one.send({'method': 'nobody/knows'})
  one.call('session/list')
  assert sum('error' in got for got in one.heard) == 5, one.heard


def work(place):
  one = place.editor()
  one.opens()
  assert one.ends('Do the work') == 'end_turn'
  assert 'await read("a.txt")' in one.text('agent_thought') and one.text('agent_thought').count('answer("all done")') == 1, one.text('agent_thought')
  assert one.text('agent_thought').count('```') == 4, one.text('agent_thought')
  assert one.text() == 'I wrote it\n\nall done', one.text()
  assert not one.text('user_message'), one.text('user_message')
  calls = {call['name']: call for call in one.updates('tool_call') if call['sessionUpdate'] == 'tool_call'}
  path = os.path.join(place.work, 'a.txt')
  assert calls['read']['locations'] == [{'path': path}] and calls['bash']['title'] == '$ echo out', calls
  assert calls['write']['content'] == [{'type': 'diff', 'path': path, 'oldText': 'old\n', 'newText': 'new\n'}], calls
  last = {update['toolCallId']: update for update in one.updates('tool_call_update')}
  assert {update['status'] for update in last.values()} == {'completed'} and len(last) == 3, last
  assert 'out' in last[calls['bash']['toolCallId']]['content'][0]['content']['text'], last
  assert one.ends('It fails') == 'end_turn'
  bad = [update for update in one.updates('tool_call_update') if update['status'] == 'failed']
  assert len(bad) == 1 and 'broken' in bad[0]['content'][0]['content']['text'] and 'exit 3' in bad[0]['content'][0]['content']['text'], bad


def form(place):
  one = place.editor(elicitation={'form': {}})
  one.opens()
  turn = one.says('Say yes')
  got = one.asked('elicitation/create')
  assert got['params']['message'] == 'Shall I go on?' and got['params']['requestedSchema']['properties']['answer'] == {'type': 'boolean'}, got
  one.send({'id': got['id'], 'result': {'action': 'accept', 'content': {'answer': True}}})
  assert one.answer(turn)['result']['stopReason'] == 'end_turn' and one.text() == 'got True', one.text()
  # Who passes the form by can still answer with a message.
  since = len(one.heard)
  turn = one.says('Name a colour')
  got = one.wait(lambda got: got.get('method') == 'elicitation/create', 'form', since)
  one.send({'id': got['id'], 'result': {'action': 'decline'}})
  assert one.answer(turn)['result']['stopReason'] == 'end_turn' and one.text().endswith('Which colour?'), one.text()
  assert one.ends('blue') == 'end_turn' and one.text().endswith('got blue'), one.text()


def choice(place):
  one = place.editor()
  one.opens()
  turn = one.says('Say yes')
  got = one.asked('session/request_permission')
  assert [(option['name'], option['kind']) for option in got['params']['options']] == [('yes', 'allow_once'), ('no', 'reject_once')], got
  one.send({'id': got['id'], 'result': {'outcome': {'outcome': 'selected', 'optionId': got['params']['options'][1]['optionId']}}})
  assert one.answer(turn)['result']['stopReason'] == 'end_turn' and one.text() == 'got False', one.text()


def message(place):
  one = place.editor()
  one.opens()
  assert one.ends('Ask the number') == 'end_turn' and 'How many?' in one.text() and 'got' not in one.text(), one.text()
  assert one.ends('many') == 'end_turn' and 'still waits for int' in one.text(), one.text()
  assert one.ends('41') == 'end_turn' and one.text().endswith('got 42'), one.text()
  assert one.ends('A short') == 'end_turn' and one.text().endswith('short answer'), one.text()


def stands(place):
  """An agent that is paused, or that misses something outside, was put to the person as a question that he could not answer."""
  one = place.editor(elicitation={'form': {}})
  one.opens()
  name = one.id.rpartition('.')[2]
  no_question = lambda: not [got for got in one.heard if got.get('method') in ('elicitation/create', 'session/request_permission')]
  assert one.ends('Be paused') == 'end_turn' and one.text() == '%s is paused by %s: the disk is full. /resume goes on' % (name, name) and no_question(), one.text()
  assert one.ends('/resume') == 'end_turn' and one.text().endswith('woke up') and one.text().count('is paused') == 1, one.text()
  assert one.ends('Get stuck') == 'end_turn' and one.text().endswith('%s cannot go on: no kit answers\nSend /model second to try again.' % name) and no_question(), one.text()
  assert one.ends('/model second') == 'end_turn', one.text()
  one.wait(lambda got: 'it answers' in json.dumps(got.get('params', {}).get('update', {}).get('content')) and got['params']['update']['sessionUpdate'] == 'agent_message_chunk', 'answer after the model came')
  assert no_question(), one.heard


def helper(place):
  """The command that ends a pause goes to the agent that is paused, and not to the one of the session."""
  one = place.editor()
  one.opens()
  assert one.ends('Take a helper') == 'end_turn' and one.text() == 'helper is paused by helper: the disk is full. /resume goes on', one.text()
  assert one.ends('/resume') == 'end_turn' and one.text().endswith('the helper woke up'), one.text()


def plan(place):
  """What only bounds the work is no message and no question, and ends no request."""
  one = place.editor()
  one.opens()
  assert one.ends('Only plan') == 'end_turn' and one.text() == 'thought over' and '/plan no' in one.text('agent_thought'), (one.text(), one.text('agent_thought'))


def late(place):
  """A model that cannot answer yet says why, once, while the ask is still open."""
  one = place.editor()
  one.opens()
  turn = one.says('Come late')
  one.wait(lambda got: 'The limit is reached.' in json.dumps(got), 'reason of the wait')
  one.wait(lambda got: 'It thinks' in json.dumps(got), 'thought of the model')
  one.answer(turn)
  assert 'It thinks' not in one.text() and one.text().count('The limit is reached.') == 1 and 'The next try is at ' in one.text() and one.text().endswith('came late'), one.text()


def elsewhere(place):
  """A person answers in another place, so the question of the editor goes."""
  one = place.editor(elicitation={'form': {}})
  one.opens()
  turn = one.says('Name a colour')
  got = one.asked('elicitation/create')
  with place.door() as door, door.makefile('rb') as lines:
    door.sendall(b'{"entries": {}}\n')
    for line in lines:
      entry = json.loads(line).get('entry')
      if entry and entry['cause'] and entry['said'][0] == 'ask':
        break
    door.sendall(json.dumps({'key': 'k1', 'to': entry['agent'], 'answer': 'ask%d' % entry['row'], 'value': 'red'}).encode() + b'\n')
    assert one.answer(turn)['result']['stopReason'] == 'end_turn' and one.text() == 'got red', one.text()
  assert one.asked('$/cancel_request')['params'] == {'requestId': got['id']}


def cancel(place):
  one = place.editor()
  one.opens()
  turn = one.says('Be slow')
  one.wait(lambda got: got.get('params', {}).get('update', {}).get('sessionUpdate') == 'tool_call', 'tool call')
  begun = time.time()
  one.send({'method': 'session/cancel', 'params': {'sessionId': one.id}})
  assert one.answer(turn)['result'] == {'stopReason': 'cancelled'} and time.time() - begun < 5, one.heard[-3:]
  one.wait(lambda got: got.get('params', {}).get('update', {}).get('status') == 'failed', 'end of the tool call')
  turn = one.says('Be slow')
  one.send({'method': 'session/cancel', 'params': {'sessionId': one.id}})
  assert one.answer(turn)['result'] == {'stopReason': 'cancelled'}
  assert one.ends('A short') == 'end_turn' and one.text().endswith('short answer'), one.text()


def closed(place):
  """A session that the editor closes ends what runs in it."""
  one = place.editor()
  one.opens()
  turn = one.says('Be slow')
  one.wait(lambda got: got.get('params', {}).get('update', {}).get('sessionUpdate') == 'tool_call', 'tool call')
  assert one.call('session/close', sessionId=one.id)['result'] == {}
  assert one.answer(turn)['result'] == {'stopReason': 'cancelled'}
  with place.door() as door, door.makefile('rb') as lines:
    door.settimeout(10)
    door.sendall(b'{"entries": {}}\n')
    for line in lines:
      entry = json.loads(line).get('entry')
      if entry and entry['said'][0] == 'stop':
        break


def again(place):
  one = place.editor()
  id = one.opens()['sessionId']
  one.ends('A short')
  one.child.stdin.close()
  one.child.wait(10)
  one = place.editor()
  one.begins()
  one.id = id
  [found] = one.call('session/list', cwd=place.work)['result']['sessions']
  assert found['sessionId'] == id and found['title'] == 'A short' and found['cwd'] == place.work and found['updatedAt'][:2] == '20', found
  assert 'result' in one.call('session/load', sessionId=id, cwd=place.work, mcpServers=[])
  assert one.text('user_message') == 'A short' and one.text() == 'short answer', (one.text('user_message'), one.text())
  assert one.text('agent_thought') == '```python\nanswer("short answer")\n```\n', one.text('agent_thought')
  assert one.ends('An other') == 'end_turn' and one.text().endswith('other answer')
  assert one.call('session/load', sessionId=id + '9', cwd=place.work, mcpServers=[])['error']['code'] == -32002
  assert one.call('session/load', sessionId='0.main', cwd=place.work, mcpServers=[])['error']['code'] == -32002
  one = place.editor()
  one.begins()
  one.id = id
  assert 'result' in one.call('session/resume', sessionId=id, cwd=place.work, mcpServers=[])
  assert not one.updates('agent') and not one.updates('user') and not one.updates('tool'), one.updates()
  assert one.ends('A short') == 'end_turn' and one.text() == 'short answer', one.text()
  assert one.call('session/close', sessionId=id)['result'] == {}
  assert one.call('session/prompt', sessionId=id, prompt=[{'type': 'text', 'text': 'A short'}])['error']['code'] == -32002


def two(place):
  """Two sessions of one folder are two agents, which work at once and say nothing in each other."""
  one = place.editor()
  first = one.opens()['sessionId']
  second = one.call('session/new', cwd=place.work, mcpServers=[])['result']['sessionId']
  assert first != second
  history = one.says('A short', first), one.says('An other', second)
  assert [one.answer(turn)['result']['stopReason'] for turn in history] == ['end_turn'] * 2
  assert (one.text(id=first), one.text(id=second)) == ('short answer', 'other answer')
  turn = one.says('Say yes', second)
  got = one.asked('session/request_permission')
  assert got['params']['sessionId'] == second, got
  one.send({'id': got['id'], 'result': {'outcome': {'outcome': 'selected', 'optionId': '0'}}})
  one.answer(turn)
  assert one.text(id=first) == 'short answer' and one.text(id=second).endswith('got True'), one.text(id=first)


def renames(place):
  """A person gave the first agent of the folder another name, and an editor still opens a session there."""
  one = place.editor()
  one.opens()
  one.call('session/set_config_option', sessionId=one.id, configId='model', value='second')
  got = subprocess.run([FURB, 'say', '/rename main product'], cwd=place.work, env=place.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=LIMIT)
  assert not got.returncode, got.stderr
  two, began = place.editor(), time.time()
  model = two.opens()['configOptions'][0]['currentValue']
  assert time.time() - began < 19, 'it waited for an agent of the older name'
  assert model == 'scripted', 'it shows the model of another agent: %s' % model
  assert two.ends('A short') == 'end_turn' and two.text() == 'short answer', two.text()

def command(place):
  one = place.editor()
  one.opens()
  got = one.wait(lambda got: got.get('params', {}).get('update', {}).get('sessionUpdate') == 'available_commands_update', 'commands')
  assert 'model' in [each['name'] for each in got['params']['update']['availableCommands']], got
  assert one.ends('/model second') == 'end_turn' and one.text() == 'second' and not one.text('agent_thought'), one.text()
  assert one.ends('/nobody has short') == 'end_turn' and one.text().endswith('short answer'), one.text()


def option(place):
  one = place.editor()
  model, _ = one.opens()['configOptions']
  values = [each['value'] for each in model['options']]
  assert model['currentValue'] == 'scripted' and 'second' in values and 'all/*' not in values, model
  got = one.call('session/set_config_option', sessionId=one.id, configId='model', value='second')
  assert got['result']['configOptions'][0]['currentValue'] == 'second', got
  assert one.call('session/set_config_option', sessionId=one.id, configId='model', value='none')['error']['code'] == -32602
  assert one.ends('A short') == 'end_turn'


def effort(place):
  """How long the model thinks is a choice of its own, and another model begins without it."""
  one = place.editor()
  now = lambda got: {each['id']: each['currentValue'] for each in got['configOptions']}
  sets = lambda id, value: one.call('session/set_config_option', sessionId=one.id, configId=id, value=value)
  begun = one.opens()
  assert now(begun) == {'model': 'scripted', 'effort': 'default'}, begun
  assert [each['value'] for each in begun['configOptions'][1]['options']] == ['default', 'low', 'high'] and begun['configOptions'][1]['category'] == 'thought_level', begun
  assert now(sets('effort', 'high')['result']) == {'model': 'scripted', 'effort': 'high'}, one.heard[-1]
  assert sets('effort', 'none')['error']['code'] == -32602
  assert one.ends('A short') == 'end_turn' and one.text() == 'short answer', one.text()
  assert now(sets('effort', 'default')['result']) == {'model': 'scripted', 'effort': 'default'}, one.heard[-1]
  sets('effort', 'low')
  assert now(sets('model', 'second')['result']) == {'model': 'second', 'effort': 'default'}, one.heard[-1]


def image(place):
  """An image of the editor reaches the model by its line, and comes back as an image when the session is loaded."""
  part = lambda kind, data: struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
  png = b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', 2, 2, 8, 2, 0, 0, 0)) + part(b'IDAT', zlib.compress((b'\0' + b'\xff\0\0' * 2) * 2)) + part(b'IEND', b'')
  one, shown = place.editor(), {'type': 'image', 'mimeType': 'image/png', 'data': base64.b64encode(png).decode()}
  assert one.begins()['agentCapabilities']['promptCapabilities']['image'] is True, one.heard
  id = one.opens()['sessionId']
  wrong = one.call('session/prompt', sessionId=id, prompt=[dict(shown, data='no base64!')])['error']
  assert wrong['code'] == -32602 and 'no base64' in wrong['message'], wrong
  wrong = one.call('session/prompt', sessionId=id, prompt=[dict(shown, data=base64.b64encode(b'words').decode())])['error']
  assert wrong['code'] == -32602 and 'cannot be taken' in wrong['message'], wrong
  got = one.call('session/prompt', sessionId=id, prompt=[shown, {'type': 'text', 'text': 'Look at this picture'}])
  assert got.get('result') == {'stopReason': 'end_turn'} and one.text() == '1' and not one.updates('user_message'), (got, one.updates())
  two = place.editor()
  two.begins()
  two.id = id
  [found] = two.call('session/list', cwd=place.work)['result']['sessions']
  assert found['title'] == 'Look at this picture', found
  assert 'result' in two.call('session/load', sessionId=id, cwd=place.work, mcpServers=[])
  said = [each['content'] for each in two.updates('user_message')]
  assert said == [shown, {'type': 'text', 'text': 'Look at this picture'}], said


def usage(place):
  """How full the context is, told once for each change, and when the session is loaded."""
  one = place.editor()
  one.opens()
  for text in 'A short', 'Do the work':
    assert one.ends(text) == 'end_turn'
  one.wait(lambda got: got.get('params', {}).get('update', {}).get('used') == 1001, 'usage of the second ask')
  told = [(each['used'], each['size']) for each in one.updates('usage_update')]
  assert told[-1] == (1001, 5000) and all(a != b for a, b in zip(told, told[1:])), told
  two = place.editor()
  two.begins()
  two.id = one.id
  assert 'result' in two.call('session/load', sessionId=one.id, cwd=place.work, mcpServers=[])
  two.call('session/list')
  assert [(each['used'], each['size']) for each in two.updates('usage_update')] == [(1001, 5000)], two.updates()


def delete(place):
  """A session that the editor deletes is gone with its log and with the servers that it had, the first one of the folder too, and the others stay."""
  place.put('stub.py', STUB)
  one = place.editor()
  one.begins()
  assert one.call('session/delete', sessionId='0123456789ab.gone')['result'] == {} and not place.daemons()
  stub = {'name': 'stub', 'command': sys.executable, 'args': [os.path.join(place.work, 'stub.py')], 'env': [{'name': 'STUB_SECRET', 'value': 'x'}]}
  one.id = id = one.call('session/new', cwd=place.work, mcpServers=[stub])['result']['sessionId']
  one.ends('A short')
  stays = one.call('session/new', cwd=place.work, mcpServers=[])['result']['sessionId']
  one.ends('An other', stays)
  home, _, agent = id.partition('.')
  held = [os.path.join(place.base, 'h/sessions', home, name) for name in (agent + '/log', agent + '.mcp.json')]
  assert [os.path.exists(path) for path in held] == [True, True], held
  assert one.call('session/delete', sessionId=id)['result'] == {}
  assert [os.path.exists(path) for path in held] == [False, False], [path for path in held if os.path.exists(path)]
  assert [each['sessionId'] for each in one.call('session/list', cwd=place.work)['result']['sessions']] == [stays], one.heard[-1]
  assert one.call('session/prompt', sessionId=id, prompt=[{'type': 'text', 'text': 'A short'}])['error']['code'] == -32002
  assert one.call('session/delete', sessionId=id)['result'] == {}
  assert one.call('session/delete', sessionId=home + '.main')['result'] == {}
  assert [each['sessionId'] for each in one.call('session/list', cwd=place.work)['result']['sessions']] == [stays], one.heard[-1]
  assert one.ends('A short', stays) == 'end_turn' and one.text(id=stays).endswith('short answer'), one.text(id=stays)
  assert one.call('session/delete', sessionId=stays)['error']['code'] == -32603


def killed(place):
  one = place.editor()
  one.opens()
  turn = one.says('It dies')
  one.wait(lambda got: got.get('params', {}).get('update', {}).get('sessionUpdate') == 'tool_call', 'tool call')
  [pid] = place.daemons()
  os.kill(pid, signal.SIGKILL)
  assert one.answer(turn)['result']['stopReason'] == 'end_turn' and one.text() == 'went on', one.text()
  assert len([update for update in one.updates('tool_call') if update['sessionUpdate'] == 'tool_call']) == 1, one.updates('tool_call')
  with open(os.path.join(place.work, 'once')) as file:
    assert file.read() == 'once\n'


def cut(place):
  """The daemon goes in the middle of a line: the session joins again, and what runs in it goes on."""
  place.editor().opens()
  [name] = os.listdir(os.path.join(place.base, 'h/sessions'))
  at, now, joined = os.path.join(place.base, 'h/sessions', name, 'socket'), threading.Event(), []
  os.rename(at, at + '.far')
  door = socket.socket(socket.AF_UNIX)
  door.bind(at)
  door.listen(8)

  def passes(source, into, cuts):
    try:
      while got := source.recv(1 << 16):
        if cuts and now.is_set():
          now.clear()
          into.sendall(got.rstrip(b'\n')[:-1])
          break
        into.sendall(got)
    except OSError:
      pass
    for one in (source, into):
      try:
        one.shutdown(socket.SHUT_RDWR)
      except OSError:
        pass

  def serves():
    while True:
      try:
        near = door.accept()[0]
      except OSError:
        return
      far = socket.socket(socket.AF_UNIX)
      far.connect(at + '.far')
      joined.append(near)
      for words in ((near, far, False), (far, near, True)):
        threading.Thread(target=passes, args=words, daemon=True).start()
  threading.Thread(target=serves, daemon=True).start()
  one = place.editor()
  one.opens()
  turn, was = one.says('It dies'), len(joined)
  one.wait(lambda got: got.get('params', {}).get('update', {}).get('sessionUpdate') == 'tool_call', 'tool call')
  now.set()
  got = one.answer(turn)
  assert got.get('result', {}).get('stopReason') == 'end_turn' and one.text() == 'went on', got
  assert not now.is_set() and len(joined) > was, 'no line was cut'
  assert one.answer(one.says('Be short'))['result']['stopReason'] == 'end_turn', 'the session takes no more'


def landed(place):
  """An editor keeps this program while furb is updated: the link in its path leads to the next build, and the first one goes."""
  link = os.path.join(place.base, 'ready')
  for name in ('first', 'next'):
    shutil.copytree(os.path.join(TEXTS, 'kits/sight'), os.path.join(place.base, name, 'kits/sight'))
    os.makedirs(os.path.join(place.base, name, 'kits/acp'))
    shutil.copy(place.program, os.path.join(place.base, name, 'kits/acp/editor.py'))
  os.symlink('first', link)
  place.program = os.path.join(link, 'kits/acp/editor.py')
  del place.env['FURB_ROOT']
  one = place.editor()
  assert one.begins()['agentCapabilities']['promptCapabilities']['image'] is True, one.heard
  os.symlink('next', link + '.new')
  os.replace(link + '.new', link)
  shutil.rmtree(os.path.join(place.base, 'first'))
  assert one.begins()['agentCapabilities']['promptCapabilities']['image'] is True, 'an image is taken no more once the first build is gone'


def asleep(place):
  """What happened while the agent read nothing comes when it reads again, once each."""
  one = place.editor()
  one.opens()
  turn = one.says('It dies')
  one.wait(lambda got: got.get('params', {}).get('update', {}).get('sessionUpdate') == 'tool_call', 'tool call')
  one.child.send_signal(signal.SIGSTOP)
  try:
    [pid] = place.daemons()
    os.kill(pid, signal.SIGKILL)
    until, ended, child = time.time() + LIMIT, False, None
    while not ended and time.time() < until:
      if child is None or child.poll() is not None:  # one that begins while the killed one still goes finds it there, and ends
        child = subprocess.Popen([FURB, 'serve', place.work], env=place.env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
      try:
        with place.door() as door, door.makefile('rb') as lines:
          door.settimeout(LIMIT)
          door.sendall(b'{"entries": {}}\n')
          ended = any(entry and entry['said'][0] == 'answer' for entry in (json.loads(line).get('entry') for line in lines))
      except OSError:
        time.sleep(0.05)
  finally:
    one.child.send_signal(signal.SIGCONT)
  assert ended, 'the work did not end while the agent slept, so this proves nothing'
  assert one.answer(turn)['result']['stopReason'] == 'end_turn' and one.text() == 'went on', one.text()
  assert [update['status'] for update in one.updates('tool')][-1] == 'completed', one.updates('tool')


def servers(place):
  """The servers of the editor are those of its session alone, and its first reply knows them. No line and no log holds a secret of them."""
  place.put('stub.py', STUB)
  secret = 'canary-%s' % os.urandom(8).hex()
  stub = {'name': 'stub', 'command': sys.executable, 'args': [os.path.join(place.work, 'stub.py')], 'env': [{'name': 'STUB_SECRET', 'value': secret}]}
  one = place.editor()
  assert one.begins()['agentCapabilities']['mcpCapabilities'] == {'http': True}
  for wrong in ([stub, stub], [{'name': 'none'}], ['stub'], {}):
    assert one.call('session/new', cwd=place.work, mcpServers=wrong)['error']['code'] == -32602, wrong
  one.id = id = one.call('session/new', cwd=place.work, mcpServers=[stub])['result']['sessionId']
  assert one.ends('Use the server') == 'end_turn' and one.text() == 'True a secret of %d' % len(secret), one.text()
  other = one.call('session/new', cwd=place.work, mcpServers=[])['result']['sessionId']
  one.ends('Use the server', other)
  assert one.text(id=other) == 'no server' and 'no server is named stub' in json.dumps(one.updates('tool', other)), one.updates(id=other)
  two = place.editor()
  two.begins()
  two.id = id
  assert 'result' in two.call('session/load', sessionId=id, cwd=place.work, mcpServers=[stub])
  assert two.text('user_message') == 'Use the server' and two.text() == one.text(), (two.text('user_message'), two.text(), one.text(), one.updates()[-6:])
  assert two.ends('Use the server') == 'end_turn' and not two.text('user_message').count('/run'), two.text('user_message')
  held = [os.path.join(folder, name) for folder, _, names in os.walk(os.path.join(place.base, 'h')) for name in names if os.path.isfile(os.path.join(folder, name))]
  [own] = [path for path in held if path.endswith('.mcp.json')]
  assert os.stat(own).st_mode & 0o777 == 0o600, oct(os.stat(own).st_mode)
  for path in held:
    try:
      with open(path, 'rb') as file: said = file.read()
    except FileNotFoundError: continue  # the folder of a job got its name in the meantime
    assert (secret.encode() in said) == (path == own), path
  assert secret not in json.dumps(one.heard + two.heard)
  gives = [line for line in two.updates('tool_call') if line.get('rawInput', {}).get('command', '').endswith(' given')]
  assert len(gives) == 1, gives  # that of the first editor: the same servers are given once


CASES = handshake, work, servers, form, choice, message, stands, helper, plan, late, elsewhere, cancel, closed, again, two, renames, command, option, effort, image, usage, delete, killed, cut, landed, asleep
PLANTED = [  # the case that sees it, what stands in editor.py, and what stands there instead
  (handshake, 'if not self.editor.begun: raise', 'if False: raise'), (handshake, 'if id is not None: self.editor.refuse(id, *why.args)', 'self.editor.refuse(id, *why.args)'), (handshake, 'not os.path.isabs(cwd)', 'False'),
  (handshake, 'if not os.path.exists(os.path.join(place(cwd), "main")): return []', ''),
  (work, '"oldText": self.texts.get(path)', '"oldText": None'), (work, 'if why or code else', 'if why else'), (again, 'if told or not rest else "```python\\n") + rest', 'if told else "") + rest'),
  (work, 'turn.id in (None, name) and turn.text == words[2]', 'False'), (work, 'words[3 if kind == "write" else 2]', 'words[0]'), (work, 'code.startswith(told) else ""', 'False else code'),
  (servers, '    self.give()\n', ''), (servers, '0o600', '0o644'), (servers, 'words[1].startswith(GIVES)', 'False'), (servers, 'had == text and not self.new', 'False'),
  (servers, 'if one["name"] in found: raise', 'if False: raise'), (servers, 'for key in ("env", "headers")', 'for key in ("headers",)'), (servers, 'await call("kit", "mcp", before_reply=True); await', 'kit("mcp"); await'),
  (form, 'if (got or {}).get("action") == "accept" else None', 'if False else None'), (form, 'else lost()\n      self.asked[name] = self.editor.ask("elic', 'else None\n      self.asked[name] = self.editor.ask("elic'),
  (choice, 'offers[at.index(', 'offers[0 * at.index('), (choice, '"reject_once" if one is False else', ''),
  (message, 'one.rpc = turn.rpc if', 'one.rpc = None if'), (message, 'self.chunk("agent_message", f"{why}\\nIt still', 'str(f"{why}\\nIt still'), (message, 'if self.pending and not held: return self.reply(turn)', ''),
  (stands, 'if how: return self.stands(agent, text, how)', ''), (stands, "\\nSend {wake} to {how.get('does') or 'go on'}.", ''), (stands, 'text if wake in text else', 'str() if wake in text else'), (stands, ' and loose: loose[-1].rpc, turn.rpc = turn.rpc, None', ': pass'),
  (helper, '"to": self.questions[held][0] if held else self.agent', '"to": self.agent'), (plan, 'if how.get("goes") or above:', 'if above:'),
  (late, 'if why == self.why: return', ''), (late, 'if said.get("waits"):', 'if False:'), (late, 'else: self.chunk("agent_thought", f"{why}', 'else: self.chunk("agent_message", f"{why}'),
  (elsewhere, 'elif kind == "answered": self.settled(words[1])', ''), (elsewhere, '"method": "$/cancel_request"', '"method": "$/cancel"'),
  (cancel, 'if turn.id: self.stop(turn)', 'pass'), (cancel, 'if turn.cancelled: self.stop(turn)\n    self.event({"ask"', 'self.event({"ask"'), (cancel, 'self.done(own, words[1], None, "it was stopped")', 'None'),
  (again, 'agent, method == "session/load")', 'agent, True)'), (again, 'if not self.seen: raise', 'if False: raise'), (again, 'home != os.path.basename(place(cwd))', 'False'), (closed, 'with one.lock: one.close()', 'one.leave()'),
  (closed, 'self.cancel()\n    if not self.turns: self.leave()', 'self.leave()'),
  (renames, 'any(one["name"] == "start_agent" for those in line["commands"].values() for one in those)', '"main" in line["commands"]'),
  (renames, 'own = self.works.get(self.agent)', 'own = None'),
  (two, 'if one["agent"] not in self.family: return', ''), (command, 'if order and any(', 'if False and any('), (command, 'any(one["name"] == order[1]', 'any(True'),
  (option, ' and "*" not in one["name"]', ''), (option, 'if text != (value if', 'if False and (value if'),
  (effort, '"command": f"/{key} {value}"', '"command": f"/model {value}"'), (effort, 'return (model, effort) if', 'return (self.model, "default") if'), (effort, 'if efforts else []', 'if False else []'), (effort, 'model if value == "default" else', ''),
  (image, 'IMAGE.sub("", text)', 'text'), (image, 'validate=True', 'validate=False'), (image, 'if ran.returncode: raise', 'if False: raise'), (image, 'self.said(words[2])', 'self.chunk("user_message", words[2])'), (image, '"image": os.path.exists(SEES)', '"image": False'),
  (usage, 'if self.ready: self.tell("usage_update"', 'if False: self.tell("usage_update"'), (usage, 'if self.usage: self.tell(', 'if False: self.tell('),
  (delete, '"end": "delete"', '"end": "keep"'), (delete, 'if "refused" in line: raise Wrong(-32603, line["why"])\n      if "kept" in line: break', 'break'), (delete, 'if name in self.sessions: self.sessions.pop(name).leave()', ''),
  (delete, ' or not os.path.exists(os.path.join(folder, agent, "log")): return', ': return'), (delete, 'os.remove(os.path.join(folder, f"{agent}.mcp.json"))', 'pass'),
  (landed, 'os.path.realpath if os.path.islink(__file__) else os.path.abspath', 'os.path.realpath'),
  (asleep, 'if self.rows: self.put({"entries": self.rows})', 'if self.rows: self.put({"entries": {name: row + 99 for name, row in self.rows.items()}})'), (killed, 'if self.rows: self.put({"entries": self.rows})', 'if self.rows: self.put({"entries": {}})'),
  (cut, 'if line[-1:] == b"\\n": yield', 'yield'),
]


def conforms(program, tck, more):
  """The official kit starts each session in a folder of its own, so the script that plays the model stands in the settings of the person."""
  place, home = Place(program), None
  try:
    home, kit = os.path.join(place.base, 'h'), os.path.join(place.work, '.furb/kits/scripted')
    with open(os.path.join(kit, 'model.py'), 'w') as file:
      file.write(MODEL.replace("plays[history[at][1].split('\\n[')[0].split()[-1]]", "plays.get(history[at][1].split('\\n[')[0].split()[-1], plays['short'])"))
    shutil.rmtree(home)
    shutil.move(os.path.join(place.work, '.furb'), home)
    env = [word for name in ('HOME', 'FURB_HOME', 'FURB_ROOT', 'USER') for word in ('--agent-env', '%s=%s' % (name, place.env[name]))]
    ran = subprocess.run(['uv', 'run', 'acp-tck', '--agent-cwd', place.work, '--timeout', '20', '--test-timeout', '60', '--cancel-prompt', 'Be slow', *more, *env, '--', sys.executable, program], cwd=tck, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    # Each law that holds or that furb does not offer has a line there, some two hundred in all, and the count at the end holds them too.
    print(*(line for line in ran.stdout.decode(errors='replace').splitlines() if line.strip() and ' PASS' not in line and 'SKIPPED' not in line), sep='\n')
    return ran.returncode
  finally:
    for line in subprocess.run(['ps', '-axo', 'pid=,command='], capture_output=True, text=True).stdout.splitlines():
      if FURB + ' serve ' in line and '/acp-tck-' in line:
        os.kill(int(line.split()[0]), signal.SIGTERM)
    place.end()


def real(program, settings):
  """A real model finds the server of the editor by what it reads, and the web by its kit. The home is that of the person, where the tokens stand."""
  place = Place(program)
  try:
    shutil.rmtree(os.path.join(place.work, '.furb'))
    shutil.copy(settings, os.path.join(place.base, 'h/furb.toml'))
    place.env['HOME'] = os.path.expanduser('~')
    place.put('stub.py', STUB)
    one = place.editor()
    one.begins()
    stub = {'name': 'stub', 'command': sys.executable, 'args': [os.path.join(place.work, 'stub.py')], 'env': [{'name': 'STUB_SECRET', 'value': 'x' * 37}]}
    one.id = one.call('session/new', cwd=place.work, mcpServers=[stub])['result']['sessionId']
    for text, want in ('Which tool does the server stub have? Call it, and answer with its words alone.', 'a secret of 37'), ('Search the web for the Agent Client Protocol, and answer with the address of its own site alone.', 'agentclientprotocol'):
      got = one.wait(lambda got, id=one.says(text): got.get('id') == id and 'method' not in got, 'answer of the model', limit=300)
      print(text, '->', one.text()[-300:], flush=True)
      assert got.get('result') == {'stopReason': 'end_turn'} and want in one.text(), got
  finally:
    place.end()


def fails(case, program):
  place = Place(program)
  try:
    case(place)
  except Exception as no:
    return '%s: %s' % (type(no).__name__, no)
  finally:
    place.end()


def main(names):
  program, bad = os.path.join(HERE, 'editor.py'), 0
  if names[:1] == ['--tck']:
    return conforms(program, names[1], names[2:])
  if names[:1] == ['--real']:
    return real(program, os.path.abspath(names[1]))
  with open(program) as file:
    source = file.read()
  cases = [case for case in CASES if not names or case.__name__ in names]
  planted = [one for one in PLANTED if one[0] in cases]

  def sees(one):
    case, old, new = one
    with tempfile.TemporaryDirectory() as folder:
      copy = os.path.join(folder, 'editor.py')
      with open(copy, 'w') as file:
        file.write(source.replace(old, new))
      return old in source and fails(case, copy)

  with concurrent.futures.ThreadPoolExecutor(20) as pool:
    for case, why in zip(cases, pool.map(lambda case: fails(case, program), cases)):
      bad += bool(why)
      print(case.__name__, why or 'holds', flush=True)
    if bad:
      return bad
    for (case, old, new), seen in zip(planted, pool.map(sees, planted)):
      bad += not seen
      if not seen:
        print('%s sees no fault when %r is %r' % (case.__name__, old, new), flush=True)
  print('%d cases, %d planted faults, %d bad' % (len(cases), len(planted), bad))
  return bad


if __name__ == '__main__':
  sys.exit(bool(main(sys.argv[1:])))
