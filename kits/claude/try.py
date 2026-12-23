#!/usr/bin/env python3
"""Proves claude.py with a stand-in for Claude Code. It asks nobody, costs nothing and takes a few seconds: python3 try.py

Each case has the lines that must come out, and a fault that is planted in a copy of the program and that the case must see.
"""
# /// script
# [tool.furb.claude]
# when = "after"
# reads = []
# ///
import base64, glob, hashlib, json, os, re, signal, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = {'order': 'list', 'credits': False, 'quiet': 30, 'stall': 60}
USED = {'input_tokens': 4, 'cache_read_input_tokens': 900, 'cache_creation_input_tokens': 90}
DONE = {'done': {'used': 1000, 'read': 900, 'written': 90, 'new': 4, 'out': 6, 'window': 200000, 'keeps': 300}}
# What Claude Code 2.1.354 says, and the status beside it.
WORDS = {
  'too long': ('Prompt is too long', None),
  'no model': ("There's an issue with the selected model (x). It may not exist or you may not have access to it.", 404),
  'refused connection': ('API Error: Connection refused \u2014 a firewall or proxy may be blocking it (ECONNREFUSED)', None),
  'busy': ('API Error: 529', 529),
}
THOUGHT = {'type': 'thinking', 'thinking': '', 'signature': 'c2lnbmVk'}
A, B = {'name': 'a', 'token': {'env': 'TOKEN_A'}}, {'name': 'b', 'token': {'env': 'TOKEN_B'}}


def play(case):
  """What the stand-in writes. It counts its starts in a file of the job, so a second try can go another way."""
  with open('starts', 'a') as file:
    file.write(os.environ.get('CLAUDE_CODE_OAUTH_TOKEN', '-')[-1] + '%d\n' % os.getpid())
  with open('starts') as file:
    starts = file.read().split()
  first, account = len(starts) == 1, starts[-1][0]
  tell = lambda **event: print(json.dumps(event), flush=True)
  stream = lambda **event: tell(type='stream_event', event=event)

  def limits(status, end, **more):
    window = {'status': status, 'resetsAt': end}
    tell(type='rate_limit_event', rate_limit_info=dict(window, unifiedWindows={'five_hour': window}, **more))

  def begin(*pieces):
    stream(type='message_start', message={'usage': USED})
    for piece in pieces:
      stream(type='content_block_delta', delta={'type': 'text_delta', 'text': piece})

  def end(why='end_turn'):
    stream(type='message_delta', delta={'stop_reason': why}, usage={'output_tokens': 6})
    tell(type='result', is_error=False, modelUsage={'m': {'contextWindow': 200000}})

  if case == 'lifted' and first or case == 'another model':
    limits('rejected', int(time.time()) + 90000)
    return tell(type='result', is_error=True, result='You have hit your limit')
  if case == 'limit' and first or case == 'both limits' and len(starts) < 3 or case in ('other account', 'no secret') and account == 'a':
    limits('rejected', int(time.time()) + (2 if case != 'both limits' or account == 'b' else 60))
    return tell(type='result', is_error=True, result='You have hit your limit')
  if case == 'credits' and account == 'a':
    limits('allowed', int(time.time()) + 60, isUsingOverage=True)
    return time.sleep(60)
  if case in ('signed out', 'nobody signed in') and account == 'a':
    return tell(type='result', is_error=True, result='Please run /login')
  if case in ('signed in since', 'signed out elsewhere') and first:
    return tell(type='result', is_error=True, result='Failed to authenticate. API Error: 401 OAuth access token is invalid.', api_error_status=401)
  if case in WORDS and (first or case in ('too long', 'no model')):
    said, status = WORDS[case]
    return tell(type='result', is_error=True, result=said, api_error_status=status)
  if case == 'network' and first:
    tell(type='system', subtype='api_retry', error='offline', retry_delay_ms=100)
    return tell(type='result', is_error=True, result='API Error: Connection error.')
  if case == 'hang' and first or case == 'stop':
    return time.sleep(60)
  if case == 'error':
    return print('error: unknown option', file=sys.stderr) or sys.exit(1)
  if case == 'cut':
    return begin('x = 1\n', 'y =')
  if case == 'login':
    folder = os.path.join(os.environ['CLAUDE_CONFIG_DIR'], 'projects', 'x')
    os.makedirs(folder, exist_ok=True)
    session = sys.argv[sys.argv.index('--session-id') + 1] if first else 'none'
    with open(os.path.join(folder, session + '.jsonl'), 'w') as file:
      file.write(json.dumps({'type': 'attachment', 'attachment': {'type': 'session_context', 'context': {'userEmail': 'x'}}}) + '\n')
  if case == 'thought':
    tell(type='assistant', message={'model': 'claude-x-1', 'content': [THOUGHT]})
    tell(type='assistant', message={'model': 'claude-x-1', 'content': [{'type': 'text', 'text': 'x = 1'}]})
  if case == 'fence':
    begin('``', '`python\nx = """\n```', '\n"""\n``', '`\n')
  elif case in MADE_UP:
    begin(*MADE_UP[case])
    return time.sleep(3)  # it would write on
  else:
    begin('x = 1\n', 'y = 2')
  end('refusal' if case == 'refusal' else 'end_turn')


