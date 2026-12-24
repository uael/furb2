#!/usr/bin/env python3
"""web.py page URL | web.py search QUERY: prints a page as Markdown, or what a search found. A fault goes to stderr, with exit 1.

A search asks the server of Parallel for agents, which takes no key: https://parallel.ai/customer-terms. The same server reads a public page
that a site shows to no program, or that is a PDF or drawn by a program: --alone asks it for no page."""
import html.parser, ipaddress, json, os, re, sys, urllib.error, urllib.parse, urllib.request

SEARCH = os.environ.get('FURB_SEARCH') or 'https://search.parallel.ai/mcp'
AGENT = 'Mozilla/5.0 (compatible; furb; +https://github.com/uael/furb)'
MOST = 10 << 20  # bytes of a page
EXCERPT = 1500  # characters of one result
TEXTS = re.compile(r'crates/furb-agent/text/|json|xml|javascript|yaml|toml')
SKIPPED = {'script', 'style', 'noscript', 'template', 'svg', 'iframe', 'canvas', 'nav'}
BLOCKS = {'p', 'div', 'section', 'article', 'main', 'header', 'footer', 'aside', 'ul', 'ol', 'dl', 'dt', 'dd', 'table', 'figure', 'figcaption', 'form', 'blockquote', 'details', 'summary', 'hr'}
MARK = re.compile(r'\n\0*(-|\d+\.) ')
KINDS = 'text/markdown, text/html;q=0.9, */*;q=0.5', 'text/html, */*;q=0.8'  # a site of documents gives its Markdown. Another one has no page for that word
OWN = re.compile(r'token|key|sig|secret|auth|pass|code|session', re.I)  # words of an address that lets in who has it
MARKS = {'strong': '**', 'b': '**', 'em': '*', 'i': '*', 'del': '~~'}


class Markdown(html.parser.HTMLParser):
  """The text of a page of HTML. A tag that a page never closes costs no text after it."""

  def __init__(self, url):
    super().__init__()
    self.url, self.out, self.skipped, self.pre, self.lists, self.links, self.rows, self.cells = url, [], [], False, [], [], 0, None
    self.main, self.deep = None, 0  # the tag that holds what the page is about and where it begins and ends, and how deep in it this is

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
    if not self.main and (tag == 'main' or has.get('role') == 'main'):
      self.main = [tag, len(self.out), None]
    self.deep += bool(self.main) and tag == self.main[0]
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
    if self.main and self.main[2] is None and tag == self.main[0]:
      self.deep -= 1
      self.main[2] = None if self.deep else len(self.out)

  def handle_data(self, data):
    if not self.skipped and (self.pre or data.strip() or not (self.out and MARK.fullmatch(self.out[-1]))):
      self.put(data if self.pre else re.sub(r'\s+', ' ', data))

  def text(self):
    """The page as Markdown. What it is about comes first, and what stands around that, such as its menus, comes last."""
    _, begin, end = self.main or ('', 0, None)
    head = next((n + 1 for n, one in enumerate(self.out[:begin]) if self.out[n - 1:n] == ['\n\n# ']), 0)
    around = tidy(self.out[head:begin] + ['\n\n'] + (self.out[end:] if end else []))
    said = tidy(self.out[:head] + ['\n\n'] + self.out[begin:end])
    return said + '\n# Around the page\n\n' * bool(around.strip()) + around.lstrip('\n') if begin else said

  def empty(self):
    """Whether it holds no more than its title."""
    return not re.sub(r'(?m)\A# .*$', '', self.text()).strip()


def tidy(out):
  """These pieces as lines, with no empty item and no two empty lines."""
  lines, fenced = [], False
  for line in ''.join(out).split('\n'):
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


def ask(url, data=None, kinds=KINDS[0]):
  """What stands at an address, with its address after each redirect, its kind and its charset."""
  heads = {'User-Agent': AGENT, 'Accept': kinds}
  if data is not None:
    heads['Content-Type'] = 'application/json'
  with urllib.request.build_opener(Follow).open(urllib.request.Request(url, data, heads), timeout=60) as answer:
    body = answer.read(MOST + 1)
    if len(body) > MOST:
      raise ValueError('it is larger than %d bytes. Take it with a command: curl -L -o <file> <url>' % MOST)
    return answer.geturl(), answer.headers.get_content_type() if answer.headers.get('Content-Type') else '', answer.headers.get_content_charset(), body


