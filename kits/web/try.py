#!/usr/bin/env python3
"""try.py: is a page read and a search made as they should? A server on this machine stands in place of the web, and each case has a planted fault."""
# /// script
# [tool.furb.web]
# when = "change"
# reads = ["kits/web"]
# ///
import http.server, json, os, re, subprocess, sys, tempfile, threading
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = '''<html><head><title>The page</title><style>p { color: red }</style><script>var x = "<p>hidden</p>"</script></head><body><nav>menu</nav>
<h2 id="a">One   <code>two</code><a href="#a">\u00b6</a></h2><p>A <a href="next?x=1">link
here</a> &amp; <b>bold</b><br>new line<p>second &eacute;
<ul><li>one<ul><li>deep</li></ul></li><li>two</li></ul><ol><li>first<li> <p>second</p></li><li></li></ol>
<pre><code>def f():
    return "a  b"

</code></pre><table><tr><th>k</th><th>v</th></tr><tr><td><p>a</p></td><td>1</td></tr></table></body></html>'''
WANT = '''# The page

## One `two`

A [link here]({at}/next?x=1) & **bold**
new line

second é

- one
  - deep
- two

1. first
2. second

```
def f():
    return "a  b"
```

| k | v |
| --- | --- |
| a | 1 |
'''
MAIN = '<title>Doc</title><header>top</header><div>menu <div role="main"><div><h1>Body</h1></div><p>said</p></div> side</div><p>foot'
LENT = {'results': [{'url': 'x', 'title': 'Lent', 'acquired_at': '2026-01-02T00:00:00Z', 'full_content': 'words of another'}]}
WALL, LOANS = 'http://docs.example.com/', 'Read by 127.0.0.1 on 2026-01-02, since %s.\n\n# Lent\n\nwords of another'  # the stand-in is the proxy of each name
SAID = 'Read by 127.0.0.1, since %s.\n\n# Second\n\nwhat is said\nto its end\n'
FOUND = 'Title: Y\nURL: https://y.z\nPublished: 2026-02-03T00:00:00Z\nAuthor: a\nHighlights:\nfound second\n\n---\n\nTitle: Z\nURL: https://z.z\nHighlights:\nthird'
RESULTS = {'results': [{'url': 'https://x.y', 'title': 'X', 'publish_date': '2026-01-02', 'excerpts': ['what it says ' * 200]}]}
# Each case: the words, the exit, what stdout and stderr hold, and a fault as (old, new).
CASES = {
  'html': (['page', '{at}/html'], 0, WANT, None, ("SKIPPED = {'script', ", "SKIPPED = {")),
  'link': (['page', '{at}/moved'], 0, '({at}/deep/next?x=1)', None, ("return answer.geturl(),", "return url,")),
  'for good': (['page', '{at}/kept'], 0, '({at}/deep/next?x=1)', None, ("return self.http_error_302(", "return None and self.http_error_302(")),
  'table': (['page', '{at}/html'], 0, '| --- | --- |\n| a | 1 |', None, ("if self.rows == 1:", "if self.rows == 9:")),
  'item': (['page', '{at}/html'], 0, '\n1. first\n2. second\n', None, ("if not (self.out and MARK.fullmatch(self.out[-1])):", "if True:")),
  'code': (['page', '{at}/html'], 0, '\n    return "a  b"\n', None, ("self.put(data if self.pre else", "self.put(data if False else")),
  'text': (['page', '{at}/text'], 0, 'a  <b>\n', None, ("if 'html' in kind", "if 'text' in kind")),
  'charset': (['page', '{at}/latin'], 0, 'caf\u00e9', None, ("charset or", "None and")),
  'image': (['page', '{at}/png'], 1, None, 'no text but image/png.*curl', ("if kind and not TEXTS", "if False and not TEXTS")),
  'large': (['page', '{at}/large'], 1, None, 'larger than', ("if len(body) > MOST:", "if False:")),
  'missing': (['page', '{at}/none'], 1, None, 'answers 404', ("answers %s %s'", "says no %.0s%.0s'")),
  'empty': (['page', '{at}/empty'], 1, None, 'a program of the page writes it', ("if made.empty():", "if False:")),
  'main': (['page', '{at}/main'], 0, '# Doc\n\n# Body\n\nsaid\n\n# Around the page\n\ntop\n\nmenu\n\nside\n\nfoot\n', None, ("or has.get('role') == 'main'", "")),
  'markdown': (['page', '{at}/both'], 0, '# From Markdown\n[a]({at}/b) [c](//d/e)', None, ("'text/markdown, text/html", "'text/html")),
  'no markdown': (['page', '{at}/picky'], 0, 'Body', None, ("if no.code not in (404, 406):", "if True:")),
  'wall': (['page', WALL + 'wall'], 0, LOANS % 'the site answers 403 to a program', None, ("SHUT = (403,", "SHUT = (0,")),
  'drawn': (['page', WALL + 'empty?v=1'], 0, LOANS % 'the page holds no text of its own: a program of the page writes it in a browser', None, ("raise Unread('the page", "raise ValueError('the page")),
  'plain': (['page', '{at}/plain'], 0, 'plain words', None, ("r'text/|json", "r'crates/text/|json")),
  'person': (['page', WALL + 'person'], 0, LOANS % 'the site lets in no program and asks for a person', None, ("if walled(said):", "if False:")),
  'person at home': (['page', '{at}/person'], 1, None, 'asks for a person', ("if walled(said):", "if False:")),
  'thin': (['page', WALL + 'thin'], 0, LOANS % 'the page holds little text of its own', None, ("thin(said):", "False:")),
  'thin at home': (['page', '{at}/thin'], 0, 'A few words', None, ("text of its own', said)", "text of its own')")),
  'longer': (['page', WALL + 'longer'], 0, '# Longer', None, ("max(lent(shared, why), text, key=len)", "lent(shared, why)")),
  'second': (['page', WALL + 'lost/again/wall'], 0, SAID % 'the site answers 403 to a program', None, ("else (first, second)", "else (first,)")),
  'two walls': (['page', WALL + 'walled/again/wall'], 0, SAID % 'the site answers 403 to a program', None, ("and not walled(text)", "")),
  'video': (['page', 'http://www.youtube.com/watch?v=again'], 0, SAID % 'it is a video', None, ("for read in (second, first) if", "for read in (first, second) if")),
  'dropped': (['page', WALL + 'dropped'], 0, LOANS % 'the site gives a program no answer', None, ("  except OSError as no:\n    why", "  except KeyError as no:\n    why")),
  'pdf': (['page', WALL + 'pdf'], 0, LOANS % 'it is no text but application/pdf', None, ("Unread if kind ==", "ValueError if kind ==")),
  'gone': (['page', WALL + 'none'], 1, None, 'answers 404', ("    if no.code not in SHUT:\n      raise\n", "")),
  'alone': (['page', WALL + 'wall', '--alone'], 1, None, 'answers 403', ("if not alone and public", "if public")),
  'a key': (['page', WALL + 'wall?access_token=1'], 1, None, 'answers 403', ("return any(OWN", "return False and any(OWN")),
  'a key behind it': (['page', WALL + 'wall#json=5fA1,Kq3'], 0, LOANS % 'the site answers 403 to a program', None, ("else url.partition('#')[0]", "else url")),
  'a key in the way': (['page', WALL + 'reset/token/SECRET/wall'], 1, None, 'answers 403', ("any(BEFORE", "False and any(BEFORE")),
  'a key that was made': (['page', WALL + 'd/1aB2cD3eF4gH5iJ6kL7/wall'], 1, None, 'answers 403', ("> 3", "> 99")),
  'a key in a way of the page': (['page', WALL + 'wall#/open?token=1'], 1, None, 'answers 403', ("'&' + more", "''")),
  'no key': (['page', WALL + 'docs/keys/how-to-begin/api-keys/Begin/wall'], 0, LOANS % 'the site answers 403 to a program', None, ("BEFORE.fullmatch(one)", "BEFORE.search(one)")),
  'a way of the page': (['page', WALL + 'wall#/docs/lost'], 1, None, 'answers 403', ("url if re.search('#!?/', url) else ", "")),
  'at home': (['page', '{at}/wall'], 1, None, 'answers 403', ("    return False\n", "    return True\n")),
  'of a network': (['page', 'http://wiki.corp/wall'], 1, None, 'answers 403', ("|corp|", "|")),
  'no loan': (['page', WALL + 'lost/wall'], 1, None, 'answers 403', ("    except (OSError, ValueError, KeyError, IndexError):\n      continue", "    except OSError:\n      continue")),
  'search': (['search', 'what'], 0, '## X\nhttps://x.y, 2026-01-02\n\nwhat it says', None, ("text[:EXCERPT]", "text[:0]")),
  'refused': (['search', 'nothing'], 1, None, 'too many.*second server.*too many', ("or result.get('isError')", "")),
  'search again': (['search', 'limited'], 0, '## Y\nhttps://y.z, 2026-02-03\n\nAuthor: a\nHighlights:\nfound second\n\n## Z\nhttps://z.z\n\nHighlights:\nthird', None, ("  if not told:\n    try:", "  if False:\n    try:")),
  'nothing found': (['search', 'neither'], 0, 'Try other words', None, ("Try other words", "It is so")),
}


