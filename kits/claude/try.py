#!/usr/bin/env python3
"""Proves claude.py with a stand-in for Claude Code. It asks nobody, costs nothing and takes a few seconds: python3 try.py

Each case has the lines that must come out, and a fault that is planted in a copy of the program and that the case must see.
"""
# /// script
# [tool.furb.claude]
# when = "after"
# reads = []
# ///
import contextlib, base64, calendar, functools, glob, hashlib, http.server, json, os, re, shutil, signal, subprocess, sys, tempfile, threading, time, types
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = {'order': 'list', 'credits': False, 'quiet': 30, 'stall': 60, 'keep': 2}
SOON = 'EARLY = time.time(), 50', 'EARLY = time.time(), 299'  # a past is read again each second
LONG = ("version or ''), 2)", "version or ''), 20)"), ('PATIENCE = 900, 30', 'PATIENCE = 900, 300')  # a busy machine takes longer than the program waits for who paid, and than a case waits for what a fault holds up
USED = {'input_tokens': 4, 'cache_read_input_tokens': 900, 'cache_creation_input_tokens': 90}
DONE = {'done': {'used': 1000, 'read': 900, 'written': 90, 'new': 4, 'out': 6, 'window': 200000, 'keeps': 300, 'usd': 0.25, 'plan': True}}
# What Claude Code 2.1.354 says, and the status beside it.
WORDS = {
  'too long': ('Prompt is too long', None),
  'a mark too many': ('API Error: 400 A maximum of 4 blocks with cache_control may be provided. Found 5.', 400),
  'no model': ("There's an issue with the selected model (x). It may not exist or you may not have access to it.", 404),
  'refused connection': ('API Error: Connection refused \u2014 a firewall or proxy may be blocking it (ECONNREFUSED)', None),
  'busy': ('API Error: 529', 529),
  'busy, and it counts': ('API Error: 529', 529),
  'a busy host that speaks of a limit': ('API Error: Server is temporarily limiting requests (not your usage limit)', 429),
  'spend limit': ("You've hit your monthly spend limit \u00b7 raise it at clau.de/usage-credits", 429),
  'no money': ('Credit balance is too low', 400),
  'no credits': ("You're out of usage credits \u00b7 /usage-credits to buy more", None),
  'shut': ("Your account is on hold and can't use Claude Code. View details or appeal: https://claude.ai/restricted", 403),
  'all shut': ('This organization has been disabled.', 400),
}
THOUGHT = {'type': 'thinking', 'thinking': '', 'signature': 'c2lnbmVk'}
LOGIN = {'loggedIn': True, 'email': 'ada@x.org', 'orgName': 'Acme', 'orgId': 'n1'}
PAYERS = 'Claude (ada@x.org, Acme)', 'a', 'b', 'k (billed by use)'
A, B = {'name': 'a', 'token': {'env': 'TOKEN_A'}}, {'name': 'b', 'token': {'env': 'TOKEN_B'}}
K = {'name': 'k', 'key': {'env': 'TOKEN_K'}}  # a key of the API


def play(case):
  """What the stand-in writes. It counts its starts in a file of the job, so a second try can go another way."""
  with open('starts', 'a') as file:
    file.write((os.environ.get('CLAUDE_CODE_OAUTH_TOKEN') or os.environ.get('ANTHROPIC_API_KEY') or '-')[-1] + '%d\n' % os.getpid())
  with open('models', 'a') as file:
    file.write(sys.argv[sys.argv.index('--model') + 1] + '\n')
  with open('starts') as file:
    starts = file.read().split()
  first, account = len(starts) == 1, starts[-1][0]
  tell = lambda **event: print(json.dumps(event), flush=True)
  stream = lambda **event: tell(type='stream_event', event=event)

  def limits(status, end, **more):
    window = {'status': status, 'resetsAt': end}
    tell(type='rate_limit_event', rate_limit_info=dict(window, unifiedWindows={'five_hour': window}, **more))

  def begin(*pieces):
    stream(type='message_start', message={'usage': USED, 'model': 'claude-opus-5-6' if case == 'a long reply' else 'claude-x-1'})
    for piece in pieces:
      stream(type='content_block_delta', delta={'type': 'text_delta', 'text': piece})

  def end(why='end_turn'):
    stream(type='message_delta', delta={'stop_reason': why}, usage={'output_tokens': 6})
    if case == 'the last words':
      time.sleep(3)  # its work after the last word
      with open('ended', 'w'):
        pass
    tell(type='result', is_error=False, total_cost_usd=0.25, modelUsage={'m': {'contextWindow': 200000}})

  if case == 'stands ready':  # its folder is not always that of the ask
    with open(os.path.join(os.environ['XDG_STATE_HOME'], 'begun'), 'a') as file:
      file.write('%d\n' % os.getpid())
    said = json.loads(sys.stdin.readline())['message']['content'][-1]['text']
    begin('x = %r' % said.split('\n')[-1])
    end()
    return time.sleep(60)
  if account == 'k' and 'CLAUDE_CODE_OAUTH_TOKEN' in os.environ:
    return tell(type='result', is_error=True, result='Invalid bearer token', api_error_status=401)
  if case in ('the same start', 'the same ask', 'copies at once', 'a mark that goes'):
    with open('times', 'a') as file:
      file.write('%f\n' % time.time())
    ends = time.time() + 60
    while (not first or case == 'a mark that goes') and not os.path.exists('go') and time.time() < ends:  # until the case saw what the other ask does meanwhile
      time.sleep(0.02)
  if case == 'signed out' and account == 'b':
    time.sleep(2 ** sum(one[0] == 'a' for one in starts) + 0.5)  # the reply ends once a may be asked again
  if case.startswith('a long reply'):
    names = sys.argv[sys.argv.index('--resume') + 1], 'last.jsonl'
    with open('sent', 'a') as file:
      file.write(hashlib.sha256(re.sub('"sessionId": "[^"]*"', '', ''.join(read('', name) for name in names)).encode()).hexdigest() + '\n')
    len(starts) < 4 and begin(*['x = 1\n'] * first)
    if not first:
      return time.sleep(60)
    ends = time.time() + (15 if case == 'a long reply' else 3)
    while len(read('', 'starts').split()) < 4 and time.time() < ends:  # by the fourth start two were read to their first word, and that one says none
      time.sleep(0.02)
    stream(type='content_block_delta', delta={'type': 'text_delta', 'text': 'y = 2'})
    return end()
  if case == 'lines that are none':
    tell(note='of a kind that nobody knows')
    print('{"type": "stream_ev', flush=True)
  if case == 'what it thinks':
    stream(type='message_start', message={'usage': USED, 'model': 'claude-x-1'})
    stream(type='content_block_start', content_block={'type': 'thinking', 'thinking': ''})
    tell(type='system', subtype='thinking_tokens', estimated_tokens=50, estimated_tokens_delta=50)
    for words in ['', 'hm'] if '{"showThinkingSummaries": true}' in sys.argv else ['']:
      stream(type='content_block_delta', delta={'type': 'thinking_delta', 'thinking': words})
    if first:
      return tell(type='result', is_error=True, result='API Error: 529', api_error_status=529)
  if case == 'a torn text' and first:
    begin('x = 1\n')
    print('{"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "te', flush=True)
    return end()
  if case == 'lifted' and first or case == 'another model' or case == 'one signed out' and account == 'b':
    limits('rejected', int(time.time()) + 90000)
    return tell(type='result', is_error=True, result='You have hit your limit')
  if case == 'a reset that passed' and first:
    limits('rejected', int(time.time()) - 2)
    return tell(type='result', is_error=True, result='You have hit your limit')
  if case == 'limit' and first or case == 'both limits' and len(starts) < 3 or case in ('other account', 'what it passed', 'no secret', 'a key after the rest') and account == 'a':
    limits('rejected', int(time.time()) + (2 if case == 'limit' or account == 'b' else 60))
    return tell(type='result', is_error=True, result='You have hit your limit')
  if case.startswith('a full account') and not first and not os.path.exists('lifted'):
    ends = time.time() + 30
    while not os.path.exists('come') and time.time() < ends:  # each of the four has looked at the account by then, however late it began
      time.sleep(0.02)
    limits('rejected', int(time.time()) + 90000)
    return tell(type='result', is_error=True, result='You have hit your limit')
  if case == 'credits' and account == 'a':
    limits('allowed', int(time.time()) + 60, isUsingOverage=True)
    return time.sleep(60)
  if case in ('signed out', 'nobody signed in', 'one signed out') and account == 'a':
    return tell(type='result', is_error=True, result='Please run /login')
  if case == 'signs':
    if not os.path.exists(os.path.join(signed_at(), 'signed')):
      return tell(type='result', is_error=True, result='Not logged in \u00b7 Please run /login')
    begin('say("I am back")\n')
    return end()
  if case in ('signed in since', 'signed out elsewhere') and first:
    return tell(type='result', is_error=True, result='Failed to authenticate. API Error: 401 OAuth access token is invalid.', api_error_status=401)
  if case in WORDS and (case == 'shut' and account == 'a' or case != 'shut' and first or case in ('too long', 'no model', 'all shut')):
    said, status = WORDS[case]
    return tell(type='result', is_error=True, result=said, api_error_status=status)
  if case == 'network' and first:
    tell(type='system', subtype='api_retry', error='offline', retry_delay_ms=100)
    return tell(type='result', is_error=True, result='API Error: Connection error.')
  if case == 'hang' and first or case in ('stop', 'nobody answers'):
    return time.sleep(60)
  if case == 'error':
    return print('error: unknown option', file=sys.stderr) or sys.exit(1)
  if case == 'cut' and first:
    return begin('x = 1\n', 'y =')
  if case in ('login', 'a torn file'):
    folder = os.path.join(os.environ['CLAUDE_CONFIG_DIR'], 'projects', 'x')
    os.makedirs(folder, exist_ok=True)
    session = sys.argv[sys.argv.index('--session-id') + 1] if first else 'none'
    with open(os.path.join(folder, session + '.jsonl'), 'w') as file:
      file.write(json.dumps({'type': 'attachment', 'attachment': {'type': 'session_context', 'context': {'userEmail': 'x'}}})[:70 if case == 'a torn file' else None] + '\n')
  if 'thought' in case:
    tell(type='assistant', message={'model': 'claude-x-1', 'content': [THOUGHT]})
    tell(type='assistant', message={'model': 'claude-x-1', 'content': [{'type': 'text', 'text': 'x = 1'}]})
  if case == 'what is left':
    tell(type='rate_limit_event', rate_limit_info={'status': 'allowed', 'unifiedWindows': {'five_hour': {'status': 'allowed', 'utilization': 0.25, 'resetsAt': 2000000000}}})
  if case == 'fence':
    begin('``', '`python\nx = """\n```', '\n"""\n``', '`\n')
  elif case == 'a name that is lost':
    begin(' =', ' await x\n', '= 1')
  elif case == 'names that are lost':
    begin(', b', ' = 1, 2\n')
  elif case in MADE_UP:
    begin(*MADE_UP[case])
    return time.sleep(3)  # it would write on
  else:
    begin('x = 1\n', 'y = 2')
  if case == 'a full disk' and first:  # nothing of the account can be written from here on, and Claude tells of its limits
    os.chmod(os.path.dirname(os.environ['CLAUDE_CONFIG_DIR']), 0o500)
    limits('allowed', int(time.time()) + 60)
  if case == 'a closed folder':
    os.chmod(os.path.normpath(os.path.join(os.environ['CLAUDE_CONFIG_DIR'], '../../../held')), 0o500)
  end('refusal' if case.startswith('refusal') else 'end_turn')


def signed_at():
  """The folder that holds a login: the one that Claude Code was given, or that of the person."""
  return os.environ.get('CLAUDE_SECURESTORAGE_CONFIG_DIR', os.environ.get('CLAUDE_CONFIG_DIR')) or os.path.expanduser('~/.claude')


def signs_in():
  """What `claude auth login` of 2.1.357 does with no terminal. The browser of the person is a file here: once it stands, he signed in there."""
  at = 'https://claude.com/cai/oauth/authorize?code=true&client_id=x'
  print("Opening browser to sign in\u2026\nIf the browser didn't open, visit: \x1b]8;;%s\x07%s\x1b]8;;\x07" % (at, at), end='\nPaste code here if prompted > ', flush=True)
  os.makedirs(signed_at(), exist_ok=True)
  code = []
  threading.Thread(target=lambda: code.append(sys.stdin.readline().strip()), daemon=True).start()
  while not code and not os.path.exists(os.path.join(signed_at(), 'browser')):
    time.sleep(0.02)
  if code and code != ['right#1']:
    print("Couldn't log in: That code wasn't accepted. Run the command again.", flush=True)
    os._exit(1)
  open(os.path.join(signed_at(), 'signed'), 'w').close()
  print('Login successful.', flush=True)
  os._exit(0)


