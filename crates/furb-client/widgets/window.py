"""window: what a person sees of a session, in Python that he can change while it is open.

A widget is a function with a public name that gives what it shows: after @widget("clock"), show("clock") gives what this function gives.
The same name again replaces the widget. @wrap("top") takes what a widget gives, and gives something around it or in its place. A kit brings
its own from its window.py by the same doors, and an open window shows them within a second. A fault of a widget shows as a line, and the
widget below stands in for it. furb://kits/README.md lists each door, and furb://crates/furb-client/widgets/widgets.py holds the widgets of
furb: top, side, room, input, foot and more."""
import ast, asyncio, base64, bisect, difflib, fnmatch, functools, inspect, json, re, sys, time, traceback, types

me = types.SimpleNamespace(title="", leaves=0, left_at=0, near=0, had=0, left=None, rests="", who="", may="command", people=[], id="", folder="", model="", commands={}, config={"keys": [], "wrong": []}, width=80, wide=80, height=24, now=0.0, due=None, linked=False, since=0.0, heard=0.0, tied=0.0, tip=None, why="", promised=None, lent="", paper="#16161c", home="", focused=True, n=0, count=0, theme=None, looks=None, status=None, cell=None, releases=False, laid={}, at={}, rows=[0], room=18, skip=0, drew=None, hits=0, beside=False, words=[], first="main", opened="", anew=False, known=False, told=False, changed=0.0, whole=False, began=0.0, pages=0, paged=False, held={}, shown={}, back=False, hands="")
class Stack(list):
  """The views over the page, the newest last. What an agent opens goes under the one that has the keys, else under his draft."""
  def append(self, d):
    d.on, d.asks = me.acting, not me.acting
    over = None if me.acting else taker()
    self.insert(len(self) if over is None else self.index(over), d)
  def lift(self, d):
    """He goes to this one, by tab or a press."""
    self[:] = [*(one for one in self if one is not d), d]; d.on = True
out, made, brought, kits, kept, notices, dialogs = [], [], {}, {}, {}, [], Stack()
loading = "furb"

# What a widget is made of. Rust lays it out, and it alone knows how wide a text is.

@functools.lru_cache(9)
def at_home(home): return re.compile(rf"(?<![\w./~-]){re.escape(home)}(?=$|[/\s'\"`:;,)\]}}>|…!?*]|\.(?!\w))")
def homed(said):
  """A text with ~ for the home of the machine of the session. A list [text, style] is drawn as it was written, as code is."""
  return at_home(me.home).sub("~", said) if me.home and me.home in said else said
TEMPS = re.compile(r"(?<![\w.~}/-])(?:(?:/private)?(?:/tmp/|/var/folders/\w+/[\w+]+/T/)(?:tmp[\w.]+/)?|[~\w./-]*/\.furb/sessions/\w+/[\w.-]+/tmp/)(?=\w)")
def inside(path):
  """A path as it stands from the folder of the session."""
  return homed(str(path)).removeprefix(homed(me.folder).rstrip("/") + "/").removeprefix("./")
def untemp(said): return TEMPS.sub("", said) if "/tmp/" in said or "/T/" in said else said  # a file is named by what it is
def pieces(x):
  """A text, a (text, style), a (text, style, on) that takes a press, or a list of them, as the pieces of one paragraph."""
  if x is None: return []
  if isinstance(x, str): return [[homed(x), ""]]
  if isinstance(x, tuple): return [[homed(x[0]), *x[1:]]]
  made = []
  for y in x:
    if type(y) is str: made.append([homed(y), ""])
    elif type(y) is tuple: made.append([homed(y[0]), *y[1:]])
    elif type(y) is list and len(y) in (2, 3) and all(isinstance(z, str) for z in y): made.append(y)
    else: made += pieces(y)
  return made

SPIN = "⣇⡏⠟⠻⢹⣸⣴⣦"
def spin():
  """The sign in the place of a line number while that line runs. The window turns it by itself wherever its look says `turns`."""
  again(1 - me.now % 1)
  return SPIN[0]
def shine(word, look_="ember", soft=False):
  """A word that says what goes on, with a light over it. The window draws it by itself, thirty times a second. One word at a time has all of it, the lowest, and soft gives way to any other."""
  again(1 - me.now % 1)
  return [(word, f"{look_} glow" + "-soft" * soft)]
def text(*x, lead=None, right=None, rest=None, **o):
  """A paragraph. lead stands before its first row and indents the others, right stands at the right end of the first,
  rest=("─", style) fills what is free before it, cut=True keeps one row, on="name" takes a click."""
  if lead: o["lead"] = pieces(lead)
  if right: o["right"] = pieces(right)
  if rest: o["rest"] = pieces(rest)
  return ["t", o, pieces(list(x))]

def nodes(xs): return [text(x) if isinstance(x, (str, tuple)) else x for x in xs if x is not None and x is not False]
def column(*x, **o): return ["c", o, nodes(x)]
def row(*x, **o):
  """Widgets side by side: one with w=20 is that wide, one with grow=True takes the rest, as also in a column."""
  return ["r", o, nodes(x)]
def box(x, title=None, foot=None, edge="round", style="", pad=0, **o):
  """A frame around a widget: edge is round, bar, level or none, and pad is the air inside of all but the first."""
  side = lambda sign, on="": [[sign, style + on + " aside"]]  # ▕ touches the plate, where ┃ lets the page show between
  if edge == "bar": return ["b", dict(o, before=side("▕", " on:none" * ("fill" in o)) + side(" "), after=side(" " * pad)), *nodes([x])]
  if edge != "round": return ["b", {**o, "before": [[" ", "on:none aside"], *side(" " * (pad - 1))] if edge == "level" else side(" " * pad), "after": side(" " * pad)}, *nodes([x])]
  rule = lambda start, said, end: text(*pieces(said), lead=(start, style), right=(end, style), rest=("─", style), cut=True)
  return column(rule("╭─", title, "╮"), ["b", {"before": side("│ "), "after": side(" │")}, *nodes([x])], rule("╰─", foot, "╯"), **o)
def aired(x, fill, **o):
  """A box on a paper of its own, with half a row of it above and below, and a whole one beside a bar: no line is half a row high."""
  ink = (fill[3:] if fill[:3] == "on:" else fill + "-air") + " aside"
  air = lambda sign: row(*[text((" ", "on:none"), w=1)] * (o.get("edge") == "level"), text(rest=(sign, ink)))
  if o.get("edge") == "bar": return box(column("", x, ""), fill=fill, **o)
  return column(air("▄"), box(x, fill=fill, **o), air("▀"), **{k: o[k] for k in ("w", "grow") if k in o})  # a row measures this one
