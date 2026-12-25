"""store, in the window: /kits lists each power of furb: what is on, what was made here, and what others published on GitHub. One press turns one on or off, and the page of a kit says what it does before it runs."""
MAKER = 22837557  # who makes furb, by the number that GitHub gave him, which no other account can take
WEB = "https://github.com"
own = state("kits", open=False, find="", front=[], wide=False, page={}, at=["", ""])  # front: those that were on as he opened the list. wide: he unfolded the kits of others. page: the kit that he looks at. at: the row of the keys, by its name and heading
had = types.SimpleNamespace(sent={}, typed="", at=0.0)  # what he asked for a moment ago, by kit: the act, and when

# What is known.

def here_(): return look(kit="store", said={}) or {}
def others_(words=""):
  """What others published, as the session last heard it. GitHub gives a hundred at once, so only of more than these his words are sought there."""
  got = look(kit="store", said={"others": ""})
  if words and (got or {}).get("all", 0) > 100:
    if had.typed != words: had.typed, had.at = words, me.now
    if me.now - had.at < 0.6: again(0.6 - me.now + had.at)
    elif more := look(kit="store", said={"others": words}): return {**got, "kits": [*got["kits"], *(one for one in more.get("kits", []) if one not in got["kits"])]}
  return got
def anew_():
  """Ask again what stands here. What was known holds until the answer, since a key can come in between."""
  for key, one in seen.items():
    if key.startswith('{"kit": "store"') and "others" not in key: one["at"] = 0

def on_(name):
  """Whether a kit is on. What he just chose counts until the session has it."""
  stands = next((bool(one["value"]) for one in me.config["keys"] if one["key"] == f"kits.{name}.on"), False)
  act, at = had.sent.get(name, ("", -99))
  if act not in ("on", "off") or me.now - at > 20 or stands == (act == "on"): return stands
  again(1)
  return act == "on"

def switches():
  """Each kit that stands here as (its name, its title, what it is for, whether it is on)."""
  those = [(m[1], k) for k in me.config["keys"] if (m := re.fullmatch(r"kits\.([^.]+)\.on", k["key"]))]
  return [(name, k.get("title") or name, k["about"].split("\n")[0], on_(name)) for name, k in those]

def ago_(at):
  s = max(0, me.now - at)
  return next(f"{s // size:.0f}{unit}" for size, unit in ((31536000, "y"), (2592000, "mo"), (86400, "d"), (3600, "h"), (60, "m")) if s >= size) if s >= 60 else "now"
def by_(maker, owner): return f"by {maker}" + ", who makes furb" * (owner == MAKER)
def starred_(n): return f"{icon('star')[0]}{n:,}"
def stands_(name):
  """Whether a kit that stands here is on, and that it is so in this session alone."""
  one = next((k for k in me.config["keys"] if k["key"] == f"kits.{name}.on"), {})
  return "off" if not on_(name) else "on in this session" if "/sessions/" in (one.get("file") or "") else "on"
def listed_(words): return " and ".join(filter(None, [", ".join(words[:-1]), *words[-1:]]))
def told_(one): return one["about"] or (f"It changes {listed_(one['does'])}" if one["does"] else "It says nothing of itself")

# What he does. Each act is one command, and his press, his key and his words call this.

DOING = {"install": "Installing", "try": "Installing", "remove": "Removing", "upgrade": "Upgrading", "mine": "Keeping", "project": "Keeping"}
def acts_(name, act, repo="", sha=""):
  if me.may != "command": return notice("You can read here, and change no kit", "warn")
  made_, place = next((one for one in [*here_().get("made", []), *filter(None, [own.page and (known_() or {}).get("kit")])] if one["name"] == name and one.get("place", "session") == "session"), None), {"mine": "mine", "project": "project"}.get(act)
  if act == "alter": closes_(); return emit("fill", f"Change the kit {name}: ")
  if act in ("upgrade", "publish"): closes_()  # each asks him, and over a page he could not answer
  if own.page: own.page = {**own.page, "why": ""}
  if act in ("install", "try"): line_ = f"/install {repo} kit={name} seen={sha[:12]}" + " place=session" * (act == "try")
  elif act in ("remove", "upgrade", "publish"): line_ = f"/{'uninstall' if act == 'remove' else act} {name}"
  elif place: line_ = f"/make_kit {name} place={place}" if made_["about"] else f"/run await make_kit({name!r}, place={place!r}, about={told_(made_)!r})"
  elif made_: line_ = f"/make_kit {name}" + " on=no" * (act == "off")
  else: line_ = f"/config kits.{name}.on {'yes' if act == 'on' else 'no'}"
  had.sent[name] = act, me.now
  send(command=line_, to=me.first)