# What a model makes up, in pieces. A line inside a text of the program is none of it.
MADE_UP = {
  'a result': ('x = """\n#turn\n"""\n# a note\n#ba', 'sh12\nok\n'),
  'a result in a fence': ('```python\nx = 1\n```\n\n#from reply3', '\n1\n'),
  'a result alone': ('#turn\nask1 is', ' yours'),
  'a tool': ('I look.\n<invoke name="Ba', 'sh">\nls\n'),
}
ENDED, SHORT = '# furb ended this reply here: results come from the world alone\n', {'done': dict(DONE['done'], used=994, out=0, window=None, usd=None)}
CUT, CALLED = ({'done': dict(SHORT['done'], made_up=what)} for what in ('result', 'tool'))
HEADS = [['ask1', 'one'], ['reply2', 'x = 1'], ['bash3', '#@ada\n# two']]
REPLY = [{'text': 'x = 1\n'}, {'text': 'y = 2'}, {'text': '\n'}, DONE]
PAID = REPLY[:3] + [{'done': dict(DONE['done'], plan=False)}]
GROWN = [['ask1', 'one'], ['reply2', 'x = 1'], ['bash3', 'two'], ['reply4', 'y = 2'], ['tell5', 'three']]
BEGUN = [['told1', 'one'], ['first_programs2', 'x = 1'], ['rules3', 'two'], ['first_programs4', 'y = 2'], ['ask5', 'three']]
SETUP = [['setup', 'one'], ['first_programs2', 'x = 1'], ['rules3', 'two'], ['first_programs4', 'y = 2'], ['bash5', 'three']]
COPIED = [['ask1', 'one'], ['created', 'You are b'], ['ask9', 'two']]
IMAGE = b'an image'
NAMES = ['%s.png' % hashlib.sha256(IMAGE * size).hexdigest() for size in (1, 750001, 750002, 750003)]
SEEN = [['ask1', 'one'], ['reply2', 'x = 1'], ['bash3', '3x2\n[image %s]\nThen [image %s] and ![a b.png](/home/ada/.local/state/furb/images/%s) too\n[image %s.png]' % (NAMES[0], NAMES[0], NAMES[0], 64 * '0')]]
MANY = [['ask1', '\n'.join('[image %s]' % name for name in NAMES)]]
# case: settings, the lines that must come out with a pattern for each wait, the pattern of stderr, and the fault to plant as (old, new)
CASES = {
  'pieces': ({}, REPLY, None, ("say(text=piece)", "self.__dict__.setdefault('all', []).append(piece)")),
  'the last words': ({}, REPLY, None, ("        reply.add('', last=True)\n", "")),
  'old thoughts': ({}, REPLY, None, ("touched(swept) > 3600", "touched(swept) > 0")),
  'fence': ({}, [{'text': 'x = """'}, {'text': '\n```\n"""'}, {'text': '\n'}, DONE], None, (r"'\A\s*```[^\n]*\n'", r"'\A\s*~~~\n'")),
  'a name that is lost': ({}, [{'text': '_ ='}, {'text': ' await x\n'}, {'text': '= 1'}, {'text': '\n'}, DONE], None, ("'_ ', self.kept)", "'', self.kept)")),
  'names that are lost': ({}, [{'text': '_ , b'}, {'text': ' = 1, 2\n'}, DONE], None, ("(?=[=,])", "(?==)")),
  'a result': ({}, [{'text': 'x = """\n#turn\n"""\n# a note\n'}, {'text': ENDED}, CUT], None, (r"(\1|\Z)", r"(\1)")),
  'a result in a fence': ({}, [{'text': 'x = 1\n```\n\n'}, {'text': ENDED}, CUT], None, ("self.over = ends(", "_ = ends(")),
  'a result alone': ({}, [{'text': "raise Refused('This reply began with a result, which the world alone gives: write a program')\n"}, CUT], None, ("if began else '#", "if False else '#")),
  'a tool': ({}, [{'text': 'I look.\n'}, {'text': "raise Refused('This reply began to call a tool, and you have none: write Python, such as await bash(command)')\n"}, CALLED], None, ("if reply.over:", "if False:")),
  'limit': ({'accounts': [A]}, ['a is at its 5-hour limit until'] + REPLY, None, ("min(end, time.time() + AGAIN)", "end + 60")),
  'other account': ({'accounts': [A, B]}, ['b goes on in place of a'] + REPLY, None, ("<= time.time()]", "> 0 or True]")),
  'what it passed': ({'accounts': [A, B]}, ['b goes on in place of a'] + REPLY, None, ("if one not in ready]", "if False]")),
  'both limits': ({'accounts': [A, B]}, ['b goes on in place of a', 'a is at its 5-hour limit until .*, b is at its 5-hour limit until '] + REPLY, None,
    ("[known['until'][key] for key", "[known['until'][key] + 60 for key")),
  'credits': ({'accounts': [A, B]}, ['b goes on in place of a'] + REPLY, None, ("not info.get('isUsingOverage')", "True")),
  'signed out': ({'accounts': [A, B]}, ['a, which is signed out'] + REPLY, None, ("'/login|", "'")),
  'nobody signed in': ({'accounts': [A]}, ['signed out: .*a is signed out.*/claude_login a'] * 3, 'needs a person: .*a is signed out.*/claude_login a', ("(0,))[0] > 3", "(0,))[0] > 2")),
  'signed in since': ({'accounts': [A]}, ['signed out: .*a is signed out.*/claude_login a'] + REPLY, None, ("(0,))[0] > 3", "(0,))[0] > 0")),
  'signed out elsewhere': ({'accounts': [A]}, ['signed out: .*a is signed out.*/claude_login a'] + REPLY, None, ("accounts.signed_out(name, why, 4", "accounts.park(name, SIGNED_OUT + ' /login', time.time() + 60) or accounts.signed_out(name, why, 4")),
  'too long': ({}, [], r'\Atoo long: ', ("'too long|context", "'x|context")),
  'no model': ({}, [], r'\Aneeds a person: ', ("404: 'needs a person'", "404: 'busy'")),
  'refused connection': ({}, ['no network: .*ECONNREFUSED'] + REPLY, None, ("'connect|network|socket|fetch failed|ENOTFOUND|ECONN'", "'nothing'")),
  'busy': ({}, ['busy: .*Nothing is lost: try 2 comes at '] + REPLY, None, ("503, 504, 529)", "503, 504)")),
  'busy, and it counts': ({}, ['busy: '] + REPLY, None, ("until, tries=tries)", "until)")),
  'a busy host that speaks of a limit': ({'accounts': [A, B]}, ['busy: '] + REPLY, None, ("(?<!not your )", "")),
  'spend limit': ({'accounts': [A, B]}, ['b goes on in place of a, which is at its limit: .*spend limit'] + REPLY, None, ("(usage|spend) limit", "usage limit")),
  'no credits': ({'accounts': [A, B]}, ['b goes on in place of a, which is at its limit: .*credits'] + REPLY, None, ("out of (extra )?usage|", "")),
  'no money': ({'accounts': [K, B]}, ['b goes on in place of k, which is at its limit: .*balance'] + REPLY, None, ("credit balance|", "")),
  'a key': ({'accounts': [K]}, PAID, None, ("ANTHROPIC_API_KEY=self.token", "CLAUDE_CODE_OAUTH_TOKEN=self.token")),
  'a key is paid': ({'accounts': [K]}, PAID, None, ("return name not in self.billed and 'key' not in self.one(name)", "return name not in self.billed")),
  'a key after the rest': ({'order': 'reset', 'accounts': [K, A]}, ['k goes on in place of a, which is at its 5-hour limit'] + PAID, None, ("      return float('inf')", "      return 0")),
  'shut': ({'accounts': [A, B]}, ['b goes on in place of a, which is shut by Claude: .*on hold.*restricted'] + REPLY, None, ("(SHUT, 'account is on hold|", "(SHUT, '")),
  'all shut': ({'accounts': [A]}, [], r'\Aneeds a person: .*a is shut by Claude: .*disabled.*/claude_login NAME', ("self.shut(one['name']) or self.out", "self.out")),
  'what is left': ({}, REPLY, None, ("limits=accounts.limits(name).get('windows') or {}", "limits={}")),
  'network': ({}, ['offline', 'no network: .*Connection error'] + REPLY, None, ("'connect|network", "'network")),
  'hang': ({'quiet': 1, 'stall': 5}, ['nothing for 1 seconds', 'nothing for 5 seconds'] + REPLY, None,
    ("if silent:", "if False:")),
  'cut': ({}, [{'text': 'x = 1\n'}, {'text': 'y ='}, {'again': True}, 'cut: '] + REPLY, None, ("      say(again=True)\n", "")),
  'what it thinks': ({'thoughts': True}, ['Claude thinks', {'thought': 50}, {'thinks': 'hm'}, {'again': True}, 'busy: ', 'Claude thinks', {'thought': 50}, {'thinks': 'hm'}] + REPLY, None, ("(reply.sent or reply.thought)", "reply.sent")),
  'refusal': ({}, REPLY[:2], r'\Arefused: .*safety check.*/rewind.*/model', ("if why not in (", "if why in ('x', ")),
  'refusal, and another model': ({'refused': 'codex/x'}, REPLY[:2], r'\Arefused: stopped by a safety check of Claude \[0 codex/x\]\s*\Z', ("settings.get('refused') and", "None and")),
  'error': ({}, [], 'unknown option', ("file.read().strip()[-500:]", "''")),
  'stop': ({}, None, None, ("subprocess.Popen(words,", "subprocess.Popen(words, start_new_session=True,")),
  'no secret': ({'accounts': [A, B]}, ['b goes on in place of a'] + REPLY, None,
    ("part = ", "text += os.environ.get('TOKEN_A', ''); part = ")),
  'login': ({}, REPLY, None, ("accounts.learn(name, session)", "None")),
  'kept': ({}, REPLY, None, ("raise Kept(got)", "pass")),
  'kept by its account alone': ({}, REPLY, None, ("one['name'] == mark.get('name')", "True")),
  'kept by no full account': ({}, REPLY, None, ("not accounts.full(accounts.limits(one['name']))", "accounts.until(one['name']) <= time.time()")),
  'a long reply': ({}, REPLY, None, ("*[keeps.start] * bool(settings['keep'])", "")),
  'a long reply that keeps nothing': ({'keep': 0}, REPLY, None, ("bool(settings['keep'])", "True")),
  'thought': ({}, REPLY, None, ("'blocks', []) +", "'none', []) +")),
  'a thought behind an image': ({}, REPLY, None, ("if kept.get('beside', beside.hexdigest()) != beside.hexdigest()", "if False")),
  'another model': ({'accounts': [A], 'fallback': 'openrouter/x'}, [], r'\Alimit: .*a is at its 5-hour limit until .*\[\d+ openrouter/x\]', ("if settings.get('fallback')", "if None")),
  'lifted': ({'accounts': [A]}, ['a is at its 5-hour limit until'] + REPLY, None, ("and not sooner()", "")),
  'a reset that passed': ({'accounts': [A]}, ['a is at its 5-hour limit until'] + REPLY, None, ("5 if end > time.time() - 60 else 300", "300")),
  'a limit that is over': ({'accounts': [A]}, REPLY, None, ("else max(known, self.until(name))", "else known")),
  'a full account is tried by one': ({'accounts': [A]}, REPLY, None, ("if account and not accounts.takes(account['name']):", "if False:")),
  'a full account is tried each minute': ({'accounts': [A]}, REPLY, None, ("if full and not free:", "if False:")),
  'a full account that opens': ({'accounts': [A]}, REPLY, None, ("tidy(begun, accounts.speaks, lambda: accounts.answers(name, since)", "tidy(begun")),
  'updated': ({}, ['odd: Claude Code is away.*No such file', 'odd: Claude Code is away.*Exec format'] + REPLY, None, ("if gone and answered()", "if False")),
  'heads': ({}, REPLY, None, (r"HEAD.sub(' #', text)", "text")),
  'a new release': ({}, REPLY, None, ("['--model', accounts.asked]", "['--model', model]")),
  'lines that are none': ({}, REPLY, None, ("except (ValueError, KeyError, TypeError, AttributeError):", "except ZeroDivisionError:")),
  'a torn text': ({}, [{'text': 'x = 1\n'}, {'again': True}, 'cut: '] + REPLY, None, ("if b'text_delta' in line:", "if False:")),
  'a torn file': ({}, REPLY, None, ("    except Exception as no:", "    except ZeroDivisionError as no:")),
  'a full disk': ({}, REPLY, None, ("    except OSError:\n      self.known[name]", "    except ZeroDivisionError:\n      self.known[name]")),
  'a closed folder': ({}, REPLY, None, ("    except Exception as no:", "    except ZeroDivisionError as no:")),
  'limits of another build': ({'accounts': [A]}, REPLY, None, ("return known if fits else", "return known if known else")),
  'no program': ({'command': ['/nowhere/claude']}, ['odd: .*No such file'] * 2, 'needs a person: .*Install Claude Code', ("(2 if gone", "(1 if gone")),
  'another file that is gone': ({}, ['odd: claude.err: No such file'] + REPLY, None, ("no.filename == words[0]", "True")),
  'nobody answers': ({'quiet': 1, 'stall': 200}, None, None, (" and not self.silent()", "")),
  'a mark that goes': ({}, None, None, ("os.fstat(file.fileno())", "os.stat(mark)")),
  'a keychain that asks': ({'accounts': [dict(A, token={'keychain': 'x'})]}, ['keychain of this machine asks'] + REPLY, None, ("(1, 60) if say", "(9, 60) if say")),
  'one signed out': ({'accounts': [A, B], 'fallback': 'openrouter/x'}, ['b goes on in place of a'], r'\Alimit: .*\[\d+ openrouter/x\]', ("resets and min(resets) > time", "until > time")),
  'the same start': ({}, REPLY, None, ("fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)", "pass")),
  'the same ask': ({}, REPLY, None, ("self.marks * (len(self.marks) == 1)", "[]")),
  'copies at once': ({}, REPLY, None, ("self.shared * self.cold", "[] * self.cold")),
  'a copy': ({}, REPLY, None, ("in shared * shares + last[-1:]", "in last[-1:]")),
  'an image': ({}, REPLY, None, ("text[at:line.end()]", "text[at:line.start()]")),
  'an image of another kind': ({}, REPLY, None, ("'/9j/': 'jpeg'", "'/9j/': 'png'")),
  'many images': ({}, REPLY, None, ("total > 20 << 20", "total > 40 << 20")),
  'the same beginning': ({}, REPLY, None, ("['message']['content'][-1:] if begun", "[][-1:] if begun")),
  'the beginning behind a compaction': ({}, REPLY, None, ("else begins(ask['history'])\n", "else 0\n")),
  'the beginning while its own past is cached': ({}, REPLY, None, ("begun * accounts.cold(account['name'])", "begun")),
  'stands ready': ({'accounts': [A]}, None, None, ("taken(stands_for(words, account, env, session)) or ", "")),
  'a mark too many': ({}, REPLY, None, ("if shares and 'cache_control'", "if False and 'cache_control'")),
  'same bytes': ({}, REPLY, None, ("'#%s\\n%s' % (name,", "'#%s\\n%s %s' % (name, time.time(),")),
}


