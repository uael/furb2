"""hands: what the keys and presses of a person do in the window, played on its widgets alone, with no window, no session and no build.

  uv run --no-project -p 3.15 python -B xtask/check/hands.py [law ..]

Each law is played with a planted fault too, in the lines of the widgets, and must see it."""
# /// script
# requires-python = "==3.15.*"
# [tool.furb.hands]
# when = "commit"
# reads = ["crates/furb-agent/interpreter/kernel.py", "crates/furb-agent/text/engine.py", "crates/furb-client/widgets", "kits/shortcuts/window.py", "kits/choose/window.py", "kits/git/window.py", "kits/headroom", "kits/projects/window.py", "kits/spending/window.py", "kits/store/window.py", "kits/theme/window.py", "xtask/check/hands"]
# ///
import builtins, functools, json, os, pathlib, re, statistics, sys, time, types

ROOT = pathlib.Path(os.environ.get("FURB_ROOT") or pathlib.Path(__file__).resolve().parents[2])
WIDGETS = ROOT / "crates/furb-client/widgets"
CHOOSE, PREFER, ENGINE = "kits/choose/window.py", "kits/theme/window.py", "crates/furb-agent/text/engine.py"
OFFERS = 'typing.Literal["Postgres", "SQLite"]'

# Each window of a law reads the same texts, and a planted fault changes one of them: what was compiled once is taken again. A law that measures time clears this first: code that ran before is faster, and then so is the key that it compares with. A tree of syntax can be changed by who asks for it, so it is made anew.
compile_ = builtins.compile
kept = functools.lru_cache(None)(compile_)
builtins.compile = lambda source, name, mode="exec", *x, **more: (kept if isinstance(source, str) and not x and not more else compile_)(source, name, mode, *x, **more)

class Hand:
  """A window of 120 by 40 on a session with one agent, whose clock moves with each step."""
  def __init__(self, change=None, kits=(), closed=None, had=None):
    self.change, self.now, self.out, self.row, self.page = change or {}, [1.8e9, 0], [], 0, "null"
    sys.modules["_furb"] = types.SimpleNamespace(library=lambda name: None)
    for name in "kernel", "window": sys.modules.pop(name, None)
    sys.modules["kernel"] = kernel = types.ModuleType("kernel")
    exec(compile((ROOT / "crates/furb-agent/interpreter/kernel.py").read_text() + (WIDGETS / "kernel.py").read_text(), "kernel", "exec"), kernel.__dict__)
    own = sorted((p for p in WIDGETS.glob("*.py") if p.name not in ("kernel.py", "window.py")), key=lambda p: (p.name != "widgets.py", p.name))
    kernel.begin(self.text(WIDGETS / "window.py"), [["furb", "".join(f"\x0c{p.name}\n{self.text(p)}" for p in own)]], {})
    self.kernel, self.furb = kernel, kernel.furb
    self.step(["open", {"id": "w", "session": "s", "folder": "/home/ada/room", "zone": "+0000", "width": 120, "height": 40, "opened": "", "anew": False, "far": False, "words": []}, had, *[[closed]] * bool(closed)])
    self.step(["linked"])
    self.own = next(m[3].__globals__ for m in self.furb.made if m[0] == "furb" and m[1] == "widget" and "typed" in m[3].__globals__)
    self.line(you="@ada", may="command", people=[{"name": "@ada", "owner": True, "here": True, "may": "command", "windows": 1}])
    self.line(agents={"main": {"model": "opus/high", "used": 1000, "window": 200000}}); self.line(past=[], view="main", before=None)
    self.line(commands={"main": [{"name": n, "kit": "furb", "label": about, "about": f"{about}.", "words": [{"name": word, "type": "text", "must": True}]} for n, word, about in (("model", "name", "Take another model"), ("effort", "level", "Think more or less"))]})
    for name in kits: self.step(["kit", name, self.text(ROOT / f"kits/{name}/window.py")])
    self.step(far=2)
  def text(self, path):
    said = path.read_text()
    for old, new in self.change.get(str(path.relative_to(ROOT)), ()):
      many = len(re.findall(r"(?<!\w)" * old[:1].isidentifier() + re.escape(old), said))  # a name that grew in front, as last_seen of seen, was cut in two
      if many != 1: raise LookupError(f"the place of a planted fault stands {many} times in {path.name}: {old}")  # no AssertionError: that one says that a law saw the fault
      said = said.replace(old, new)
    return said
  def step(self, *events, far=0.12):
    self.now[:] = self.now[0] + far, self.now[1] + 1
    said = json.loads(self.kernel.step(json.dumps([*self.now, events])))
    self.out += said["calls"]; self.page = json.dumps(said["waits"] or json.loads(self.page), ensure_ascii=False)
    assert not (bad := [n for n in self.furb.notices if " failed: " in str(n)]), bad  # a wrap that raises leaves out what it adds and says so in one row alone: the list of all commands had lost its field
  def line(self, **said): self.step(["line", said])
  def entry(self, *said, cause="room"): self.row += 1; self.line(entry={"agent": "main", "row": self.row, "cause": cause, "at": self.now[0], "said": [*said]}); return self.row
  def key(self, *names):
    for name in names: self.step(["key", name])
  def types(self, said):
    for sign in said: self.step(["type", sign])
  def asks(self, words, answer_type=OFFERS): return self.entry("ask", "room", "@people", answer_type, words, [])
  def rests(self):
    for _ in range(4): self.step(far=1)
  @property
  def draft(self): return self.own["draft"].text
  @property
  def sent(self): return [c[1] for c in self.out if c[0] == "send" and {"say", "command", "answer", "stop"} & {*c[1]}]