@on("told")
def _(line, said):
  """What came of it. A refusal stands on the page of the kit, where he asked for it."""
  if not re.match(r"/(install|uninstall|make_kit|upgrade|publish|run await make_kit)\b", str(line)): return
  anew_()
  if (name := own.page.get("name")) and re.search(rf"\b{re.escape(name)}\b", str(line)):
    if "is gone" in str(said) and (p := Shelf.shown()): had.sent.pop(name, None); p.end(); list_().on = True; return
    if str(line).startswith("/upgrade"): had.sent.pop(name, None)
    if not re.search(r"runs (for|from) |is (on|off)\b|stays (as|at)|newest commit", str(said)): had.sent.pop(name, None); own.page = {**own.page, "why": short(plain(str(said)), 600)}

def closes_():
  own.open, own.page = False, {}
  for p in [p for p in dialogs if type(p).__name__ in ("Palette", "Shelf")]: dialogs.remove(p)

# The page of one kit.

class Shelf(View):
  """One kit: what it adds, what it starts and who made it, before it runs. enter does what he most likely wants."""
  back = "all kits"
  def sheet(self):
    one, page = known_(), own.page
    told = "  ".join([*[stands_(page["name"])] * (not strange_()), *(by_(who, page.get("owner")) for who in [page.get("maker")] if who), *(starred_(n) for n in [page.get("stars")] if n is not None)])
    if not one: again(0.5); return sheet(page.get("title") or page["name"], text(("Reading it", "dim"), lead="  "), told=told)
    if "why" in one: return sheet(page.get("title") or page["name"], text((one["why"], "bad"), lead="  "), told=told)
    one = one["kit"]
    facts = [row(text((f"  {name}", "dim"), w=16), text(*said_, measure=READS, grow=True), text(" ", w=2)) for name, said_ in facts_(one)]
    rows = [text(told_(one), lead="  ", measure=READS), "", *facts]
    if doing := doing_(page["name"]): again(1); rows += ["", text(*shine(f"{doing[0]} it"), (f"  {seconds(me.now - doing[1])}" if me.now - doing[1] >= 1 else "", "faint"), lead="  ")]
    elif page.get("why"): rows += ["", text((page["why"], "bad"), lead="  ", measure=READS)]
    return sheet(page.get("title") or page["name"], *rows, told=told)
  def keys(self):
    """enter does what he most likely wants, and never undoes it when it is pressed twice: on a kit that is on it only looks."""
    one = (known_() or {}).get("kit")
    if not one or doing_(own.page["name"]): return []
    name = own.page["name"]
    does_ = lambda act: lambda: acts_(name, act, own.page.get("repo", ""), one.get("sha", ""))
    looks_ = [("c", "read the code", lambda: do("open", f"{WEB}/{own.page['repo']}/tree/{one['sha']}" if strange_() else one["folder"]))]
    if strange_(): return [("enter", "install", does_("install")), ("t", "try in this session", does_("try")), *looks_]
    if any(k["key"].startswith(f"kits.{name}.") and k["key"] != f"kits.{name}.on" for k in me.config["keys"]): looks_.insert(0, ("s", "settings", lambda: (closes_(), order(f"/config kits.{name}"))))
    if on_(name): (_, *first_), *looks_ = looks_; keys_ = [("enter", *first_), ("o", "turn off", does_("off"))]
    else: keys_ = [("enter", "turn on", does_("on"))]
    if one.get("place") == "session": keys_ += [("k", "keep for all my sessions", does_("mine")), ("p", "keep for this folder", does_("project")), ("a", "alter", does_("alter"))]
    if one.get("place") == "mine" and not one.get("from"): keys_ += [("p", "publish", does_("publish"))]
    if newer_(one): keys_ += [("u", "see what is new", does_("upgrade"))]
    if name in here_().get("came", {}): keys_ += [("x", "remove", does_("remove"))]
    return [*keys_, *looks_]
  def end(self):
    """esc leads back to the list, where he stood."""
    super().end(); own.page = {}; kits_(own.find, again_=True)