# Each fault that the providers before this one had, by its commit in furb-land or in pi-claude-session, with what shows that it is gone:
# cases of this file, what wire.py looks at, or the reason why it has no place here.
HISTORY = {
  'Claude Code was away while it updated itself (14722a78d, 6c820d9f2)': ['updated'],
  'the conversation that Claude Code keeps was lost, or cut at another place (f8c3bfe68, b202a69, 465b52d, b5b3142, bd93047)': ['same bytes', 'nothing is kept there: each ask brings the whole past'],
  'a login ended, or one process alone could not read it (741bfb4f1)': ['signed out', 'nobody signed in', 'signed in since', 'signed out elsewhere'],
  'the thoughts of the model were lost, or refused under another name of it (ef39f3781, 2a78dd58d, 648a9d9e3, 1c7248246)': ['thought', 'wire: thought'],
  'a request had more marks for the cache than Claude takes (e2ded4f32)': ['wire: cache'],
  'what stood before the newest message changed, so nothing came from the cache (db6bb9682, 0ed49a8d9, 3df4e60cc, 440cc2bee)': ['same bytes', 'wire: past'],
  'the email of the login moved with the newest message (f9981698d)': ['login'],
  'Claude Code answered for the model where a reply was cut (a40c65a65)': ['wire: words'],
  'a reply that was cut was not in the cost (7b452637b, 536a0959c, 16b4b3a76)': ['open: /cost counts whole replies alone'],
  'the list of the models was old, or two processes wrote it (52042774b, 9a52bb9e1)': ['no list is kept: kit.toml holds patterns, and Claude refuses what it does not have'],
  'the account with the later reset went first, or one with no cache (5886a1ecb, eee4a1f)': ['order'],
  'a large result was cut (181feb4)': ['wire: words'],
  'a tool ran that Claude had refused, or twice (5f8f08f)': ['wire: tools', 'Claude has no tool here'],
  'a request that was tried again counted twice in the context (4c1ee9d)': ['network', 'busy'],
  'an account had no money left, and the free ones were never tried': ['spend limit', 'no credits'],
  'the work stood still after the reset of a limit (eea019f)': ['limit', 'lifted', 'both limits', 'a reset that passed'],
  'a reply was charged to credits (eee4a1f)': ['credits'],
  'the cache was asked for an hour, which costs more (4a27b23)': ['wire: cache'],
  'Claude Code changed a heavy image the first time alone, so what stood behind it was written again': ['wire: past'],
  'a change of the system text joined two lines (2640cbf)': ['wire: system', 'it goes whole with each ask'],
  'a new release changed the model of an open conversation and wrote its whole cache again': ['a new release'],
  'the model was not known yet at the start (0d7c594)': ['kit.toml names it before any process runs'],
}


def order(source):
  """What is wrong with the account that a conversation takes, or nothing."""
  with tempfile.TemporaryDirectory() as folder:
    space = {'__name__': 'accounts'}
    exec(source, space)
    space['STATE'] = folder
    now, said = time.time(), [['user', 'one'], ['assistant', 'x'], ['user', 'two']]
    pick = lambda how, said=said: space['Accounts']('m', {'order': how, 'accounts': [A, B]}, 's', said)
    for name, resets in ('a', now + 9000), ('b', now + 60):
      space['save'](pick('list').path(name, 'limits.json'), json.dumps({'resets': resets, 'until': {}, 'why': ''}))
    one, two, new = pick('list', said[:1]), pick('list', said[:1]), lambda **_: None
    holds, two.patience, waited = one.first('a', new), 0.5, []
    for _ in range(2):  # two keys, and then another try
      begun = time.time()
      two.first('a', new)
      waited.append(time.time() - begun)
    holds(False)
    if not 0.4 < waited[0] < 0.9 or waited[1] > 0.3:
      return 'an ask waits %s s for the cache of another one, and its patience is 0.5 s in all' % waited
    if (pick('list').pick()['name'], pick('reset').pick()['name']) != ('a', 'b'):
      return 'a new conversation takes another account than its setting says'
    pick('list', said[:1]).held('a', None, 'm-1')
    if [(one.pick() and one.asked) for one in (pick('list'), pick('list', [['user', 'new']]))] != ['m-1', 'm']:
      return 'a conversation in the cache leaves its model, or a new one takes an old model'
    pick('reset', [['user', 'other']]).held('a')
    if pick('reset', [['user', 'other']]).pick()['name'] != 'a':
      return 'a conversation leaves the account that has it in its cache'
    pick('list').held('a', None, 'm-1')
    turned = space['Accounts']('m', {'order': 'list', 'accounts': [B, A]}, 's', said + [['assistant', 'y'], ['user', 'three']])
    if (turned.pick()['name'], turned.asked) != ('b', 'm'):
      return 'a new order of the accounts leaves an open conversation where it is'
    turned.park('b', 'at its limit', now + 60)
    turned.answers('b', now)
    if (turned.pick()['name'], turned.asked) != ('a', 'm-1'):
      return 'a conversation whose first account is full goes to none'
    turned.park('b', '', 0)
    for one in glob.glob(os.path.join(folder, 'held', '*')):
      os.utime(one, (now - 301, now - 301))
    if pick('reset', [['user', 'other']]).pick()['name'] != 'b':
      return 'a cache that has ended still holds the conversation'
    for name, resets in ('a', now + 9 * 86400), ('b', now + 5 * 86400):
      space['save'](pick('list').path(name, 'limits.json'), json.dumps({'resets': resets, 'until': {}, 'why': ''}))
    for days, want in (2, 'a'), (-2, 'b'), (7, 'b'):  # it ends before each week does, it is over, and it ends after the week of the other
      spare = time.strftime('%Y-%m-%d', time.localtime(now + days * 86400))
      if space['Accounts']('m', {'order': 'reset', 'accounts': [dict(A, free=spare), B]}, 's', [['user', 'fresh']]).pick()['name'] != want:
        return 'with a free reset of a that ends in %d days, %s does not answer first' % (days, want)


class Api(http.server.BaseHTTPRequestHandler):
  """What only Claude Code may ask with a token of a subscription, by the terms of Claude. The stand-in never asks it, so each request is one of furb itself."""
  asked = []

  def log_message(self, *_):
    pass

  def do_GET(self):
    self.asked.append(self.path)
    self.send_response(200)
    self.send_header('Content-Length', '0')
    self.end_headers()
  do_POST = do_GET


def payers(folder, program):
  """What is wrong with who is said to answer before anybody asks, or nothing."""
  older = os.path.join(folder, 'who/furb/claude/accounts/b/who.json')
  os.makedirs(os.path.dirname(older))
  with open(older, 'w') as file:
    file.write('{"at": 0}')  # of a build before, which reads it beside this one
  refused = os.path.join(folder, 'who/furb/claude/accounts/a/payer.json')
  os.makedirs(os.path.dirname(refused))
  Api.asked.clear()
  with open(os.path.join(folder, 'who/furb/claude/models.json'), 'w') as file:
    file.write('{"opus": {"claude-o-9": 1000000}, "haiku": {"claude-h-5": null}}')

  def told(accounts, **more):
    env = dict(os.environ, XDG_STATE_HOME=os.path.join(folder, 'who'), TOKEN_A='secret-a', TOKEN_B='secret-b', **more)
    said = json.dumps({'models': ['opus', 'haiku', 'claude-*'], 'settings': dict(SETTINGS, accounts=accounts, command=[sys.executable, os.path.abspath(__file__), 'play', 'pieces'])})
    got = json.loads(subprocess.run([sys.executable, program, 'who'], input=said, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True).stdout)
    has = [one.pop('has', None) for one in got.values()]
    if has != [{'claude-o-9': 1000000}, {'claude-h-5': None}, {'claude-o-9': 1000000, 'claude-h-5': None}]:
      raise ValueError('opus, haiku and all of Claude stand for %s' % has)
    return got['haiku'] == got['opus'] and got['opus']
  for accounts, more, who, why in ([], {}, PAYERS[0], None), ([A, B], {}, '%s, then %s' % PAYERS[1:3], None), ([A, B], {'TOKEN_A': ''}, PAYERS[2], None), ([A], {'TOKEN_A': 'old'}, None, 'refuses the token of a'), ([A], {'TOKEN_A': 'new'}, PAYERS[1], None), ([A], {'TOKEN_A': ''}, None, 'no token in env TOKEN_A'):
    env = dict(more)
    if 'old' in more.values():  # an ask met it
      with open(refused, 'w') as file:
        json.dump({'mark': hashlib.sha256(b'old').hexdigest()[:16], 'out': 'Claude refuses the token of a: say /claude_login a'}, file)
    got = told(accounts, **env) if not env else told_with(told, accounts, env)
    if not got or got['who'] != who or (why or '') not in (got['why'] or '') or bool(why) != bool(got['why']):
      return '%s answer as %s' % ([one['name'] for one in accounts], got)
  if Api.asked:
    return 'furb itself asks Claude for %s' % Api.asked
  return read(*os.path.split(older)) != '{"at": 0}' and 'the file of a build before was written over'


def loose(folder, program):
  """What is wrong with a key that stands in the environment and that nobody named, or nothing: money goes out with nobody asked only where no subscription ever was."""
  state, home = os.path.join(folder, 'loose/furb/claude/accounts'), os.path.join(folder, 'home/.claude')
  mark, known = os.path.join(state, 'API_key/loose.json'), os.path.join(state, 'login/limits.json')
  os.makedirs(home)

  def says(how, accounts=(), command=(sys.executable, os.path.abspath(__file__), 'play', 'signs')):
    env = dict({key: value for key, value in os.environ.items() if not key.startswith('CLAUDE')}, HOME=os.path.dirname(home), XDG_STATE_HOME=os.path.join(folder, 'loose'), ANTHROPIC_API_KEY='secret-key', TOKEN_K='secret-k')
    said = json.dumps({'models': ['opus'], 'settings': dict(SETTINGS, accounts=[*accounts], command=[*command])} if how == 'who' else dict(SETTINGS, accounts=[*accounts], command=[*command]))
    out = subprocess.run([sys.executable, program, how], input=said, env=env, stdout=subprocess.PIPE, universal_newlines=True).stdout
    return json.loads(out)['opus']['who'] if how == 'who' else out
  paid, offer = 'API key (billed by use)', 'API key: not used. .*/claude_accounts api key=ANTHROPIC_API_KEY'
  if says('who', command=['false']) == paid:
    return 'it is spent where nobody knows whether somebody is signed in'
  if (got := says('who')) != paid or not re.match(re.escape(paid) + ': each reply is paid.*\nIt stands in ANTHROPIC_API_KEY.*/claude_login', says('accounts')):
    return 'with nobody signed in %s answers: %s' % (got, says('accounts'))
  open(os.path.join(home, 'signed'), 'w').close()
  os.utime(mark, (1, 1))
  if (got := says('who')) != PAYERS[0] or not re.search(offer, says('accounts')):
    return 'beside a subscription %s answers: %s' % (got, says('accounts'))
  os.remove(os.path.join(home, 'signed'))
  os.makedirs(os.path.dirname(known), exist_ok=True)
  with open(known, 'w') as file:
    json.dump({'resets': 0, 'until': {}, 'why': ''}, file)
  if says('who') is not None or read('', mark) != '"offered"':
    return 'a login that ended lets it be spent'
  if says('who', [K]) != PAYERS[3] or os.path.exists(mark):
    return 'it is offered beside a key that he named'
  held = [os.path.join(at, name) for at, _, names in os.walk(os.path.join(folder, 'loose')) for name in names]
  return any('secret-' in read('', path) for path in held) and 'a file holds the key'