def config(*names): return {"keys": [{"key": n, "type": "number", "value": 5, "default": 5, "about": f"About {n}", "title": n, "fields": [], "file": None, "from": None} for n in names], "wrong": []}

def twice(change, kits=()):
  """A second enter on one question never answers the next one, which he has not read."""
  h = Hand(change, kits); first = h.asks("Which database?"); h.asks("Delete the old rows?"); h.rests()
  h.key("enter"); h.entry("done", f"ask{first}", "Postgres", None, cause=""); h.key("enter")
  assert [s.get("answer") for s in h.sent] == [f"ask{first}"], h.sent
  h.rests(); h.key("enter")
  assert len(h.sent) == 2, "the next question takes no answer after a second"

def digit(change, kits=()):
  """A message that begins with the number of a choice keeps that number, and the number alone still chooses."""
  h = Hand(change, kits); h.asks("Which database?"); h.rests(); h.types("2 of the tests fail"); h.key("enter")
  assert [s.get("say") for s in h.sent] == ["2 of the tests fail"], h.sent
  h = Hand(change, kits); h.asks("Which database?"); h.rests(); h.types("2"); h.key("enter")
  assert [s.get("value") for s in h.sent] == ["SQLite"], h.sent

def refused(change, kits=()):
  """An answer in his own words that is refused stays, also when he has begun to write something else."""
  h = Hand(change, kits); h.asks("Which name?", "str"); h.rests(); h.key("tab"); h.types("Lantern"); h.key("enter")
  assert [s.get("value") for s in h.sent] == ["Lantern"], h.sent
  h.types("n"); h.line(refused=h.sent[-1]["key"], why="somebody answered first")
  assert h.draft == "n" and "Lantern" in json.dumps([h.own["by"], h.own["past"]]), (h.draft, h.own["by"], h.own["past"])

def presses(change):
  """A press on the model or the effort opens its choices and leaves his draft alone."""
  for what in "model", "effort":
    h = Hand(change); h.types("a long message"); h.step(["click", what])
    assert h.own["palette_"]() and h.own["palette_"]().of == what, f"no choices of the {what} open"
    h.key("esc", "esc"); assert h.draft == "a long message", h.draft

def levels(change):
  """In the list of models, over the page and behind /model, left and right choose the level of the lit one from the first press on, each keeps its own while he goes through the others, a press does the same, and one enter takes both."""
  for over in True, False:
    def opens():
      h = Hand(change)
      if over: h.step(["click", "model"])
      else: h.types("/model ")
      h.step(far=1); key = next(c[1]["look"] for c in h.out if c[0] == "send" and "models" in str(c[1].get("look")))
      h.line(seen=key, models=[{"name": n, "kit": "furb", "ready": True, "why": "", "has": {}, "efforts": all_} for n, all_ in (("opus", ["low", "medium", "high", "max"]), ("swift", ["low", "high"]), ("tiny", []))]); h.step(far=1)
      return h
    lit = lambda: (h.own["lit_model"](), h.own["levels_of"](h.own["lit_model"]())[1])
    h = opens(); assert lit() == ("opus", "high"), lit()
    h.key("right"); assert lit() == ("opus", "max"), f"the first press of right gave {lit()}"
    h.key(*["right"] * 9, "left", "left"); assert lit() == ("opus", "medium"), f"behind the last level {lit()}"
    assert all(f'"level {one}"' in h.page for one in ("default", "low", "medium", "high", "max")), "the lit row does not name each level"
    h.key("down", "right"); assert lit() == ("swift", "low"), lit()
    h.key("down", "right"); assert lit() == ("tiny", "") and "no levels" in h.page, lit()
    h.key("up", "up"); assert lit() == ("opus", "medium"), f"opus lost its level: {lit()}"
    h.step(["click", "level 1"]); assert lit() == ("swift", "low"), f"a press on its level did not light the row: {lit()}"
    h.step(["click", "level high"]); assert lit() == ("swift", "high") and not h.sent, (lit(), h.sent)
    h.key("enter"); assert [s.get("command") for s in h.sent] == ["/model swift/high"] and not h.draft, (h.sent, h.draft)
    h = opens(); h.types("op"); h.key("left", "left"); assert lit() == ("opus", "low"), lit()
    h.types("u"); assert lit() == ("opus", "low"), f"the caret moved in the word that he seeks: {lit()}, {h.draft}"
    h.key("esc", "esc"); h.step(); assert not h.sent and not h.own["on_row"].levels, "esc kept a level"