class Web(http.server.BaseHTTPRequestHandler):
  def log_message(self, *_):
    pass

  def give(self, body, kind, status=200, **heads):
    self.send_response(status)
    for name, value in dict(heads, **{'Content-Type': kind, 'Content-Length': str(len(body))}).items():
      self.send_header(name, value)
    self.end_headers()
    try:
      self.wfile.write(body)
    except OSError:
      pass  # it read enough

  def do_GET(self):
    if self.path in ('/moved', '/kept'):
      return self.give(b'', 'text/plain', 302 if self.path == '/moved' else 308, Location='/deep/html')
    pages = {'html': (HTML.encode(), 'text/html; charset=utf-8'), 'text': (b'a  <b>\n', 'text/plain'), 'latin': ('caf\u00e9'.encode('latin-1'), 'text/plain; charset=latin-1'),
      'png': (b'\x89PNG', 'image/png'), 'large': (b'a' * (11 << 20), 'text/plain'), 'empty': (b'<title>It</title><div id=root></div><script>go()</script>', 'text/html'),
      'main': (MAIN.encode(), 'text/html'), 'plain': (b'plain words', 'text/plain'), 'person': (b'<title>Client Challenge</title><p>A part of this site could not load', 'text/html'),
      'thin': (b'<title>T</title><script>go()</script><p>A few words <a href="/a">and a link</a>', 'text/html'),
      'longer': (b'<title>Longer</title><script>go()</script>' + b'<p><a href="/a">a link</a>' * 30, 'text/html'), 'pdf': (b'%PDF', 'application/pdf')}
    name = self.path.split('?')[0].split('/')[-1]
    wants = self.headers['Accept']
    if name == 'both':
      return self.give(b'# From Markdown\n[a](/b) [c](//d/e)', 'text/markdown') if wants.startswith('text/markdown') else self.give(b'<p>x', 'text/html')
    if name == 'dropped':
      return self.connection.close()
    if name == 'picky' and 'markdown' not in wants:
      name = 'main'
    if name == 'wall':
      return self.give(b'no', 'text/html', 403)
    self.give(*pages[name]) if name in pages else self.give(b'no', 'text/plain', 404)

  def do_POST(self):
    asked = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
    given = asked['params']['arguments']
    tool, about = asked['params']['name'], given.get('objective') or given.get('query') or given['urls'][0]
    bad = about == 'nothing' or '#json' in about or about == 'limited' and tool == 'web_search' or tool == 'web_fetch_exa' and 'again' not in about
    if tool == 'web_fetch_exa':
      text = '# Second\nURL: x\n\n# Second\n\nwhat is said\n[Showing characters 0 to 20. Call web_fetch_exa with this URL and offset=20 to read more.]' if not given['offset'] else '# Second\nURL: x\n\n\nto its end'
    elif tool == 'web_search_exa':
      text = 'No results' if about == 'neither' else FOUND
    else:
      text = json.dumps((RESULTS if about != 'neither' else {'results': []}) if tool == 'web_search' else {'results': []} if 'lost' in about else dict(results=[dict(LENT['results'][0], full_content='Access denied')]) if 'walled' in about else LENT)
    said = {'result': {'isError': bad, 'content': [{'type': 'text', 'text': 'too many' if bad else text}]}}
    self.give(b'event: message\ndata: ' + json.dumps(said).encode() + b'\n\n', 'text/event-stream')