def enters(folder, program):
  """What is wrong with a sign-in, by the browser, by a code and by a wrong one, or nothing."""
  shows = ['https://claude.com/cai/oauth/authorize?code=true&client_id=x', 'your browser asks you to sign in']
  no = "That code wasn't accepted."
  for at, (how, code, want) in enumerate([('browser', '', (0, shows + ['a is signed in as ada@x.org'], '')), ('code', 'right#1', (0, shows + ['Claude looks at the code', 'a is signed in as ada@x.org'], '')),
      ('wrong', 'wrong', (1, shows + ['Claude looks at the code'], no)), ('none', '', (1, [], '/no/claude: No such file or directory. Install Claude Code, or name it in kits.claude.command'))]):
    here = os.path.join(folder, how)
    login, given = os.path.join(here, 'login'), os.path.join(here, 'claude.code')
    os.makedirs(here)
    with open(given, 'w') as file:
      file.write('of an older try')
    command = ['/no/claude'] if how == 'none' else [sys.executable, os.path.abspath(__file__), 'play', 'signs']
    child = subprocess.Popen([sys.executable, program, 'sign_in', 'a', given], env=dict(os.environ, XDG_STATE_HOME=os.path.join(here, 'state')), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    child.stdin.write(json.dumps({'command': command, 'account': {'name': 'a', 'folder': login}}))
    child.stdin.close()
    said = [child.stdout.readline().strip() for _ in shows if how != 'none']
    if how == 'browser':
      open(os.path.join(login, 'browser'), 'w').close()
    if code:
      with open(given + '.part', 'w') as file:
        file.write(code + '\n')
      os.replace(given + '.part', given)
    said += child.stdout.read().splitlines()
    got = child.wait(), said, child.stderr.read().strip()
    if got != want:
      return 'with %s it gives %s and not %s' % (how, got, want)
    if how == 'browser' and not os.path.exists(os.path.join(here, 'state/furb/claude/accounts/a/payer.json')):
      return 'nobody else reads that he signed in'


def left(folder, program):
  """What is wrong with what is said of each account, and with one that a person has tried again, or nothing."""
  state, now = os.path.join(folder, 'left'), time.time()
  hour = lambda at: time.strftime('%a %H:%M', time.localtime(at))
  known = {'a': {'resets': now + 9000, 'until': {'all': now + 900}, 'why': 'at its 5-hour limit until X', 'windows': {'five_hour': [1, now + 9000], 'seven_day': [0.25, now + 90000]}},
    'b': {'resets': now + 60, 'until': {'opus': now + 60}, 'why': 'at its limit', 'windows': {'five_hour': [0.9, now - 9]}}}
  for name, one in known.items():
    os.makedirs(os.path.join(state, 'furb/claude/accounts', name))
    with open(os.path.join(state, 'furb/claude/accounts', name, 'limits.json'), 'w') as file:
      json.dump(one, file)

  def says(order, *name):
    said = json.dumps(dict(SETTINGS, order=order, accounts=[A, dict(B, free=time.strftime('%Y-%m-%d', time.localtime(now + 5 * 86400))), {'name': 'c', 'token': {'env': 'NOT_SET'}}], command=['false']))
    env = dict(os.environ, XDG_STATE_HOME=state, TOKEN_A='secret-a', TOKEN_B='secret-b')
    return subprocess.run([sys.executable, program, 'accounts', *name], input=said, env=env, stdout=subprocess.PIPE, universal_newlines=True).stdout.splitlines()
  windows = '5 h 0%% left until %s; week 75%% left until %s' % (hour(now + 9000), hour(now + 90000))
  spare = time.localtime(now + 5 * 86400)
  a, b, c = 'at its 5-hour limit until X. It is tried again %s; ' % hour(now + 900), 'at its limit for opus. It is tried again %s; 5 h 100%% left; a free reset until %s' % (hour(now + 60), time.strftime('%a %d %b', spare)), 'c: no token in env NOT_SET'
  wants = [(('list',), [a + windows, b, c]), (('reset',), [c, b, a + windows]), (('list', 'a'), [windows, b, c]), (('list',), [windows, b, c])]
  for how, want in wants:
    got = [re.sub(r'^(a|b)( \([^)]*\))?: ', '', line) for line in says(*how)]
    if got != want:
      return '%s says %s and not %s' % (how, got, want)


def doors(source, **more):
  """The names of window.py, with what stands in for the doors of the window. A widget is a list of the rows that it shows."""
  bare = lambda *_: lambda part: part
  flat = lambda x: x if isinstance(x, str) else ''.join(map(flat, x[:1] if len(x) in (2, 3) and all(isinstance(one, str) for one in x) else x)) if x else ''
  space = dict(dict.fromkeys(('wrap', 'click', 'tip', 'wheel', 'on', 'known_as', 'complete'), bare), command=lambda part: part, state=lambda name, **first: types.SimpleNamespace(**first), functools=functools,
    types=types, re=re, json=json, time=types.SimpleNamespace(strftime=time.strftime, localtime=time.gmtime, strptime=time.strptime, mktime=calendar.timegm), dialogs=[], agents={}, again=lambda wait: None, calls={}, live={}, running=lambda: [],
    spent_ink=lambda share: '' if share is None or share < 0.75 else 'warn' if share < 0.95 else 'bad', view=types.SimpleNamespace(agent='main'), pieces=lambda x: [[x, '']] if isinstance(x, str) else [list(one) for one in x], sheet=lambda title, *rows, **_: [one for row in rows for one in (row if isinstance(row, list) else [row])],
    View=type('View', (), {'up': False, 'shown': classmethod(lambda kind: kind.up), 'open': classmethod(lambda kind: setattr(kind, 'up', True))}),
    icon=lambda name, ink='': (name + ' ', ink), text=lambda *said, lead='', right='', **_: [flat(lead) + flat(said) + (' |' + flat(right) if flat(right).strip() else '')],
    column=lambda *rows: [row for one in rows for row in (one if isinstance(one, list) else [one])])
  space.update(more)
  exec(source, space)
  return space


def keyed(accounts, **more):
  return {'keys': [{'key': 'kits.claude.' + key, 'value': value} for key, value in dict(more, accounts=[dict({'name': name}, **FREE.get(name, {})) for name in accounts]).items()]}


def feed(source):
  """What is wrong with the line that says why another account answers, or nothing."""
  calls = {}
  for row, (agent, told) in enumerate([('m', {'who': 'a (x)', 'passed': ''}), ('n', {'who': 'c', 'passed': ''}), ('m', {'who': 'a (x)', 'passed': ''}), ('m', {'who': 'b (y)', 'passed': 'a is at its limit'}),
      ('m', {'who': 'other'}), ('m', {'who': 'b', 'passed': 'a is at its limit'}), ('m', {'who': 'a (x)', 'passed': ''}), ('k', {'who': 'b', 'passed': 'a is shut'}), ('n', {'who': 'a (x)', 'passed': ''})]):
    calls[agent, row] = types.SimpleNamespace(agent=agent, name='reply%d' % (9 + row), kind='reply', words=['opus', row, []], value=['', 1, told])
  made = lambda order: doors(source, calls=calls, me=types.SimpleNamespace(config=keyed('ab', order=order)), text=lambda said, **_: said[0], column=lambda *rows: rows[1] if rows else 'nothing')
  rows = lambda space: [space['moved']('', types.SimpleNamespace(call=a, key=a.name)) for a in calls.values()]
  space = made('list')
  got = rows(space) + rows(made('reset'))
  free = lambda why: 'a is used from now on: it ' + why
  kept = types.SimpleNamespace(call=types.SimpleNamespace(words=['opus', 9, [['keep', '']]], kind='reply', value=None, agent='m', name='reply99'), key='reply99')
  if space['moved']('a program', kept) != 'nothing':
    return 'a past that is kept stands as a program'
  want = [row for again, first in (('is free again and comes first in your order', 'comes first in your order'), ('is free again and resets first', 'resets first'))
    for row in ('', '', '', 'b is used from now on: a is at its limit', '', '', free(again), 'b is used from now on: a is shut', free(first))]
  return got != want and 'the feed says %s and not %s' % (got, want)


FREE = {'g': {'free': '1970-01-12'}, 'c': {'free': '1970-01-11'}, 'k': {'key': {'env': 'X'}}}  # what he named beside a name: a free reset that ends today, one that is over, and a key
KNOWN = {  # what the files of an account hold, at 1e6: Monday 13:46
  'a': {'limits': {'resets': 1015200, 'until': {'all': 1000900}, 'why': 'at its limit until 18:00', 'windows': {'five_hour': [1, 1015200], 'seven_day': [0.25, 1090000]}}, 'payer': {'org': 'Acme'}},
  'b': {'payer': {'out': 'no token in file ~/b'}},
  'c': {'limits': {'resets': 1000009, 'until': {'opus': 1000060}, 'why': 'at its limit: You are out of credits', 'windows': {'five_hour': [0.62, 999999], 'seven_day': [0.85, 1080000]}}},
  'd': {}, 'e': {'limits': {'until': 5}}, 'k': {'payer': {'org': 'billed by use'}},
  'f': {'limits': {'resets': 0, 'until': {'all': 1080000}, 'why': 'shut by Claude: Your account is on hold. Appeal: https://x.y'}},
  'g': {'limits': {'resets': 1200000, 'until': {}, 'why': '', 'windows': {'seven_day': [0.5, 1200000]}}}, 'h': {'limits': {'resets': 1100000, 'until': {}, 'why': '', 'windows': {'seven_day': [0.5, 1100000]}}},
}
LEFT = ['     5 h   <bad ' + '━' * 14 + '><bad  100% used>  resets 18:00', '     week  ' + '━' * 4 + '─' * 10 + '  25% used  resets Tue 14:46']
SPENT = ['     5 h   ' + '─' * 14 + '   0% used  has reset', '     week  <warn ' + '━' * 12 + '>──<warn   85% used>  resets Tue 12:00', '     You are out of credits']
NEW, PAYS = '     Its limits show after its first reply.', '     Each reply is paid, and no subscription limits it.'
LISTS = [  # the accounts, their order, the model, who last used, more settings, and the rows without the head and the last one
  ('ab', 'list', 'opus/high', 'a (Acme)', {}, ['<warn a resets first, 18:00. Then the work continues by itself.>', '', '  1  a  Acme |  <bad limit reached, resets 18:00>   last used', *LEFT, '', '  2  b |  <bad signed out>', '     no token in file ~/b']),
  ('a', 'list', 'opus', None, {'fallback': 'other/x'}, ['<warn a resets first, 18:00. other/x is used until then.>', '', '  1  a  Acme |  <bad limit reached, resets 18:00>', *LEFT]),
  ('b', 'list', 'opus', None, {}, ['<warn Sign in to use them.>', '', '  1  b |  <bad signed out>', '     no token in file ~/b']),
  ('f', 'list', 'opus', None, {}, ['<warn Sign in to use them.>', '', '  1  f |  <bad shut by Claude>', '     Your account is on hold. Appeal: https://x.y']),
  ('ac', 'reset', 'sonnet', 'c', {}, ['', '  1  c |  <warn full for opus, next try 13:47>   <accent in use>', *SPENT, '', '  2  a  Acme |  <bad limit reached, resets 18:00>', *LEFT]),
  ('hg', 'reset', 'opus', None, {}, ['', '  1  g |  <accent next>', '     week  ' + '━' * 7 + '─' * 7 + '  50% used  resets Wed 21:20', '     <warn One free reset, to use before Mon 12 Jan>', '', '  2  h', '     week  ' + '━' * 7 + '─' * 7 + '  50% used  resets Tue 17:33']),
  ('dc', 'list', 'haiku', 'c', {}, ['', '  1  d |  <accent next>', NEW, '', '  2  c |  <warn full for opus, next try 13:47>   last used', *SPENT]),
  ('ka', 'reset', 'opus', None, {}, ['', '  1  a  Acme |  <bad limit reached, resets 18:00>', *LEFT, '', '  2  k  billed by use |  <accent next>', PAYS]),
  ('', 'reset', 'opus', None, {'loose': 'serves'}, ['', '  1  Claude |  <bad signed out>', '     enter to sign in, in your browser. Your subscription answers then', '', '  2  API key  billed by use |  <accent next>', PAYS]),
  ('', 'reset', 'opus', None, {'loose': 'offered'}, ['', '  1  Claude |  <accent next>', NEW, '', '  2  API key  billed by use |  <bad not used>', '     ANTHROPIC_API_KEY holds it. You pay each reply, so it answers only once you put it first']),
  ('cd', 'list', 'opus', 'other', {}, ['', '  1  c |  <bad full for opus, next try 13:47>', *SPENT, '', '  2  d |  <accent next>', NEW]),
]


def listed(source):
  """What is wrong with /claude_accounts of the window, or nothing."""
  def marked(x):
    if isinstance(x, str) or not x:
      return x or ''
    if isinstance(x, list):
      return ''.join(map(marked, x))
    return x[0].replace('━', '─') if x[1] == 'line' else '<%s %s>' % (x[1], x[0]) if x[0] and x[1] in ('bad', 'warn', 'accent') else x[0]

  def play(names, order, model='opus', last=None, high=40, ran=(), loose=None, **more):
    files = [('/x/%s/%s.json' % (name, part), json.dumps(known)) for name in names for part, known in KNOWN[name].items()] + [('/x/a/other.json', '{"wind')] + [('/x/API_key/loose.json', json.dumps(loose))] * bool(loose)
    space = doors(source, look=lambda **what: files, agents={'main': {'who': last, 'model': model}}, sent=[], notice=lambda *said: None, state=lambda name, **first: types.SimpleNamespace(**first, text=''),
      icon=lambda name, ink='': (name + ' ', ink), text=lambda *said, lead='', right=(), **_: [marked(lead) + ''.join(map(marked, said)) + ' |' * bool(marked(right).strip()) + marked(right).rstrip()],
      me=types.SimpleNamespace(now=1e6, width=70, height=high, offset=0, tip=None, config=keyed(names, order=order, **more)))
    space.update(send=lambda **said: space['sent'].append(said), calls={one.name: one for one in ran}, live={('main', one.name): one for one in ran})
    space['claude_accounts']()
    return space
  for names, order, model, last, more, want in LISTS:
    got = play(names, order, model, last, **more)['Accounts']().sheet()[:-1]  # the last row adds an account
    if got != want[not want[0]:] + ['']:
      return 'of %s it shows\n%s\nand not\n%s' % (names, '\n'.join(got), '\n'.join(want))
  space = play('acd', 'list', high=15)
  panel = space['Accounts']()
  for _ in range(5):
    panel.move(1)
  if 'Add an account' not in ''.join(panel.sheet()) or len(panel.sheet()) > 6:
    return 'the chosen row is not on a low screen: %s' % panel.sheet()
  panel.move(-1), panel.keys()[1][2](), space['claude_accounts']('a', '~/new.token')
  if space['sent'] != [{'command': '/claude_accounts d', 'to': 'main'}, {'command': '/claude_accounts a ~/new.token', 'to': 'main'}]:
    return 'a press says %s' % space['sent']
  space = play('', 'reset', loose='offered')
  space['puts']('API key')
  if space['sent'] != [{'command': '/claude_accounts api key=ANTHROPIC_API_KEY', 'to': 'main'}]:
    return 'a press on the key of his environment says %s' % space['sent']
  ran = lambda name, end=None, value=None: types.SimpleNamespace(agent='main', name='bash3', kind='bash', words=['python3 -B /k/claude.py sign_in %s "$TMPDIR/claude.code"' % name, '{}'], at=1e6 - 9, end=end, error=None, value=value, text='https://x.y\nyour browser asks you to sign in\n')
  signing = ['     Sign in on the page that opens in your browser.', '     <accent open the page again>   <accent enter the code from the page>']
  for name, end, want in ('b', None, ['  1  b |  <accent signing in>'] + signing), ('b', 1e6 - 1, ['  1  b |  <bad signed out>', '     Sign-in failed: the code is wrong']), ('b', 1e6 - 9000, ['  1  b |  <bad signed out>', '     no token in file ~/b']), ('new', None, ['  1  b |  <bad signed out>', '     no token in file ~/b', '', '  2  new |  <accent signing in>'] + signing):
    one = play('b', 'list', ran=[ran(name, end, end and [1, 'https://x.y\nthe code is wrong'])])
    got = one['Accounts']().sheet()[2:-1]
    if got != want + ['']:
      return 'while %s signs in it shows\n%s\nand not\n%s' % (name, '\n'.join(got), '\n'.join(want))
    pressed = one['puts']('b')
    hasattr(pressed, 'close') and pressed.close()  # it asks for a code, and nobody gives one here
    if end and one['sent'] != [{'command': '/claude_login b', 'to': 'main'}]:
      return 'a press on an account that is signed out says %s' % one['sent']


def offers(folder, program):
  """What is wrong with what the first screen says while every account is at its limit, or nothing."""
  state = os.path.join(folder, 'offers')
  for name in ('login', 'a'):
    os.makedirs(os.path.join(state, 'furb/claude/accounts', name))
    with open(os.path.join(state, 'furb/claude/accounts', name, 'limits.json'), 'w') as file:
      json.dump({'resets': 0, 'until': {'all': time.time() + 60}, 'why': 'at its 5-hour limit until X'}, file)
  for accounts, want in ([], 'Claude is at its 5-hour limit until X. Another account goes on at once: /claude_login NAME adds one'), ([A], 'a is at its 5-hour limit until X. /claude_accounts NAME tries one now'), ([A, B], None):
    said = json.dumps({'models': ['opus'], 'settings': dict(SETTINGS, accounts=accounts, command=[sys.executable, os.path.abspath(__file__), 'play', 'pieces'])})
    env = dict(os.environ, XDG_STATE_HOME=state, TOKEN_A='secret-a', TOKEN_B='secret-b')
    got = json.loads(subprocess.run([sys.executable, program, 'who'], input=said, env=env, stdout=subprocess.PIPE, universal_newlines=True).stdout)['opus']
    if bool(got['who']) == bool(want) or not re.fullmatch(want or '', got['why'] or ''):
      return '%s at their limits answer as %s' % ([one['name'] for one in accounts], got)


def told_with(told, accounts, env):
  """The same with another token in the environment."""
  names, was = [dict(one, token={'env': 'OTHER_' + one['name']}) if 'TOKEN_' + one['name'].upper() in env else one for one in accounts], dict(os.environ)
  os.environ['OTHER_a'] = env['TOKEN_A']
  try:
    got = told(names)
  finally:
    os.environ.clear()
    os.environ.update(was)
  if got and got['why']:
    got['why'] = got['why'].replace('OTHER_a', 'TOKEN_A')
  return got


def begins(folder, program, *words):
  env = dict(os.environ, PATH=folder + ':' + os.environ['PATH'], XDG_STATE_HOME=os.path.join(folder, 'state'), TOKEN_A='secret-a', TOKEN_B='secret-b', TOKEN_K='secret-k')
  return subprocess.Popen([sys.executable, program, *words], cwd=folder, env=env, start_new_session=True, universal_newlines=True,
    stdin=subprocess.PIPE if words else None, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def talk_on(folder, program, case):
  """What is wrong with a Claude Code that stands ready after a reply: the next ask takes it and starts none, one with another past or another effort starts its own, and it ends with who held it."""
  begun, first = lambda: [int(pid) for pid in read(folder, 'state/begun').split()], ['reply4', "x = 'two'\n"]

  def says(history, starts, word):
    out, err = ask(folder, program, case, history).communicate(timeout=20)
    if "x = '%s" % word not in out or '"done"' not in out:
      return 'after %s it says %s %s' % (history[-1], out, err[-300:])
    return len(begun()) != starts and 'after %s Claude Code was started %d times and not %d' % (history[-1], len(begun()), starts)

  def ready():
    before, child, ends = len(begun()), begins(folder, program, 'ready', folder), time.time() + 15
    child.stdin.write(first[1])
    child.stdin.close()
    # Its place can stand before the program in it has begun, and that one counts too.
    while not (glob.glob(os.path.join(folder, 'state/furb/claude/ready/*')) and len(begun()) > before) and child.poll() is None and time.time() < ends:
      time.sleep(0.02)
    return child
  bad = says(GROWN[:3], 1, 'two')
  held = ready()
  bad = bad or says([*GROWN[:3], first, ['tell5', 'three']], 2, 'three')
  bad = bad or stay([held.pid] if held.poll() is None else []) and held.poll() is None and 'who held it goes on'
  ask(folder, program, case, GROWN[:3]).communicate(timeout=20)
  held = ready()
  bad = bad or says([*GROWN[:3], ['reply4', 'z = 3'], ['tell5', 'other']], 5, 'other')
  os.killpg(held.pid, signal.SIGTERM)
  held.wait()
  bad = bad or says([*GROWN[:3], first, ['tell5', 'later']], 6, 'later')
  return bad or stay(begun()) and 'a Claude Code still runs'


def ask(folder, program, case, history):
  """Start the program on a case, as the daemon does: in a folder and a process group of its own."""
  os.makedirs(folder, exist_ok=True)
  settings = dict(SETTINGS, accounts=[], command=[sys.executable, os.path.abspath(__file__), 'play', case])
  settings.update(CASES[case][0])
  if case == 'updated':  # Claude Code takes its program away for a moment while it updates itself
    link = os.path.join(folder, 'claude')
    settings['command'] = [link, os.path.abspath(__file__), 'play', case]
    os.makedirs(os.path.join(folder, 'state/furb/claude'))
    with open(os.path.join(folder, 'state/furb/claude/models.json'), 'w') as file:
      file.write('{"haiku": {"claude-x-0": 200000}}')

    def back():
      if os.path.isdir(folder):
        with open(os.open(link, os.O_WRONLY | os.O_CREAT, 0o755), 'w') as file:  # npm puts this in its place first, with no line that names a shell
          file.write('echo "Error: claude native binary not installed." >&2\nexit 126\n')
        time.sleep(4)
        os.path.isdir(folder) and [os.remove(link), os.symlink(sys.executable, link)]
    threading.Timer(8, back).start()
  if case == 'another file that is gone':
    os.symlink('gone/err', os.path.join(folder, 'claude.err'))
    os.makedirs(os.path.join(folder, 'state/furb/claude'))
    with open(os.path.join(folder, 'state/furb/claude/models.json'), 'w') as file:
      file.write('{"haiku": {"claude-x-0": 200000}}')  # Claude Code answered here before, so one that is gone would be said to be away

    def comes():
      while os.path.isdir(folder) and not os.path.exists(os.path.join(folder, 'last.jsonl')):
        time.sleep(0.05)
      time.sleep(1)  # the first try met it by now, and the next one comes after two seconds
      os.path.isdir(folder) and os.mkdir(os.path.join(folder, 'gone'))
    threading.Thread(target=comes, daemon=True).start()
  if case == 'a keychain that asks':
    with open(os.open(os.path.join(folder, 'security'), os.O_WRONLY | os.O_CREAT, 0o700), 'w') as file:
      file.write('#!/bin/sh\nsleep 2\necho secret-a\n')
  if case == 'limits of another build':
    os.makedirs(os.path.join(folder, 'state/furb/claude/accounts/a'))
    with open(os.path.join(folder, 'state/furb/claude/accounts/a/limits.json'), 'w') as file:
      file.write('{"until": 7}')
  part = os.path.join(folder, 'ask.json.new')  # another ask of the case can read it at this moment
  with open(part, 'w') as file:
    json.dump({'model': 'haiku', 'effort': 'low', 'system': 'You write Python.', 'history': history, 'same': 0, 'agent': 'root', 'settings': settings}, file)
  os.replace(part, os.path.join(folder, 'ask.json'))
  if 'image' in case and not os.path.exists(os.path.join(folder, 'state', 'furb', 'images')):
    os.makedirs(os.path.join(folder, 'state', 'furb', 'images'))
    for name, size in zip(NAMES, (1, 750001, 750002, 750003)):
      with open(os.path.join(folder, 'state', 'furb', 'images', name), 'wb') as file:
        file.write((b'\xff\xd8\xff' if case == 'an image of another kind' else IMAGE) * size)  # one that was made smaller after it had its name
  return begins(folder, program)


def alive(pid):
  try:
    os.kill(pid, 0)
    return True
  except OSError:
    return False


def stay(pids, most=5):
  """Those that still run so many seconds later, and it ends them: one that was killed a moment ago is there until the system takes it away, on a busy machine for long."""
  ends = time.time() + most
  while time.time() < ends and any(map(alive, pids)):
    time.sleep(0.05)
  return [pid for pid in pids if alive(pid) and not os.kill(pid, signal.SIGKILL)]


def read(folder, name):
  with open(os.path.join(folder, name)) as file:
    return file.read()


def unmarked(said):
  """What Claude reads. A mark for the cache is no part of it, and moves on with each ask."""
  return json.loads(json.dumps(said), object_hook=lambda one: {key: value for key, value in one.items() if key != 'cache_control'})


def hear(child):
  """The lines of a program as they come, and the thread that ends with them."""
  lines = []
  thread = threading.Thread(target=lambda: [lines.append(line) for line in child.stdout], daemon=True)
  thread.start()
  return lines, thread


def alike(folder, program, case):
  """What is wrong when two agents begin alike and the first gets no answer, or the mark by which the second waits for it goes."""
  starts, ends = lambda: len(read(folder, 'starts').split()) if os.path.exists(os.path.join(folder, 'starts')) else 0, time.time() + 30
  one = ask(folder, program, case, GROWN[:1])
  while not starts() and time.time() < ends:
    time.sleep(0.02)
  two = ask(folder, program, case, GROWN[:1])
  if case == 'a mark that goes':
    two.stdout.readline()  # it waits by now
    for mark in glob.glob(os.path.join(folder, 'state/furb/claude/held/*')):
      os.remove(mark)
    open(os.path.join(folder, 'go'), 'w').close()
    outs = [child.communicate(timeout=20) for child in (one, two)]
    return ('No such file' in str(outs) or not all('"done"' in out for out, _ in outs)) and 'an ask whose mark is gone says %s' % outs[1][0]
  heard, ends = [hear(child)[0] for child in (one, two)], time.time() + 25
  while not (starts() > 1 and all('no answer since' in ''.join(lines[-1:]) for lines in heard)) and time.time() < ends:
    time.sleep(0.02)
  asked, last = starts(), [json.loads(lines[-1]) if lines else {'waits': ''} for lines in map(list, heard)]
  for child in one, two:
    os.killpg(child.pid, signal.SIGKILL)
    child.wait()
  told = {(line.get('down'), re.sub(r' It is asked.*', '', line['waits'])) for line in last}
  return (asked != 2 or len(told) != 1 or not re.match('Claude has given no answer since ', last[0]['waits'])) and '%d of two asked Claude, and they say %s' % (asked, last)


def wrong(folder, program, case):
  """What is wrong in a case, or nothing."""
  _, lines, cause, _ = CASES[case]
  if case in ('nobody answers', 'a mark that goes'):
    return alike(folder, program, case)
  if case == 'stands ready':
    return talk_on(folder, program, case)
  if case == 'old thoughts':  # they are looked at once an hour, and not after each reply
    at = os.path.join(folder, 'state/furb/claude')
    os.makedirs(os.path.join(at, 'thoughts'))
    old, swept = os.path.join(at, 'thoughts', 'old'), os.path.join(at, 'swept')
    for path in old, swept:
      with open(path, 'w'):
        pass
    os.utime(old, (1, 1))
    for since, stands in (0, True), (7200, False):
      os.utime(swept, (time.time() - since,) * 2)
      ask(folder, program, case, GROWN[:3]).communicate(timeout=20)
      if os.path.exists(old) != stands:
        return 'an old thought %s, %d s after the last look' % ('is gone' if stands else 'still stands', since)
    return None
  if case == 'lifted':  # another ask of the person finds that the limit was lifted before its reset
    def lifts(known=os.path.join(folder, 'state/furb/claude/accounts/a/limits.json'), ends=time.time() + 30):
      while time.time() < ends and not (os.path.exists(known) and '"all"' in read(folder, known)):
        time.sleep(0.05)  # on a busy machine the limit is told seconds after the start
      time.sleep(0.5)
      os.path.exists(known) and os.remove(known)
    threading.Thread(target=lifts, daemon=True).start()
  asked = time.time()
  child = ask(folder, program, case, {'login': GROWN[:1], 'a torn file': GROWN[:1], 'heads': HEADS, 'an image': SEEN, 'an image of another kind': SEEN, 'a thought behind an image': SEEN, 'many images': MANY, 'a mark too many': COPIED}.get(case, GROWN[:3]))
  if case == 'stop':
    while not os.path.exists(os.path.join(folder, 'starts')) or not read(folder, 'starts').endswith('\n'):
      time.sleep(0.02)
    os.killpg(child.pid, signal.SIGTERM)
    child.wait()
    return stay([int(read(folder, 'starts').split()[0][1:])]) and 'Claude Code still runs after the stop'
  if case == 'the last words':
    said = any(json.loads(line).get('text') == '\n' for line in child.stdout)
    late = os.path.exists(os.path.join(folder, 'ended'))
    child.stdout.read(), child.wait()
    return (not said or late) and 'the last statement waits for the end of Claude Code'
  try:
    out, err = child.communicate(timeout=60 if case == 'nobody signed in' else 20)  # its waits alone are 14 s
  except subprocess.TimeoutExpired:
    with contextlib.suppress(PermissionError):  # macOS says so of one that ended right now
      os.killpg(child.pid, signal.SIGKILL)
    out, err = child.communicate()
  got, err = [json.loads(line) for line in out.splitlines()], re.sub(r'(?m)^note: .*\n', '', err)
  spent, got = [one['spent'] for one in got if 'spent' in one], [one for one in got if 'spent' not in one]
  if any(dict(one, who=None) != dict(SHORT['done'], plan=one['plan'], who=None) for one in spent) or case == 'pieces' and not spent:
    return 'a reply that is stopped would count %s' % spent
  if any(one['done'].pop('who', None) not in PAYERS for one in got if 'done' in one):
    return 'nobody reads who paid for the reply'
  passed = [one['done'].pop('passed', None) for one in got if 'done' in one]
  if passed and passed != ([' '.join(re.search(r'(\w), which (is .*)', got[0]['waits']).groups())] if 'goes on in place' in got[0].get('waits', '') else ['']):
    return 'the reply says of the accounts before its own: %s' % passed
  versions = [one['done'].pop('version', None) for one in got if 'done' in one]
  if case == 'pieces' and (versions, json.loads(read(folder, 'state/furb/claude/models.json'))) != (['claude-x-1'], {'haiku': {'claude-x-1': 200000}}):
    return 'the reply says that %s gave it, and the list has %s' % (versions, read(folder, 'state/furb/claude/models.json'))
  left = [one['done'].pop('limits', None) for one in got if 'done' in one]
  if None in left or case == 'what is left' and left != [{'five_hour': [0.25, 2000000000]}]:
    return 'the reply says of the limits: %s' % left
  if case.startswith('a long reply'):  # it takes longer than Claude keeps its past, so that is read again beside it, and all of it counts
    done, pids, sent = got[-1].get('done', {}), [int(one[1:]) for one in read(folder, 'starts').split()], read(folder, 'sent').split()
    left = stay(pids)
    if len(pids) != (4 if case == 'a long reply' else 1) or len(set(sent)) != 1:
      return 'its past went out %d times, in %d forms' % (len(pids), len(set(sent)))
    if left:
      return '%d that kept the past still run' % len(left)
    if case == 'a long reply':
      mark = max(os.path.getmtime(one) for one in glob.glob(os.path.join(folder, 'state/furb/claude/held/*')))
      kept, later, usd = done.pop('kept', None), done['keeps'] - 300, done['usd']
      if kept != 323 or not 2 <= later < 15 or abs(usd - 0.25 * (1 + 323 / 191.5)) > 0.001 or time.time() - mark < 0.5:
        return 'what kept the past counts as %s, for %s s more and %s dollars' % (kept, later, usd)
      done.update(keeps=300, usd=0.25)
  for one in got:  # the past is kept from the moment when it was asked for, and what an ask waited before that comes on top
    if 'done' in one and one['done']['keeps']:
      later, one['done']['keeps'] = one['done']['keeps'] - 300, 300
      if not (2 if case == 'busy' else 0) <= later <= time.time() - asked + 1:
        return 'its past is kept %s s longer than from its start on' % later
  if case == 'one signed out':  # and a may be asked again before b has said that it is full
    got = [one for one in got if 'a goes on in place of b' not in one.get('waits', '')]
  if case == 'hang':  # on a busy machine the second start is silent too
    got = [one for n, one in enumerate(got) if not n or 'nothing for 1 seconds' not in one.get('waits', '')]
  fits = lambda want, one: re.search(want, one.get('waits', '')) if isinstance(want, str) else want == one
  same = len(got) == len(lines) and all(map(fits, lines, got))
  if not same or child.returncode != (1 if cause else 0) or not re.search(cause or r'\A\Z', err) or cause and err.count('\n') > 2:
    return 'exit %s, lines %s, stderr %s' % (child.returncode, got, err[-300:])
  if any('tries' in one and 'try %d comes at ' % (one['tries'] + 1) not in one['waits'] or ('tries' in one) != ('Nothing is lost' in one.get('waits', '')) for one in got):
    return 'a wait does not say which try comes: %s' % got
  if case == 'no secret':
    held = [os.path.join(at, name) for at, _, names in os.walk(folder) for name in names]
    return any('secret-' in text for text in [out, err] + [read('', path) for path in held]) and 'a file or a line holds a token'
  if case in ('signed out', 'signed in since'):  # the list and the first screen read it there
    known = json.loads(read(folder, 'state/furb/claude/accounts/a/payer.json'))
    return ('Claude refuses the token of a: say /claude_login a' == known.get('out')) != (case == 'signed out') and 'of the token of a others read %s' % known
  if 'shut' in case:  # more asks of an account that Claude shut only add to what it holds against it
    before = read(folder, 'starts').split()
    out, err = ask(folder, program, case, GROWN[:3]).communicate(timeout=20)
    more = read(folder, 'starts').split()[len(before):]
    return [one[0] for one in more] != ['b'] * (case == 'shut') and 'the next ask goes to %s' % more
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
  if case.startswith('kept'):  # an agent at rest: the same bytes again, up to the first word, and by nobody but the account that has them in its cache
    state = os.path.join(folder, 'state', 'furb', 'claude', 'held')
    sends = lambda: re.sub('"sessionId": "[^"]*"', '', read(folder, 'past.jsonl')) + read(folder, 'last.jsonl')  # Claude reads no name of a session
    asked = sends()
    mark = max((os.path.join(state, name) for name in os.listdir(state)), key=os.path.getsize)
    if case == 'kept by its account alone':
      os.remove(mark)
    elif case == 'kept by no full account':  # its limit is over by the clock, and nobody knows yet whether it is
      limits = os.path.join(os.path.dirname(state), 'accounts', json.loads(read('', mark))['name'], 'limits.json')
      os.makedirs(os.path.dirname(limits), exist_ok=True)
      with open(limits, 'w') as file:
        json.dump({'resets': 0, 'until': {'all': 1}, 'why': 'at its limit'}, file)
    else:
      os.utime(mark, (1, 1))
    os.remove(os.path.join(folder, 'starts'))
    out, err = ask(folder, program, case, GROWN[:3] + [['keep', '']]).communicate(timeout=20)
    got = [one for one in map(json.loads, out.splitlines()) if 'waits' not in one]
    if case != 'kept':
      return (os.path.exists(os.path.join(folder, 'starts')) or got[0]['done']['keeps']) and 'a past that no account holds is asked: %s' % got
    if [one.get('done') for one in got] != [dict(SHORT['done'], window=200000)] or sends() != asked:
      return 'a past at rest is kept by %s, %s' % (got, err[-300:])
    return time.time() - os.path.getmtime(mark) > 60 and 'nobody learns that the past is kept'
  if case == 'thought':
    for history, same in (GROWN, True), ([['past', 'in short']] + GROWN[2:], False), (GROWN, True):
      ask(folder, program, case, history).communicate(timeout=8)
      last = [json.loads(line)['message'] for line in read(folder, 'past.jsonl').splitlines()][-1]
      if (last['content'][0] == THOUGHT and last['model'] == 'claude-x-1') != same:
        return 'the thought of the reply before stands as %s' % last
  if case == 'a thought behind an image':
    image = os.path.join(folder, 'state', 'furb', 'images', NAMES[0])
    for there in True, False, True:
      if there != os.path.exists(image):
        os.replace(*(image + '.away', image) if there else (image, image + '.away'))
      ask(folder, program, case, SEEN + GROWN[3:]).communicate(timeout=8)
      last = [json.loads(line)['message'] for line in read(folder, 'past.jsonl').splitlines()][-1]
      if (last['content'][0] == THOUGHT) != there:
        return 'with the image %s, the thought behind it stands as %s' % ('there' if there else 'gone', last)
    return None
  if case == 'login':
    ask(folder, program, case, GROWN[:3]).communicate(timeout=8)
    return 'userEmail' not in read(folder, 'past.jsonl').split('\n')[0] and 'the words of the login do not stand at the start'
  if case == 'heads':
    text = json.loads(read(folder, 'last.jsonl'))['message']['content'][0]['text']
    return '\n #@ada\n# two' not in text and 'a line of a file reads as what a person says'
  if case == 'a copy':  # what copies share is marked in their first ask, and stands there as the same block for good
    copy = [['ask1', 'one'], ['created', 'You are b'], ['ask9', 'two']]
    ask(folder, program, case, copy).communicate(timeout=8)
    first = json.loads(read(folder, 'last.jsonl'))['message']['content']
    ask(folder, program, case, copy + [['reply2', 'x = 1'], ['ask10', 'three']]).communicate(timeout=8)
    after = json.loads(read(folder, 'past.jsonl').splitlines()[0])['message']['content']
    return ([one['text'] for one in first] != ['#ask1\none\n\n', '#created\nYou are b\n\n#ask9\ntwo'] or not all('cache_control' in one for one in first)
      or unmarked(after) != unmarked(first)) and 'a copy says %s, and later %s' % (first, after)
  if case in ('the same start', 'the same ask', 'copies at once'):  # two at once: the second begins once the first has its first words, and then nobody waits
    if case == 'the same start':  # and else the text of the system stands in the cache already
      shutil.rmtree(os.path.join(folder, 'state'))
    os.remove(os.path.join(folder, 'times'))
    children, ends = [], time.time() + 25
    for name in 'bc':
      children.append(ask(folder, program, case, GROWN[:1] + [['created', 'You are %s' % name]] * (case == 'copies at once')))
      while case == 'copies at once' and not os.path.exists(os.path.join(folder, 'times')) and time.time() < ends:
        time.sleep(0.02)  # both read one file, and the second writes another ask there
    heard = [hear(child) for child in children]
    begun = lambda: len(read(folder, 'times').split()) if os.path.exists(os.path.join(folder, 'times')) else 0
    while (not begun() or begun() < 2 and 'Another agent begins' not in str(heard)) and time.time() < ends:
      time.sleep(0.02)
    time.sleep(0.5)  # who says that it waits also does
    asked = begun()
    open(os.path.join(folder, 'go'), 'w').close()
    [thread.join(20) for _, thread in heard]
    return (asked, begun()) != (1, 2) and '%d of two asks wrote the same start before its first words, and %d in all' % (asked, begun())
  if case == 'a limit that is over':  # one ask tries the account, and each other one names the time of its own try
    known = os.path.join(folder, 'state/furb/claude/accounts/a/limits.json')
    os.makedirs(os.path.dirname(known), exist_ok=True)
    for opens in -5, 20:  # also when it opens before that try
      now = time.time()
      with open(known, 'w') as file:
        json.dump({'resets': 0, 'until': {'all': now - 5}, 'opens': {'all': now + opens}, 'why': 'at its 5-hour limit until X', 'asked': now, 'tried': now}, file)
      child = ask(folder, program, case, GROWN[:3])
      late = threading.Timer(15, lambda: child.poll() is None and os.killpg(child.pid, signal.SIGKILL))
      late.start()
      told = next((json.loads(line) for line in child.stdout if '"until"' in line), {})
      late.cancel()
      child.poll() is None and os.killpg(child.pid, signal.SIGKILL)
      child.communicate()
      if (told.get('until') or 0) < now + 59:
        return 'an ask names a time at which nobody asks: %s' % told
  if case.startswith('a full account'):  # four agents wait, and he lifts the limit by hand
    known, starts = os.path.join(folder, 'state/furb/claude/accounts/a/limits.json'), lambda: len(read(folder, 'starts').split())
    def since():
      with open(known + '.new', 'w') as file:
        json.dump({'resets': 0, 'until': {'all': time.time() + 1700}, 'opens': {'all': time.time() + 90000}, 'why': 'at its 5-hour limit until X', 'asked': time.time() - 61}, file)
      os.replace(known + '.new', known)
    since()
    before, children = starts(), [ask(folder, program, case, GROWN[:3]) for _ in range(4)]
    heard = [[] for _ in children]
    def hears(child, lines):
      for line in child.stdout:
        lines.append(line)
    def comes(holds, most):  # what a busy machine takes four seconds for counts as nothing here
      ends = time.time() + most
      while not holds() and time.time() < ends:
        time.sleep(0.02)
    readers = [threading.Thread(target=hears, args=pair, daemon=True) for pair in zip(children, heard)]
    for reader in readers:
      reader.start()
    full = lambda: sum('at its 5-hour limit' in ''.join(lines) for lines in heard)
    looked = lambda: starts() - before + full()
    comes(lambda: looked() >= 4, 40)  # each one asks Claude or says that it waits. One that does neither waits for the cache of the first, as if the account were free
    tried, silent = starts() - before, 4 - looked()
    open(os.path.join(folder, 'come'), 'w').close()
    comes(lambda: full() == 4, 10 if tried == 1 else 0)
    open(os.path.join(folder, 'lifted'), 'w').close()
    since()
    comes(lambda: all(child.poll() is not None for child in children), 25 if tried == 1 else 0)
    for child, reader in zip(children, readers):
      if child.poll() is None:
        os.killpg(child.pid, signal.SIGKILL)
      child.wait()
      reader.join(5)
    told = [''.join(lines) for lines in heard]
    if silent > 0 or tried != 1 or [out.count('"done"') for out in told] != [1] * 4 or starts() - before != 5:
      return 'of four agents at a full account %d said nothing, and they asked %d times, then %d more, and heard %s' % (silent, tried, starts() - before - tried, told)
    return max(out.count('at its 5-hour limit') for out in told) > 2 and 'the limit is told again and again: %s' % told
  if case == 'a new release':
    ask(folder, program, case, GROWN).communicate(timeout=8)
    return read(folder, 'models').split() != ['haiku', 'claude-x-1'] and 'the models that were asked are %s' % read(folder, 'models').split()
  if 'image' in case:
    content = json.loads(read(folder, 'last.jsonl'))['message']['content']
    if case == 'an image of another kind':
      kinds = [one['source']['media_type'] for one in content if one['type'] == 'image']
      return kinds != ['image/jpeg'] * 2 and 'a JPEG under a name that ends with png goes out as %s' % kinds
    shown = [hashlib.sha256(base64.b64decode(one['source']['data'])).hexdigest() + '.png' for one in content if one['type'] == 'image']
    text = [one.get('text') for one in content]
    if case == 'many images':
      return shown != NAMES[3:] and 'the images %s are shown' % [NAMES.index(name) for name in shown]
    first, _, rest = SEEN[2][1].partition(']')
    at = rest.index(')') + 1
    want = ['#bash3\n%s]' % first, None, rest[:at], None, rest[at:]]  # one within a line stands at its place too
    return (shown != NAMES[:1] * 2 or text != want or 'cache_control' not in content[-1]) and 'the message is %s' % content
  if case == 'a mark too many':
    content = json.loads(read(folder, 'last.jsonl'))['message']['content']
    return ['cache_control' in one for one in content] != [False, True] and 'the second try sends %s' % content
  if case.startswith('the beginning'):  # a stand-in of the cache: it keeps what stood before each mark, and a request reads the longest that it has
    kept, seen = set(), []
    short = SETUP + [['past', 'in short'], ['reply9', 'w = 4'], ['bash10', 'six']]
    for history in SETUP + [['ask6', 'four']], short, short + [['reply11', 'z = 3'], ['bash12', 'five']]:
      ask(folder, program, case, history).communicate(timeout=20)
      rows = [json.loads(line)['message'] for line in read(folder, 'past.jsonl').splitlines()] + [json.loads(read(folder, 'last.jsonl'))['message']]
      texts, marked = [json.dumps(unmarked(row)) for row in rows], [at for at, row in enumerate(rows) if 'cache_control' in json.dumps(row)]
      seen.append((max([n for n in range(1, len(rows) + 1) if ''.join(texts[:n]) in kept] or [0]), marked))
      kept |= {''.join(texts[:at + 1]) for at in marked}
    return seen != [(0, [2, 4]), (3, [2, 6]), (7, [8])] and 'of its messages each ask reads so many from the cache, and marks these: %s' % seen
  if case == 'the same beginning':  # agents that begin alike share all before their last message, and no later ask needs the mark
    for history, want in (BEGUN, [2, 4]), (GROWN, [4]):
      ask(folder, program, case, history).communicate(timeout=8)
      rows = [json.loads(line)['message'] for line in read(folder, 'past.jsonl').splitlines()] + [json.loads(read(folder, 'last.jsonl'))['message']]
      marked = [at for at, row in enumerate(rows) if 'cache_control' in json.dumps(row)]
      if marked != want:
        return 'the messages %s of %d are marked, and not %s' % (marked, len(rows), want)
    return None
  if case == 'same bytes':
    before = [json.loads(line)['message'] for line in read(folder, 'past.jsonl').splitlines()]
    ask(folder, program, case, GROWN).communicate(timeout=8)
    after = [json.loads(line)['message'] for line in read(folder, 'past.jsonl').splitlines()]
    return (unmarked(after[:len(before)]) != unmarked(before) or len(after) != 4) and 'the past changed'


FEET = [  # the share used of each window of a and of b, whether the week of a was reset since, what stands there already, and what the foot then says
  ((0.12, 0.01), (0.1, 0.1), False, [], ''),
  ((0.12, 0.85), (0.1, 0.1), False, [], 'a 85%  resets Tue 00:16'),
  ((0.12, 0.85), (0.1, 0.1), False, [('3 agents work', 'dim')], '3 agents work   a 85%  resets Tue 00:16'),
  ((0.12, 0.85), (0.1, 0.1), True, [], ''),
  ((1.0, 0.1), (0.1, 0.3), False, [], ''),  # b answers alone, and the side tells of a
  ((1.0, 0.1), (0.1, 1.0), False, [], 'full until 18:36'),
]


def foot(source):
  """What is wrong with what the foot of the window says of the limits, or nothing."""
  for a, b, reset, stood, want in FEET:
    ends = [1015200 + 2160, 1036800 + 960]
    kept = {'~/s/accounts/%s/limits.json' % name: json.dumps({'windows': dict(zip(('five_hour', 'seven_day'), zip(used, [ends[0], 900000] if reset and name == 'a' else ends)))}) for name, used in (('a', a), ('b', b))}
    kept['~/s/accounts/a/payer.json'] = '{"windo'  # cut by `most`
    space = doors(source, look=lambda **what: list(kept.items()), me=types.SimpleNamespace(now=1e6, width=66, beside=False, offset=0, config=keyed('ab', order='list')))
    got = ''.join(one[0] for one in space['limits'](stood) or [])
    if got != want:
      return 'at %s and %s the foot says %r and not %r' % (a, b, got, want)
    space['me'].beside = True
    if space['limits'](stood) is not stood:
      return 'the foot tells the limits that the side beside it tells'


def side(source):
  """What is wrong with the rows of the accounts in the side, or nothing: the limit that ends first, and a free reset before the time when a full one opens. It is Monday 12 January 13:46."""
  used = {'a': (0.2, 0.1), 'b': (0.99, 0.1), 'c': (0.1, 0.99), 'd': (0.3, 0.5)}
  free = {'a': '1970-01-31', 'b': '1970-01-13', 'c': '1970-01-02'}
  kept = {'~/s/accounts/%s/limits.json' % name: json.dumps({'windows': {'five_hour': [five, 1017360], 'seven_day': [week, 1037760]}}) for name, (five, week) in used.items()}
  config = {'order': 'list', 'accounts': [dict({'name': name}, **({'free': free[name]} if name in free else {})) for name in [*used, 'new', 'out']]}
  kept['~/s/accounts/out/payer.json'] = '{"out": "say /claude_login out"}'  # who has to sign in first is no account that nobody used
  space = doors(source, look=lambda **what: list(kept.items()), me=types.SimpleNamespace(now=1e6, width=160, beside=True, offset=0, config={'keys': [{'key': 'kits.claude.' + key, 'value': value} for key, value in config.items()]}))
  other = ('Codex', '', '5h', 0.1, '')
  for wide, says in (36, 'resets Tue 00:16'), (30, 'Tue 00:16'):  # its share stands whole beside it
    want = [other, ('a', 'free reset', '5h', 0.2, 'accounts a'), ('b', 'reset by 13 Jan', '5h', 0.99, 'accounts b'), ('c', says, 'week', 0.99, 'accounts c'), ('d', says, 'week', 0.5, 'accounts d'), ('new', '', '', None, 'accounts new')]
    got = space['shares']([other], wide)
    if got != want:
      return 'the side shows %r and not %r' % (got, want)
  for name, want in ('d', '5 h 30%, resets 18:36   week 50%, resets Tue 00:16'), ('new', 'how much of each limit is used'):
    got = space['door'](name)[0][0]
    if got != want:
      return 'the tip of %s says %r and not %r' % (name, got, want)


def window(shown):
  """What is wrong with what window.py shows, each part with its planted faults. `try.py window` plays these alone, in under a second."""
  failed = []
  bad = foot(shown)
  bad and failed.append('foot: ' + bad)
  for old, new in ('(0 if ends < me.now else share, ends)', '(share, ends)'), ('if spent_ink(share) and', 'if 1 and'), ('    except ValueError: continue', '    except KeyError: continue'), ('min(opens)', 'max(opens)'), ('if not after and opens', 'if False'), ('* bool(below and told)', '* False'), (' or me.beside', ''):
    try:
      seen = old in shown and foot(shown.replace(old, new))
    except ValueError:
      seen = True
    seen or failed.append('foot: the planted fault %r was not seen' % new)
  for old, new in ('', ''), ('free if a.spare > me.now else f"resets', 'f"resets'), ('<= wide else at', '<= 99 else at'), ('and not a.state and not a.key', 'and not a.key'), ('if not a.windows and', 'if False and'), ('if a.spare < me.now + 3 * 86400 else "free reset"', 'if True else ""'), ('max(known)', 'min(known)'), ('[*(below or []), *made]', 'made'), ('(("five_hour", "5 h"), ("seven_day", "week"))', '(("seven_day", "week"),)'):
    bad = (not old or old in shown) and side(shown.replace(old, new) if old else shown)
    if bool(bad) != bool(old):
      failed.append('the side: %s' % (bad or 'the planted fault %r was not seen' % new))
  for old, new in (('', ''), ('min(bar, max(share > 0, round(bar * share)))', 'bar'), ('if last in free and given("order") != "list" else', 'if last in free else'), ('key=lambda a: a.lost)', 'key=lambda a: 0)'), ('min(a.resets, a.spare) if a.spare > me.now else a.resets', 'a.resets'), ('* (a.spare > me.now)', '* bool(a.spare)'),
      (' or who.get("out"))', ')'), ('while own.first < here and', 'while False and'), ('used", spent_ink(share) or "dim")', 'used", "dim")'), ('float("inf") if a.key else ', ''), ('if loose == "serves": those[0].free', 'if False: those[0].free'), ('"/claude_accounts api key=ANTHROPIC_API_KEY" if name == "API key" else ', ''), ('if of in ("all", model)', 'if of == "all"'), ('0 if ends < me.now else share', 'share')):
    try:
      bad = (not old or old in shown) and listed(shown.replace(old, new) if old else shown)
    except Exception as no:
      bad = not old and '%s: %s' % (type(no).__name__, no)
    if bool(bad) != bool(old):
      failed.append('the list: %s' % (bad or 'the planted fault %r was not seen' % new))
  for old, new in ('', ''), ('[[["keep", ""]]]', '0'), ('name == was or ', ''), ('c.agent == a.agent and ', ''), (' and row(c) < row(a)', ''), ('told["passed"]) if "passed" in told', 'told.get("passed", "")) if told'), (' or not why and not was', ''), ('* (f"{name} is " in passed)', '* 1'), ('if given("order") == "list" else "resets', 'if True else "resets'):
    bad = (not old or old in shown) and feed(shown.replace(old, new) if old else shown)
    if bool(bad) != bool(old):
      failed.append('feed: %s' % (bad or 'the planted fault %r was not seen' % new))
  return failed


FIRSTS = [  # what stands in settings.json, more of the environment, and the model that furb begins with
  ({'model': 'opus', 'effortLevel': 'low', 'modelSettings': {'claude-opus-5-6': {'effortLevel': 'high'}, 'claude-opus-4-8': {'effortLevel': 'max'}, 'claude-sonnet-5-5': {'effortLevel': 'medium'}}}, {}, 'opus/high'),
  ({'model': 'opus', 'effortLevel': 'low', 'modelSettings': {'claude-opus-10-1': {}, 'claude-opus-5-6': {'effortLevel': 'high'}}}, {}, 'opus'),
  ({'model': 'claude-sonnet-5-5[1m]', 'modelSettings': {'claude-sonnet-5-5': {'effortLevel': 'medium'}}}, {}, 'claude-sonnet-5-5/medium'),
  ({'model': 'opus[1m]', 'effortLevel': 'low'}, {}, 'opus/low'),
  ({'model': 'opus'}, {'ANTHROPIC_MODEL': 'haiku'}, 'haiku'),
  ({'model': 'opusplan'}, {}, 'sonnet'),
  ({'model': 'strata-local', 'effortLevel': 'low'}, {}, None),
  ({'theme': 'dark'}, {}, None),
  (None, {}, None),
]


def firsts(folder, program):
  """What is wrong with the model of the first start, or nothing. It is what a person set in Claude Code, and when he last used that."""
  for n, (said, more, want) in enumerate(FIRSTS):
    home = os.path.join(folder, 'home%d' % n)
    os.mkdir(home)
    for name, text in ('settings.json', '{"half' if said is None else json.dumps(said)), ('history.jsonl', ''):
      with open(os.path.join(home, name), 'w') as file:
        file.write(text)
    os.utime(os.path.join(home, 'settings.json'), (1000, 1000))
    os.utime(os.path.join(home, 'history.jsonl'), (2000, 2000))
    env = dict({name: value for name, value in os.environ.items() if name != 'ANTHROPIC_MODEL'}, CLAUDE_CONFIG_DIR=home, **more)
    ask = lambda: json.loads(subprocess.run([sys.executable, program, 'first'], stdin=subprocess.DEVNULL, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True).stdout or '{}')
    if ask() != {'model': want, 'at': 2000, 'of': 'Claude Code'}:
      return '%s gives %s' % (said, ask())
  env['CLAUDE_CONFIG_DIR'] = os.path.join(folder, 'none')
  if ask() is not None:
    return 'with no Claude Code it gives %s' % ask()


PARTS = {  # what no single ask shows: what plays it, and its planted faults
  'order': (lambda folder, program: order(read(folder, 'accounts.py')), (("if self.settings['order'] == 'reset':\n", 'if False:\n'), ('else len(names), default', 'else 0, default'), (" if self.settings['order'] == 'reset' and 'key'", " if 'key'"), ('touched(mark) < KEEPS', 'touched(mark) < 9000'), ("if known.get('asked', 0) < began:", 'if True:'), ('min(resets, free) if free > time.time() else resets', 'resets'), ('min(resets, free) if free > time.time() else resets', 'min(resets, free or resets)'), ('self.patience = max(0, until - time.time())', 'pass'))),
  'who answers': (payers, (("if one == name or", "if one != name or"), ("fnmatch.fnmatch(version, name)", "False"), ("    new = self.of(account['name'])\n", "    new = self.of(account['name'])\n    __import__('urllib.request').request.urlopen(os.environ['ANTHROPIC_BASE_URL'])\n"), ('one is not first)', 'one is first)'), ("if 'out' in known:", 'if False:'), ("if known.get('mark') != new['mark']:", "if 'mark' not in known:"))),
  'a sign-in': (enters, (("os.path.exists(given) and os.remove(given)  #", 'None  #'), ("STEERS.sub('', b''.join(said).decode(errors='replace'))\n      address", "b''.join(said).decode(errors='replace')\n      address"), ('  tidy(lambda: accounts.who(account))  #', '  None  #'), ('    sys.exit(re.sub(', '    print(re.sub('))),
  'a key that nobody named': (loose, (("get('loggedIn') is False", "get('loggedIn') is not True"), (" and not load(self.path('login', 'limits.json'))", ''), ('touched(path) < 600', 'touched(path) < 9e9'), ("if self.loose == 'serves':", 'if False:'), ("or any('key' in one for one in self.all)", ''))),
  'the first screen': (offers, (('if first is None:', 'if False:'), ("if ask['settings']['accounts'] else", 'if True else'))),
  'the first model': (firsts, (("or one.startswith('claude-%s-' % name)", ''), ('[int(part) for part in re.findall(r\'\\d+\', one)]', 'one'), ("os.environ.get('ANTHROPIC_MODEL') or ", ''), ('if name and each is not None:', 'if False:'), ("max(used), 'of'", "min(used), 'of'"), ("{'opusplan': 'sonnet'}", '{}'), ("re.sub(r'\\[\\w+\\]$', '', ", 'str('))),
  'accounts': (left, (("until=dict.fromkeys(known['until'], 0), ", ''), ("if self.settings['order'] == 'reset' else lambda", "if False else lambda"), ('* (ends > time.time())', ''), ("' for ' + ' and '.join(shut)", "''"), ('yet\']) + free)', 'yet\']))'))),
}
MORE = {  # further planted faults of a case
  'stands ready': (("made.update(file.read()", "(file.read()"), ("        line.recv(1)  #", "        time.sleep(60)  #")),
  'a limit that is over': (('max(known, self.until(name))', '(known if known > time.time() else self.until(name))'),),
  'signed out': (("passed=accounts.passed,", "passed=accounts.pick() and accounts.passed,"),),
  'pieces': (("save(path, json.dumps(dict(kept, **{model: one})))", "save(path, '{}')"), ('version=version, ', '')),  # which version answered
  'a long reply': (("self.child and self.child.kill()", "pass"), ("      self.since = at\n", ""), ("self.read.append(got)", "pass"), ("done['usd'] *=", "done['usd'] +="), ('0.05 if', '0.1 if')),
}


def main():
  os.environ.pop('ANTHROPIC_API_KEY', None)  # that of who plays this
  server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Api)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  os.environ['ANTHROPIC_BASE_URL'] = 'http://127.0.0.1:%d' % server.server_port
  sources, failed, only = {name: read(HERE, name) for name in ('claude.py', 'accounts.py')}, [], sys.argv[1:]
  names = [*CASES, *PARTS, 'window']
  for old, new in LONG:
    file = next((file for file, text in sources.items() if old in text), None) or sys.exit('nothing holds %r any more' % old)
    sources[file] = sources[file].replace(old, new)
  if set(only) - set(names):
    sys.exit('no case %s. The names are: %s' % (', '.join(sorted(set(only) - set(names))), ', '.join(names)))

  def played(name, old='', new=''):
    """What is wrong with a case or a part, also with a planted fault: nothing when the sources lack what it takes the place of."""
    if old and not any(old in text for text in sources.values()):
      return None
    folder = tempfile.mkdtemp()
    try:
      for file, text in sources.items():
        with open(os.path.join(folder, file), 'w') as out:
          text = text.replace(old, new) if old else text
          out.write(text.replace(*SOON) if name.startswith('a long reply') else text)
      program = os.path.join(folder, 'claude.py')
      return PARTS[name][0](folder, program) if name in PARTS else wrong(os.path.join(folder, 'played'), program, name)
    except ValueError as no:
      return str(no)
    finally:  # a program that a planted fault left can still write there
      ends = time.time() + 5
      while shutil.rmtree(folder, ignore_errors=True) or os.path.exists(folder) and time.time() < ends:
        time.sleep(0.05)

  def judged(name, *fault):
    bad = played(name, *fault)
    if bool(bad) != bool(fault):
      failed.append('%s: %s' % (name, bad or 'the planted fault %r was not seen' % (fault,)))

  only = only or names
  with ThreadPoolExecutor(16) as pool:
    cases = [name for name in only if name in CASES]
    [*pool.map(lambda one: judged(*one), [one for name in cases for one in ((name,), (name, *CASES[name][3]), *((name, *fault) for fault in MORE.get(name, ())))])]
  Api.asked and failed.append('furb itself asks Claude for %s' % set(Api.asked))
  for name in only:
    for fault in ((), *PARTS[name][1]) if name in PARTS else ():
      judged(name, *fault)
  if 'window' in only:
    failed += window(read(HERE, 'window.py'))
  here = not sys.argv[1:] and shutil.which('claude')
  if not sys.argv[1:]:
    known = set(CASES) | {'order'} | {'wire: ' + name for name in ('words', 'thought', 'file', 'cache', 'tools', 'system', 'past')}
    failed += ['%s: nothing shows that it is gone' % fault for fault, shows in HISTORY.items() if not known & set(shows) and ' ' not in shows[0]]
    failed += ['%s: there is no %s' % (fault, one) for fault, shows in HISTORY.items() for one in shows if one.startswith('wire: ') and one not in known]
  if here:
    sys.path.insert(0, HERE)
    sys.dont_write_bytecode = True
    import wire
    failed += wire.check()
  print('%d of %d cases and parts%s, each with its planted faults, %d wrong' % (len(only), len(names), ' and the Claude Code of this machine' if here else '', len(failed)), *failed, sep='\n')
  sys.exit(bool(failed))


if __name__ == '__main__':
  if sys.argv[-1] == 'status':
    print(json.dumps(LOGIN if 'signs' not in sys.argv or os.path.exists(os.path.join(signed_at(), 'signed')) else {'loggedIn': False}))
  elif sys.argv[-2:] == ['auth', 'login']:
    signs_in()
  else:
    play(sys.argv[2]) if sys.argv[1:2] == ['play'] else main()