def strange_(): return bool(own.page.get("repo")) and own.page["name"] not in here_().get("came", {})
def known_():
  """What the page tells of its kit. The last answer stands in the state, so a key that comes while the widgets begin anew does what the page says."""
  got = look(kit="store", said={"repo": own.page["repo"], "kit": own.page["name"]} if strange_() else {"kit": own.page["name"]})
  if got and got != own.page.get("known"): own.page = {**own.page, "known": got}
  return got or own.page.get("known")
def newer_(one):
  """What GitHub holds of a kit that stands here, when that came after what runs."""
  if strange_() or not (from_ := one.get("from")) or not from_["base"] or not from_["id"]: return None
  new = (look(kit="store", said={"repo": from_["repo"], "kit": one["name"]}) or {}).get("kit")
  return new if new and new["sha"] != from_["base"][0] and new["changed"] > from_["base"][1] else None
def doing_(name):
  """What goes on with it, as (word, since when), until the machine shows it done: between the answer and that a second enter would do it again."""
  act, at = had.sent.get(name, ("", 0))
  if act not in DOING or me.now - at > 300: return None
  place = ((known_() or {}).get("kit") or {}).get("place")  # what GitHub said of it names none, and holds until the machine answers
  return None if (place and not strange_() if act in ("install", "try") else place == act) else (DOING[act], at)

def day_(at): return time.strftime("%-d %B %Y", time.localtime(at + me.offset))
def facts_(one):
  """What it adds, what it starts and what it may, each as (label, pieces)."""
  adds = [*one["does"][:8], *[many(len(one["skills"]), "skill")] * bool(one["skills"]), *["a model"] * one["model"], *[f"some {one['tokens']} tokens in each request"] * (one["tokens"] > 9)]
  runs = [*[f"{'the program' if len(one['programs']) == 1 else 'the programs'} {', '.join(one['programs'][:4])}"] * bool(one["programs"]), *["commands of the shell"] * ("commands" in one["acts"])]
  yield "It adds", [(listed_(adds) or "nothing that its code tells", "")]
  yield "It starts", [(listed_(runs) or "nothing beside furb", ""), (". It reaches the web" if "the web" in one["acts"] else "", "")]
  if own.page.get("maker") or one.get("from"): yield "It can do", [("all that you can do on this machine. furb does not stop it", "warn" if strange_() else "")]
  if sha := one.get("sha") or (one.get("from") or {}).get("sha"):
    changed = one.get("changed") or one["from"]["changed"]
    yield "Version", [(f"{day_(changed)}, {one['lines']:,} lines", ""), (f"  {sha[:7]}", "faint")]
  else: yield "Its size", [(f"{one['lines']:,} lines", "")]
  if new := newer_(one): yield "Newer", [(f"{day_(new['changed'])}, ", ""), ("see what is new", "accent", "key type u")]
  if one.get("from"): yield "It came from", [(one["from"]["repo"], "")]
  elif strange_(): yield "License", [(own.page.get("license") or "none that GitHub knows", "")]
  elif place := {"session": "made here, for this session alone", "project": "of this folder", "mine": "yours, in all your sessions", "furb": "comes with furb"}.get(one.get("place")): yield "It is", [(place, "")]
  if one["own"] and (strange_() or one.get("from")): yield "In place of", [("the kit of this name that comes with furb", "warn")]
  if strange_() and own.page.get("owner") != MAKER and all(got["owner"] != own.page.get("owner") for got in here_().get("came", {}).values()): yield "Trust", [(f"Your first kit from {own.page['maker']}. To install it says that you trust them", "warn")]