def wrong(program, case, at):
  words, code, out, err, _ = CASES[case]
  got = subprocess.run([sys.executable, '-B', program] + [word.format(at=at) for word in words], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=dict(os.environ, FURB_SEARCH=at, FURB_SECOND=at, http_proxy=at, no_proxy='127.0.0.1'), timeout=60)
  said, why = got.stdout.decode(), got.stderr.decode()
  good = got.returncode == code and (out is None or out.replace('{at}', at) in said) and (err is None or re.search(err, why)) and 'Traceback' not in why
  return not good and 'exit %s, %r, %r' % (got.returncode, said[:900], why[-300:])


def names(source):
  """A name that leads into the network of the person is told to no other server, whatever it looks like."""
  space = {'__name__': 'web'}
  exec(compile(source, 'web.py', 'exec'), space)
  space['urllib'].request.getproxies, real = dict, space['urllib'].request.getproxies
  space['socket'].getaddrinfo, looks = lambda name, _: [(0, 0, 0, '', ({'wiki.example.com': '10.0.0.7', 'far.example.com': '93.184.216.34'}[name], 443))], space['socket'].getaddrinfo
  try:
    return [name for name, open_ in (('wiki', False), ('far', True)) if space['public']('https://%s.example.com/a' % name) != open_]
  finally:
    space['urllib'].request.getproxies, space['socket'].getaddrinfo = real, looks