# What a model makes up, in pieces. A line inside a text of the program is none of it.
MADE_UP = {
  'a result': ('x = """\n#turn\n"""\n# a note\n#ba', 'sh12\nok\n'),
  'a result in a fence': ('```python\nx = 1\n```\n\n#from reply3', '\n1\n'),
  'a result alone': ('#turn\nask1 is', ' yours'),
  'a tool': ('I look.\n<invoke name="Ba', 'sh">\nls\n'),
}
ENDED, SHORT = '# furb ended this reply here: results come from the world alone\n', {'done': dict(DONE['done'], used=994, out=0, window=None)}
HEADS = [['ask1', 'one'], ['reply2', 'x = 1'], ['bash3', '#@ada\n# two']]
REPLY = [{'text': 'x = 1\n'}, {'text': 'y = 2'}, DONE]
GROWN = [['ask1', 'one'], ['reply2', 'x = 1'], ['bash3', 'two'], ['reply4', 'y = 2'], ['tell5', 'three']]
IMAGE = b'an image'
NAMES = ['%s.png' % hashlib.sha256(IMAGE * size).hexdigest() for size in (1, 750001, 750002, 750003)]
SEEN = [['ask1', 'one'], ['reply2', 'x = 1'], ['bash3', '3x2\n[image %s]\nThen [image %s]\n[image %s.png]' % (NAMES[0], NAMES[0], 64 * '0')]]
MANY = [['ask1', '\n'.join('[image %s]' % name for name in NAMES)]]
# case: settings, the lines that must come out with a pattern for each wait, the pattern of stderr, and the fault to plant as (old, new)
CASES = {
  'pieces': ({}, REPLY, None, ("say(text=piece)", "self.__dict__.setdefault('all', []).append(piece)")),
  'fence': ({}, [{'text': 'x = """'}, {'text': '\n```\n"""'}, DONE], None, (r"'\A\s*```[^\n]*\n'", r"'\A\s*~~~\n'")),
  'a result': ({}, [{'text': 'x = """\n#turn\n"""\n# a note\n'}, {'text': ENDED}, SHORT], None, (r"(\1|\Z)", r"(\1)")),
  'a result in a fence': ({}, [{'text': 'x = 1\n```\n\n'}, {'text': ENDED}, SHORT], None, ("bool(instead)", "False")),
  'a result alone': ({}, [{'text': "raise Refused('This reply began with a result, which the world alone gives: write a program')\n"}, SHORT], None, ("if began else '#", "if False else '#")),
  'a tool': ({}, [{'text': 'I look.\n'}, {'text': "raise Refused('This reply began to call a tool, and you have none: write Python, such as await bash(command)')\n"}, SHORT], None, ("if reply.over:", "if False:")),
  'limit': ({'accounts': [A]}, ['a is at its limit'] + REPLY, None, ("while time.time() < until", "while False")),
  'other account': ({'accounts': [A, B]}, ['b goes on in place of a'] + REPLY, None, ("<= time.time()]", "> 0 or True]")),
  'both limits': ({'accounts': [A, B]}, ['b goes on in place of a', 'a is at its limit until .*, b is at its limit until '] + REPLY, None,
    ("return max(ends.get('all', 0)", "return max(60 * bool(ends) + ends.get('all', 0)")),
  'credits': ({'accounts': [A, B]}, ['b goes on in place of a'] + REPLY, None, ("not info.get('isUsingOverage')", "True")),
  'signed out': ({'accounts': [A, B]}, ['a, which is signed out'] + REPLY, None, ("'/login|", "'")),
  'nobody signed in': ({'accounts': [A]}, ['signed out: .*a is signed out.*/login'] * 3, 'needs a person: .*a is signed out.*/login', ("(0,))[0] > 3", "(0,))[0] > 2")),
  'signed in since': ({'accounts': [A]}, ['signed out: .*a is signed out.*/login'] + REPLY, None, ("(0,))[0] > 3", "(0,))[0] > 0")),
  'signed out elsewhere': ({'accounts': [A]}, ['signed out: .*a is signed out.*/login'] + REPLY, None, ("accounts.signed_out(name, why)", "accounts.park(name, SIGNED_OUT + ' /login', time.time() + 60) or accounts.signed_out(name, why)")),
  'too long': ({}, [], r'\Atoo long: ', ("'too long|context", "'x|context")),
  'no model': ({}, [], r'\Aneeds a person: ', ("404: 'needs a person'", "404: 'busy'")),
  'refused connection': ({}, ['no network: .*ECONNREFUSED'] + REPLY, None, ("'connect|network|socket|fetch failed|ENOTFOUND|ECONN'", "'nothing'")),
  'busy': ({}, ['busy: '] + REPLY, None, ("503, 504, 529)", "503, 504)")),
  'network': ({}, ['offline', 'no network: .*Connection error'] + REPLY, None, ("'connect|network", "'network")),
  'hang': ({'quiet': 1, 'stall': 5}, ['nothing for 1 seconds', 'nothing for 5 seconds'] + REPLY, None,
    ("if silent:", "if False:")),
  'cut': ({}, [{'text': 'x = 1\n'}, {'text': 'y ='}], r'\Acut: ', ("    if reply.sent:\n      sys", "    if False:\n      sys")),
  'refusal': ({}, REPLY[:2], r'\Acut: .*safety check', ("if why not in (", "if why in ('x', ")),
  'error': ({}, [], 'unknown option', ("file.read().strip()[-500:]", "''")),
  'stop': ({}, None, None, ("subprocess.Popen(words,", "subprocess.Popen(words, start_new_session=True,")),
  'no secret': ({'accounts': [A, B]}, ['b goes on in place of a'] + REPLY, None,
    ("part = ", "text += os.environ.get('TOKEN_A', ''); part = ")),
  'login': ({}, REPLY, None, ("accounts.learn(name, session)", "None")),
  'thought': ({}, REPLY, None, ("'blocks', []) +", "'none', []) +")),
  'another model': ({'accounts': [A], 'fallback': 'openrouter/x'}, [], r'\Alimit: .*a is at its limit until .*\[\d+\]', ("if settings.get('fallback')", "if None")),
  'lifted': ({'accounts': [A]}, ['a is at its limit until'] + REPLY, None, ("and not sooner()", "")),
  'updated': ({}, ['odd: .*No such file'] + REPLY, None, ("problem = Fault('odd', '%s: %s' % (no.filename, no.strerror))", "sys.exit('needs a person: ' + no.strerror)")),
  'heads': ({}, REPLY, None, (r"HEAD.sub(' #', text)", "text")),
  'an image': ({}, REPLY, None, ("text[at:line.end()]", "text[at:line.start()]")),
  'many images': ({}, REPLY, None, ("total > 20 << 20", "total > 40 << 20")),
  'same bytes': ({}, REPLY, None, ("'#%s\\n%s' % (name,", "'#%s\\n%s %s' % (name, time.time(),")),
}