def lit(change):
  """What is lit in the list of ctrl+p stays lit when a question comes into it, and when the row above it goes with its answer."""
  h = Hand(change); lit_ = lambda: h.own["palette_"]().rows()[h.own["palette_"]().pick].name
  h.key("ctrl+p"); h.key(*["down"] * 3); was = lit_(); h.asks("Which database?"); h.step(); assert lit_() == was, (was, lit_()); h.key("esc")
  ask = h.asks("Which port?"); h.step(); h.key("ctrl+p"); h.key(*["down"] * 3); rows, was = [one.name for one in h.own["palette_"]().rows()], lit_()
  h.entry("done", f"ask{ask}", "Postgres", None, cause=""); h.step(); now = [one.name for one in h.own["palette_"]().rows()]
  assert rows != now and lit_() == was, (was, lit_(), rows[:4], now[:4])

def first(change):
  """What fits a word of his best is lit as soon as it comes, also above a row that stood first until then: a session that came late left the search lit, and enter ran that."""
  h = Hand(change); h.key("ctrl+p"); h.types("answer main"); h.step(); p = h.own["palette_"](); was = p.found()[p.pick].name
  h.asks("Which database?"); h.step(); now = p.found()
  assert was != "Answer main" == now[p.pick].name, (was, now[p.pick].name)

def opened(change, kits=()):
  """Settings that an agent opens while he writes take none of his keys before tab, and his message goes out."""
  h = Hand(change, kits); h.line(config=config("alpha")); h.types("please stop")
  h.entry("reply", "room", "opus/high", 0, [], []); h.entry("say", "room", "", "/", "/config alpha"); h.types(" now"); h.key("enter")
  assert [s.get("say") for s in h.sent] == ["please stop now"], h.sent
  h.key("tab", "enter"); assert h.own["state"]("form").edit == "5", "after tab the settings take no key"

def fields(change, kits=()):
  """The refused value of one setting never comes into the field of another one that he edits."""
  h = Hand(change, kits); h.line(config=config("alpha", "beta")); h.types("/config"); h.key("enter")
  h.key("enter", "ctrl+u"); h.types("0"); h.key("enter", "down", "enter", "ctrl+u"); h.types("77")
  h.line(refused=h.sent[-1]["key"], why="it takes a larger number"); assert h.own["state"]("form").edit == "77", h.own["state"]("form").edit

def waits(change):
  """An agent that waits says since when nothing goes on, and not when it asked the oldest of what it waits for."""
  h = Hand(change); h.line(agents={"kid": {"model": "opus/high"}}); first = h.entry("reply", "room", "opus/high", 0, [], []); h.entry("ask", "room", "kid", "str", "Dig", [], cause=f"reply{first}"); h.entry("done", f"reply{first}", "ok", None, cause="")
  h.step(far=9000); last = h.entry("reply", "room", "opus/high", 0, [], []); h.entry("done", f"reply{last}", "ok", None, cause=""); h.step(far=60)
  rank, _, at, _ = h.own["stands"]("main"); assert rank == 2 and h.now[0] - at < 90, (rank, h.now[0] - at)

def long(name): return "\n".join(f"{name} line {n}" for n in range(40))

def pasted(change):
  """A draft with a long paste that he let go of comes back with its own text, also after another paste with as many lines."""
  h = Hand(change); h.types("fix "); h.step(["paste", long("first")]); h.key("ctrl+c"); h.types("read "); h.step(["paste", long("second")]); h.key("enter", "up", "up", "enter")
  assert [("first line 7" in s["say"], "second line 7" in s["say"]) for s in h.sent] == [(False, True), (True, False)], h.sent

def closed(change):
  """Each draft of a window that closed comes back in the next one: with what he pasted, the one that he put aside, and his Python."""
  h = Hand(change); h.types("a long plan"); h.key("ctrl+s"); h.types("why? "); h.step(["paste", long("first")])
  n = Hand(change, closed=json.loads(json.dumps(h.furb.kept))); n.types("short"); n.key("ctrl+u", "up", "enter")
  assert ["first line 7" in s["say"] for s in n.sent] == [True], n.sent
  n.key("up", "up"); assert n.draft == "a long plan", n.draft

def listed(change):
  """A list that an agent opens while he writes takes none of his keys before tab, and his message goes out."""
  h = Hand(change); h.types("please "); h.entry("reply", "room", "opus/high", 0, [], []); h.entry("say", "room", "", "/", "/help"); h.types("stop")
  assert h.own["palette_"](), "no list came"
  h.key("enter"); assert [s.get("say") for s in h.sent] == ["please stop"], h.sent
  h.key("tab"); h.types("x"); assert (h.draft, h.own["palette_"]().value) == ("", "x"), "after tab the list takes no key"

