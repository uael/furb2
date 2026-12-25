from hands import Hand, W
import json, re, types

HOME = "crates/furb-client/widgets/"

def plain(node): return "".join(re.findall(r'\["([^"]*)"', json.dumps(node, ensure_ascii=False)))
def kit(h, name): return next(m[3].__globals__ for m in h.furb.made if m[0] == name and hasattr(m[3], "__globals__"))
def talk(h, words): return next(i for i in h.own["items"] if i.sort == "talk" and words in i.text)

def between_agents(change):
  """What a command gave the agent that had asked for it stands as a row between the two, and never like a message to a person."""
  h = Hand(change); h.line(agents={"kid": {"model": "opus/high"}}); row = h.entry("command", "kid", "/look", cause="")
  h.entry("say", f"command{row}", "kid", f"command{row}", "[[39, 34729]]", False)
  i = talk(h, "34729"); said = plain(h.own["show"]("talk", i))
  assert i.to == "kid" and "main to kid" in said, said

def whole_name(change):
  """A command that is written to its end stands with those alone whose name begins so, and never with one that only has the word in it."""
  h = Hand(change); h.line(commands={"main": [{"name": n, "kit": "furb", "label": about, "about": f"{about}.", "words": []} for n, about in (("model", "Take another"), ("models", "All"), ("pick", "Use this model"))]})
  got = {so: [one[0] for one in h.own["commands"](so) if one[0] != "login"] for so in ("mode", "model")}
  assert got == {"mode": ["model", "models", "pick"], "model": ["model", "models"]}, got

def one_form(change):
  """The model and its effort are two words from the first moment on, also before the kit of the model said which efforts it has."""
  h = Hand(change); said = plain(h.own["show"]("steers", "main", ""))
  assert "opus  high" in said and "opus/high" not in said, said

def long_path(change):
  """A long path of a file that an agent wrote for itself gives way at its front, so what changed in it and the time still stand."""
  h = Hand(change); said = h.own["file_as"]("/tmp/" + "deep/" * 40 + "term.rs")[0]
  assert said.endswith("/term.rs") and len(said) <= h.own["me"].width // 2, said

def clock_above(change):
  """On the page of one agent the time of a message stands above its words, at the right, and never at the end of a row of its first sentence."""
  h = Hand(change); h.line(agents={"kid": {"model": "opus/high"}})
  h.line(entry={"agent": "kid", "row": 1, "cause": "room", "at": h.now[0], "said": ["say", "room", "", "", "The hook stands."]})
  h.own["view"].agent = "kid"; rows = h.own["show"]("talk", talk(h, "The hook"))[2]; rows = rows[2] if rows[0] == "c" else rows
  first, words = json.dumps(rows[0]), json.dumps(rows[1:])
  assert '"right"' in first and "hook" not in first and "The hook stands." in words and '"right"' not in words, rows

def beside_quote(change):
  """A message that begins with a quote has its time beside the first row of the quote, and no empty row above it."""
  h = Hand(change)
  def timed(node): return [node] if node[:1] == ["t"] and "right" in node[1] else [t for one in node if isinstance(one, list) for t in timed(one)]
  for said in ("> the old words\n\nand mine", "> - one of a list\n\nand mine", "# a head\n\nand mine"):
    h.entry("message", "@ada", "", "", said, cause=""); at = [plain(t) for t in timed(h.own["show"]("talk", talk(h, said)))]
    assert len(at) == 1 and re.search("old|list|head", at[0]), (said, at)

def names_stops(change):
  """What furb asks an agent by itself says so, and while it runs beside a program each stop names what it ends."""
  h = Hand(change); row = h.entry("ask", "", "main", "str", "Look for a faster way.", []); h.entry("ask", f"ask{row}", "str", "Look for a faster way.", [], "main", cause=""); said = plain(h.own["show"]("talk", talk(h, "faster way")))
  assert "by itself" in said and "stop this" in said and h.own["asks_itself"]("main"), said

def names_matter(change):
  """What a message is about has the title of that thing, and with none no row stands there, since a piece of his words names nothing."""
  h = Hand(change, ["wishes"]); own, about = kit(h, "wishes"), h.own["about_what"]; one = {"id": "wish1", "words": "and so on among way too many"}
  own["of_id"] = lambda id: one if id == "wish1" else None
  bare = about("wish1"); one["title"] = "Fewer agents"
  assert (bare, about("wish1"), about("notes.py")) == ("", "“Fewer agents”", "notes.py"), (bare, about("wish1"), about("notes.py"))

def one_path(change):
  """The folder above the page is one path in its order."""
  h = Hand(change); h.rests(); said = plain(h.own["show"]("top"))
  assert "/home/ada/room" in said, said