def main():
  server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Web)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  at, failed = 'http://127.0.0.1:%d' % server.server_port, []
  with open(os.path.join(HERE, 'web.py')) as file:
    source = file.read()

  def both(case):
    old, new = CASES[case][4]
    with tempfile.TemporaryDirectory() as folder:
      fault = os.path.join(folder, 'web.py')
      with open(fault, 'w') as file:
        file.write(source.replace(old, new))
      return case, wrong(os.path.join(HERE, 'web.py'), case, at), old in source and wrong(fault, case, at)

  with ThreadPoolExecutor(6) as pool:
    for case, bad, seen in pool.map(both, CASES):
      bad and failed.append('%s: %s' % (case, bad))
      seen or failed.append('%s: the planted fault was not seen' % case)
  with open(os.path.join(HERE, 'kit.toml')) as file:
    if not re.search('(?m)^default = true', file.read()):
      failed.append('the kit is off at the first start')
  for plant in '', 'is_global':
    bad = names(source.replace(plant, 'is_loopback') if plant else source)
    if bool(bad) != bool(plant):
      failed.append('names: %s' % (bad or 'the planted fault was not seen'))
  print('%d cases, each with a planted fault, %d wrong' % (len(CASES), len(failed)), *failed, sep='\n')
  sys.exit(bool(failed))


if __name__ == '__main__':
  main()