def called(change):
  """A message that no link took comes back by esc with the name of its agent, wherever he looks then."""
  h = Hand(change); h.line(agents={"kid": {"model": "opus/high"}}); h.types("@kid"); h.key("enter"); h.step(["lost", "gone"]); h.types("delete it"); h.key("enter")
  h.types("@main"); h.key("enter", "esc"); assert h.draft == "@kid delete it", h.draft

JOBS = [{"state": "jobs", "goes": True, "over": {}, "jobs": {f"job{n}": {"what": what, "text": "", "form": "every 30m", "in": 600, "paused": False, "why": "", "run": None, "by": "@ada"} for n, what in enumerate(("read the issues", "count the tests"), 1)}}]

def stacked(change, kits=()):
  """What an agent opens takes no letter that he types: a question, a list and a view stand under his draft, and under the view that he works in, whose keys the foot goes on telling. A window that begins anew keeps them there."""
  def begins(): h = Hand(change, kits); h.entry("ask", "room", "@people", "None", "", JOBS); h.line(config=config("alpha", "beta")); return h
  def opens(h, line): h.entry("reply", "room", "opus/high", 0, [], []); h.entry("say", "room", "", "/", line)
  foot = lambda h: json.dumps(h.furb.show("foot"), ensure_ascii=False)
  h = begins(); h.types("one ")
  for line, word in ("/help", "two "), ("/schedule", "three "), ("/config alpha", "four"): opens(h, line); h.types(word)
  assert h.draft == "one two three four", f"his draft is {h.draft!r}"
  n = Hand(change, kits, closed=json.loads(json.dumps(h.furb.kept))); n.types(" five"); assert "five" in n.draft, "after a restart the view of an agent took his letters"
  h = begins(); h.types("/config"); h.key("enter", "down"); was = foot(h); opens(h, "/schedule"); h.step()
  assert foot(h) == was, f"he works in his settings, and the foot tells the keys of another view: {foot(h)}"
  h.key("esc"); assert "use this view" in foot(h), f"the view of the agent does not wait behind his: {foot(h)}"
  h.key("tab", "down"); assert h.own["state"]("schedule").on == "main job2", "after tab the view takes no key"
  h = begins(); h.key("ctrl+p"); h.types("mo"); opens(h, "/schedule"); h.types("del"); assert h.own["palette_"]().value == "model", "the list that he types in lost his letters"
  assert "use this view" not in foot(h), "he types in a list, and the foot names a key that does another thing there"
  h = begins(); h.step(["kit", "other", "class Other(View):\n  def sheet(self): return sheet('Other', text('of the agent'))\n@command\ndef other(): Other.open()"]); h.types("/schedule"); h.key("enter"); opens(h, "/other"); h.step()
  over = lambda: json.dumps(h.furb.show("sheet")); assert "read the issues" in over(), f"he works in one view, and that of the agent stands in its place: {over()}"
  h.key("esc"); assert "of the agent" in over(), f"the view of the agent is not there after his: {over()}"; h.key("esc"); assert "of the agent" in over(), "esc of a draft shut the view of the agent"
  h.key("tab", "esc"); assert "of the agent" not in over() and not h.furb.dialogs, "esc shuts no view"

W, P, K, R = (f"crates/furb-client/widgets/{name}.py" for name in ("widgets", "palette", "window", "recall"))
def floats(change):
  """A press beside a menu or a list shuts it and does nothing else, and one on its own ground leaves it open."""
  h = Hand(change); h.step(["menu", "nothing", 5, 5]); h.step(["click", "tell float"]); assert h.own["now"].menu, "a press on its ground shuts the menu"
  h.step(["click", "model"]); assert not h.own["now"].menu and not h.own["palette_"](), "a press beside the menu does more than shut it"
  h.key("ctrl+p"); h.step(["click", "effort"]); assert not h.own["palette_"](), "a press beside the list does more than shut it"
  h.key("ctrl+p"); h.step(["menu", "nothing", 5, 5]); did = []; h.furb.brought["click", "probe"] = [("furb", "click", "probe", did.append, False)]
  h.own["now"].menu.those[0] = "Go", lambda: h.own["pressed"]("probe it"); h.step(["click", "do 0"]); assert did == ["it"], "what a menu over a list does is lost"
  if not h.own["palette_"](): h.key("ctrl+p")
  h.step(["menu", "nothing", 5, 5]); h.step(["click", "tell plate"]); assert not h.own["now"].menu and h.own["palette_"](), "a press on the ground of the list leaves the menu over it, or shuts both"

def works(change):
  """With an agent lit in the list behind @, the arrow to the right opens its work, and what he wrote before that name stays."""
  h = Hand(change); h.line(agents={"kid": {"model": "opus/high"}}); h.types("ask @ki"); h.rests(); h.key("right")
  assert h.own["view"].agent == "kid", "its work is not open"
  h.key("esc"); assert (h.own["view"].agent, h.draft) == ("main", "ask "), (h.own["view"].agent, h.draft)