def opens_(name, **page):
  own.find = p.value if (p := list_()) else own.find
  closes_(); own.page, own.at = {"name": name, "why": "", **page}, [page["title"], ""]
  Shelf.open()

# The list.

HEADS = "From others", "Made here", "On here", "Off"
def list_(): return next((d for d in dialogs if getattr(d, "only", "") == "Kits"), None)
def row_(name, title, about, on, made_, came, typed_):
  """One that stands here. Below a heading that says whether it is on, only one that he turned the other way says so itself. A blank keeps the column, so a narrow list tells below its field what the row has no room for."""
  from_, under = came.get(name), "Made here" if made_ else "On here" if name in own.front else "Off"
  says_ = " " if not typed_ and under == ("On here" if on else "Off") else "on" if on else "off"
  one = deed(title, lambda: acts_(name, "off" if on_(name) else "on"), about=about, group="Kits", rare=True, stays=True, tells=(says_, ago_(made_["at"]) if made_ else "", "" if on else "faint"), says=("turn off" if on else "turn on", "look"), also=lambda: opens_(name, title=title, **({"maker": from_["repo"].split("/")[0], "owner": from_["owner"]} if from_ and from_["owner"] else {})))
  one.under = under
  if from_ and from_["owner"]: one.beside = f"by {from_['repo'].split('/')[0]}"
  return one

def strangers_(p, came):
  """The kits of others: one row until he unfolds it, so nothing below moves once they come. Words that he types seek in all of them."""
  got, typed_ = others_(p.value.strip()), p.value.strip()
  stand_ = {name for name, *_ in switches()} - {one["name"] for one in here_().get("made", [])}
  those = [one for one in (got or {}).get("kits", []) if came.get(one["name"], {}).get("id") != one["id"] and not (one["owner"] == MAKER and one["name"] in stand_)]  # one that stands here is none to fetch, also when it came with furb
  page = lambda one: {**{k: one[k] for k in ("title", "repo", "maker", "owner", "stars", "license")}}
  if typed_ or own.wide and those:
    rows = [deed(one["title"], lambda one=one: opens_(one["name"], **page(one)), about=one["about"], group="Kits", rare=True, stays=True, tells=(starred_(one["stars"]), ago_(one["changed"])), says=("look", "")) for one in those]
    for row_, one in zip(rows, those): row_.beside = by_(one["maker"], one["owner"])
  else:
    name, about, look_ = ("Looking on GitHub", "", "") if got is None else ("Not to be read now", got["why"], "warn") if "why" in got else (f"{many(len(those), 'kit')} on GitHub", "Published by other people, the most starred first", "") if those else ("None yet", "Nobody has published one that runs here", "")
    rows = [deed(name, lambda: setattr(own, "wide", bool(those)), about=about, group="Kits", stays=True, tells=(" ", "", look_), says=("show", ""), thing="others")]
  for one in rows: one.under = "From others"
  return rows

@wrap("deeds")
def _(below):
  """What others made stands first, folded, then what was made here, what was on as he opened the list, and the rest. None moves while he turns them: a second enter would meet another one."""
  if not (p := list_()): return below
  own.front = own.front or [name for name, _, _, on in switches() if on]  # at the key it can be unknown yet, as right after a start. This kit is on, so none means unknown
  for n, head in enumerate(HEADS): p.kept.setdefault(head, n)  # what was made here is known a moment after the rest, and stands first all the same
  known = here_(); made_, came = {one["name"]: one for one in known.get("made", [])}, known.get("came", {})
  rows = [row_(name, title, told_(made_[name]) + (f"  {', '.join(made_[name]['does'])}" if made_[name]["about"] and made_[name]["does"] else "") if name in made_ else about, on, made_.get(name), came, p.value.strip()) for name, title, about, on in switches()]
  return [*(below or []), *strangers_(p, came), *sorted(rows, key=lambda one: (HEADS.index(one.under), one.name.lower()))]