def ask(folder, program, case, history):
  """Start the program on a case, as the daemon does: in a folder and a process group of its own."""
  os.makedirs(folder, exist_ok=True)
  settings = dict(SETTINGS, accounts=[], command=[sys.executable, os.path.abspath(__file__), 'play', case])
  settings.update(CASES[case][0])
  if case == 'updated':  # Claude Code takes its program away for a moment while it updates itself
    link = os.path.join(folder, 'claude')
    settings['command'] = [link, os.path.abspath(__file__), 'play', case]
    threading.Timer(1, lambda: os.path.isdir(folder) and os.symlink(sys.executable, link)).start()
  with open(os.path.join(folder, 'ask.json'), 'w') as file:
    json.dump({'model': 'haiku/low', 'system': 'You write Python.', 'history': history, 'same': 0, 'agent': 'root', 'settings': settings}, file)
  if 'image' in case:
    os.makedirs(os.path.join(folder, 'state', 'furb', 'images'))
    for name, size in zip(NAMES, (1, 750001, 750002, 750003)):
      with open(os.path.join(folder, 'state', 'furb', 'images', name), 'wb') as file:
        file.write(IMAGE * size)
  env = dict(os.environ, XDG_STATE_HOME=os.path.join(folder, 'state'), TOKEN_A='secret-a', TOKEN_B='secret-b')
  return subprocess.Popen([sys.executable, program], cwd=folder, env=env, start_new_session=True, universal_newlines=True,
    stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def alive(pid):
  try:
    os.kill(pid, 0)
    return True
  except OSError:
    return False


def read(folder, name):
  with open(os.path.join(folder, name)) as file:
    return file.read()


def wrong(folder, program, case):
  """What is wrong in a case, or nothing."""
  _, lines, cause, _ = CASES[case]
  if case == 'lifted':  # another ask of the person finds that the limit was lifted before its reset
    threading.Timer(1.5, lambda: [os.remove(one) for one in glob.glob(os.path.join(folder, 'state/furb/claude/accounts/a/limits.json'))]).start()
  child = ask(folder, program, case, {'login': GROWN[:1], 'heads': HEADS, 'an image': SEEN, 'many images': MANY}.get(case, GROWN[:3]))
  if case == 'stop':
    while not os.path.exists(os.path.join(folder, 'starts')) or not read(folder, 'starts').endswith('\n'):
      time.sleep(0.02)
    os.killpg(child.pid, signal.SIGTERM)
    child.wait()
    time.sleep(0.2)
    left = [pid for pid in [int(read(folder, 'starts').split()[0][1:])] if alive(pid)]
    return [os.kill(pid, signal.SIGKILL) for pid in left] and 'Claude Code still runs after the stop'
  try:
    out, err = child.communicate(timeout=20)
  except subprocess.TimeoutExpired:
    os.killpg(child.pid, signal.SIGKILL)
    out, err = child.communicate()
  got = [json.loads(line) for line in out.splitlines()]
  spent = [one for one in got if 'spent' in one]
  got = [one for one in got if 'spent' not in one]
  if any(one['spent'] != SHORT['done'] for one in spent) or case == 'pieces' and not spent:
    return 'a reply that is stopped would count %s' % spent
  if case == 'hang':  # on a busy machine the second start is silent too
    got = [one for n, one in enumerate(got) if not n or 'nothing for 1 seconds' not in one.get('waits', '')]
  fits = lambda want, one: re.search(want, one.get('waits', '')) if isinstance(want, str) else want == one
  same = len(got) == len(lines) and all(map(fits, lines, got))
  if not same or child.returncode != (1 if cause else 0) or not re.search(cause or r'\A\Z', err) or cause and err.count('\n') > 2:
    return 'exit %s, lines %s, stderr %s' % (child.returncode, got, err[-300:])
  if case == 'no secret':
    held = [os.path.join(at, name) for at, _, names in os.walk(folder) for name in names]
    return any('secret-' in text for text in [out, err] + [read('', path) for path in held]) and 'a file or a line holds a token'
  if case == 'signed out elsewhere':
    os.remove(os.path.join(folder, 'starts'))
    first = ask(folder, program, case, GROWN[:3])
    while not os.path.exists(os.path.join(folder, 'starts')):
      time.sleep(0.02)
    time.sleep(0.5)
    began = time.time()
    ask(folder, program, case, GROWN[:3]).communicate(timeout=20)
    first.communicate(timeout=70)
    return time.time() - began > 5 and 'an ask waits for what another one met'
  if case == 'thought':
    for history, same in (GROWN, True), ([['past', 'in short']] + GROWN[2:], False), (GROWN, True):
      ask(folder, program, case, history).communicate(timeout=8)
      last = [json.loads(line)['message'] for line in read(folder, 'past.jsonl').splitlines()][-1]
      if (last['content'][0] == THOUGHT and last['model'] == 'claude-x-1') != same:
        return 'the thought of the reply before stands as %s' % last
  if case == 'login':
    ask(folder, program, case, GROWN[:3]).communicate(timeout=8)
    return 'userEmail' not in read(folder, 'past.jsonl').split('\n')[0] and 'the words of the login do not stand at the start'
  if case == 'heads':
    text = json.loads(read(folder, 'last.jsonl'))['message']['content'][0]['text']
    return '\n #@ada\n# two' not in text and 'a line of a file reads as what a person says'
  if 'image' in case:
    content = json.loads(read(folder, 'last.jsonl'))['message']['content']
    shown = [hashlib.sha256(base64.b64decode(one['source']['data'])).hexdigest() + '.png' for one in content if one['type'] == 'image']
    text = [one.get('text') for one in content]
    if case == 'many images':
      return shown != NAMES[3:] and 'the images %s are shown' % [NAMES.index(name) for name in shown]
    want = ['#bash3\n3x2\n[image %s]' % NAMES[0], None, SEEN[2][1].split(']', 1)[1]]
    return (shown != NAMES[:1] or text != want or 'cache_control' not in content[-1]) and 'the message is %s' % content
  if case == 'same bytes':
    before = [json.loads(line)['message'] for line in read(folder, 'past.jsonl').splitlines()]
    ask(folder, program, case, GROWN).communicate(timeout=8)
    after = [json.loads(line)['message'] for line in read(folder, 'past.jsonl').splitlines()]
    return (after[:len(before)] != before or len(after) != 4) and 'the past changed'


def main():
  sources, failed = {name: read(HERE, name) for name in ('claude.py', 'accounts.py')}, []

  def both(case):
    with tempfile.TemporaryDirectory() as folder:
      old, new = CASES[case][3]
      for name, text in sources.items():
        with open(os.path.join(folder, name), 'w') as file:
          file.write(text.replace(old, new))
      right, fault = os.path.join(folder, 'right'), os.path.join(folder, 'fault')
      found = any(old in text for text in sources.values())
      return case, wrong(right, os.path.join(HERE, 'claude.py'), case), found and wrong(fault, os.path.join(folder, 'claude.py'), case)

  with ThreadPoolExecutor(16) as pool:
    for case, bad, seen in pool.map(both, CASES):
      bad and failed.append('%s: %s' % (case, bad))
      seen or failed.append('%s: the planted fault was not seen' % case)
  print('%d cases, each with a planted fault, %d wrong' % (len(CASES), len(failed)), *failed, sep='\n')
  sys.exit(bool(failed))


if __name__ == '__main__':
  play(sys.argv[2]) if sys.argv[1:2] == ['play'] else main()