def taken(change, kits=()):
  """The arrow up gives back what he said in this session also in a window that has no history of its own."""
  h = Hand(change, kits); h.entry("message", "@ada", "main", "", "paint the door", cause=""); h.furb.state("from here").took, h.furb.me.whole = False, True; h.step(); h.key("up")
  assert h.draft == "paint the door", h.draft

def signed_in(change):
  """A sign-in that is lit behind /model only since no model was known yet gives way to the first model, and one that he chose stays."""
  for moved in False, True:
    h = Hand(change); h.own["usage"] = lambda: {"ada_login": [[], "Sign in", "", "Sign in"], "bob_login": [[], "Sign in by hand", "", "Sign in by hand"]}
    h.types("/model "); h.rests(); h.key(*["down"] * moved); h.step(far=1)
    key = next(c[1]["look"] for c in h.out if c[0] == "send" and "models" in str(c[1].get("look")))
    h.line(seen=key, models=[{"name": "opus", "ready": True, "why": "", "has": {}}]); h.step(far=1)
    lit = h.own["found"]()[h.own["now"].pick][0]; assert lit == ("/bob_login" if moved else "opus"), (moved, lit)

def stopped(change):
  """Behind /stop stands what runs."""
  h = Hand(change); reply = h.entry("reply", "room", "opus/high", 0, [], []); h.entry("bash", f"reply{reply}", "make the lamp", "", 600, "."); h.types("/stop "); h.step()
  assert any("make the lamp" in one[1] for one in h.own["found"]()), h.own["found"]()

def on_him(change):
  """A request to an agent that waits for a person bears the sign of a question, and turns while the agent works."""
  h = Hand(change); h.line(agents={"kid": {"model": "opus/high"}}); reply = h.entry("reply", "room", "opus/high", 0, [], []); h.entry("ask", f"reply{reply}", "kid", "str", "Dig", []); h.step()
  one = next(a for a in h.own["calls"].values() if a.kind == "ask"); was = h.own["sign"](one)[0]
  h.line(entry={"agent": "kid", "row": 1, "cause": "room", "at": h.now[0], "said": ["ask", "room", "@people", OFFERS, "Which database?", []]}); h.step()
  assert was != "? " == h.own["sign"](one)[0], (was, h.own["sign"](one))

def starts(change):
  """An agent that was asked and has not begun says so for some minutes, and one that sleeps since a session began anew never reads as starting for hours."""
  h = Hand(change); h.line(agents={"kid": {"model": "opus/high"}}); h.entry("ask", "room", "kid", "str", "Dig", []); h.step(far=60)
  soon = h.own["stands"]("kid")[3]; h.step(far=9000); late = h.own["stands"]("kid")[3]
  assert (soon[0][0], late[0][0]) == ("starting", "idle"), (soon, late)

def ended(change):
  """A program that furb cut since its reply only repeated itself is no failure, in the very words of the engine, and any other fault is one."""
  h, said = Hand(change), re.search(r'Refused\("(the same statements came[^"]+)"\)', (ROOT / ENGINE).read_text())
  assert said, "the engine says it in other words"
  fell = lambda why: h.own["fell"](types.SimpleNamespace(agent="main", name="reply9", printed=f'Traceback (most recent call last):\n  File "reply9", line 7\nfurb.Refused: {why}', known={}, end=1))
  assert (fell(said[1]), fell("exit 1: make")) == (None, (7, "exit 1: make")), (fell(said[1]), fell("exit 1: make"))

def apart(change):
  """A program that shows nothing leaves no row, so what an agent says to another one stands right under no message to a person."""
  h = Hand(change); h.line(agents={"kid": {"model": "opus/high"}}); said = lambda key, to: h.own["put"]("talk", h.now[0], key, "main", who="main", text="It stands.", to=to, about="")
  said("first", ""); h.step(); h.entry("done", f"reply{h.entry('reply', 'room', 'opus/high', 0, [], [])}", None, None, cause=""); h.step(); said("then", "kid"); h.step()
  assert "then" not in h.own["stacked"](), h.own["stacked"]()

def leads(change, kits=()):
  """A press on another session says at once that it opens, since this page stands until the other window has its own."""
  h = Hand(change, kits); own = next(m[3].__globals__ for m in h.furb.made if m[0] == "projects")
  own["siblings"].rows = [{"id": "v9", "name": "shop", "folder": "/home/ada/shop", "project": "/home/ada/shop"}]; h.out.clear(); h.step(["click", "switch v9"])
  assert ["session", "v9"] in [c[:2] for c in h.out] and "Opening shop" in str(h.own["notices"]), (h.out, h.own["notices"])