def edge():
  """How far the page stands from each side: two columns, and more where the window is wider than any page."""
  return max(2 if me.width >= 50 else 0, (me.width - 160) // 2)
def paged(x, **o):
  """A widget between the two sides of the page. The room brings its own sides, and any other place of the screen has them."""
  return x and box(x, edge="none", left=edge(), inset=edge(), **o)
def behind_it(x, on=True):
  """A part of the page as it stands behind a list or a dialog: each cell in its place, half as bright."""
  return [x[0], {**x[1], "fill": f"{x[1].get('fill', '')} dimmed".strip()}, *x[2:]] if on and x and all(getattr(d, "dims", True) for d in dialogs) else x
def parted(**o): return text(rest=("─", "line"), **o)  # a thin line across
def plate(x, fill="quiet", soft=True, **o):
  """A widget on a paper of its own, as a message or a program stands on one."""
  return (aired if soft else box)(x, **{"edge": "none" if fill == "float" else "level", "pad": 2, "fill": fill, **o})  # level: its paper begins where that of a box with a bar does
WIDE = re.compile("[\u1100-\u115f\u2e80-\ua4cf\uac00-\ud7a3\uf900-\ufaff\ufe30-\ufe6f\uff00-\uff60\uffe0-\uffe6\U0001f300-\U0001faff]")  # the signs that take two columns
def measured(cell): return sum(len(p[0]) + len(WIDE.findall(p[0])) for p in cell)  # how wide these pieces stand in one row
def table(rows, ends=()):
  """Rows of cells, each a list of pieces, the first row as the head. What a column cannot hold goes on below. ends: "right" or "middle"."""
  wide = [max(1, *map(measured, cells)) + 2 for cells in zip(*rows)]; rule = row(parted(w=sum(wide) - 2))
  before = lambda cell, w, end: [[" " * ((w - 2 - measured(cell)) // {"right": 1, "middle": 2}[end]), ""]] if end else []
  head, *rest = [row(*[text(*before(cell, w, end), *([p[0], p[1] + " bold" * (n == 0), *p[2:]] for p in cell), w=w, inset=2) for cell, w, end in zip(cells, wide, [*ends, *[""] * len(wide)])]) for n, cells in enumerate(rows)]
  return column(head, *([y for x in rest for y in (rule, x)] if sum(wide) > 66 else [rule, *rest]))  # long cells wrap
def middle(x="", **o): return column(middle(), row(middle(), x, middle()), middle(), grow=True, **o) if x else column(grow=True)
def feed(items, skip=0, **o):
  """Named widgets, one under the other, of which the end is seen. Only this hides rows of a list, and skip says how many of the end."""
  return ["f", {**o, "skip": skip}, items]
ICONS = {n: (glyph, ink) for n, glyph, ink in (one.replace("_", " ").split(":") for one in """failed:✗:bad stopped:■:dim stuck:■:warn
  stop:■:faint asks:?:warn paused:‖:warn done:✓:dim todo:□: unread:◆: new:●: notice:●: ticked:[✓]:accent unticked:[_]:dim picked:◉:accent
  unpicked:○:dim folded:▸:faint open:▾:faint rises:▴:accent falls:▾:accent back:←:dim next:→:dim more:↓:faint came:└:faint gave:→:faint
  swaps:↔:faint drop:✕:faint close:×:dim swatch:■: file:≡:call folder:◧:number agent:◇:keyword person:◉:you star:✶:faint""".split())}
def icon(name, ink=None):
  """A sign by what it says, as icon("failed"). Its name in the style lets each client draw its own. " open" has its blank before it."""
  glyph, of = ICONS[name.strip()]
  return f" {glyph}" if name[0] == " " else f"{glyph} ", f"{of if ink is None else ink} aside icon-{name.strip()}"
def stopping(on, what=""): return [("  ", "", on), (*icon("stop"), on), (f"stop {what}".strip(), "faint", on)]  # and what it ends
def keyed(name):
  """A key as it stands on the keys."""
  if " " in name: return " ".join(map(keyed, name.split()))
  if "+" not in name: return dict(pageup="pgup", pagedown="pgdn", up="↑", down="↓", left="←", right="→").get(name, name)
  if name == "shift+enter": return name  # few fonts draw the signs of these two well
  *held, last = name.split("+")
  return "".join(dict(ctrl="⌃", shift="⇧", alt="⌥").get(k, k + "+") for k in held) + (last.upper() if len(last) == 1 else keyed(last))

MOVES, CLOSES = ("up down", "move", ""), ("esc", "close", "esc")  # what most lists tell
def toggle(on, *ways, keyed_="", air=2):
  """A switch, as pieces: each way as (its name, what a press does), the one that is on lit to its edges, then the key to the next one."""
  pad, gap = ("", " ", "  ")[air], "" if air else " "
  those = [((pad + name + pad, "bold mark" if does == on else "dim", does), gap) for name, does in ways]
  after = ways[([does for _, does in ways].index(on) + 1) % len(ways)][1] if keyed_ else ""
  return [piece for pair in those for piece in pair if piece] + [(f" {keyed(keyed_)}", "faint", after)] * bool(keyed_)

def sheet(title, *rows, count="", told="", field=None, said=None, under=""):
  """A panel over the page, one plate that grows up from the input: its title, the way out, its rows, under them what the last one hides, then the field in which he types."""
  head = text(*(title if type(title) is list else [(title, "bold")]), (f"  {told}" * bool(told), "dim"), (f"  {count}" * (count != ""), "faint"), right=[("      esc", "faint", "key esc"), (*(icon(" close") if (way := getattr(lies("sheet"), "back", "close")) == "close" else (f" {way}", "faint")), "key esc")])
  return plate(column(head, row(text("", grow=True), text("", w=11, on="key esc")), *rows, *[under] * (bool(rows) and under is not None), *[parted()] * bool(rows and field), *[field, said] * bool(field)), "fill", role="sheet", on="tell plate")
def hints(*those, right=None, last=(), on="key", left=None):
  """The keys that do something now, as many as fit, each a button too. left stands before them, what the agent does now when none is given, its first piece in the column of signs."""
  size = lambda one: len(keyed(one[0])) + len(one[1]) + 4
  if left is None: left, those, last = show("standing") or [], those if last else those[:-1], last or those[-1:]  # the last is the way out
  if over_page() and me.width < 90: last = [one for one in last if one[0] != "esc"]  # the corner of the sheet has it
  long = lambda: measured(left) + 3 + next((max(0, (6 if me.width >= 80 else 3) - len(p[0])) for p in left if p[1] == "faint" and re.fullmatch(r"( \d[\w ]*)?", p[0])), 0) if left else 0  # the time has a place, so no key moves as its number grows
  room = lambda: me.width - 2 * edge() - long()
  if left and me.width < 80 and sum(map(size, [*those[:1], *last])) + 2 > room(): left = []  # what he can do goes first
  if taker() and sum(map(size, (*those, *last))) > room() + 1:  # never left out, so a narrow window has a second row
    n = next(n for n in range(len(those), -1, -1) if sum(map(size, those[:n])) < room())
    if 0 < n: return column(hints(*those[:n], on=on, left=left), *(below[2] if (below := hints(*those[n:], last=last, right=right, on=on, left=[]))[0] == "c" else [below]))
  shown, fixed = [], 2 + 2 * edge() + long() + measured(pieces(right or [])) + sum(map(size, last))
  fit = [one for n, one in enumerate(those, 1) if fixed + sum(map(size, those[:n])) - 3 * (not right) <= me.width]
  tight = not right and fixed + sum(map(size, fit)) > me.width  # past the edge the blanks after the last one began a second row
  for n, (key_, what, does) in enumerate([*fit, *last], 1 - len(fit) - len(last)):
    shown.append(text((keyed(key_), ""), (f" {what}" + "   " * bool(n or not tight), "dim"), on=f"{on} {does}" if does else ""))
  return row(text(*left, "   ", w=long()) if left else text("  "), *shown, *([text("", grow=True), text(*pieces(right), w=sum(len(p[0]) for p in pieces(right)), cut=True)] if right else [text("")]))
def deed(name, does, slash="", about="", key="", group="", now_="", also=None, rare=False, tells=(), stays=False, says=("run", "edit"), thing=""):
  """One thing that he can do: its name in plain words, what enter does, its slash form, what it is for, its key, its group and how it stands now. also is what tab does. A rare one shows only once letters find it. tells is two short texts in the place of its slash form and its key, and the ink of the first. One that stays leaves the list of its group open, and says is what enter and tab do, in the words of the foot. thing is the name of a part of the page, as "agent ann", whose menu the second button opens on its row too. A kit gives one a sign before its name, or as under a heading of its own and the sign of that."""
  return types.SimpleNamespace(name=name, does=does, slash=slash, about=about, key=key, group=group, now=now_, also=also, rare=rare, tells=tells, stays=stays, says=says, thing=thing, sign=None, under=None, lit=())

def above(x, y, node, w=40):
  """A widget that stands over the others, at a column and a row."""
  return ["o", {"x": x, "y": y, "w": w}, node]
def edit(value, caret, **o): return ["e", o, value, caret]

def seconds(s):
  s = max(0, s)
  if s < 0.95: return f"{s:.1f}s"
  s = round(s)  # before it is parted, or a minute ends with 60 seconds
  if s < 60: return f"{s:.0f}s"
  return f"{s // 60:.0f}m {s % 60:02.0f}s" if s < 3600 else f"{s // 3600:.0f}h {s % 3600 // 60:02.0f}m"

def spent_ink(share):
  """The ink of a share that is used up, one for each place that shows one: quiet, then near, then nearly gone."""
  return "" if share is None or share < 0.75 else "warn" if share < 0.95 else "bad"
def many(n, one): return f"{n} {one}" + "s" * (n != 1)
def short(value, most=200):
  whole = str(value)
  line = " ".join(whole[:most * 20].split())  # a long text is cut first, since each frame asks
  return line if len(line) <= most and len(whole) <= most * 20 else line[:most - 1] + "…"
def unmarked(said):
  """A part of a text for one row, with no signs of its Markdown."""
  return re.sub(r"(?m)^\s*(?:#{1,6}\s+|(?:```|~~~).*$|>\s?)+|!?\[([^\]\n]+)\]\([^)\n]*\)|[`*]+", lambda m: m[1] or "", said)
def plain(value):  # nothing that steers a terminal stays, and of a line that was written over, as a progress bar, its last state
  if "\x1b" in value: value = re.sub(r"\x1b(\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(\x07|\x1b\\)|.)", "", value)
  return re.sub(r"(?m)^[^\n]*\r(?=[^\r\n])|\r+$", "", value.replace("\r\n", "\n")) if "\r" in value else value

INLINE = re.compile(r"\\(?P<sign>[!-/:-@\[-`{-~])|(?P<ticks>`+)(?!`)(?P<code>[^\n]+?)(?<!`)(?P=ticks)(?!`)"
  r"|(?P<two>\*\*|(?P<low>(?<![\w/.])__))(?=\*?[^\s*])(?P<bold>(?:`[^`\n]+`|(?(low)(?!__))[^`\n])+?)(?<=\S)(?P=two)(?!\*)(?:(?<=\*)|(?!\w|\.\w|\())"
  r"|(?P<one>(?<![\w*])\*|(?<![\w/.])_)(?=[^\s*_])(?P<italic>(?:`[^`\n]+`|(?!(?P=one))[^`\n])+)(?<=\S)(?P=one)(?!\w)"
  r"|~~(?=\S)(?P<strike>.+?)~~|\[\^(?P<note>\w+)\]|!?\[(?P<label>(?:`[^`\n]+`|\\.|\[[^\[\]\n]*\]|[^\[\]\\`\n])+)\]"
  r"\(<?(?P<link>(?:[^\s()<>]|\([^\s()]*\))+)>?(?:\s+[\"'][^\n)]*)?\)|<?(?P<bare>https?://[^\s<>\]|`]+?)(?:>|(?=[.,;:!?*_'\"…)]*(?:[\s<>\]|`]|$)))")
RAISED = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
def inline(line, base="", on=None):  # what stands in bold, leaning and struck words and in the name of a link is read the same way
  made, at = [], 0
  for m in INLINE.finditer(line):
    how, said = m.lastgroup, m[m.lastgroup]
    ink = base if how == "sign" else f"{base} { {'note': 'faint', 'bare': 'link'}.get(how, how)}".strip()
    made.append([homed(line[at:m.start()]), base, on]); at = m.end()
    if how in ("bold", "italic", "strike"): made += inline(said, ink, on)
    elif how == "link": made += inline(m["label"], ink, f"link {said}")
    else:
      said = said.translate(RAISED) if how == "note" else re.sub(r"^ (.*\S.*) $", r"\1", said)
      file = how == "code" and re.fullmatch(r"(?!\d)[\w./-]*\w\.\w{1,6}(:\d+)?", said)
      name = how == "code" and re.fullmatch(r"(?=\d*[a-f])(?=[a-f]*\d)[0-9a-f]{7,40}|(?:bash|read|write|files|ask|reply)\d+", said)
      made.append([homed(said), ink, on or (f"link {said}" if how == "bare" else f"file {said}" if file else f"clip {said}" if name else None)])
  return [p if p[-1] else p[:2] for p in [*made, [homed(line[at:]), base, on]] if p[0]]

PYTHON = re.compile(r"(#[^\n]*)|([rbf]{0,2}(?:'''[\s\S]*?(?:'''|$)|\"\"\"[\s\S]*?(?:\"\"\"|$)|'(?:\\.|[^'\\\n])*'?|\"(?:\\.|[^\"\\\n])*\"?))|\b(and|as|assert|async|await|break|case|class|continue|def|del|elif|else|except|finally|for|from|if|import|in|is|lambda|match|not|or|pass|raise|return|try|while|with|yield|None|True|False)\b|\b(\d[\w.]*)|(\w+)(?=\()")
@functools.lru_cache(4000)
def python(code):
  """The pieces of a program, each in its color."""
  made, at = [], 0
  for m in PYTHON.finditer(code):
    made += [[code[at:m.start()], ""], [m[0], ("faint", "string", "keyword", "number", "call")[m.lastindex - 1]]]
    at = m.end()
  return [p for p in [*made, [code[at:], ""]] if p[0]]

# A comment, a string, what looks like either and is none, and the words of each language. python() is the one for Python.
SLASHED, QUOTED = r"//[^\n]*|/\*[\s\S]*?(?:\*/|\Z)", r"\"(?:\\.|[^\"\\\n])*\"?|'(?:\\.|[^'\\\n])*'?"
GRAMMARS = {
  "rust": (r"//[^\n]*|/\*", r"\b(?:b|c)?r(?P<hashes>#*)\"[\s\S]*?(?:\"(?P=hashes)|\Z)|(?:\b[bc])?\"(?:\\[\s\S]|[^\"\\])*(?:\"|\Z)|\bb?'(?:\\(?:u\{\w+\}|x\w\w|.)|[^\\'\n])'|'(?:\\(?:u\{\w+\}|x\w\w|.)|[^\\'\n])'", r"'\w+|r#\w+", "as async await break const continue crate dyn else enum extern false fn for if impl in let loop match mod move mut pub ref return self Self static struct super trait true type unsafe use where while"),
  "script": (SLASHED, QUOTED + r"|`(?:\\[\s\S]|[^`\\])*(?:`|\Z)|(?<=[=(,:\[!&|?{};])[ \t]*/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/[a-z]*", "", "abstract as async await break case catch class const continue debugger declare default delete do else enum export extends false finally for from function get if implements import in infer instanceof interface is keyof let namespace new null of private protected public readonly return satisfies set static super switch this throw true try type typeof undefined var void while with yield"),
  "zig": (r"//[^\n]*", r"\\\\[^\n]*|" + QUOTED, "", "align and anyerror anyframe anytype asm async await break callconv catch comptime const continue defer else enum errdefer error export extern false fn for if inline noalias null opaque or orelse packed pub resume return struct suspend switch test threadlocal true try undefined union unreachable usingnamespace var volatile while"),
  "toml": (r"#[^\n]*", r"\"\"\"[\s\S]*?(?:\"\"\"|\Z)|\'\'\'[\s\S]*?(?:\'\'\'|\Z)|\"(?:\\.|[^\"\\\n])*\"?|'[^'\n]*'?", "", "true false inf nan"),
  "shell": (r"(?<![^\s;|&()])#[^\n]*", r"<<-?[ \t]*(?P<mark>['\"]?)(?P<end>\w+)(?P=mark)[\s\S]*?(?:\n[ \t]*(?P=end)\b|\Z)|\$?'[^']*(?:'|\Z)|\"(?:\\[\s\S]|[^\"\\])*(?:\"|\Z)", r"\\.|\$\{?[\w#@*?!-]+", "case do done elif else esac exec exit export fi for function if in local readonly return select set shift then trap unset until while"),
  "json": (SLASHED, r"\"(?:\\.|[^\"\\\n])*\"?", "", "true false null"),
  "yaml": (r"(?<!\S)#[^\n]*", r"(?<=[\s\[{,(])(?:\"(?:\\[\s\S]|[^\"\\])*(?:\"|\Z)|'[^']*(?:'|\Z))", "", "true false null yes no on off"),
  "markdown": (r"<!--[\s\S]*?(?:-->|\Z)", r"^[ \t]*(?P<fence>```+|~~~+)[\s\S]*?(?:^[ \t]*(?P=fence)[ \t]*$|\Z)|`[^`\n]+`", "", ""),
  "go": (SLASHED, QUOTED + r"|`[^`]*(?:`|\Z)", "", "break case chan const continue default defer else fallthrough false for func go goto if import interface iota map nil package range return select struct switch true type var"),
  "c": (SLASHED, QUOTED, "", "auto bool break case catch char class const constexpr continue default delete do double else enum explicit extern false final float for friend if inline int long namespace new noexcept nullptr operator override private protected public register return short signed sizeof static struct super switch template this throw true try typedef typename union unsigned using var virtual void volatile while package import extends implements interface abstract boolean byte null instanceof throws synchronized"),
  "swift": (r"//[^\n]*|/\*", r"\"\"\"[\s\S]*?(?:\"\"\"|\Z)|\"(?:\\.|[^\"\\\n])*\"?", "", "as async await break case catch class continue default defer deinit do else enum extension false fileprivate final for func guard if import in init inout internal is let mutating nil open override private protocol public repeat return self Self static struct subscript super switch throw throws true try var weak where while fun object when val"),
  "ruby": (r"#[^\n]*", QUOTED, r":\w+", "alias and begin break case class def do else elsif end ensure false for if in module next nil not or redo rescue retry return self super then true undef unless until when while yield"),
  "lua": (r"--\[(?P<long>=*)\[[\s\S]*?(?:\](?P=long)\]|\Z)|--[^\n]*", r"\[(?P<deep>=*)\[[\s\S]*?(?:\](?P=deep)\]|\Z)|" + QUOTED, "", "and break do else elseif end false for function goto if in local nil not or repeat return then true until while"),
  "css": (r"/\*[\s\S]*?(?:\*/|\Z)", QUOTED, r"#\w+", ""),
}
LANGUAGES = {ending: lang for lang, endings in {"python": "py pyi python python3", "diff": "diff patch", "rust": "rs rust", "script": "js jsx mjs cjs ts tsx mts cts javascript typescript", "zig": "zig zon", "toml": "toml", "shell": "sh bash zsh shell console", "json": "json jsonc json5", "yaml": "yaml yml", "markdown": "md markdown mdx",
  "go": "go golang", "c": "c h cc cpp cxx hh hpp java cs", "swift": "swift kt kts kotlin", "ruby": "rb ruby", "lua": "lua", "css": "css scss less"}.items() for ending in endings.split()}

@functools.lru_cache(20)
def grammar(lang):
  comment, string, other, words_ = GRAMMARS[lang]
  heads = r"^#{1,6}[ \t][^\n]*" if lang == "markdown" else r"^[ \t]*\[[^\n\]]*\]+(?=[ \t]*(?:#|$))" if lang == "toml" else rf"\b(?:{'|'.join(words_.split())})\b" if words_ else r"(?!)"
  number, call = (r"(?!)", r"(?!)") if lang == "markdown" else (r"\b\d[\w.]*", r"[\w.-]+(?=:(?:\s|$))" if lang == "yaml" else r"\w+(?=\()" + r"|\w+!(?=[(\[{ ])" * (lang == "rust"))
  return re.compile(rf"(?P<faint>{comment})|(?P<string>{string})|(?P<plain>{other or '(?!)'})|(?P<keyword>{heads})|(?P<number>{number})|(?P<call>{call})", re.M)

@functools.lru_cache(4000)
def code(said, lang=""):
  """The pieces of a text in the colors of its language, by the ending of a file or the word of a fence. Give it all lines at once."""
  lang = LANGUAGES.get(lang.lower())
  if lang == "python": return python(said)
  if lang == "diff": return changed(said)
  if not lang: return [[said, ""]]
  made, at, seek, find = [], 0, 0, grammar(lang)
  while m := find.search(said, seek):
    end = m.end()
    if m[0] == "/*":  # in these languages one comment can hold another
      deep = 1
      for one in re.compile(r"/\*|\*/").finditer(said, end):
        deep += 1 if one[0] == "/*" else -1
        if not deep: end = one.end(); break
      else: end = len(said)
    if m.lastgroup != "plain": made += [[said[at:m.start()], ""], [said[m.start():end], m.lastgroup]]; at = end
    seek = end
  return [p for p in [*made, [said[at:], ""]] if p[0]]

READS = 160  # the most columns of a line of words: those of the page, since a person refused a narrower column of words beside free space

def changed(code):
  """The lines of a diff, each in the color of what it does."""
  return [[l, {"+": "good", "-": "bad", "@": "faint"}.get(l[:1], "")] for l in code.splitlines(True)]
# The signs in whose place a terminal draws an image: one for each cell, with its row and column on it, in the color that is its number.
MARKS = [chr(int(one, 16)) for one in """0305 030D 030E 0310 0312 033D 033E 033F 0346 034A 034B 034C 0350 0351 0352 0357 035B 0363 0364 0365 0366 0367 0368 0369 036A 036B 036C 036D 036E 036F 0483 0484
  0485 0486 0487 0592 0593 0594 0595 0597 0598 0599 059C 059D 059E 059F 05A0 05A1 05A8 05A9 05AB 05AC 05AF 05C4 0610 0611 0612 0613 0614 0615 0616 0617 0657 0658
  0659 065A 065B 065D 065E 06D6 06D7 06D8 06D9 06DA 06DB 06DC 06DF 06E0 06E1 06E2 06E4 06E7 06E8 06EB 06EC 0730 0732 0733 0735 0736 073A 073D 073F 0740 0741 0743""".split()]
shots, painted = {}, {}  # what came of each path, and when each image that the terminal holds was drawn last

def picture(path, name="", wide=0, deep=0):
  """A PNG of the machine of the session as the terminal draws it, over its name, which opens it. Until it came the name stands alone."""
  if made := show("picture", path, name, wide): return made  # what a kit draws there, such as a film
  shot = shots.setdefault(path, types.SimpleNamespace(asked=0, sha="", bytes="", size=None, why=""))
  if me.cell and me.linked and me.now - shot.asked > 10:
    if shot.asked and not (shot.size or shot.why): shot.why = "has not come yet"
    shot.asked = me.now; do("send", {"look": f"picture {path}", "bytes": path, "known": shot.sha})
  if me.cell and me.linked and not shot.size: again(10.1 - me.now + shot.asked)  # nothing else may draw until then, and one that comes later takes its place by itself
  said = text((name or untemp(path), "link", f"file {path}"), (f"  {shot.why or 'loading the image' * bool(me.cell and me.linked and not shot.size)}", "faint"))
  if not me.cell or not shot.size: return said
  (across, down), (x, y) = shot.size, me.cell
  wide, high = min(wide or READS, me.width - 2 * edge() - 6, len(MARKS)), min(max(4, me.height // 3 - 2), len(MARKS))
  part = min(1, wide * x / across, high * y / down)
  wide, high = max(1, min(wide, round(across * part / x))), max(1, min(high, round(down * part / y)))
  number = int(shot.sha[:6], 16) ^ (wide << 7 | high) or 1  # one that has another size there is another image to the terminal
  if number not in painted: do("act", {"image": [number, wide, high, shot.bytes]})
  painted[number] = me.now
  return column(*[text((row, f"#{number:06x} aside", f"file {path}"), cut=True) for row in seats(wide, high)], said)

@functools.lru_cache(50)
def seats(wide, high): return ["".join("\U0010eeee" + MARKS[y] + MARKS[x] for x in range(wide)) for y in range(high)]

def arrives(shot, data="", sha="", why=""):
  """What the session gave of an image. What stands on the screen stays, also when its file is gone."""
  if why or not data: shot.why = "" if shot.size else why or "has nothing in it"
  else:
    head = base64.b64decode(data[:32])
    size = [int.from_bytes(head[n:n + 4], "big") for n in (16, 20)]  # one that was cut before its size has none
    shot.sha, shot.bytes, shot.size, shot.why = (sha, data, size, "") if head[:4] == b"\x89PNG" and all(size) else (sha, "", None, "is no PNG, so it opens beside this window")

no_result = types.SimpleNamespace(after=1200, every=60)  # seconds with no change and no answer until a row says so, and between two looks
held_for = types.SimpleNamespace(images=60)  # seconds without being seen, from which on the terminal need not hold an image
def forgets():
  """Let go of what nobody saw for a minute, in the terminal and here."""
  for n in [n for n, at in painted.items() if me.now - at > held_for.images]: del painted[n]; do("act", {"image": [n, 0, 0, ""]})
  if not painted: shots.clear()

def by_line(said):  # of a text that was colored as one, since a line inside of a long string says nothing of that by itself
  made = [[]]
  for part_, *look_ in said:
    first, *rest = part_.split("\n")
    made[-1].append([first, *look_]); made += [[[one, *look_]] for one in rest]
  return [[p for p in line if p[0]] for line in made]
@functools.lru_cache(400)
def fenced(said, name, first=1, wide=0):  # a line that is too long goes on below its own indent, and the name stands where the first line leaves room
  made, rows = [], by_line(code(said, name or "py")); high = len(rows) > 1 and name.lower() in LANGUAGES and len(str(first + len(rows) - 1))
  for n, line in enumerate(rows, first):
    if pad := re.match(" {0,24}", line[0][0] if line else "")[0]: line[0][0] = line[0][0][len(pad):]
    lead = [(f"{n:>{high or 1}}  ", "faint aside")] * bool(high) + [(pad, "")]
    label = n == first and name and (not wide or measured([*lead, *line]) + 2 + len(name) <= wide)
    made.append(text(*line, lead=lead, right=(f"  {name}", "faint aside") if label else None))
  return column(*made)
def markdown(said, wide=0, base="", deep=0):
  """A text as people and models write it. A row that is ![name](shot.png) shows that image, and a press opens what stands in <details>."""
  if deep > 8: return text(("nested too deep to show", "faint"))
  made, late = marked(said, base), {"picture": picture, "part": part, "quote": quoted, "drawn": by_kit}
  return [*made[:2], [late[x[0]](*x[1:], wide, deep + 1) if x[0] in late else x for x in beside_(made[2], wide or me.width - 2 * edge() - 6)]] if "![" in said or ">" in said or "```" in said or "|" in said else made
def by_kit(name, said, below, above, more, wide, deep):  # a kit draws a fence of its name, and "rows" is each table. All words are given
  if made := show(f"fence {name}", said, wide): return column(*[""] * above, made, *[""] * more)
  return below if name == "rows" else aired(fenced(said, name, below, (wide or me.width - 2 * edge() - 6) - 4), "quiet", edge="none", pad=2)
def beside_(those, wide):
  """Pictures with nothing but empty rows between them stand side by side, while each of them has 24 columns."""
  made, held = [], []
  for x in [*those, None]:
    if x and (x[0] == "picture" or held and x[0] == "t" and not x[2]): held.append(x); continue
    shots_ = [one for one in held if one[0] == "picture"]
    share = wide // max(1, len(shots_)) - 2
    if len(shots_) > 1 and me.cell and share >= 24: held = [row(*[column(picture(*s[1:], share), w=share + 2) for s in shots_]), text("")]
    made += [*held, x] if x else held
    held = []
  return made
def part(shown, head, body, wide=0, deep=0):
  key = f"part {shown:d} {head}"
  open_ = state("folds").get(key, shown)
  row_ = text(*inline(head), lead=icon("open" if open_ else "folded"), cut=True, on=key)
  return column(row_, box(markdown(body, wide, "", deep), edge="none", left=2, inset=2)) if open_ else row_
def quoted(head, hue, body, wide=0, deep=0):  # a note has a head and its hue. Each level has a bar of its own
  inside = column(*[text((head, f"bold {hue}".strip()))] * bool(head), markdown(body, wide, "" if head else "dim", deep))
  return ["b", {"before": [["▎ ", (hue or ("dim" if head else "faint")) + " aside"]]}, inside]
REFERS = re.compile(r"^ {0,3}\[([^\]^\n]+)\]:[ \t]+<?(\S+?)>?(?:[ \t]+[\"'(].*)?(?:\n|\Z)", re.M)
LINKS = re.compile(r"(^[ >]*(```+|~~~+)[\s\S]*?(?:^[ >]*\2|\Z)|`[^`\n]+`)|(?:^ {0,3}\[[^\]^\n]+\]:[ \t]+\S+(?:[ \t]+[\"'(].*)?(?:\n|\Z))+\n*|\[([^\[\]\n]+)\](?:\[([^\[\]\n]*)\])?(?![\[(:])", re.M)  # code stays as it is
@functools.lru_cache(400)  # each frame shows each text again, and nearly all of them stand as they stood
def marked(said, base=""):
  if refs := dict(REFERS.findall(said)):  # a link whose address stands in a line of its own
    said = LINKS.sub(lambda m: m[0] if m[1] else "\n" * (m.string[max(m.start() - 2, 0):m.start()] not in ("", "\n\n")) if not m[3] else f"[{m[3]}]({refs[m[4] or m[3]]})" if (m[4] or m[3]) in refs else m[0], said)
  made, lines = [], said.rstrip().expandtabs(4).split("\n")
  while lines:
    line = lines.pop(0)
    if m := re.match(r"(\s*)(```+|~~~+)\s*(\w*)(?: (\d+)$)?", line):
      inner = []
      while lines and not lines[0].strip().startswith(m[2]): inner.append(re.sub(rf"^ {{0,{len(m[1])}}}", "", lines.pop(0)))
      if lines: lines.pop(0)
      while made and made[-1][0] == "t" and not made[-1][2]: made.pop()  # the plate brings its own air
      while lines and not lines[0].strip(): lines.pop(0)
      made.append(["drawn", m[3], "\n".join(inner), int(m[4] or 1), bool(made and made[-1][0] != "drawn"), bool(lines)])
    elif m := re.match(r"\s*<details( open)?[^>]*>", line):
      body, level = [line[m.end():]], line.count("<details") - line.count("</details>")
      while lines and level > 0: body.append(lines.pop(0)); level += body[-1].count("<details") - body[-1].count("</details>")
      whole = "\n".join(body)
      body, _, after = whole.rpartition("</details>") if "</details>" in whole else (whole, "", "")
      if after.strip(): lines.insert(0, after)
      head = re.match(r"\s*<summary[^>]*>([\s\S]*?)(</summary>|$)", body)
      made.append(["part", bool(m[1]), short(re.sub(r"</?\w[^>]*>", "", head[1]) if head else "Details"), body[head.end() if head else 0:].strip("\n")])
    elif m := re.fullmatch(r"\s*!\[([^\]]*)\]\(([^)]+)\)\s*", line): made.append(["picture", m[2], m[1]])
    elif m := re.match(r"(#{1,6})\s+(.*)", line): made.append(text(*inline(m[2], f"{base} bold{' dim' * (len(m[1]) > 2)}".strip()), *[" "] * (len(m[1]) < 2), rest=("─", "line aside") if len(m[1]) < 2 else None))  # three levels, told apart in grey too
    elif m := re.match(r"(\s*)[-*+]\s+\[([ xX])\]\s+(.*)", line): made.append(text(*inline(m[3], base), lead=[(m[1], ""), icon("todo" if m[2] == " " else "done")], measure=READS))
    elif m := re.match(r"\s*\[\^(\w+)\]:\s+(.*)", line): made.append(text(*inline(m[2], "dim"), lead=(m[1].translate(RAISED) + " ", "faint"), measure=READS))
    elif re.match(r"\s*>", line):
      body = [line]
      while lines and re.match(r"\s*>", lines[0]): body.append(lines.pop(0))
      head, *rest = body = [re.sub(r"^\s*> ?", "", one) for one in body]
      kind = "".join(re.findall(r"^\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$", head))
      made.append(["quote", kind.capitalize(), {"WARNING": "warn", "CAUTION": "bad"}.get(kind, ""), "\n".join(rest if kind else body)])
    elif m := re.match(r"(\s*)([-*+]|\d+[.)])\s+(.*)", line): made.append(text(*inline(m[3], base), lead=(m[1] + ("•" if m[2] in "-*+" else m[2]) + " ", "dim"), measure=READS))
    elif re.match(r"\s*\|.*\|\s*$", line):
      rows = [line]
      while lines and re.match(r"\s*\|.*\|\s*$", lines[0]): rows.append(lines.pop(0))
      raw = "\n".join(rows)
      rows = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))] for r in rows]
      ends = [("middle" if c[0] == ":" else "right") if c[-1:] == ":" else "" for c in rows[1]] if rows[1:] and all(re.fullmatch(":?-+:?", c) for c in rows[1]) else []
      rows = [r for r in rows if not all(re.fullmatch(":?-*:?", c) for c in r)]
      wide = max(map(len, rows)) if rows else 0
      if rows: made.append(["drawn", "rows", raw, table([[inline(c, base) for c in r + [""] * (wide - len(r))] for r in rows], ends), 0, 0])
    elif re.match(r"\s*([-*_])(\s*\1){2,}\s*$", line): made.append(parted())
    else: made.append(text(*inline(line, base), measure=READS))
  return column(*made)

# The doors of a kit.

def bring(sort, name, f, wraps=False):
  made.append((loading, sort, name, f, wraps))
  return f
def widget(name): return lambda f: bring("widget", name, f)
def wrap(name): return lambda f: bring("widget", name, f, True)
def hide(name): bring("widget", name, lambda *x: None)
def command(f): return bring("command", f.__name__.strip("_"), f)
def known_as(name, *words):
  """The words by which other programs name this command, as known_as("quit", "exit"): who types one is offered the command."""
  for word in words: bring("as", word, lambda: name)
def as_known(): return [(word, one[3]()) for (sort, word), those in brought.items() if sort == "as" for one in those]
def complete(sign): return lambda f: bring("complete", sign, f)
def key(*names, over=False): return lambda f: [bring("over" if over else "key", n, f) for n in names] and f
def on(*kinds): return lambda f: [bring("on", k, f) for k in kinds] and f

def click(*names):
  """What a press does on a thing whose on begins with this word. It gets the rest of that name."""
  return lambda f: [bring("click", n, f) for n in names] and f
def tip(*names):
  """What the foot tells of such a thing while the pointer rests on it."""
  return lambda f: [bring("tip", n, f) for n in names] and f
def wheel(*names):
  """What the wheel does over such a thing."""
  return lambda f: [bring("wheel", n, f) for n in names] and f
def menu(*names):
  """What the second button offers there, as [label, function] pairs."""
  return lambda f: [bring("menu", n, f) for n in names] and f

def sorts(sort): return {name: found[-1][3] for (s, name), found in brought.items() if s == sort}

files = {"furb"}  # the names of the code that a fault can name
def load(name, code):
  """Take a kit in place of its version before, over all that came before it. An empty text takes it away. One that raises gives nothing."""
  global loading
  loading, made[:] = name, [m for m in made if m[0] != name]
  had, dialogs[:] = len(made), [d for d in dialogs if isinstance(d, Dialog) or d.__module__ != name]
  for one in helpers.values():
    if one.kit == name: one.heard = lambda line: None; one.end()
  blame(name)
  space, (first, *parts) = {**{k: v for k, v in globals().items() if k[0] != "_"}, "__name__": name}, code.split("\f")
  try:
    for file, part in [(name, first), *(p.partition("\n")[::2] for p in parts)]: files.add(file); exec(compile(part, file, "exec"), space)  # each file of furb names its own lines
  except BaseException as why:
    del made[had:]
    if name == "furb": raise RuntimeError(f"The window cannot show this session: {fault(why)}. What runs in it goes on, and furb rollback opens it with the furb of before.") from None
    notice(f"window.py of {name} has an error, so it is off until it changes: {fault(why)}", "bad")
  finally: loading = "furb"; blame("")
  kits[name] = code
  dialogs.extend(stood({name: space}))
  brought.clear()
  for one in made:
    found = brought.setdefault(one[1:3], [])
    if one[1] == "widget" and one[0] == name != "furb" and not one[4] and (who := [m[0] for m in found if not m[4] and m[0] not in ("furb", name)]): notice(f"{name} shows {one[2]} in place of {who[-1]}", "warn")
    found.insert(0 if one[1] == "widget" and not one[4] and all(m[4] for m in found) else len(found), one)  # what a kit wraps can come after the wrap, as when it is read anew

def fault(why):
  where = traceback.extract_tb(why.__traceback__)
  line = next((f" at line {t.lineno} of {t.filename}" for t in reversed(where) if t.filename in files), "")
  return f"{type(why).__name__}: {why}{line}"

def owned(kit, below, made_):
  """What a kit adds to the foot opens the settings of that kit by a press, where it names no act of its own."""
  if not isinstance(made_, list) or made_ is below or made_[0] not in "cr": return made_
  old = [below, *(below[2] if isinstance(below, list) and below[0] in "cr" else [])]
  for one in made_[2]:
    if one not in old and one[0] == "t" and "on" not in one[1] and any(p[0].strip() for p in one[2]) and all(len(p) < 3 for p in one[2]): one[1]["on"] = f"kit {kit}"
  return made_

def show(name, *x):
  """What a widget shows now, through each kit that wraps it. A widget that fails says so once, and the one below it stands in."""
  layers = brought.get(("widget", name), [])
  d = lies(name) if name in ("room", "sheet", "input", "foot") else None
  if name == "foot" and me.tip and d or name in ("foot", "input") and asks_keys(): layers = [one for one in layers if one[0] == "furb"]
  elif d: layers = [*layers, (d.__module__, "widget", name, getattr(d, name), False)]
  def at(i):
    if i < 0: return None
    kit, _, _, f, wraps = layers[i]
    below = at(i - 1) if wraps else None
    if kit != "furb": blame(kit)
    try: return owned(kit, below, f(below)) if name == "foot" and wraps and kit != "furb" else f(below, *x) if wraps else f(*x)
    except Exception as why:
      notice(f"{name} of {kit} failed: {fault(why)}", "bad")
      return below if wraps else at(i - 1)
    finally:
      if kit != "furb": blame("")
  return at(len(layers) - 1)

def lies(name):
  """The view that draws this part of the page, or None. The foot tells the keys, so it is that of who has them. A view of a kit that is a function draws by its wraps, over all that lies below it."""
  if name == "foot": return d if isinstance(d := taker(), View) else None
  for d in reversed(dialogs):
    if isinstance(d, View):
      if getattr(d, name) and (d.on or name == "room" or name == "sheet" and not isinstance(d, Dialog)) and not (name == "input" and d.sheet): return d
    elif d.__module__ != "furb" and getattr(d, "on", True): return None

def has(name): return ("widget", name) in brought

class State(dict):
  """What a widget keeps, by name and as an attribute. It takes only what JSON can hold."""
  __getattr__ = dict.get
  def __setattr__(self, k, v):
    if self.get(k) != v: self[k] = v; me.dirty = True
def state(name, **first):
  """The state of a widget, which a new version of its code and a restart both find again."""
  one = kept.get(name)
  if not isinstance(one, State): one = kept[name] = State(one or {})
  for k, v in first.items(): one.setdefault(k, v)
  return one
me.dirty = me.acting = False
view = state("view", agent="main", read=None)  # whose work the window shows, who hears words with no name, and which part of its context
places = state("places")  # where each view was left, as the last thing on the screen and how many of its rows were below, None at its end
panels = state("panels", those=[])  # the views that stand: kit, name, whether over his draft, whether an agent opened it
def stood(spaces):
  """The views that stood in the window before, made anew from the names of their kits."""
  those = []
  for kit, what, on, *asks in panels.those:
    if callable(d := spaces.get(kit, {}).get(what)) and lasts(d := d() if isinstance(d, type) else d):  # else it takes each key
      d.on, d.asks = on, any(asks); those.append(d)
  return those
def taker():
  """What has the keys: the newest view that he opened or went to. With none it is his draft."""
  return next((d for d in reversed(dialogs) if getattr(d, "on", True)), None)
def lasts(d): return d.lasts if isinstance(d, View) else isinstance(d, types.FunctionType) and d.__globals__.get(d.__name__) is d and getattr(d, "lasts", False)
looks = state("looks", away=False, told="")  # whether he looks at another window of his machine, and the last question that called him

def title(text):
  """What the tab of the terminal says. Once a kit gave one, furb gives none."""
  me.title = text
  do("act", {"title": homed(text)})
def do(kind, *x): out.append([kind, *x])
def save():
  """Keep the state on the disk now, and not with the next change."""
  me.dirty = False
  do("keep", kept, True)
hasty, slowed = {}, {}  # when each kit asked for a frame that comes at once, and until when it gets one a second
def again(wait):
  """Draw again after so many seconds. A kit that asks for the next frame at each frame gets one a second, and is named."""
  if wait < 0.1 and abs((ends := me.now + wait) - round(ends)) > 1e-4 and (kit := sys._getframe(1).f_globals["__name__"]) not in ("furb", "window"):  # its own widgets ask by the clock, and no person can turn them off. So does a kit that waits for the next full second, however many frames others bring just before it
    hasty[kit] = [t for t in hasty.get(kit, []) if 0 < me.now - t < 10] + [me.now]
    if len(hasty[kit]) > 40 or me.now < slowed.get(kit, 0): wait, slowed[kit] = 1, me.now + 5; notice(f"{kit} asks all the time to be drawn again, so it is drawn once a second", "warn", 3)
  me.due = min(me.due or 1e300, me.now + wait)

def copy(text):
  """Put a text on the clipboard of this person, also over ssh."""
  do("act", {"copy": base64.b64encode(text.encode()).decode()}); now.marked = text
  notice(f"copied {len(text):,} character{'s' * (len(text) != 1)}: {short(text[:999].strip().split(chr(10))[0], 40)}", "", 3)

def notice(said, style="dim", stay=8):
  """Say something to this person alone, for some seconds."""
  notices[:] = [n for n in notices if n[0] != said][-3:] + [[said, style, me.now + stay]]
def to_inbox(who, said): notice(f"{who}: {said}", "bad")  # the loop of the kernel tells a fault here

async def run(name, work):
  """What a command or a key began and that waits for something."""
  try: await work
  except asyncio.CancelledError: pass
  except Exception as why: notice(f"{name} failed: {fault(why)}", "bad")

def call(name, f, *x):
  """Run a function of furb or of a kit. A kit that computes without end in it is off afterwards, and the window goes on."""
  kit = type(f).__module__ if isinstance(f, View) and not isinstance(f, Dialog) else getattr(getattr(f, "__func__", f), "__globals__", {}).get("__name__", "furb")
  if kit != "furb": blame(kit)
  try: got = f(*x)
  except Exception as why: return notice(f"{name} failed: {fault(why)}", "bad")
  finally:
    if kit != "furb": blame("")
  if asyncio.iscoroutine(got): loop.create_task(run(name, got)); return None
  return got

def press(name, *x, over=False):
  """Give a key to the newest dialog, else to each function that asked for it, the newest first, until one takes it. @key("*") gets each
  that no other took, with its name. Those of @key(over=True) come before a dialog, one that hands a key on by press() asks them no more."""
  took = lambda sort, asked, *also: any(call(name, m[3], *also, *x) is not False for m in reversed(brought.get((sort, asked), [])))
  if over and (took("over", name) or took("over", "*", name)): return True
  if d := taker(): return call(name, d, name, *x)
  return took("key", name) or took("key", "*", name)

def as_typed(p, said):
  """A word of a command as the type of its parameter, or of what stands there without it, as an agent gets it."""
  kind = type(p.default) if p.annotation is p.empty else p.annotation
  if kind is bool and said in ("yes", "on", "true", "True", "no", "off", "false", "False"): return said in ("yes", "on", "true", "True")
  return kind(said) if kind in (int, float) else said

def words(f, rest):
  """The words after a command, each in the type that the signature gives. The last text takes the rest of the line."""
  every = [p for p in inspect.signature(f).parameters.values() if p.kind is not p.VAR_KEYWORD]
  takes, only = [p for p in every if p.kind is not p.KEYWORD_ONLY], "|".join(p.name for p in every if p.kind is p.KEYWORD_ONLY)
  got, named = [], {}
  while only and (m := re.search(rf"(?:^|\s)({only})=(\S+)\s*$", rest)): named[m[1]] = m[2]; rest = rest[:m.start()]
  for i, p in enumerate(takes):
    rest = rest.strip()
    if not rest: break
    while (m := re.match(r"(\w+)=(\S+)\s*", rest)) and m[1] in [q.name for q in every]: named[m[1]] = m[2]; rest = rest[m.end():]
    if not rest or p.name in named: continue
    one, rest = (rest, "") if i == len(takes) - 1 or p.kind is p.VAR_POSITIONAL else (rest.split(None, 1) + [""])[:2]
    got.append(as_typed(p, one))
  return got, {p.name: as_typed(p, named[p.name]) for p in every if p.name in named}

def window_command(name):
  """The command of this window that a name stands for, also with its kit in front as git:changes or by an older name, or an empty text."""
  of, _, plain = name.rpartition(":")
  if ("command", plain) not in brought: plain = next((c["now"] for c in me.commands.get(view.agent, []) if c["name"] == plain and c.get("now")), plain)
  return plain if ("command", plain) in brought and of in ("", brought["command", plain][-1][0]) else ""

def order(line):
  """Run a line that starts with /. It gives False when no command has that name, so what was typed stays."""
  name, rest = (line[1:].split(None, 1) + ["", ""])[:2]
  known, given = sorts("command"), {c["name"] for c in me.commands.get(view.agent, [])}
  if not (own := window_command(name)):
    near = [n for word, n in as_known() if word == name and n in known.keys() | given] or difflib.get_close_matches(name, known, 1, 0.8)
    if name in given or not near: return send(command=line, to=view.agent) or True  # the session tells none from one whose kit is off
    notice(f"no command has the name /{name}. Did you mean {' or '.join(f'/{n}' for n in near)}?", "bad")
    return False
  name = own
  got, named = words(known[name], rest)
  call(f"/{name}", known[name], *got, **named) if not named else call(f"/{name}", lambda: known[name](*got, **named))
  return True

# Dialogs: what a command or a kit asks this person, as await choose("Which?", ["one", "two"]).

def aligned(old, new):
  """What two lists share, of lines or words: difflib gives the steps. What each holds once leads, and what lies between is searched only
  while it is small, since difflib takes the product of all that comes again: one long file used up all that a window may compute."""
  def many(rows):
    of = {}
    for row in rows: of[row] = of.get(row, 0) + 1
    return of
  short_ = min(len(old), len(new))
  top = next((n for n in range(short_) if old[n] != new[n]), short_)
  low = next((n for n in range(short_ - top) if old[-1 - n] != new[-1 - n]), short_ - top)
  ends = len(old) - low, len(new) - low
  one, two = many(old[top:ends[0]]), many(new[top:ends[1]])
  place = {new[j]: j for j in range(top, ends[1]) if two[new[j]] == 1}
  last, before_ = [], {}  # the longest chain of such lines that keep their order: its end for each length, and what stands before each
  for i in range(top, ends[0]):
    if one[old[i]] != 1 or (j := place.get(old[i])) is None: continue
    at = bisect.bisect_left(last, j, key=lambda pair: pair[1])
    before_[i, j] = last[at - 1] if at else None
    last[at:at + 1] = [(i, j)]
  chain, pair = [], last[-1] if last else None
  while pair: chain.append(pair); pair = before_[pair]
  made = [[0, 0, top]]
  def joins(i, j, n):
    if made[-1][0] + made[-1][2] == i and made[-1][1] + made[-1][2] == j: made[-1][2] += n
    elif n: made.append([i, j, n])
  for i, j in [*reversed(chain), ends]:
    a, b = made[-1][0] + made[-1][2], made[-1][1] + made[-1][2]
    ours, theirs, of = old[a:i], new[b:j], many(new[b:j])
    if ours and theirs and sum(of.get(row, 0) for row in ours) <= 4000:
      for x, y, n in difflib.SequenceMatcher(None, ours, theirs, autojunk=False).get_matching_blocks(): joins(a + x, b + y, n)
    elif ours and theirs:  # too much that comes again, as in a table: each line is held against the one at its place
      for n, (x, y) in enumerate(zip(ours, theirs)): joins(a + n, b + n, x == y)
    joins(i, j, low if (i, j) == ends else 1)
  found = difflib.SequenceMatcher(None, (), ())
  found.matching_blocks = [*[one_ for one_ in made if one_[2]], [len(old), len(new), 0]]
  return found

def words_changed(old, new):
  """Two versions of a line as pieces, where what differs is marked. Each stands whole and with no mark when they have little in common."""
  a, b = (re.findall(r"\w+|\s+|[^\w\s]", said) for said in (old, new))
  found = aligned(a, b)
  if 4 * sum(n for _, _, n in found.matching_blocks) < len(a) + len(b): return [(old, "")], [(new, "")]
  steps = [("".join(a[i:j]), "".join(b[k:l]), op != "equal") for op, i, j, k, l in found.get_opcodes()]
  return [(was, "minusword" * on) for was, _, on in steps if was], [(now_, "plusword" * on) for _, now_, on in steps if now_]

def valued(k):
  """The value of a setting in words. Of a secret there is only the place where it stands."""
  v = k["value"]
  if k["type"] == "secret" and isinstance(v, dict): return ", ".join(f"in the {dict(env='variable').get(w, w)} {at}" for w, at in v.items())
  if isinstance(v, bool): return "yes" if v else "no"
  if isinstance(v, list): return ", ".join(map(str, v if k["type"] != "list of tables" else [len(v)] if v else [])) or "none"
  if k["type"] == "table": return ", ".join(f"{key} {valued({'type': 'secret', 'value': one})}" for key, one in [*v.items()][1:])
  if isinstance(v, float) and v.is_integer(): v = int(v)
  if (told_ := k.get("words") or {}) and (one := told_.get(str(v), told_.get("*"))): return one.replace("*", str(v))
  if k["type"] == "percent": return f"{v} %"
  if k["type"] == "seconds": return many(v, "second") if v < 120 or v % 60 else many(v // 60, "minute")
  if isinstance(v, int): return f"{v:,}"
  return v if isinstance(v, str) and v else "none" if v in (None, "") else json.dumps(v, ensure_ascii=False)

def choices(k):
  """What a setting can be, when that is one of a few words."""
  if k["type"] == "yes or no": return ["true", "false"]
  return k["type"].split(" or ") if " or " in k["type"] else []

# A key that edits a text, for each field in which a person writes: the draft, a dialog, a setting and the answer to a question.
def joined(c): return c in "\u200d\ufe0f\u20e3" or "\u0300" <= c <= "\u036f" or "\U0001f3fb" <= c <= "\U0001f3ff"
def beside(text, at, step):
  """The place one sign before or after another. A sign can hold several characters, as some emoji do."""
  at += step
  while 0 < at < len(text) and (joined(text[at]) or text[at - 1] == "\u200d"): at += step
  return min(max(at, 0), len(text))
def jump(text, at, step):
  """The place one word before or after another."""
  while 0 <= at - (step < 0) < len(text) and not text[at - (step < 0)].isalnum(): at += step
  while 0 <= at - (step < 0) < len(text) and text[at - (step < 0)].isalnum(): at += step
  return at
REACHES = {"left": lambda said, at: beside(said, at, -1), "right": lambda said, at: beside(said, at, 1),
  "alt+left": lambda said, at: jump(said, at, -1), "alt+right": lambda said, at: jump(said, at, 1),
  "home": lambda said, at: said.rfind("\n", 0, at) + 1, "end": lambda said, at: (said + "\n").find("\n", at)}
for to_, names_ in {"alt+left": "ctrl+left alt+b", "alt+right": "ctrl+right alt+f", "home": "ctrl+a super+left", "end": "ctrl+e super+right"}.items():
  REACHES |= dict.fromkeys(names_.split(), REACHES[to_])
TAKES = {"backspace": "left", "shift+backspace": "left", "delete": "right", "ctrl+u": "home", "super+backspace": "home", "ctrl+k": "end",
  **dict.fromkeys(("alt+backspace", "ctrl+w", "ctrl+backspace"), "alt+left"), **dict.fromkeys(("alt+delete", "alt+d"), "alt+right")}
def edits(said, at, name, new="", *_):
  """What such a key does to a text: the part that goes and what comes there, with the caret behind it. None for any other key."""
  if name in ("type", "paste"): return at, at, new
  if name in TAKES: return *sorted((at, REACHES[TAKES[name]](said, at))), ""
  if name in REACHES: return REACHES[name](said, at), REACHES[name](said, at), ""
def edit_by(said, at, *key):
  """A text and its caret after a key, and both as they were when it edits nothing."""
  lo, hi, new = edits(said, at, *key) or (at, at, "")
  return said[:lo] + new + said[hi:], lo + len(new)

STEPS = {"up": -1, "k": -1, "wheelup": -1, "pageup": -5, "down": 1, "j": 1, "wheeldown": 1, "pagedown": 5}
class View:
  """What lies over the page, with its keys. A kit writes one class at the top of its file: sheet() stands over the page, room() in its place, foot() gives its keys, open() puts it up and end() takes it away. What it knows stands in state(), so it comes back over a new version of its file, a restart and a kill."""
  lasts, room, sheet, dims, back = True, None, None, True, "close"  # dims: a sheet darkens the page behind it. back: what esc does
  @classmethod
  def shown(cls): return next((d for d in dialogs if type(d) is cls), None)
  @classmethod
  def open(cls):
    if not cls.shown(): dialogs.append(cls())
  def end(self):
    if self in dialogs: dialogs.remove(self)
  def keys(self):
    """Each key that does something now: its name, its word, or none to stay out of the foot, and what it does."""
    return []
  def move(self, by): """What the arrows, the wheel and the keys of a page do, as so many steps."""
  def input(self):
    said = state("draft").text
    return text(("your message waits  ", "faint"), (short(said), "dim"), lead="  ", cut=True) if said else None
  def foot(self): return hints(*[(key_, word, does and (key_ if len(key_) > 1 else f"type {key_}")) for key_, word, does in self.keys() if word], last=[("esc", self.back, "esc")])
  def __call__(self, name, *x):
    if name == "type": name = x[0][:1].replace(" ", "space")  # one that is held comes as several at once
    if name in ("esc", "ctrl+c"): return self.end()
    if does := next((does for key_, _, does in self.keys() if key_ == name), None): return does()
    return self.end() if name == "q" else self.move(STEPS[name]) if name in STEPS else None

half = state("half", texts={})  # what he wrote in a dialog of several rows and did not give yet
class Dialog(View):
  """A question of this window. One that a key or a click opened takes the keys. Any other waits for tab or a click, so typing goes on."""
  lasts, input = False, None
  def __init__(self, title, options=None, value="", lines=False, hint=""):
    self.title, self.options, self.value, self.lines, self.hint = title, options, value, lines, hint
    self.of = f"{title} {value}" * lines
    self.value = value = half.texts.get(self.of, value)
    self.pick, self.caret, self.done = 0, len(value), loop.create_future()
    dialogs.append(self)
  def shuts(self, what):
    if self.on and not self.lines and what not in ("choose", "level", "plate"): self.end(None); return True
  def end(self, value):
    super().end()
    if value is not None: half.texts = {k: v for k, v in half.texts.items() if k != self.of}
    elif self.of in half.texts: notice("What you wrote is kept, and stands there when you open this again")
    if not self.done.done(): self.done.set_result(value)
  def found(self): return [o for o in self.options if self.value.lower() in str(o).lower()]
  def foot(self): return hints(*[MOVES] * bool(self.options and len(self.found()) > 1), ("enter", "select" if self.options else "save", "enter"), *[("shift+enter" if me.releases else "ctrl+j", "new line", "")] * self.lines, ("esc", "close", "esc"))
  def sheet(self):
    those, fit = self.found() if self.options else [], max(1, min(9, me.height - 13))  # the chosen one stays on a screen of any height
    at = self.pick % max(1, len(those))
    lo = max(0, min(at - fit // 2, len(those) - fit))
    rows = [text((str(o), "bold" if i == at else ""), lead="  ", fill="mark" if i == at else "", on=f"choose {i}", cut=True) for i, o in enumerate(those[lo:lo + fit], lo)]
    hint = self.hint or ("Type to filter" if self.options else "Type a value, then press enter")
    field = edit(self.value, self.caret, hint=hint, lead=pieces(("› ", "accent")), most=max(3, me.height // 3)) if self.value or len(self.options or ()) not in range(1, 6) else None
    return sheet(self.title, *rows, count=f"{at + 1} of {len(those)}" if len(those) > fit else "", field=field)
  def __call__(self, name, *x):
    lo, hi = self.value[:self.caret], self.value[self.caret:]
    match name:
      case "esc" | "ctrl+c": self.end(None)
      case "enter" if self.options is None: self.end(self.value)
      case "enter" if self.found(): self.end(self.found()[self.pick % len(self.found())])
      case "click" if x[0].startswith("choose "): self.end(self.found()[int(x[0][7:])])
      case "up" | "shift+tab" if self.options: self.pick -= 1
      case "down" | "tab" if self.options: self.pick += 1
      case "up" | "down" if self.lines:
        rows, n, at = self.value.split("\n"), lo.count("\n"), len(lo.rpartition("\n")[2])
        n = min(max(n + (1 if name == "down" else -1), 0), len(rows) - 1)
        self.caret = sum(len(row) + 1 for row in rows[:n]) + min(at, len(rows[n]))
      case "shift+enter" | "ctrl+j" | "alt+enter" if self.lines: self.value, self.caret = lo + "\n" + hi, self.caret + 1
      case _:
        was = self.value; self.value, self.caret = edit_by(was, self.caret, name, *x)
        if self.value != was: self.pick = 0
    if self.lines and self in dialogs: half.texts = {**dict([*half.texts.items()][-20:]), self.of: self.value}

async def choose(title, options):
  """Ask for one of these, for that one or for None after esc. Typing finds one."""
  return await Dialog(title, [*options]).done
async def sure(title): return await Dialog(title, ["no", "yes"]).done == "yes"
async def ask(title, value="", lines=False, hint=""):
  """Ask for a text, of several lines when lines is set."""
  return await Dialog(title, None, value, lines, hint).done

# A program of a kit, where this person sits: his microphone, his camera or his browser is there, and the session can run elsewhere.

helpers = {}
class Program:
  """A file of a kit that runs beside this window, in ~/.furb/state/<kit>. heard(line) gets each line of JSON that it writes, and
  heard(None) its end, with why it failed in .why. With no file it is furb itself, which tells of the sessions of this machine. It ends when what it reads does: after end(), with this window, or with the version of the
  code that started it. Between its lines {"busy": true} and {"busy": false} no newer furb takes the place of this window. A kit that came
  with the folder of a project starts one only when this person turned it on for that folder in his own file."""
  why, busy = "", False
  def __init__(self, file, heard, *words):
    self.kit, self.file, self.heard = getattr(heard, "__func__", heard).__globals__["__name__"], file, heard
    me.count += 1
    self.name = f"program{me.count}"
    helpers[self.name] = self
    do("start", self.name, {"kit": self.kit if file else "furb", "file": file, "words": [str(w) for w in words]})
  def say(self, **line): do("give", self.name, line)
  def end(self): do("give", self.name)  # no line follows

# The session, from its entries alone.

class Call:
  """Something that an agent did or still does. end is the time of its end, or None."""
  end = value = error = answered = guess = over = None  # guess: its end was not told, an open one takes it back. over: its end there
  line = row = 0  # the line of the program that made it, and its row in the log of its agent
  under, item, parts = "", None, ()  # the program that made it, its row on the page, and the programs that worked on it when a kit asked it
  printed = ""  # what a program printed, or the fault that ended it, once its agent was told
  def __init__(self, agent, name, kind, by, words, at): self.agent, self.name, self.kind, self.by, self.words, self.at, self.known = agent, name, kind, by, words, at, {}
  @property
  def lasted(self): return (self.end or me.now) - self.at

class Item:
  """One thing in the room: sort is talk, program, ask or note, and key names it for good."""
  def __init__(self, sort, at, key, **o): self.sort, self.at, self.key = sort, at, key; self.__dict__.update(o)

calls, agents, asked, waits, live, halted, plays, ended, orders, programs, holds = {}, {}, {}, {}, {}, [], {}, {}, {}, {}, {}
every, items = [], []  # each thing of the session, and those of them that the view of now shows
heights = []  # how many rows each of items takes, -1 for one never drawn. A sum over it costs nothing in any session
DONE = "say", "answer", "stop", "forget", "first_programs", "commands", "bound"  # what is done once the log holds it
me.did = me.drawn = 0  # when a command or a write ended last, since a list of files of before can lack one, and when a frame was made
me.quiet, me.then, me.seq, me.news = None, None, 0, 0  # how long what came can wait for a frame, when the last frame wanted the next
me.last, me.past, me.asking = {}, {}, None  # by agent the last row here, by view the place before which more stands, the view that waits
here = set()  # each row that is here, since a view and that of main both bring what an agent told people
me.empty = 0  # how many answers in a row brought nothing older to the view

me.clock, touched = (0, 0), set()  # when the entry that is read now came, with its row, and the calls to which something happened

unended = []  # the calls that run, so that no frame looks at all that ever ran
def once(f):
  """What many widgets of one frame ask, worked out at the first question of that frame. With no frame it is worked out each time."""
  def got():
    if me.frame is None: return f()
    if f not in me.frame: me.frame[f] = f()
    return me.frame[f]
  return got
me.frame = None
def still(f):
  """The same, kept while nothing but time goes on and commands write."""
  def got():
    if me.frame is None: return f()
    if got.at != me.seq: got.at, got.of = me.seq, f()
    return got.of
  got.at = -1
  return got
def lasting(f):
  """What f says of a call, worked out anew only when something came to it: what it wrote or printed, its end or that of a call it made."""
  def got(a, *x):
    flow, made_ = live.get((a.agent, a.name)), programs.get((a.agent, a.name), ())
    key = a.end, len(a.printed), len(flow.text) if flow else 0, len(made_), sum(b.end is not None for b in made_)
    if a.known.get(f, ("",))[0] != key: a.known[f] = key, f(a, *x)
    return a.known[f][1]
  return got

@once
def runs_of():
  """The calls that run, by agent, and all of them at None. The list of agents asks some 70 times in one frame."""
  unended[:] = [a for a in unended if a.end is None]
  of = {None: unended}
  for a in unended: of.setdefault(a.agent, []).append(a)
  return of
def running(agent=None, row=0): return [a for a in runs_of().get(agent, ()) if not row or int(re.search(r"\d+$", a.name)[0]) < row]
def begins(agent, name, *x):
  """The call of that name, a new one the first time that something tells of it."""
  if (agent, name) not in calls:
    calls[agent, name] = one = Call(agent, name, *x); unended.append(one)
    if one.kind == "ask" and type(one.words[0]) is not str: one.words = [str(one.words[0]), *one.words[1:]]  # an agent can ask a number
    if (agent, name) in ended: one.end, one.value, one.error = ended.pop((agent, name))  # its call can come later, and then ran for ever
  return calls[agent, name]
@once
def asked_here(): return [a for a in running() if a.kind == "ask" and a.words[0] in ("@people", "@" + me.who)]
@once
def questions():
  """What people are asked now. A posture with "leaves" names those of its agent that wait until a person takes them up."""
  off = {(a.agent, id) for a in asked_here() for id in (posture(a.words) or {}).get("leaves", ())}
  return [a for a in asked_here() if not posture(a.words) and (a.agent, a.name) not in off]
def posture(words):
  """What an ask to people says of how its agent stands, as {"state": "paused", "who", "why", "until", "wake"}, when it is no question."""
  how = words[3] if len(words) > 3 and isinstance(words[3], list) else []
  return how[0] if how and isinstance(how[0], dict) and how[0].get("state") else None
def states(agent):
  """How an agent stands by its own word, each with since when, such as paused. One with "goes" set works on, so it does not stand here."""
  return [(how, a.at) for a in asked_here() if a.agent == agent and (how := posture(a.words)) and not how.get("goes")]
def requests():
  """Each open request as its agent, its name and the names that it waits on, as the session says them."""
  return [(agent, id, on) for agent, those in waits.items() for id, on in those.items() if id != "room"]

relays, relayed = {}, set()  # when an agent gave another one a command, as /pause, and those that came so: the room shows the one given
def shows(i):
  """Whether the view of now has a thing: that of an agent has all of its own, that of main also what anybody says to people."""
  return not view.read and (i.agent == view.agent or view.agent == me.first and i.at >= (agents.get(i.agent) or {}).get("born", 0) and (i.sort == "ask" or i.sort == "talk" and (i.to not in agents or i.who[:1] == "@") and not getattr(i, "relayed", False))) and not set_aside(i)

backs, cleared = {}, {}  # where each agent went back to, by its row, and those that a person did by /clear, with time and whether anew
def left_by(agent):
  """What /clear set aside of an agent and nobody opened here, the newest first: its first row, its last, and what brings it back."""
  gone, upto, known = [], float("inf"), cleared.get(agent) or {}
  while known and (row := max((r for r in backs.get(agent, {}) if r <= upto), default=0)):
    if (one := known.get(row)) and not state("anew").get(f"{agent} {row}"):
      gone.append((0 if one.anew else backs[agent][row], row - 1, row))
      if one.anew: break
    upto = backs[agent][row] - 1
  return gone
def set_aside(i):
  """Whether /clear took a thing out of the view of now. What others said to people, and what stands in no log, goes by its time."""
  if not (gone := left_by(view.agent)): return False
  agent, _, row = i.key.rpartition(".")
  if agent == i.agent == view.agent and row.isdigit(): return any(first <= int(row) <= last for first, last, _ in gone)
  first, _, row = gone[-1]
  return not first and i.at < cleared[view.agent][row].at
def unfold(agent, row):
  """Show what /clear set aside, as it stood, or no more."""
  own, name = state("anew"), f"{agent} {row}"
  own[name] = not own.get(name)
  me.dirty = True
  refill()

@still
def living(): return {name: one for name, one in agents.items() if "model" in one and not one.get("errand") or name == me.first}
def ends(name):
  """An agent is gone. What it did stays, for who looks at it."""
  for k in ("model", "used", "window"): agents.get(name, {}).pop(k, None)
  waits.pop(name, None)

def lives(now):
  """All agents that live, with their models. What stood here holds until then, since a link that comes back tells them one by one."""
  those = {one["name"]: one for one in now if not one["ended"]}
  for was, name in [(was, one["name"]) for one in now for was in one.get("was", ()) if was in (view.agent, me.first, me.opened, *agents)]: takes_name(was, name)  # a new window knows an agent by an older name alone
  for name in agents.keys() - those.keys(): ends(name)
  for name, one in those.items(): agents.setdefault(name, State()).update({k: one[k] for k in ("model", "used", "window", "who", "usd", "plan") if k in one})
  me.known = True
  if me.anew and me.opened and me.opened not in those: do("quit", f"there is no agent {me.opened} in this session. Agents here: {', '.join(sorted(those))}")
  me.anew = False
  stands_whole()

def takes_name(was, name):
  """An agent goes on under another name: all that stands here of it moves there, and who looks at it stays with it."""
  key = lambda old: name + old[len(was):] if old.startswith((f"{was}.", f"{was} ")) else old
  for those in agents, waits, backs, cleared, places, me.last, me.past, me.commands:
    if was in those: those[name] = those.pop(was)
  for those in calls, asked, live, ended, orders, programs, holds:
    for agent, id in [k for k in those if k[0] == was]: those[name, id] = those.pop((agent, id))
  for i in [*every, *calls.values()]:
    if i.agent == was: i.agent = name
  for i in every:
    i.key = key(i.key)
    if i.agent == name: i.__dict__.update({k: name for k in ("who", "to") if i.__dict__.get(k) == was})
  here.update([(name, row) for agent, row in here if agent == was])
  for those in me.laid, state("anew"):
    for old in [k for k in those if key(k) != k]: those[key(old)] = those.pop(old)
  for k, at in places.items():
    if isinstance(at, (list, tuple)) and at and isinstance(at[0], str): places[k] = [key(at[0]), *at[1:]]
  for k in "asking", "opened", "first":
    if getattr(me, k) == was: setattr(me, k, name)
  if view.agent == was: view.agent = name
  me.dirty = True
  refill()

def gone(agent):
  """Whether an agent ended. Nothing is known of it before the session told who lives."""
  return me.known and agent not in living()

def home():
  """The view that esc goes back to: the agent that this window was opened on, or the first one."""
  return me.opened if me.opened and not gone(me.opened) else me.first

def opens(agent): return [*me.words, "--agent", agent] if me.words else []

# What a kit needs of the page too.
def clock(at):
  """When something was or will be: the hour today, with its weekday within six days, then the day and the month, and another year."""
  then, today = (time.localtime(one + me.offset) for one in (at, me.now))
  return time.strftime("%H:%M" if then[:3] == today[:3] else "%a %H:%M" if abs(at - me.now) < 6 * 86400 else f"{then[2]} %b" + " %Y" * (then[0] != today[0]), then)
def when(at): return time.strftime("%H:%M:%S" if clock(at)[2:3] == ":" else "%a %d %b %Y %H:%M:%S", time.localtime(at + me.offset))  # whole
where = types.SimpleNamespace(at=None, skip=0)  # the last item that is seen and how many of its rows are below, or None at the end
now = types.SimpleNamespace(pick=0, shut="", quit=0.0, halt=0.0, answers=None, offers=None, since=0.0, digits=None, aside=None, seek=None, aim=None, marked="", looks=False, menu=None, hold="", full=True, works=0.0, rests=0.0, did=False, hit=None, to=0, past="", none="", fold=None)
def thousands(n): return f"{n:.0f}" if n < 1000 else f"{n / 1000:.1f}k" if n < 10_000 else f"{n / 1000:.0f}k" if n < 1_000_000 else f"{n / 1_000_000:.1f}M".replace(".0M", "M")
def homeless(folder, id): return not folder or folder.endswith(f"/{id}/files") or ":" in folder and bool(re.search(r"/sessions/[^/]+/files$", folder))  # it began with no folder, so it works in a place of its own
def breadth():
  """How wide the list of agents and the context are, which stand in one column, or as a sheet in a narrow window."""
  return 48 if me.wide >= 180 else 40 if me.wide >= 140 else 34 if me.wide >= 110 else me.width - 2 * edge() - 4
def spent(agent=""):
  """What an agent cost so far, or all of them, over each compaction, at list price."""
  those = [m["usd"] for name, m in agents.items() if m.get("usd") is not None and agent in ("", name)]
  if not those: return "no price known" if any(m.get("used") and agent in ("", name) for name, m in agents.items()) else ""
  return "less than a cent" if 0 < sum(those) < 0.01 else f"${sum(those):,.2f}"
missed_models = set()  # each is asked for once
def ready(model):
  """What the kit of a model says of it: whether it is ready, and who answers for it."""
  every = look(models=True)
  one = next((m for m in every if fnmatch.fnmatch(model, m["name"]) or model.startswith(m["name"] + "/")), None)
  if every and model and one is None and model not in missed_models:  # its kit came after the last look, which else waits for its turn
    missed_models.add(model); seen[json.dumps({"models": True})]["at"] = 0; look(models=True)
  return one or {}

trail = state("trail", was=[], next=[])  # views he came through, and those he went back from, each as [agent, what of its context is read]
trail.steps = False
def leaves_view(agent, read):
  """He goes from one view to another. A way to where he came from is a step back, so forward leads here again."""
  if trail.steps: return
  here_ = [view.agent, view.read]
  if trail.was and trail.was[-1] == [agent, read]: trail.was.pop(); trail.next.append(here_)
  else: trail.was, trail.next = [*trail.was[-49:], here_], []
def go(agent):
  """Show the work of an agent. Each view comes back where it was left."""
  if agent not in agents or agent == view.agent and not view.read: return
  leaves_view(agent, None)
  me.held = {}  # it is of the view before
  view.agent, view.read = agent, None
  refill()

def refill():
  """Fill the room anew with what the view of now has, at the row where it was left."""
  me.empty = 0
  items[:] = filter(shows, every)
  heights[:] = [me.laid.get(i.key, -1) for i in items]
  emit("shows", view.agent)

def put(sort, at, key="", agent=None, **o):
  """Keep a thing at its time, since each agent brings rows of its own, old ones too. The room shows it when the view of now has it."""
  one = Item(sort, at, key or f"own{me.count}.{len(every)}", agent=agent or view.agent, place=(at, int((re.search(r"\.(\d+)(?:\.[a-z]+)?$", key) or [0, 0])[1])), **o)  # its row parts those of one moment, also when a kit puts it later
  every.insert(bisect.bisect(every, one.place, key=place_of), one)
  if shows(one):
    items.insert(n := bisect.bisect(items, one.place, key=place_of), one)
    heights.insert(n, -1)
    if n < len(items) - 1: emit("grown", 1, n)
  return one
def place_of(i): return i.place

def puts(one, place):
  """Put a thing at another place of the page."""
  if not one or one.place == place: return
  old = None
  for those in every, [] if view.read else items:
    old = next((n for n in range(bisect.bisect_left(those, one.place, key=place_of), bisect.bisect(those, one.place, key=place_of)) if those[n] is one), None)
    if old is not None: del those[old]
  one.place = place
  every.insert(bisect.bisect(every, place, key=place_of), one)
  if old is None: return
  items.insert(new := bisect.bisect(items, place, key=place_of), one)
  heights.insert(new, heights.pop(old))
  if new != old: emit("grown", -1, old); emit("grown", 1, new)

def inner_(a):
  """Whether a call is what a kit asks its own agent. What a person asks by a command, or a program, is talk."""
  if not hasattr(a, "inner"): a.inner = a.kind == "ask" and a.words[0] == a.agent and (not a.by or a.by[:7] == "command" and str(a.words[2])[:40] not in orders.get((a.agent, a.by), ""))
  return a.inner

ENDLESS = float("inf")
def placed_(a):
  """The place that a program has: with its last act, which stands above the words that follow it, or the end of the page while it or an act of it runs."""
  acts = [b for b in programs.get((a.agent, a.name), ()) if not show("hides", b)]
  if any(b.end is None for b in (a, *acts)): return ENDLESS, a.at
  return max(b.over or (b.end, 0) for b in acts or [a])

def outlives(program, a):
  """Whether a program of such a question runs on after its end: then it stands on the page, or nobody could look at it or stop it."""
  return a.end is not None and placed_(program)[0] == ENDLESS

def arranges():
  """What runs is the last thing of the page, and all that ended stands above it where it ended, so the clocks of a page only rise. What was done for a question of a kit stands with it."""
  those = {calls.get((a.agent, a.under), a) for a in touched}
  touched.clear()
  for a in {own if (own := calls.get((a.agent, a.by))) and inner_(own) else a for a in those}:
    if a.kind == "reply": puts(a.item, placed_(a))
    elif a.kind == "ask" and inner_(a):
      puts(a.item, place := (ENDLESS, a.at) if a.end is None else ((a.over or (a.end,))[0], 0))
      for b in a.parts: puts(b.item, placed_(b) if outlives(b, a) else (*place, *placed_(b)))

def made_by(a, line, row):
  """Put a call under the program that made it, at its line, or where an old log names none, under the last one of the agent."""
  name, _, at = (line or "").partition(":")
  a.line, a.row = int(at or 0), row
  if not name: name = agents.setdefault(a.agent, State()).get("last", "")
  if name: a.under = name; programs.setdefault((a.agent, name), []).append(a); touched.add(a)

def ending(wrote, most=400):
  """The last rows of what a command wrote, all that is ever shown, since the whole can be millions of letters."""
  if len(wrote) < 20000: return wrote
  end = wrote[-200 * most:].split("\n")[-most:]
  return f"… {wrote.count(chr(10)) - len(end) + 1} earlier rows, kept in the log\n" + "\n".join(end)

def over(agent, id, at, value=None, error=None):
  """A call ended. One that is older than what is here is kept for the day that it comes."""
  a = calls.get((agent, id))
  if a and a.kind == "bash" and value: value = [value[0], ending(value[1])]
  if not a: ended[agent, id] = at, value, error
  elif a.end is None or a.guess: a.end, a.value, a.error, a.guess, a.over = at, value, error, None, me.clock; touched.add(a)
  if a and a.kind in ("write", "bash"): me.did = me.now
  if (flow := live.pop((agent, id), None)) and error == "stopped" and a and a.kind == "bash":
    state("cut", of=[]).of = [*state("cut", of=[]).of[-8:], [f"{agent} {id}", ("\n" + flow.text)[-4000:].partition("\n")[2]]]
  if one := asked.get((agent, id)): one.update(end=at, why=error)

def cut_off(a): return dict(state("cut", of=[]).of).get(f"{a.agent} {a.name}", "")  # what a stopped command wrote is in no log

def person(said): return next((p for p in me.people if p["name"] == "@" + said.lstrip("@")), None)
def others(): return [p for p in me.people if p["name"] != "@" + me.who]

def gathered(who, may, all_):
  """Who this person is, and who else is there. What changed of the others shows as a line, but not what stood when the window came."""
  was, me.who, me.may, me.people = {p["name"]: p for p in me.people}, who[1:], may, all_
  if not was: return
  for name in was.keys() | {p["name"]: p for p in all_}.keys() if who in was else ():
    old, new = was.get(name), person(name)
    if name == who or old == new: continue
    told = f"the invitation of {name} ended" if not new else f"{name} may {new['may']} now" if not old or old["may"] != new["may"] else f"{name} {'is here' if new['here'] else 'left'}" if old["here"] != new["here"] else ""
    if told: put("note", me.now, text=told, style="faint")

def asks(agent, id):
  """Who asked an agent this, when it was a person. What agents ask each other shows at the one that asks, and in the view of the other."""
  who = (asked.get((agent, id)) or {}).get("who") or ""
  return who if who[:1] == "@" else ""

def entry(**f):
  """One entry of a log. One that cannot be read costs its own row, and never the window."""
  try: enters(**f)
  except Exception as why: put("note", f["at"], f"{f['agent']}.{f['row']}", f["agent"], text=f"an entry of {f['agent']} cannot be shown: {fault(why)}", style="bad")

def enters(agent, row, cause, at, said, undone=None, line=None, **_):
  me.last[agent] = max(me.last.get(agent, 0), row)
  if (agent, row) in here: return
  here.add((agent, row))
  me.clock = at, row
  own = agents.setdefault(agent, State())
  own["at"] = max(at, own.get("at") or 0)
  key, (kind, *w) = f"{agent}.{row}", said
  if undone: return put("note", at, key, agent, text=f"a step of {agent} was undone: {short(undone.strip().split("\n")[-1])}", style="bad")
  if cause:
    a = begins(agent, f"{kind}{row}", kind, w[0], w[1:], at)
    if kind == "talk" and isinstance(w[2], dict) and "command" in w[2]: relays[w[1], w[2]["command"]] = at
    if kind in DONE: a.end = at
    if kind == "kit" and w[1] not in (had := state("taken", names=[]).names): had.append(w[1]); do("kit", w[1])  # with its window parts
    match kind, a.words:
      case "say", [to, "/", line]:  # an agent gives a command of a window
        mine = bool(window_command(line[1:].split(" ")[0]))
        put("note", at, key, text=f"{agent} gave {line}" + (f" to {to}" if to else "") + ("" if mine else ", which no window has"), style="dim" if mine else "bad")
        if mine and to in ("", "@" + me.who) and me.now - at < 5: order(line)
      case "say", [to, about, text, *bad]:  # with whether the command failed whose answer it is
        put("talk", at, key, agent, who=agent, text=text, to="" if (gives := (agent, about) in orders and to[:1] in ("", "@")) else to, about=orders.get((agent, about), about), answers=gives, of=about, relayed=(agent, about) in relayed, failed=bad == [True])
        if (agent, about) in orders:
          emit("told", orders[agent, about], text)
          if me.now - at < 60: emit("ran", orders[agent, about], bad == [True])
        if by := calls.get((agent, (line or "").partition(":")[0] or own.get("last", ""))): by.told = [*getattr(by, "told", []), me.now]
      case "answer", [id, value, *why]:
        by = (asked.get((agent, id)) or {}).get("who") or ""
        if by: put("talk", at, key, agent, who=agent, text=f"It cannot be done: {why[0]}" if why else value if isinstance(value, str) else json.dumps(value, ensure_ascii=False), to="" if by[:1] == "@" else by, about="")
      case "stop", [id, *_]: over(agent, id, at, error="stopped")
      case "ask", [to, *_] if to[:1] == "@" and not (line or agents.get(agent, {}).get("last") or posture(w[1:])): put("ask", at, key, agent, call=a)
      case "bound", [program, held]: holds[agent, program] = held
      case ("forget" | "first_programs" | "commands"), _: pass
      case "reply", _:
        agents.setdefault(agent, State())["last"] = a.name
        a.item = put("program", at, key, agent, call=a)
        touched.add(a)
        if (one := calls.get((agent, a.by))) and inner_(one): one.parts = *one.parts, a
        for name, said in w[3]:  # what a program printed or raised comes with the next ask of its agent
          if name.startswith("from ") and (one := calls.get((agent, name[5:]))): one.printed += said + "\n"
      case _ if a.by: made_by(a, line, row)
    return
  match kind, w:
    case "message", ["furb", _, about, text] if about[:12] == "/clear back ":  # people read by it that /clear is done, and how to undo it
      which, said = int(about[12:]), re.search(r"(\d+) in all", text)
      cleared.setdefault(agent, {})[which] = State(at=at, anew=bool(said))
      for k in [k for k, one in state("sent").items() if one["got"] and one["text"][:6] == "/clear" and one["line"].get("to") == agent]: del state("sent")[k]; me.dirty = True
      put("anew", at, key, agent, back=which, many=int(said[1]) if said else 0)
      if agent == view.agent: refill()
    case "message", [who, to, about, text]:
      if who[:1] != "@": return
      mine = who == "@" + me.who
      put("talk", at, key, agent, who=who, text=text, to=to or (agent if agent != me.first else ""), about=about, mine=mine)
      if mine: landed(text, at)
    case "command", [who, *_, text]:
      orders[agent, f"command{row}"] = text
      if by := 0 <= at - relays.get((agent, text), float("-inf")) < 60: relayed.add((agent, f"command{row}"))
      put("talk", at, key, agent, who=who, text=text, to="" if who[:1] == "@" else agent, about="", mine=who == "@" + me.who, plain=True, relayed=by)
      if who == "@" + me.who: landed(text, at)
    case "ask", [id, answer_type, text, _, who]:
      asked[agent, id] = State(answer_type=answer_type, text=text, at=at, who=who)
      if who: one = put("talk", at, key, agent, who=who, text=text, to=agent if agent != me.first or who[:1] != "@" else "", about="", mine=who == "@" + me.who)
      if who and (a := calls.get((agent, id))): a.item = one; touched.add(a)
    case "done", [id, value, error]:
      over(agent, id, at, value, error)
    case "answered", [who, id, value, *_]:
      over(agent, id, at, value)
      if (agent, id) in calls: calls[agent, id].answered = who
    case "stop", [id, *who]:
      over(agent, id, at, error="stopped")
      if who and (agent, id) in calls: calls[agent, id].stopped = who[0]
    case "back", [first, _, stands, *_]:
      backs.setdefault(agent, {})[row] = first
      for a in running(agent, row):  # a new window hears first what runs, and then the past
        if a.kind == "back" or a.name not in stands: over(agent, a.name, at, error=None if a.kind == "back" else "stopped")
    case "created", _:
      if row > 1:  # a copy, or one that ended and hears again: what ran before this is over
        for a in running(agent, row): over(agent, a.name, at)
      if row > 1 and w[2:] != [{}]:  # what stands before this came with a copy, and stays with its source
        own["born"] = at
        put("note", at, key, agent, text=f"{agent} began here as a copy, and what is above came with it", style="dim")

def fronted(said):
  """A name that stands in front of a message, and what is said behind it, as the session reads it. With no name there: "" and all of it."""
  m = re.match(r"@([\w.-]+)[,:]?\s+(?=\S)", said)
  return (m[1], said[m.end():]) if m else ("", said)

def landed(text, at):
  """What this person sent stands in the log now, so it waits no more. The session takes the name in front away when it leads somewhere."""
  sent = next((k for k, p in state("sent").items() if text in (p["text"], fronted(p["text"])[1]) and at >= p["at"] - 2), None)
  if sent: del state("sent")[sent]; me.dirty = True

def past(entries, name, before):
  """A part of the past of a view, from before what is here. A call among them runs only when the session said that it is open."""
  asked, me.asking, known, many = me.asking or not me.whole, None, {*calls}, len(items)
  if asked: me.past[name] = before  # else it is the last page once more, for what an agent said that began while the link was cut
  lasts = {f["agent"]: agents.setdefault(f["agent"], State()).get("last") for f in entries}
  for agent in lasts: agents[agent]["last"] = ""
  for f in entries: entry(**f)
  for agent, last in lasts.items(): agents[agent]["last"] = last or agents[agent].get("last")
  for k in calls.keys() - known:
    a = calls[k]
    if a.end is None: a.guess, a.end = True, a.at; touched.add(a)
  arranges()
  me.empty = 0 if len(items) > many else me.empty + bool(asked)
  emit("grown", 0, 0)
  if not me.paged and name == view.agent:
    me.pages += 1
    key = (places.get(view.agent) or [""])[0]
    if behind() and me.pages < 10 and (view.agent not in me.past or key and not any(i.key == key for i in items)): more()  # he read further up, so the page holds until that is here
    else: me.paged = True; stands_whole()

def stands_whole():
  """The page shows by itself once its past is here and who lives is known, since the side and the input tell that."""
  if me.paged and me.known and not me.whole: me.whole = True; emit("shows", view.agent)

def behind():
  """Whether more of the past of this view stands in the session, as far as is known here."""
  return not view.read and me.past.get(view.agent, "") is not None and not any(first == 0 for first, *_ in left_by(view.agent))

def more():
  """Ask for what this view showed before what is here. Main has in it what others told people, by its time, so no gap stands there."""
  if me.linked and not me.asking and behind(): me.asking = view.agent; do("send", {"view": view.agent, "before": me.past.get(view.agent), "most": PIECE << min(me.turned.get(view.agent, 0), 2)}); me.turned[view.agent] = me.turned.get(view.agent, 0) + 1
PIECE, me.turned = 300, {}  # rows: some screens of a page. A long run is one row there, so each next piece is larger, up to four times

def late():
  """Whether he waits for the past of this view for so long that he must read why."""
  if me.whole: return False
  again(max(me.began + 1 - me.now, 0.5))
  return me.now - me.began >= 1

def held(name, *x):
  """A part of the page. Until the past of the view is here it stands as the last window of this person left it, so a window that begins anew shows no empty page. One that looks at files or asks a kit, as for the limits of an account, stands so until that was answered, or for ten seconds."""
  if not me.whole and name in me.held: return me.held[name]
  me.frame.pop("late", None)
  node = show(name, *x)
  if "late" in me.frame and name in me.held and me.now - me.began < 10: return me.held[name]
  if me.frame.get("late") == "session" and me.back and not me.held: me.frame["bare"] = True  # a program of a kit takes up to a second on a busy machine, so the page of another session waits for none
  if me.whole: me.shown[name] = node
  return node

class Flow:
  """What a call that runs wrote so far. For a reply it is the program as its model writes it, and why it waits."""
  down = until = tries = thought = 0  # since when no answer comes, when it is asked next, how often it was, and the tokens of its thought
  def __init__(self): self.raw = self.text = self.waits = self.thinks = ""
  def add(self, name, new):
    if not name.startswith("reply"): self.text = (self.text + new)[-20000:]; return
    *whole, self.raw = (self.raw + new).split("\n")
    for l in whole:
      try: l = json.loads(l)
      except ValueError: continue
      if "again" in l: self.text, self.thinks, self.thought = "", "", 0
      self.thinks, self.thought = (self.thinks + (l.get("thinks") or ""))[-20000:], l.get("thought") or self.thought
      if "text" in l: self.text += l["text"]; self.waits = ""
      if "waits" in l: self.waits = l["waits"]; self.down, self.until, self.tries = (l.get(k) or 0 for k in ("down", "until", "tries"))

seen, last_seen = {}, {}  # each look by its words, and what came last of each kind
def look(**what):
  """What the session sees and no log has: paths="word", files=[patterns] with most=n, or models=True. Until it answers, this gives what was
  last seen of that kind, and then the window draws again. look(kit="git", said={...}) starts look.py of that kit where the session is, with
  said as JSON on its stdin, and gives the JSON that it prints: None at first, and {"why": ...} when it has none."""
  key, kind, kit = json.dumps(what), next(iter(what)), "kit" in what
  if kit and me.may != "command": return {"why": f"you can {me.may} here, but not run commands"}
  if kit and key not in seen:  # one that no frame asked for in the last minute goes, since each can hold 1 MB
    for old in [k for k, one in seen.items() if "asked" in one and me.now - one["asked"] > 60]: del seen[old]
  one = seen.setdefault(key, {"at": 0, "got": None if kit else [] if kind == "files" else last_seen.get(kind, [])})
  if kit: one["asked"] = me.now
  wait = 2 if kind == "files" and me.did > one["at"] or kind == "paths" and not one["got"] and me.now - me.near < 10 else 600 if kind in ("agents", "context") and me.changed < one["at"] else 10
  if me.linked and me.now - one["at"] > wait: one["at"] = me.now; do("send", {"look": key, **what})
  elif wait == 2: again(one["at"] + 2.01 - me.now)  # in a busy session a command ends each moment
  if "came" not in one and me.frame is not None: me.frame["late"] = me.frame.get("late") or ("kit" if kit else "session")
  return one["got"]

def emit(kind, *x):
  """Give an event to each function that asked for its kind."""
  for m in brought.get(("on", kind), []): call(kind, m[3], *x)

def line(said):
  """One line of the socket."""
  me.heard = me.now
  match said:
    case {"entry": f}: entry(**f)
    case {"you": who, "may": may, "people": all_}: gathered(who, may, all_)
    case {"open": entries}:
      closed = {f["said"][1] for f in entries if f["said"][0] == "done"}  # what runs stands at the end, however far back it began
      for f in entries:
        kind, name, own = f["said"][0], f"{f['said'][0]}{f['row']}", agents.setdefault(f["agent"], State())
        if {kind, name, str(f.get("line")).partition(":")[0]} & {"done", *closed}: was = own.get("last", ""); entry(**f); own["last"] = was
        if kind == "done" or name in closed or not (a := begins(f["agent"], name, kind, f["said"][1], f["said"][2:], f["at"])).guess: continue
        a.end = a.guess = None; touched.add(a); unended[:] = [*(b for b in unended if b is not a), a]  # it came in one step with the past
    case {"first": name}: me.first = name
    case {"past": entries, "view": name, "before": before, **more_}:
      if not me.whole and view.agent == me.asking and name == me.first: view.agent = name  # the one that this window was left on is gone
      for agent, row in more_.get("rows", {}).items(): me.last[agent] = max(me.last.get(agent, 0), row)
      past(entries, name, before)
    case {"kept": key, **more}:
      if more.get("text"): put("talk", me.now, who="furb", mine=False, to="", about="", text=more["text"])
      if one := state("sent").get(key):
        if one["text"] and not more.get("text"): one["got"] = True
        else: del state("sent")[key]
        me.dirty = True
        emit("kept", one, more)
    case {"refused": key, "why": why} if not str(key).endswith(".keep"):  # a draft that was not kept says itself again
      one = state("sent").pop(key, None)
      emit("refused", one, why)
      notice(f"{REFUSED}{why}", "bad", 30)
      me.dirty = True
    case {"named": {"was": was, "is": name}}: takes_name(was, name)
    case {"waits": now}: waits.update(now)
    case {"halted": now}: halted[:] = now; plays.clear(); plays.update(said.get("plays", ()))
    case {"agents": dict(now)}:
      me.told, me.changed = me.told or look(agents=True) is not None, me.now  # so its commands are here before the model shows
      for name, about in now.items():
        if about is None: ends(name)
        else:
          if (was := agents.setdefault(name, State()).get("folder", ".")) != about.get("folder", was):  # what it found there is elsewhere
            last_seen["paths"] = []; seen.update({key: {"at": 0, "got": []} for key in seen if key[:9] == '{"paths":' and json.loads(key).get("to") == name})
          agents[name].update(about); me.anew = me.anew and name != me.opened
    case {"commands": now}: me.commands = {**me.commands, **now}
    case {"config": now}: me.config = now
    case {"seen": key, "bytes": dict(got)}: arrives(shots.get(key.partition(" ")[2]) or types.SimpleNamespace(size=None), **got)
    case {"seen": key, "paths": paths, **more}: me.quiet = 0; seen[key].update(got=paths, came=True, fault=more.get("fault")); last_seen["paths"] = paths
    case {"seen": key, **got} if key in seen:  # a kit can ask by itself, as for an image that got lost
      if not got: seen[key]["at"] = me.quiet = 0  # a newer word came first: a frame asks it again if he is back at it
      for kind, value in got.items():
        if "came" not in seen[key] or seen[key]["got"] != value: me.quiet = 0
        seen[key]["got"] = value; seen[key]["came"] = True
        if kind != "kit": last_seen[kind] = value
      if "agents" in got: lives(got["agents"])
    case {"flow": [agent, name, text]}: live.setdefault((agent, name), Flow()).add(name, text)
  if touched: arranges()


REFUSED = "not done: "
def send(**said):
  """Say an event in the name of this person. It stands in the state until the log holds it, so neither a lost link nor a kill loses it."""
  said = show("says", said) or said
  if trail.next and said.keys() & {"say", "command", "answer"}: trail.next = []  # he goes on from here
  if "say" in said or "command" in said: said = {**said, "to": said.get("to") or me.first}  # one with no agent goes where he chose last
  if "say" in said and not me.lent: send(choose=True, to=said["to"])  # so his phone reaches it too. To look at an agent chooses nobody
  notices[:] = [n for n in notices if n[0][:len(REFUSED)] != REFUSED]  # it told of what he said before
  me.count += 1
  key = me.lent or said.get("key") or f"{me.id}.{me.count}"
  state("sent")[key] = {"at": me.now, "got": False, "text": said.get("say") or said.get("command") or "", "line": {"key": key, **said}}
  save()
  do("send", state("sent")[key]["line"])  # also with no link: the step of a key is the one that gives it the right to go later

def promise(**to):
  """At a key or click: the right to send his draft a moment later as his enter does, by later() that this gives, to the agent of to.
  It holds 10 s, and gives whether it went: his next key or click ends it, and the words then stay in the input."""
  me.count += 1
  key, kit = f"{me.id}.{me.count}", sys._getframe(1).f_globals["__name__"]
  do("promise", {"key": key, **to})
  mine = me.promised = key, me.now + 10
  def later():
    if me.promised != mine or me.now > mine[1] or taker() or sys._getframe(1).f_globals["__name__"] != kit: return False
    me.promised, me.lent = None, key
    try: press("enter")
    finally: me.lent = ""
    return key in state("sent")
  return later

def tipped():
  """What the thing under the pointer tells now. It is asked again in each frame, so no tip outlives what it told of."""
  what, _, rest = me.rests.removeprefix("tell ").partition(" ")
  me.tip = call(f"tip of {what}", f, rest) if (f := sorts("tip").get(what)) else None

def asks_keys():
  """The view that an agent opened: it takes no key before tab or a click, as a Dialog, and his input stands below it meanwhile."""
  return None if taker() else next((d for d in reversed(dialogs) if getattr(d, "asks", False) and type(d) is not Dialog), None)
def pressed(name):
  """A press on a thing. The function of its first word takes it, else the newest dialog or key that asked for a click."""
  what, _, rest = name.removeprefix("tell ").partition(" ")  # a large ground takes a press and lights nothing
  me.tip = None
  emit("pressed", name)
  f = sorts("click").get(what)
  if name and what != "key" and (d := asks_keys()) and (not f or f.__module__ == d.__module__): dialogs.lift(d)
  if f: call(name, f, rest)
  elif name: press("click", name)

# What comes in, and what goes out.

def receive(kind, *x):
  said = x[0] if kind == "line" else {}
  its = [said["entry"]["agent"]] if "entry" in said else said.get("flow", ())[:1] or [name for k in ("waits", "commands", "agents") for name in said.get(k, ())]
  me.seq += "flow" not in said  # what one frame worked out holds no more, also when the next one comes later
  me.news += "flow" not in said and kind not in ("type", "wheel", "rest", "laid", "cell")  # what can change how an agent stands
  gap = (0.2 if view.agent in its else 1) if its else 1 if "seen" in said and "bytes" not in said else 0
  me.quiet = gap if me.quiet is None else min(me.quiet, gap)
  me.acting = kind in ("key", "type", "paste", "click", "menu") and x[0][:5] != "wheel"
  if me.acting: me.promised, me.focused, looks.away = None, True, False
  if me.acting or kind in ("wheel", "focused", "size", "rest"): me.near = me.now
  if me.acting and kind != "type" and x[0][:7] != "notice ": notices[:] = [n for n in notices if n[1] != "bad"]  # his next act ends it
  match [kind, *x]:
    case ["open", about, old, *others]: _opens(about, old or {}, sum(others, []))
    case ["left", had]: me.left, me.paper = had, had["paper"]
    case ["kit", name, code]: load(name, code)  # it came or changed while the window stands, and the next one has it from its start
    case ["goes"]:  # a newer build or a new sandbox stands here in a moment
      leaves(); state("said", those=[]).those = notices; do("keep", kept, True)
    case ["size", wide, high]: me.room += high - me.height; me.held, me.wide, me.height = me.held if [wide, high] == [me.wide, me.height] else {}, wide, high  # it comes too when only the size of a cell got known
    case ["cell", size]: me.cell = size
    case ["laid", it, skip, rows, hits, *room]: me.skip, me.rows, me.hits, me.room = skip, rows, hits, *(room or [me.height - 6]); laid(it)
    case ["line", said]: line(said)
    case ["home", path]:
      if (path := (path or "").rstrip("/")) != me.home: me.home = path; marked.cache_clear()
    case ["linked"]:
      me.linked, me.why, me.tied, me.sees = True, "", me.now, None
      live.clear()
      for one in seen.values(): one["at"] = 0
      do("send", {"window": True, "entries": {**me.last}, "last": 0, "view": me.first, "most": PIECE} if me.whole else {"window": True, "view": view.agent, "most": PIECE})
      if not me.whole: me.asking = view.agent
      for shot in shots.values(): shot.asked = 0
      me.told = False
      # In the order in which they were said: a window that began anew read them sorted by their keys, where 10 comes before 2.
      for one in sorted(state("sent").values(), key=lambda o: (o["at"], len(o["line"]["key"]), o["line"]["key"])): do("send", one["line"])
    case ["lost", why]:
      if me.linked or not me.since: me.since = me.now
      me.linked, me.why, me.asking = False, why, None
    case ["said", name, what] if name in helpers:
      one = helpers[name]
      if isinstance(what, dict): one.busy = what.get("busy", one.busy)
      call(f"a program of {one.kit}", one.heard, what)
    case ["ended", name, why] if name in helpers:
      one = helpers.pop(name)
      one.why = why
      if why: notice(f"{one.file} of {one.kit} ended: {why}", "bad", 20)
      call(f"a program of {one.kit}", one.heard, None)
    case ["newer"]:
      those = sorted({one.kit for one in helpers.values() if one.busy})
      notice("furb updates itself when " + (" and ".join(those) + " is done" if those else "nothing is selected here"), stay=2)
    case ["paper", color]: me.paper = color
    case ["focused", value]: me.focused = bool(value); looks.away = not value
    case ["note", said]: notice(said, "bad", 30)
    case ["release" | "releases", *_]: me.releases = True
    case ["key", name]: press(name, over=True)
    case ["type", said]: press("type", said, over=True)
    case ["paste", said]: press("paste", plain(said.replace("\r\n", "\n").replace("\r", "\n")), over=True)
    case ["click", name, *_]:  # beside what stands over the page a press of his shuts that alone
      what = name.removeprefix("tell ").partition(" ")[0]
      if what != "float" and (what == "key" or not (dialogs and getattr(dialogs[-1], "shuts", lambda _: False)(what)) and what != "plate"): pressed(name)
    case ["rest", name]:
      me.rests = name
      tipped()
    case ["wheel", name, on]:
      what, rows = on.removeprefix("tell ").split(" ")[0], -3 if name == "wheelup" else 3
      if f := sorts("wheel").get(what): call(f"wheel over {what}", f, rows)
      else: press(name)  # a dialog has the keys, and the wheel too
  emit("read" if kind == "line" and str(x[0].get("seen") or "").startswith("reads ") else kind, *x)  # a text to read is no line of the talk

def _opens(about, old, others):
  """A window begins, and knows nothing of the session yet. The kits of its snapshot stand here, and what they said counts from now."""
  for at in [one.pop("torn") for one in (old, *others) if "torn" in one]: notice(f"this window lost what it kept: its file was torn, or of a furb that keeps it in another form, and is kept beside {at}", "warn", 60)
  me.__dict__.update(about, wide=about["width"], began=me.now, back=bool(old or me.left))
  me.offset = int(about["zone"][:3] or 0) * 3600 + int(about["zone"][:1] + about["zone"][3:] or 0) * 60  # as `date` says it: +0530
  left = me.left
  for name, had in old.items(): state(name).update(had)
  notices[:] = [n for n in state("said", those=[]).those if n[2] > me.now] + [[said, style, at + me.now] for said, style, at in notices]
  spaces = {m[0]: m[3].__globals__ for m in made}
  dialogs[:] = stood(spaces)
  if me.anew and me.opened: view.agent = me.opened
  me.focused = me.anew or not looks.away  # a terminal tells only a change of it, and a new sandbox heard none
  if left and [left.get("session"), left["view"], left["size"]] == [me.session, view.agent, [me.wide, me.height]]: me.held = left["parts"]

def laid(those):
  """How tall things are now, each by its key. The room said at which place each one stands."""
  me.laid.update(those)
  for key, rows in those:
    if (at := me.at.get(key)) is not None: heights[at] = rows

def leaves():
  """The page in its parts, which the next window shows until the session has told it its own."""
  do("parts", {"session": me.session, "view": view.agent, "size": [me.wide, me.height], "paper": me.paper, "theme": me.looks, "parts": me.shown if me.whole else me.held})

def draw():
  gap, me.quiet = me.quiet, None
  if me.linked and me.sees != view.agent: me.sees = view.agent; do("send", {"view": view.agent, "most": 0})  # for its commands
  next_ = max(me.drawn + (me.now - max(me.near, me.began) > 60), min(me.then or 1e300, me.drawn + (gap or 0)))  # what others write shows with the next frame, and with nobody at the keys for a minute it draws once a second
  if me.near != me.now > 0 and not me.dirty and me.now < next_: me.due = min(me.due or 1e300, next_); return None
  me.frame, opens = {}, not me.whole and me.now - me.began < 1
  early = not me.whole and me.now - me.began < 10
  hands = ("wait" if dialogs else "early") if early else "" if all(map(lasts, dialogs)) else "full"  # his keys wait for their view, a press for the past, and a newer build for him
  if hands != me.hands: me.hands = hands; do("hands", hands)
  if opens or early: again(me.began + (1 if opens else 10) - me.now)
  if opens and me.back and not me.held: return None  # what stands on the screen stays until the page is here
  try:
    tree = drawn()
    if "bare" not in me.frame or me.now - me.began >= 1:
      me.drew = me.frame.get("drew")  # the key of the item that this frame ends with, and whether it is the last. A page that is held back was never laid out, so what the terminal said of an older one would move him
      return tree
    again(me.began + 1 - me.now)  # after a kill nothing of the last page stands here, so the first one comes with what its parts ask for
  finally: me.frame, me.then, me.drawn = None, me.due, me.now
def over_page():
  """Whether a sheet that has the keys stands over the page. It is as the last window left it until the session told this one its page, since a view of a kit stands here later than furb."""
  return me.held["over"] if not me.whole and "over" in me.held else me.shown.update(over=(o := bool((d := lies("sheet")) and d.on))) or o
def drawn():
  notices[:] = [n for n in notices if n[2] > me.now]
  if me.tip: tipped()
  if notices: again(min(n[2] for n in notices) - me.now)
  known = {n[0] for n in notices}
  side = held("side")  # it comes first, since each other widget measures by the width that it leaves
  wide = me.wide - (side[1]["w"] if side and side[0] != "o" else 0)
  if wide != me.width: me.width = wide; me.laid.clear(); heights[:] = [-1] * len(heights)
  me.beside = wide < me.wide
  tree = show("screen") or text("no widget draws the screen")
  if painted: forgets()
  if side: tree = row([tree[0], {**tree[1], "grow": True}, *tree[2:]], behind_it(side, over_page()))
  if (theme := show("theme")) != me.theme:
    me.theme, me.looks = theme, {**theme, **{f"{name}-air": look[3:] for name, look in theme.items() if look[:3] == "on:"}}
    do("theme", me.looks)  # with each paper as an ink too
  if (me.whole or late()) and (status := show("status")) != me.status:
    me.status = status
    kind, said, *asked = [homed(re.sub(r"[\0-\x1f\x7f-\x9f]", "", str(one))) for one in status]  # no sign of control in a status
    do("act", {"status": [kind, base64.b64encode(said.encode()).decode()]})
    if asked and looks.told != asked[0]:
      looks.told = asked[0]
      if not me.focused: do("act", {"notify": f"furb in {me.folder.split('/')[-1]}{f': {asked[1]}' if asked[1:] else f' asks: {said}'}"})
  if me.whole:  # the next window begins here, also after a kill: soon after he scrolled or typed, or he is back on an old page
    if me.near > me.left_at and me.now - me.near >= 0.3 or me.leaves and me.now >= me.leaves: me.leaves, me.left_at = 0, me.now; leaves()
    elif len(items) != me.had: me.had, me.leaves = len(items), min(me.leaves or me.now + 1, me.now + 1); again(1)  # for a kill
    elif not me.leaves: me.leaves = me.now + 4; again(4)
    if me.near > me.left_at: again(0.3)
  if me.whole: emit("drawn", view.agent)  # what must outlive a kill is kept as it changes, since a kill says no word before it
  if me.whole: panels.those = [[d.__module__, getattr(d, "__name__", type(d).__name__), getattr(d, "on", True), getattr(d, "asks", False)] for d in dialogs if lasts(d)]
  if me.dirty: me.dirty = False; do("keep", kept, False)
  if {n[0] for n in notices} - known: again(0)  # a widget failed after the row that tells it was drawn
  return tree
