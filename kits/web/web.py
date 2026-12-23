#!/usr/bin/env python3
"""web.py page URL | web.py search QUERY: prints a page as Markdown, or what a search found. A fault goes to stderr, with exit 1.

A search asks the server of Parallel for agents, which takes no key: https://parallel.ai/customer-terms."""
import html.parser, json, os, re, sys, urllib.error, urllib.parse, urllib.request

SEARCH = os.environ.get('FURB_SEARCH') or 'https://search.parallel.ai/mcp'
AGENT = 'Mozilla/5.0 (compatible; furb; +https://github.com/uael/furb)'
MOST = 10 << 20  # bytes of a page
EXCERPT = 1500  # characters of one result
TEXTS = re.compile(r'text/|json|xml|javascript|yaml|toml')
SKIPPED = {'script', 'style', 'noscript', 'template', 'svg', 'iframe', 'canvas', 'nav'}
BLOCKS = {'p', 'div', 'section', 'article', 'main', 'header', 'footer', 'aside', 'ul', 'ol', 'dl', 'dt', 'dd', 'table', 'figure', 'figcaption', 'form', 'blockquote', 'details', 'summary', 'hr'}
MARK = re.compile(r'\n\0*(-|\d+\.) ')
MARKS = {'strong': '**', 'b': '**', 'em': '*', 'i': '*', 'del': '~~'}


class Markdown(html.parser.HTMLParser):
  """The text of a page of HTML. A tag that a page never closes costs no text after it."""

  def __init__(self, url):
    super().__init__()
    self.url, self.out, self.skipped, self.pre, self.lists, self.links, self.rows, self.cells = url, [], [], False, [], [], 0, None

  def put(self, text):
    self.out.append(text)

  def gap(self):
    """Begin a new block, but not between the mark of an item and its first words."""
    if not (self.out and MARK.fullmatch(self.out[-1])):
      self.put('\n\n')

  def handle_starttag(self, tag, attrs):
    has = dict(attrs)
    if tag in SKIPPED:
      self.skipped.append(tag)
    if self.skipped:
      return
    if tag == 'title':
      self.put('\n\n# ')
    elif re.fullmatch('h[1-6]', tag):
      self.put('\n\n' + '#' * int(tag[1]) + ' ')
    elif tag == 'pre':
      self.pre = True
      self.put('\n\n```\n')
    elif tag == 'code' and not self.pre:
      self.put('`')
    elif tag == 'br':
      self.put('\n')
    elif tag in ('ul', 'ol'):
      self.lists.append(0 if tag == 'ol' else None)
      self.put('' if len(self.lists) > 1 else '\n\n')
    elif tag == 'li':
      if self.lists and self.lists[-1] is not None:
        self.lists[-1] += 1
      mark = '%d.' % self.lists[-1] if self.lists and self.lists[-1] is not None else '-'
      self.put('\n' + '\0' * max(0, len(self.lists) - 1) + mark + ' ')
    elif tag == 'tr':
      self.cells = 0
      self.put('\n| ')
    elif tag == 'img' and has.get('alt'):
      self.put('![%s](%s)' % (has['alt'], urllib.parse.urljoin(self.url, has.get('src') or '')))
    elif tag == 'a':
      self.links.append((len(self.out), has.get('href')))
    elif tag in MARKS:
      self.put(MARKS[tag])
    elif tag in BLOCKS and self.cells is None:
      self.rows = 0 if tag == 'table' else self.rows
      self.gap()

  def handle_startendtag(self, tag, attrs):
    if tag not in SKIPPED:
      self.handle_starttag(tag, attrs)

  def handle_endtag(self, tag):
    if tag in self.skipped:
      del self.skipped[self.skipped.index(tag):]
      return
    if self.skipped:
      return
    if tag == 'pre':
      self.pre = False
      self.out[-1] = self.out[-1].rstrip('\n')
      self.put('\n```\n\n')
    elif tag == 'code' and not self.pre:
      self.put('`')
    elif tag in ('ul', 'ol') and self.lists:
      self.lists.pop()
      self.put('' if self.lists else '\n\n')
    elif tag in ('td', 'th') and self.cells is not None:
      self.cells += 1
      self.put(' | ')
    elif tag == 'tr' and self.cells is not None:
      self.rows += 1
      if self.rows == 1:
        self.put('\n|' + ' --- |' * self.cells)
      self.cells = None
    elif tag == 'a' and self.links:
      at, href = self.links.pop()
      text = ''.join(self.out[at:])
      if text == '\u00b6':  # the sign with which a page links to its own heading
        del self.out[at:]
      elif href and text.strip() and not href.startswith(('javascript:', '#')):
        self.out[at:] = ['[%s](%s)' % (' '.join(text.split()), urllib.parse.urljoin(self.url, href))]
    elif tag in MARKS:
      self.put(MARKS[tag])
    elif tag == 'title' or re.fullmatch('h[1-6]', tag) or tag in BLOCKS and self.cells is None:
      self.gap()

  def handle_data(self, data):
    if not self.skipped and (self.pre or data.strip() or not (self.out and MARK.fullmatch(self.out[-1]))):
      self.put(data if self.pre else re.sub(r'\s+', ' ', data))

  def text(self):
    lines, fenced = [], False
    for line in ''.join(self.out).split('\n'):
      fenced ^= line == '```'
      line = line.rstrip() if fenced else line.strip(' ').rstrip().replace('\0', '  ')
      if re.fullmatch(r'\s*(-|\d+\.|\|)', line):
        continue
      if line.strip('# ') or fenced or line == '```' or lines and lines[-1]:
        lines.append(line if fenced or line.strip('# ') else '')
    return '\n'.join(lines).strip('\n') + '\n'