def calm(change):
  """With nobody at the keys for a minute the page is drawn once a second, and his first key brings each change back at once: a window that nobody looked at took 15% of a core beside many agents."""
  h = Hand(change); h.step(far=100)
  def frames():
    each = set()
    for _ in range(20): h.entry("ask", "room", "kid", "str", "Dig", []); each.add(h.furb.me.drawn)
    return len(each)
  alone = frames(); h.types("a"); beside = frames()
  assert alone <= 4 and beside >= 8, (alone, beside)

def comes(change):
  """The page of another session stands with the first answers of that one, and waits for no program of a kit: on a busy machine one held it back for most of a second."""
  def shown(what):
    h = Hand(change); h.furb.me.began, h.furb.me.back, h.furb.me.whole = h.now[0], True, True; [one.update(came=True) for one in h.furb.seen.values()]
    h.step(["kit", "tide", f"@wrap('side')\ndef _(side):\n  look({what})\n  return [*side[:2], [text('the tide'), *side[2]]]\n"]); return "the tide" in h.page
  assert (shown("kit='tide', said={}"), shown("files=['tide.md']")) == (True, False), (shown("kit='tide', said={}"), shown("files=['tide.md']"))

def took(change):
  """A folded program whose one command failed with a code that it took shows that command and its code, and no fault of furb."""
  h, code = Hand(change), 'await bash("false", ok=None)'; reply = h.entry("reply", "room", "opus/high", 0, [], []); h.row += 1
  h.line(entry={"agent": "main", "row": h.row, "cause": f"reply{reply}", "at": h.now[0], "line": f"reply{reply}:1", "said": ["bash", "room", "false", "", 600, "."]}); ran = h.row
  h.entry("done", f"bash{ran}", [1, ""], None, cause=""); h.entry("done", f"reply{reply}", [code, 1000, {}], None, cause=""); h.step(); h.rests()
  item = next(i for i in h.own["items"] if i.sort == "program")
  try: said = str(h.own["show"]("program", item))
  except IndexError as why: said = f"it raises {why}"
  assert "exit 1" in said and "false" in said and not h.own["notices"], (said, h.own["notices"])

LAWS = [  # each with what it is played with, and the lines of its planted fault
  (twice, (), {W: [("  if me.now - now.since < 1:", "  if a.lasted < 1:")]}), (twice, ("choose",), {CHOOSE: [("and me.now - takes.since < 0.5: takes.since", "and 0: takes.since")]}),
  (digit, (), {W: [("    if me.now - at < 2: said = was + said", "    if 0: said = was + said")]}), (digit, ("choose",), {CHOOSE: [("return press(key, typed + x[0])", "return press(key, x[0])")]}),
  (refused, (), {W: [("    keeps(str(own))", "    pass"), ("    elif not by.text: by.text", "    elif 0: by.text")]}),
  (presses, None, {W: [('def _(_): opens_list("model")', 'def _(_): fill("/model ")')]}), (lit, None, {P: [("self.pick = names_.index(self.saw[1])", "pass")]}),
  (levels, None, {"crates/furb-client/widgets/recall.py": [("  if leveler(1): return\n", "")]}), (levels, None, {P: [('"level", "key"', '"key"')]}), (levels, None, {W: [("on_row.levels[name] = (all_[", "on_row.levels.clear(); on_row.levels[name] = (all_[")]}),
  (first, None, {P: [("(self.pick or not self.value and not self.of) and self.saw and", "self.saw and")]}),
  (opened, ("theme",), {K: [("d.on, d.asks = me.acting, not me.acting", "d.on, d.asks = True, False")]}), (fields, ("theme",), {PREFER: [('"").startswith("/config ") and form.edit is None: form.update(', '"").startswith("/config "): form.update(')]}),
  (pasted, None, {W: [("+ whole(draft.text)); return leaves_by()", "+ draft.text); return leaves_by()")]}), (closed, None, {"crates/furb-client/widgets/recall.py": [('whole(own_.get("text", ""), held_)', 'own_.get("text", "")')]}),
  (works, None, {R: [('[3:] == ["agent"]: name', '[3:] == [""]: name')]}), (taken, ("projects",), {"kits/projects/window.py": [("past.said, from_here.took = [*dict.fromkeys(said_), *past.said]", "past.said, from_here.took = [*past.said]")]}),
  (listed, None, {P: [('commands, agents and settings")', 'commands, agents and settings").on = True')]}), (called, None, {W: [("    back(one, \"\")", "    fill(one[\"text\"])")]}),
  (floats, None, {"crates/furb-client/widgets/window.py": [('"shuts", lambda _: False)(what)) and what', '"shuts", lambda _: False)(what) and 0) and what')]}),
  (stacked, ("theme", "schedule"), {K: [("else self.index(over)", "else len(self)")]}), (stacked, ("theme", "schedule"), {K: [("return None if taker() else next(", "return next(")]}),
  (signed_in, None, {W: [('(got[0][0][:1] != "/" or at[0] == "@")', "1")]}), (stopped, None, {W: [('stop.words = {"name": "what runs", ', "stop.words = {")]}),
  (apart, None, {W: [("if i.call.value else not i.call.error or i.call.error == \"stopped\" and not stopper(i.call))", "if i.call.value else 0)")]}),
  (leads, ("projects",), {"kits/projects/window.py": [("notice(f\"Opening {headed(one)", "str(f\"Opening {headed(one)")]}),
  (calm, None, {K: [("me.began) > 60)", "me.began) > 6000)")]}),
  (comes, None, {K: [('("kit" if kit else "session")', '"session"')]}),
  (took, None, {W: [("*rest_[1:]] if rest_ else [])]", "*rest_[1:]] * bool(rest_))]")]}),
  (on_him, None, {W: [("if on_him(a) else (spin()", "if 0 else (spin()")]}),
  (waits, None, {"crates/furb-client/widgets/side.py": [("or open_ or [0]), getattr(", "or open_ or [0]), 0 and getattr(")]}),
  (starts, None, {"crates/furb-client/widgets/side.py": [("me.now - a.at < 600", "me.now - a.at < 60000")]}),
  (ended, None, {W: [('"the same statements came five times"', '"never"')]}),
]