@command
def kits_(find="", *, again_=False):
  """See what furb can do here, each power as a kit, turn it on or off, and add those of others"""
  own.front = []
  if not again_: own.wide, own.at = False, ["", ""]
  own.find, own.open = find, True
  opened_()
known_as("kits", "made", "tried", "plugins", "extensions", "catalogue")

def opened_():
  """The list, with the keys on the row where they were."""
  show("lists", "Kits", "Search kits by name or by what they are for", own.find)
  p = list_(); p.counts = lambda those: f"{len(those)} found" if p.value.strip() else f"{sum(on for *_, on in switches())} on"
  rows = p.rows()
  p.pick = max(range(len(rows)), key=lambda n: ((rows[n].name == own.at[0]) * (1 + (rows[n].under == own.at[1])), -n), default=0)
  return p

@on("key", "type", "click")
def _(*_):
  p = list_(); own.open = bool(p)
  if p and (rows := p.rows()): own.find, own.at = p.value, [(one := rows[p.pick % len(rows)]).name, one.under]
@on("drawn")
def _(*_):
  """A kit that goes on or off begins the widgets anew, which ends each list, and a page that he opened right then: his comes back, for the next one."""
  if Shelf.shown() or list_(): return
  if own.page: Shelf.open(); Shelf.shown().on = True; again(0)
  elif own.open: opened_().on = True; again(0)

@wrap("steers")
def _(below, agent, person):
  """Before the first words the row of the input says how many kits work here, where all of it has room: the card of the first page has 76 cells at most, of which 26 say how he writes. A model that he chose first is no word of the talk."""
  if person or not below or not me.known or agent != me.first or any(p["text"] for p in state("sent").values()) or not all(getattr(one, "plain", False) or getattr(one, "answers", False) for one in items) or show("kits told") or not (on := sum(one[3] for one in switches())): return below
  for those in (below, [(("effort", *one[1:]) if one[0] == "default effort" else one) for one in below]):
    if sum(len(one[0]) for one in those) + 3 + len(f"{on} kits") <= min(76 if me.shown.get("fresh") else 999, me.width - 8) - 26: return [*those, ("   ", ""), (f"{on} kits", "dim", "kits")]
  return below
@click("kits")
def _(_): kits_()
@tip("kits")
def _(_): return [("click to turn kits on or off, and to add others", "faint")]

# A kit that is off, found behind a slash by its name and by that of each of its commands. enter turns it on, and that command then stands in the input.

turning = state("turning", verb="", until=0.0)  # the one that he turned on a moment ago, kept while a kit with a part of the window begins that window anew
def there_(name): return name in sorts("command") or any(name in (c["name"], c.get("kit")) for c in me.commands.get(view.agent, []))

@once
def asleep_():
  off = [(k["key"][5:-3], k) for k in me.config["keys"] if re.fullmatch(r"kits\.[^.]+\.on", k["key"]) and k["value"] is False]
  says = {name: (kit, k, f"Comes with {k.get('title') or kit}") for kit, k in off for name in k.get("commands") or []} | {kit: (kit, k, k["about"].split("\n")[0]) for kit, k in off}
  return {name: ("Off now. " + about, "turn on", lambda name=name, kit=kit, k=k: wakes_(name, kit, k)) for name, (kit, k, about) in says.items() if not there_(name)}
@wrap("asleep")
def _(below): return {**(below or {}), **asleep_()}

def wakes_(name, kit, k):
  turning.verb, turning.until = name, me.now + 20
  notice(f"{k.get('title') or kit}: turning it on", stay=4)
  send(command=f"/config kits.{kit}.on yes" if k["file"] else f"/kit {kit}", to=view.agent)  # what he turned off in a file comes back there alone
@on("drawn")
def _(_):
  if not turning.verb: return
  if turning.until < me.now: turning.verb = ""; return
  if not there_(turning.verb): return again(0.3)
  if not state("draft").text: emit("fill", f"/{turning.verb}")
  turning.verb = ""