class Follow(urllib.request.HTTPRedirectHandler):
  """The Python 3.9 of macOS knows no 308, which moves a page as 307 does, but for good."""
  def http_error_308(self, req, fp, code, msg, headers):
    return self.http_error_302(req, fp, 307, msg, headers)


def ask(url, data=None, kinds='text/html, text/markdown;q=0.9, text/plain;q=0.8, */*;q=0.5'):
  """What stands at an address, with its address after each redirect, its kind and its charset."""
  heads = {'User-Agent': AGENT, 'Accept': kinds}
  if data is not None:
    heads['Content-Type'] = 'application/json'
  with urllib.request.build_opener(Follow).open(urllib.request.Request(url, data, heads), timeout=60) as answer:
    body = answer.read(MOST + 1)
    if len(body) > MOST:
      raise ValueError('it is larger than %d bytes. Take it with a command: curl -L -o <file> <url>' % MOST)
    return answer.geturl(), answer.headers.get_content_type() if answer.headers.get('Content-Type') else '', answer.headers.get_content_charset(), body


def page(url):
  url, kind, charset, body = ask(url if '://' in url else 'https://' + url)
  said = re.search(rb'<meta[^>]*charset=["\']?([\w-]+)', body[:4096])
  try:
    text = body.decode(charset or (said[1].decode() if said else 'utf-8'), 'replace')
  except LookupError:
    text = body.decode('utf-8', 'replace')
  if 'html' in kind or not kind and text.lstrip().startswith('<'):
    made = Markdown(url)
    made.feed(text)
    made.close()
    return made.text().strip() and made.text() or 'The page holds no text of its own: a program of the page writes it in a browser.\n'
  if kind and not TEXTS.search(kind):
    raise ValueError('it is no text but %s. Take it with a command: curl -L -o <file> <url>' % kind)
  return text


def search(query):
  asked = {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {'name': 'web_search', 'arguments': {'objective': query, 'search_queries': [query]}}}
  _, _, _, body = ask(SEARCH, json.dumps(asked).encode(), 'application/json, text/event-stream')
  body = body.decode()
  got = json.loads(body if body.lstrip().startswith('{') else re.findall(r'(?m)^data: *(.+)$', body)[-1])
  result = got.get('result') or {}
  said = ''.join(one.get('text', '') for one in result.get('content', []))
  if 'error' in got or result.get('isError'):
    raise ValueError(said or got['error'].get('message'))
  told = []
  for one in json.loads(said).get('results', []):
    text = '\n\n'.join(one.get('excerpts') or [])
    told.append('## %s\n%s%s\n\n%s%s\n' % (one.get('title') or one['url'], one['url'], ', %s' % one['publish_date'] if one.get('publish_date') else '', text[:EXCERPT].strip(), ' [...]' * (len(text) > EXCERPT)))
  return '\n'.join(told) or 'The search found nothing. Try other words.\n'


def main():
  what, about = sys.argv[1:]
  try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stdout.write({'page': page, 'search': search}[what](about))
  except urllib.error.HTTPError as why:
    sys.exit('%s answers %s %s' % (about, why.code, why.reason))
  except (OSError, ValueError, KeyError, IndexError) as why:
    sys.exit('%s: %s' % (about, getattr(why, 'reason', why)))


if __name__ == '__main__':
  main()