def fault(law, kits, change):
  try: law(change, *[kits] * (kits is not None))
  except AssertionError as why: return str(why) or "it does not hold"

def fades(change):
  """Behind the list of ctrl+p and behind a dialog the page is drawn darker, the list itself is not, and it is bright again with the last esc."""
  h = Hand(change); h.entry("say", "room", "", "", "a red door"); h.step(); assert "dimmed" not in h.page and "red door" in h.page, h.page[:900]
  h.key("ctrl+p"); h.step(); part = next((x for x in json.loads(h.page)[2][0][2] if "Search" in json.dumps(x) or "Take another model" in json.dumps(x)), None)
  assert "dimmed" in h.page and part and "dimmed" not in json.dumps(part), h.page[:900]
  h.key("esc"); h.step(); assert "dimmed" not in h.page, h.page[:900]

def notes(change):
  """The row of a program says each thing that its agent wrote over a line that did something, a remark of two lines as one, and no other remark."""
  h = Hand(change); said = h.own["noted_"]("# Build the crate\nawait bash('a')\n# a detail\nx = 1\n# Play the scenes\n# of the side.\nawait bash('b')\n", {2, 7})
  assert said == "Build the crate, then play the scenes of the side", said

def hundreds(change):
  """Two hundred commands that began at once stand in the order in which they began, also while they end in another one, and a key costs hardly more beside them."""
  kept.cache_clear(); h = Hand(change); far = lambda n: n * 77 % 200
  def key(): at = time.process_time(); h.step(["type", "a"]); return time.process_time() - at
  alone = min(key() for _ in range(9))  # the quickest of nine, since another check on the same core slows some of them
  reply = h.entry("reply", "room", "opus/high", 0, [], []); h.entry("done", f"reply{reply}", ['await asyncio.gather(*[bash(f"echo row{n}") for n in range(200)])', 100, {}], None, cause="")
  rows = [h.entry("bash", f"reply{reply}", f"echo row{n}", "", 600, "/home/ada/room") for n in range(200)]
  for n in range(120): h.entry("done", f"bash{rows[far(n)]}", [0, "ok"], None, cause="")
  h.step(["click", re.search(r'"(line main reply\d+ 1)"', h.page)[1]]); h.step(far=1); shown = [int(n) for n in re.findall(r"echo row(\d+)", h.page)]
  assert len(shown) > 99 and shown == sorted(shown), f"the rows stand as {shown[:30]}"
  assert (beside := min(key() for _ in range(9))) < 15 * alone, f"a key takes {beside * 1000:.1f} ms, and {alone * 1000:.1f} with nothing beside it"

def guards(change, kits=()):
  """The program that guards the machine for nobody in particular leaves an agent at rest as idle, and nothing says that it works."""
  h, begins = Hand(change, kits), re.search(r"(?s)_START = \'\'\'(.*?)\'\'\'", (ROOT / "kits/headroom/agent.py").read_text())[1]
  h.entry("bash", None, begins + "'headroom.py'", "", 1e9, "/home/ada/room", cause="created"); h.step(far=60)
  how, runs = h.own["stands"]("main"), h.own["going"]()
  assert how[0] == 3 and not runs, (how, [a.words[0][:40] for a in runs])

def finds(change):
  """An agent that gives /find with a word while he writes seeks that word, and his draft stays as it was, also behind tab and esc."""
  h = Hand(change); h.types("my own words"); h.entry("reply", "room", "opus/high", 0, [], []); h.entry("say", "room", "", "/", "/find heard"); h.step()
  assert (h.draft, h.own["now"].seek) == ("my own words", "heard"), (h.draft, h.own["now"].seek)
  h.key("tab", "esc"); assert (h.draft, h.own["now"].seek) == ("my own words", None), (h.draft, h.own["now"].seek)