def whole_numbers(change):
  """In a row that is full the way to the folder goes, and what changed in it stands whole."""
  h = Hand(change, ["git"]); own, me = kit(h, "git"), h.own["me"]; me.folder, me.beside = "/home/ada/" + "deep/" * 8 + "room", False
  own["stands"] = lambda: ({"branch": "a-branch-with-a-long-name", "more": 2512, "less": 800, "files": 3}, {}); own["checked"] = lambda pull: []; me.width = 84
  tight = plain(h.own["show"]("top")); me.width = 140; wide = plain(h.own["show"]("top"))
  assert "deep/" not in tight and "room" in tight and "−800" in tight and "deep/room" in wide, (tight, wide)

def own_account(change):
  """The foot speaks of the account that answers here, and of the others only while none can."""
  h = Hand(change, ["claude"]); own = kit(h, "claude"); h.own["me"].beside = False; far = h.now[0] + 3600
  def account(name, share, free): return types.SimpleNamespace(name=name, windows={"five_hour": (share, far)}, opens=0 if free else far, free=free)
  def says(*those): own["accounts"] = lambda: [*those]; return plain(h.own["show"]("counts"))
  calm, full = says(account("one", 0.2, True), account("two", 1, False)), says(account("one", 1, False), account("two", 1, False))
  assert "two" not in calm and "full until" in full, (calm, full)

def comes_down(change):
  """What he sends brings the page to its end, a command as well as words, and a command that only this window runs leaves him where he reads."""
  h = Hand(change); where = h.own["where"]
  for n in range(9): h.entry("say", "room", "", "", "a line\n\n" * 9)
  def sends(words): h.types(words); where.at, where.skip, h.own["me"].drew = 2, 0, None; h.key("enter"); return where.at
  got = [sends(words) for words in ("/effort low", "Go on", "/find line")]
  assert got[:2] == [None, None] and got[2] is not None and "command" in h.sent[0], (got, h.sent)

def cut_for_more(change):
  """A reply that its agent cut for newer words, before it had written anything, leaves no word of a stop, however late the next one begins. One that a person stopped says so."""
  h = Hand(change); h.own["me"].known = True; seen = []
  for more in [], ["@ada"]:
    h.entry("say", "@ada", "", "", "and more", True); name = h.entry("reply", "room", "opus/high", 0, [], []); h.entry("stop", f"reply{name}", *more, cause=""); h.step(far=9)
    seen.append(plain([h.own["show"]("program", i) for i in h.own["items"] if i.sort == "program" and i.call.name == f"reply{name}"]) + plain(h.own["show"]("feed") or ""))
  assert "stopped" not in seen[0] and "stopped" in seen[1], seen

def begins_first(change):
  """While the kits of an agent begin their work, before its model reads his first words, the foot says that it works and since when. It offered to stop what it did not name."""
  h = Hand(change); h.own["me"].known = True; h.line(waits={"main": {"setup": []}})
  for _ in range(4): h.step(far=2)
  assert re.search(r"Working \ds.*esc esc stop", said := plain(h.own["show"]("foot"))), said

def his_command(change):
  """What an agent does for a command of his is told by that command, and not by the first word of the shell that does it, such as `unset`."""
  h = Hand(change); row = h.entry("command", "@ada", "/cd docks", cause=""); h.entry("bash", f"command{row}", 'unset CDPATH; to=$(cat); cd -- "$to"', "docks", 600, ".", cause=f"command{row}"); h.step(far=3)
  assert (said := plain(h.own["doing"]("main")[0])) == "/cd docks", said

LAWS = [(beside_quote, None, {W: [('first[0] == "b" and "fill"', 'first[0] == "x" and "fill"')]}), (his_command, None, {W: [('his[:5] != "/run "', 'his[:1] != "/"')]}), (cut_for_more, None, {W: [("(not stopper(a) or i.key", "(not stopper(a) and me.now - a.end < 1 or i.key")]}), (begins_first, None, {HOME + "side.py": [('"setup" in waits.get(agent, {})', '"never" in waits.get(agent, {})')]}), (comes_down, None, {W: [("  if me.count > sent_: where", "  if said[0] != '/': where")]}), (between_agents, None, {HOME + "window.py": [(' and to[:1] in ("", "@")', "")]}), (whole_name, None, {W: [("g[0] < 1 or g[2][0]", "g[0] < 9 or g[2][0]")]}),
  (one_form, None, {W: [(" or THINKS)", " or [])")]}), (long_path, None, {W: [("(clip_front(untemp(str(path)), max(me.width // 2 - 6, 24)),", "(untemp(str(path)),")]}),
  (clock_above, None, {W: [('text("", right=mark), said)', "ended(said, mark))")]}), (names_stops, None, {HOME + "inner.py": [('("  by itself", "faint")', '("", "")')]}),
  (names_matter, None, {"kits/wishes/window.py": [("short(r['title'], 36)", "short(name_(r), 36)"), (' if r.get("title") else "")', ")")]}),
  (whole_numbers, None, {"kits/git/window.py": [("front.pop(-2)", "front")]}), (one_path, None, {W: [('"/" * bool(before)', '"  " * bool(before)')]}), (own_account, None, {"kits/claude/window.py": [("([after] if after else those)", "those")]})]