def page(url, alone=False):
  url = url if '://' in url else 'https://' + url
  try:
    return own(url)
  except urllib.error.HTTPError as no:
    why, fault = 'the site answers %s to a program' % no.code, no
    if no.code not in (403, 429, 503):
      raise
  except Unread as no:
    why, fault = str(no), no
  if alone or not public(url):
    raise fault
  try:
    return lent(url, why)
  except (OSError, ValueError, KeyError, IndexError):
    raise fault


class Unread(ValueError):
  """A page came, and this program finds no text in it."""


def own(url):
  """The text of a page, asked for by this program itself."""
  try:
    url, kind, charset, body = ask(url)
  except urllib.error.HTTPError as no:
    if no.code not in (404, 406):
      raise
    url, kind, charset, body = ask(url, kinds=KINDS[1])
  said = re.search(rb'<meta[^>]*charset=["\']?([\w-]+)', body[:4096])
  try:
    text = body.decode(charset or (said[1].decode() if said else 'utf-8'), 'replace')
  except LookupError:
    text = body.decode('utf-8', 'replace')
  if 'html' in kind or not kind and text.lstrip().startswith('<'):
    made = Markdown(url)
    made.feed(text)
    made.close()
    if made.empty():
      raise Unread('the page holds no text of its own: a program of the page writes it in a browser')
    return made.text()
  if kind == 'text/markdown':
    text = re.sub(r'(\]\()(/[^/])', lambda m: m[1] + urllib.parse.urljoin(url, '/') + m[2][1:], text)
  if kind and not TEXTS.search(kind):
    raise (Unread if kind == 'application/pdf' else ValueError)('it is no text but %s. Take it with a command: curl -L -o <file> <url>' % kind)
  return text


def public(url):
  """Whether anybody can open this address, so that another server may be told of it."""
  at = urllib.parse.urlsplit(url)
  try:
    ipaddress.ip_address(at.hostname or '')
    return False
  except ValueError:
    return '.' in (at.hostname or '') and not re.search(r'\.(local|localhost|internal|intranet|lan|home|corp|test)\.?$', at.hostname) and not at.username and at.port in (None, 80, 443) and not any(OWN.search(name) for name, _ in urllib.parse.parse_qsl(at.query, True))


def lent(url, why):
  """The text of a page as the server of the search has it, with its day."""
  [one] = tool('web_fetch', urls=[url], full_content=True)['results']
  day = (one.get('acquired_at') or '')[:10]
  return 'Read by %s%s, since %s.\n\n# %s\n\n%s\n' % (urllib.parse.urlsplit(SEARCH).hostname, day and ' on ' + day, why.partition('. ')[0], one.get('title') or url, one['full_content'].strip())


def tool(name, **words):
  """What a tool of the server of the search gives."""
  asked = {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {'name': name, 'arguments': words}}
  _, _, _, body = ask(SEARCH, json.dumps(asked).encode(), 'application/json, text/event-stream')
  body = body.decode()
  got = json.loads(body if body.lstrip().startswith('{') else re.findall(r'(?m)^data: *(.+)$', body)[-1])
  result = got.get('result') or {}
  said = ''.join(one.get('text', '') for one in result.get('content', []))
  if 'error' in got or result.get('isError'):
    raise ValueError(said or got['error'].get('message'))
  return json.loads(said)


def search(query):
  told = []
  for one in tool('web_search', objective=query, search_queries=[query]).get('results', []):
    text = '\n\n'.join(one.get('excerpts') or [])
    told.append('## %s\n%s%s\n\n%s%s\n' % (one.get('title') or one['url'], one['url'], ', %s' % one['publish_date'] if one.get('publish_date') else '', text[:EXCERPT].strip(), ' [...]' * (len(text) > EXCERPT)))
  return '\n'.join(told) or 'The search found nothing. Try other words.\n'


def main():
  what, about, *how = sys.argv[1:]
  try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stdout.write(page(about, '--alone' in how) if what == 'page' else search(about))
  except urllib.error.HTTPError as why:
    sys.exit('%s answers %s %s' % (about, why.code, why.reason))
  except (OSError, ValueError, KeyError, IndexError) as why:
    sys.exit('%s: %s' % (about, getattr(why, 'reason', why)))


if __name__ == '__main__':
  main()