def begins(change):
  """The first page ends with his first words, also while they wait for the link, and it does not come back in a window that began anew before they went."""
  def whole(h): h.own["lives"]([{"name": "main", "ended": False, "model": "opus/high"}]); h.own["stands_whole"](); h.step(); return h
  h = whole(Hand(change)); assert h.own["fresh"](), "a new session has no first page"
  h.step(["lost", "gone"]); h.types("go"); h.key("enter"); h.step(); assert not h.own["fresh"](), "his words wait for the link, and the first page still stands"
  n = whole(Hand(change, had=json.loads(json.dumps(h.furb.kept)))); assert not n.own["fresh"](), "the first page came back over words that wait"
  n.own["me"].whole = False; n.own["me"].held["fresh"] = True; assert not n.own["fresh"](), "the first page came back until the session was read"

LAWS += [
  (begins, None, {W: [("view.read or begun() or", "view.read or items or")]}), (begins, None, {W: [('me.held.get("fresh") and not begun())', 'me.held.get("fresh"))')]}),
  (guards, ("headroom",), {"kits/headroom/window.py": [("return below or not a.by and", "return below or 0 and")]}),
  (finds, None, {W: [("  search(said)\n", "  search()\n  if said: press('type', said)\n")]}),
  (notes, None, {W: [('of = [notes[m] for', 'of = not said and [notes[m] for')]}), (fades, None, {K: [('bool((d := lies("sheet")) and d.on)', "False")]}),
  (hundreds, None, {W: [("str(a.value[0]), sorted(programs.get((a.agent, a.name), []), key=lambda b: b.row)", "str(a.value[0]), sorted(programs.get((a.agent, a.name), []), key=lambda b: -b.row)")]}), (hundreds, None, {W: [("def foot():\n", "def foot():\n  [1 for a in running() for b in calls.values() for _ in range(90)]\n")]}),
]

def vast(change, kits):
  """The changes of 200 files with 10,000 lines stand at once, and the wheel over them, folded and open, costs hardly more than a key in the talk."""
  kept.cache_clear(); h = Hand(change, kits); asks = [".furb/git/changes.diff", ".furb/git/threads.jsonl"]
  def took(*event): at = time.process_time(); h.step([*event]); return time.process_time() - at
  alone = statistics.median(took("type", "a") for _ in range(9)); h.key(*["backspace"] * 9); h.types("/changes"); h.key("enter")
  lines = [f"diff --git a/part{n // 20}/file{n}.py b/part{n // 20}/file{n}.py\n" + "\n".join(f"@@ -{at},9 +{at},9 @@\n" + "\n".join([f"   kept = {k}" for k in range(4)] + [f"{sign}  value{k} = call({k}, '{sign}')" for sign in "-+" for k in range(5)]) for at in range(1, 201, 40)) for n in range(200)]
  first = took("line", {"seen": json.dumps({"files": asks}), "files": [[asks[0], 'HEAD 1\n["/home/ada/room", ""]\n' + "\n".join(lines)], [asks[1], ""]]})
  assert "200 files" in h.page and "+5000" in h.page, "the changes do not show"
  own = next(m[3].__globals__ for m in h.furb.made if m[0] == kits[0]); folded = statistics.median(took("key", "wheeldown") for _ in range(9))
  own["view"].shut = []; took("key", "home"); open_ = statistics.median(took("key", "wheeldown") for _ in range(9))
  assert first < 90 * alone and max(folded, open_) < 9 * alone, f"the first rows take {first * 1000:.0f} ms, a turn of the wheel {folded * 1000:.1f} folded and {open_ * 1000:.1f} open, and a key in the talk {alone * 1000:.1f}"

LAWS += [(vast, ("git",), {"kits/git/window.py": [("own.sums.get(path, (0, 0))\n    written", "[sum(x[0] == s for x in own.rows if x[3] == path) for s in '+-']\n    written")]})]

sys.modules["hands"] = sys.modules[__name__]
for path in sorted((ROOT / "xtask/check/hands").glob("*.py")):  # a law in a file of its own, so two that are made at once never meet in this one
  own = {}
  exec(compile(path.read_text(), str(path), "exec"), own)
  LAWS += own["LAWS"]

def main(names):
  bad, those = [], [one for one in LAWS if not names or one[0].__name__ in names]
  for law, kits, plant in those:
    called = " with ".join([law.__name__, *(kits or ())])
    if why := fault(law, kits, None): bad.append(f"FAULT {called}: {law.__doc__} {why[:600]}")
    elif not fault(law, kits, plant): bad.append(f"NOT SEEN {called}: what was planted")
  print(*bad, f"{len(those)} laws of the hand, each with its planted fault, {len(bad)} faults", sep="\n")
  sys.exit(bool(bad) or not those)

if __name__ == "__main__": main(sys.argv[1:])
