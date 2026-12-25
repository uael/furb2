"""dictation, in the window: hold the space bar and speak. The words stand in the input as they come, and at the release their exact text stands at
the caret, in the language of the settings. hear.py of this kit hears and writes. What it did not write yet stands in the state by the name of its
sound, so a window that was killed asks for it when it comes back.

A terminal that tells no release of a key has ctrl+space, f5 and a click: one press starts, the next one ends."""
import difflib, json, types
ICONS["records"] = "◎", "bad"  # the dot is that of an agent

HELD, SLOW, BEATS = 0.4, 0.9, 2  # a space bar is held, and no space, once it is down for so long and the terminal repeated it so often. One that nothing repeats for the longer time is up, and its release was lost, as from a phone
SHORT = 1  # a hold with no word that was no longer was a space, and he is not told that nothing was heard
LATE = 8  # seconds after which words that did not come hold his message no more, and a fifth of what he spoke beside it
BARS = "▁▂▃▄▅▆▇█"
LACKS = {"no key of OpenRouter": "dictation needs a key of OpenRouter", "OpenRouter refuses your key": "OpenRouter refuses your key"}  # what hear.py says, and what he reads
kept, draft = state("dictation", takes={}, latest=None, dropped=[]), state("draft")
its = types.SimpleNamespace(ear=None, rests=False, given=None, ready=False, why="", soon=False, began=[], down=0.0, typed=1, take=None, levels=[], guess="", waits={}, asked=set(), fix=None, until=0.0, shown=False, held=False, since=0.0, wrote=0.0, freed=0.0, over=False, beats=0, last=0.0, needs=0.0, lacks="", wants=0.0, goes=None)

def given(key, default=None): return next((k["value"] for k in me.config["keys"] if k["key"] == key), default)

def settings():
  names = "local", "live", "final", "translator", "language", "words", "microphone"
  router = next((one for one in given("kits.openai.services") or [] if one.get("name") == "openrouter"), {})
  return {**{n: given("kits.dictation." + n) for n in names}, "key": router.get("key") or {"env": "OPENROUTER_API_KEY"}, "signed": router.get("signed"), "url": (router.get("url") or "https://openrouter.ai/api/v1").rstrip("/")}

def talked(room=60000):
  """What was said last in this session, for the glossary: whether a person said it, and its text."""
  said = []
  for i in reversed(items):
    if i.sort == "talk" and room > 0: said.insert(0, [not i.who or i.who[0] == "@", i.text[:room]]); room -= len(i.text)
  return said

def ask(kind, name, **more):
  """Ask the program for the text of a take, with the words of this session as its glossary."""
  its.asked.add(name)
  its.ear.say(**{kind: name}, **more, settings=settings(), said=talked(), folder=me.folder)

@on("line")
def begin(*_, wanted=False):
  """Have the program ready, with the settings as they are now, and ask it for each text that an earlier window did not get. Where nobody ever dictated it says what it finds and ends, until somebody wants it."""
  now, was = settings(), its.given
  if not me.config["keys"] or now == was and (its.ear or its.rests and not wanted): return
  if now != its.given: its.began.clear(); its.needs = 0.0
  its.given = now
  if not its.ear:
    its.began = [at for at in its.began if me.now - at < 60] + [me.now]
    if len(its.began) > 3: return
    its.ear, its.asked, its.rests = Program("hear.py", heard), set(), False
  its.ear.say(warm=now, rests=not (wanted or kept.takes or now["local"]))
  if its.take and now["language"] != was["language"]: its.ear.say(language=its.take, settings=now)
  for name in kept.takes:
    if name not in its.asked: ask("text", name)

def heard(line):
  """A line of the program, or None when it ended. What he said until then stands on the disk, so the next one writes it."""
  if line is None:
    its.ear, its.take, its.ready, its.waits = None, None, False, {}
    loop.call_later(0.5, begin)
    return
  if not isinstance(line, dict): return
  if "ready" in line:
    was, its.ready, its.why, its.soon, its.rests = its.ready, line["ready"], line["why"], line.get("soon", False), line.get("rests", False)
    if its.rests: its.ear.heard, its.ear = lambda line: None, None  # it ends now, and says no more
    if its.ready and not was: its.down = 0.0  # a bar that is down since before begins with its next repeat
    if me.now - its.wants < 10 and its.why: keyless(its.why)
  if line.get("why") and "ready" in line and not its.soon and given("kits.dictation.local"): notice(f"dictation: {its.why}", "bad", 30)  # he turned it on himself
  if "terms" in line: notice("glossary: " + (", ".join(line["terms"]) or "no terms yet"), stay=30)
  name = line.get("take")
  if name not in kept.takes: return
  if "level" in line: its.levels = its.levels[-7:] + [line["level"]]
  if "guess" in line and its.take in (None, name): its.guess = line["guess"]
  if "waits" in line: its.waits[name] = line["waits"]
  if "text" in line: put_text(name, line["text"], line["why"])

# What he says goes to where the caret stood, also when he types on meanwhile.

def follow():
  """Move the place of each take with what he typed before it since the last look."""
  for one in kept.takes.values():
    old, new = one["seen"], draft.text
    if old == new: continue
    at = next((n for n, (a, b) in enumerate(zip(old, new)) if a != b), min(len(old), len(new)))
    if at < one["at"]: one["at"] = min(max(at, one["at"] + len(new) - len(old)), len(new))
    one["seen"] = new

def fitted(said, at):
  """The words with the spaces that part them from the text around their place."""
  return said and " " * bool(at and not draft.text[at - 1].isspace()) + said + " " * bool(draft.text[at:at + 1].isalnum())

def keyless(why):
  """Offer him the way to a key, where a key is what is missing."""
  its.lacks = next((says for part, says in LACKS.items() if part in why), "")
  if its.lacks: its.needs, me.dirty = me.now + 30, True
  its.wants = 0.0 if why else me.now  # the program did not say yet what is missing
  return its.lacks

def put_text(name, said, why):
  follow()
  lacks = why and keyless(why)
  one = kept.takes.pop(name)
  at = min(one["at"], len(draft.text))
  short = one.get("long", 0) < SHORT
  if not said and not lacks and one.get("bar") and (short or at and not draft.text[at - 1].isspace()):  # he said nothing, so it was a space. A busy machine hears each release late, so after a longer hold a word keeps its space too
    draft.text, draft.caret, why = draft.text[:at] + " " + draft.text[at:], draft.caret + (draft.caret >= at), "" if short else why
    for other in kept.takes.values(): other["at"] += other["at"] >= at; other["seen"] = draft.text
    me.dirty = True
  its.waits.pop(name, None)
  if its.take == name: its.take = None
  its.guess = ""
  if why and not lacks: notice(f"dictation: {why}" + (". /dictate again writes it once more" if said else ""), "warn", 12)
  if said:
    said = fitted(said, at)
    if draft.caret >= at: draft.caret += len(said if draft.caret > at else said.rstrip())  # right after the last word, where he goes on
    draft.text = draft.text[:at] + said + draft.text[at:]
    for other, one in kept.takes.items():
      one["at"] += len(said) * (one["at"] > at or one["at"] == at and other > name)
      one["seen"] = draft.text
  if said and dialogs: notice(f"in your input: {said.strip()}", stay=6)  # the view hides it
  if said or why: kept.latest = {"names": [name], "text": said}
  save()
  its.ear.say(spent=name)
  if its.goes and not kept.takes:
    (goes, until), its.goes = its.goes, None
    if not why and not goes() and me.now > until: notice("your last words came late: enter sends them", "warn", 8)

def start(held=False):
  """Hear from now on. Until the space bar is known to be held, nothing of it is shown."""
  if not its.ear: begin(wanted=True)
  elif not its.ready: its.ear.say(warm=settings())  # what was missing can stand now
  if not its.ear or not its.ready:
    return keyless(its.why) or notice(f"dictation: {its.why or 'its program is not ready yet'}", "warn", 12)
  its.take, its.levels, its.guess, its.goes = f"{int(me.now * 1000):012x}", [], "", None
  kept.takes[its.take] = {"at": draft.caret, "seen": draft.text}
  its.shown, its.held, its.since = not held, held, me.now
  me.dirty = True
  save()
  ask("open", its.take)

def end(drop=False):
  name, its.take = its.take, None
  if not name: return
  its.ear.say(**{"drop" if drop else "stop": name})
  if name in kept.takes: kept.takes[name] |= {"ended": me.now, "long": me.now - its.since}
  if drop:
    its.guess = ""
    kept.takes.pop(name, None)
    if its.shown: lets_go([name])
    save()

def lets_go(names):
  """What goes without its words stays for /dictate back: all that went at once, then with each further one what went before it, as long as its sound stays."""
  kept.latest, kept.dropped = {"names": names, "text": ""}, [*[one for one in kept.dropped if int(max(one), 16) / 1000 > me.now - 3600], names]

# The keys.

@key("type", over=True)
def space(said):
  """The bar. In a view it goes on to that view only once it went up, or it would do there what he does not mean."""
  if said.strip(" "): its.wrote = me.now; went_up(); give_back(); its.down = 0.0; return False
  its.last = me.now
  if not me.releases or not its.ready:  # a bar that is held types its spaces, and he reads what dictation needs
    if me.releases and not its.down: its.down = me.now; loop.call_later(HELD, lambda since: its.down == since and keyless(its.why), me.now)
    return False
  if its.down:  # it is still down and repeats, or is typed once more on a keyboard that tells no release
    its.beats += len(said)
    if not tells(): its.typed += len(said); return its.over
    if its.beats >= BEATS and not its.take: start(True)  # before the bar counts as held, so the first word is whole
    held(its.down); return
  if its.take: return False
  its.over, its.down, its.typed, its.beats, its.shown = bool(dialogs), me.now, len(said), len(said) - 1, False  # a window that was slow gets the first repeats with it
  loop.call_later(HELD, held, me.now); loop.call_later(SLOW, lapses, me.now)
  if its.beats >= BEATS and tells(): start(True)
  return its.over

def went_up():
  """He goes on with the keys, so the bar is up and its release was lost. What it opened by itself ends. What he saw is written, and is a space when he said nothing."""
  if not its.take or not its.held: return
  if its.shown: kept.takes[its.take]["bar"] = True
  end(drop=not its.shown)
  return True

def give_back():
  """What the bar typed goes to the view that is open."""
  if its.over and its.down and not (its.take and its.shown): its.over = False; press("type", " " * its.typed, over=False)

def tells():
  """Whether the keyboard in use tells the release of a key, since the last sign that he typed went up. That of a phone does not, though the terminal of the same window does: a space there is a space."""
  return its.freed >= its.wrote

def lapses(since):
  if its.down != since or its.shown: return
  if (left := its.last + SLOW - me.now) > 0.01: return loop.call_later(left, lapses, since)
  give_back(); its.down = 0.0
  if its.take and its.held: end(drop=True)

def held(since):
  """The bar is held: the space that it typed goes away again."""
  if its.down != since or its.shown or its.beats < BEATS or not tells() or me.now - since < HELD - 0.01: return
  if not its.take: start(True)
  if not its.take: return
  start_ = max(draft.caret - its.typed, 0)
  if not its.over and not draft.text[start_:draft.caret].strip(" "):
    word = draft.text[:start_].rstrip(" ")  # a bar that a busy machine heard late, or that was down before a restart, typed more than was counted: one space stays behind a word
    left = word + (" " if len(word) < start_ and word[-1:] not in "\n" else "")
    draft.text, draft.caret = left + draft.text[draft.caret:], len(left)
  kept.takes[its.take] = {"at": draft.caret, "seen": draft.text}
  its.shown = me.dirty = True

@on("release")
def up(name):
  its.freed = me.now
  if name == "space": give_back(); let_go()

@on("focused")
def away(here):
  if not here: let_go()  # its release goes to another window

def let_go():
  its.down = 0.0
  if its.take and its.held:
    if its.shown and not its.over: kept.takes[its.take]["bar"] = True
    end(drop=not its.shown)

@key("ctrl+space", "f5", over=True)
def turn():
  """Dictate. The same key ends it"""
  end() if its.take else start()

@key("click")
def clicked(name):
  if name == "dictate": return turn()
  if name == "dictation": return dictate()
  if name == "always" and its.fix: return teach(*its.fix)
  if name == "signs": its.needs = 0.0; return order("/openrouter_login" + " anew=yes" * ("refuses" in its.lacks))  # a key that is refused still stands
  if name == "hears": its.needs = 0.0; return order("/config kits.dictation.local")
  return False

def asks():
  """Whether a question of the window takes the keys, as that for the language."""
  return bool(dialogs) and type(dialogs[-1]) is Dialog and dialogs[-1].on

@key("enter", over=True)
def ends():
  if asks(): return False
  if its.held and not its.shown and went_up(): its.down = 0.0
  if not its.take or not its.shown: return False
  end()

@key("esc", over=True)
def drops():
  if not its.take or not its.shown or asks(): return False
  end(drop=True); dropped()

@key("enter")
def enter():
  late = {name for name, one in kept.takes.items() if me.now - one.get("ended", int(name, 16) / 1000) > LATE + one.get("long", 0) / 5}
  for name in late:
    del kept.takes[name]; its.waits.pop(name, None)
    if its.ear: its.ear.say(drop=name)
  if late: its.guess = ""; lets_go(sorted(late)); save(); notice("what you said did not come back as text, so your message went without it. /dictate back tries it once more", "warn", 12)
  if not kept.takes: return False
  if draft.text.lstrip()[:1] in ("/", "!") or getattr(draft, "python", False) or any(a.agent == view.agent for a in questions()): return notice("your last words are on their way: enter again sends them once they stand", "warn", 3)  # what is no message has no right to go later
  send(choose=True, to=view.agent)
  its.goes = promise(to=view.agent), me.now + 10

@key("esc")
def leave():
  if kept.takes and its.ear:
    its.guess = ""; lets_go([*kept.takes])
    for name in [*kept.takes]: its.ear.say(drop=name); del kept.takes[name]
    save()
  else: return False
  dropped()

def dropped(): notice("dropped. /dictate back brings it back within the hour", stay=6)

# What he sees.

@wrap("input")
def words(below):
  """The words so far, in their place in the input. Nothing else moves there: the line below tells how the take goes."""
  follow()
  if not kept.takes or its.take and not its.shown: return below
  again(0.1)
  at = kept.takes[its.take or [*kept.takes][-1]]["at"]
  guess = fitted(its.guess, at)
  def put(x):
    if not isinstance(x, list): return x
    if len(x) != 4 or x[0] != "e" or x[2] != draft.text: return [put(y) for y in x]
    return ["e", {**x[1], **({"hint": "Speak"} if its.take else {})}, x[2][:at] + guess + x[2][at:], x[3] + len(guess) * (x[3] >= at)]
  return put(below)

AS_SPOKEN = "as you speak"
TONGUES = "English", "French", "German", "Spanish", "Italian", "Portuguese", "Dutch", "Polish", "Japanese", "Chinese", AS_SPOKEN

def tongue(): return given("kits.dictation.language") or AS_SPOKEN

@click("tongue")
async def tongues(_):
  """Choose the language of his words, also of those that he says just now."""
  got = await choose("In which language shall your words stand?", [tongue(), *[one for one in TONGUES if one != tongue()]])
  if got and got != tongue(): order("/config kits.dictation.language " + json.dumps("" if got == AS_SPOKEN else got))

@tip("tongue")
def tells_tongue(_): return [("your words stand in this language, whichever you speak. A press chooses another one", "faint")]

def going():
  """How the take goes, and how it ends, or None while there is none. Over a view it says the last words too, since the input is behind it."""
  drops = text(("  esc", "dim"), (" drops it" + "  " * bool(dialogs), "faint"), on="key esc")
  if its.take and its.shown:
    bars, long = "".join(BARS[min(level * 8 // 100, 7)] for level in its.levels).rjust(8, BARS[0]), int(me.now - its.since)
    ends = text(("let go", "dim"), (" to end ", "faint")) if its.held else text((f"{keyed('enter')} or {keyed('ctrl+space')}", ""), (" ends ", "dim"), on="dictate")
    clock, waits = (f"{long // 60}:{long % 60:02} ", ""), its.waits.get(its.take)
    if waits: return row(text("  ", icon("records"), clock, (waits, "warn"), grow=True, cut=True), drops)
    last = text((its.guess[-max(me.width - 70, 0):] if dialogs else "", ""), grow=True, cut=True)
    return row(text("  ", icon("records"), clock, (bars + "  ", "bad"), on="dictate"), text((f"in {tongue()}" if tongue() != AS_SPOKEN else tongue(), "dim"), ("  ", ""), on="tongue"), last, ends, drops)
  if kept.takes and not its.take:
    waits = its.waits.get([*kept.takes][-1])
    return row(text(("  ", ""), *shine(waits, "warn"), grow=True, cut=True) if waits else text(("  ", ""), *shine("writing what you said")), drops)

@wrap("menu")
def over_view(below):
  """The row of the take over the last row of a view, whose own keys stand there."""
  if not dialogs or not (now := going()): return below
  return column(below, above(edge(), me.height - 1, plate(now, "float", soft=False, pad=0), me.width - 2 * edge()))

@wrap("foot")
def hint(foot):
  """How the take goes. Else how to begin, where that can work and the keys leave room: a click on the key begins, and one on its word opens the settings. The sign of a recording stands only while one goes on."""
  if not dialogs and (now := going()): return now
  if me.width < 60 or dialogs or foot[0] != "r" or not its.ready and not its.soon: return foot
  if its.ready: mine = [text(("hold space" if me.releases else keyed("ctrl+space"), ""), on="dictate"), text((" dictates  ", "dim"), on="dictation")]
  else: mine = [text((f"dictation: {its.why}  ", "faint"), on="dictation")]
  wide = lambda those: sum(len(p[0]) for t in those if t[0] == "t" for p in [*t[2], *t[1].get("right", [])])
  keys = [*foot[2]]
  if wide(keys[-1:]) and "w" in keys[-1][1]: mine = [text("   "), *mine]  # words that end at the right edge keep their distance
  # a narrow foot keeps the way to other sessions, and a key with no word for what it does says nothing
  while wide(keys) + wide(mine) > me.width - 2 * edge() and (last := next((k for k in reversed(keys) if k[1].get("on", "key ctrl+p") != "key ctrl+p"), None)): keys.remove(last)
  return row(column(row(*keys), grow=True), *mine)

# The words that he teaches.

@on("line")
def mended(said):
  """When he mended a word before he sent it, offer to write it so from now on."""
  entry = said.get("entry") if isinstance(said, dict) else None
  if not entry or entry["said"][:2] != ["message", "@" + me.who] or not (kept.latest or {}).get("text"): return
  old, new = ([w.strip(".,;:!?()\"'") for w in text.split()] for text in (kept.latest["text"], entry["said"][4]))
  kept.latest = {**kept.latest, "text": ""}
  for op, i, j, k, l in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
    form, term = " ".join(old[i:j]), " ".join(new[k:l])
    near = difflib.SequenceMatcher(None, form.lower().replace(" ", ""), term.lower().replace(" ", "")).ratio()
    if op == "replace" and j - i <= 3 and l - k <= 2 and near >= 0.6: its.fix, its.until = (term, form), me.now + 30

@wrap("notices")
def needs(those):
  """What dictation needs before it can hear him, each a press away."""
  if its.needs < me.now: return those
  again(its.needs - me.now)
  mac = [("   or ", "dim"), ("dictate with this Mac", "accent", "hears")] if "this Mac" in its.why else []
  after = [text(("then /dictate again writes what you said", "dim"), lead="  ")] if "refuses" in its.lacks else []
  return column(those, text((its.lacks + ": ", "dim"), ("sign in", "bold accent", "signs"), *mac, lead="  "), *after)

@wrap("notices")
def offer(those):
  if not its.fix or its.until < me.now: return those
  again(its.until - me.now)
  return column(those, text(("always write ", "dim"), (its.fix[0], "bold accent"), (f" where {its.fix[1]} is heard? ", "dim"), ("a click or /dictate " + ": ".join(its.fix), "faint"), lead="  ", on="always"))

def teach(term, form=""):
  """Write a word his way from now on, wherever it is heard."""
  its.fix = None
  old = {one.partition(":")[0].strip(): one for one in given("kits.dictation.words", [])}
  forms = [f.strip() for f in old.get(term, "").partition(":")[2].split(",") + form.split(",") if f.strip()]
  old[term] = term + ": " * bool(forms) + ", ".join(dict.fromkeys(forms))
  order("/config kits.dictation.words " + json.dumps([*old.values()], ensure_ascii=False))

GIVES = {"again": "writes what you said last once more", "back": "brings back what you dropped within the hour", "words": "shows the words of your work that it listens for"}

@command
def dictate(words=""):
  """Dictate, and choose how: with no word it opens the settings"""
  term, colon, form = words.partition(":")
  if not words: return order("/config kits.dictation")
  if not its.ear: begin(wanted=True)
  if not its.ear: return notice(f"dictation: {its.why or 'its program does not run'}", "warn")
  if words == "words": its.ear.say(terms=given("kits.dictation.words", []), folder=me.folder, said=talked())
  elif words in ("again", "back"):
    if not kept.latest: return notice("nothing was dictated here yet", "warn")
    names, old = (kept.dropped[-1], "") if words == "back" and kept.dropped else (kept.latest["names"], kept.latest["text"])
    kept.dropped = [one for one in kept.dropped if one != names]
    at = draft.text.find(old) if old else -1
    if at >= 0: draft.text, draft.caret = draft.text[:at] + draft.text[at + len(old):], at
    for name in names: kept.takes[name] = {"at": draft.caret, "seen": draft.text}
    save()
    for name in names: ask("text", name)
  else: teach(term.strip(), form)
known_as("dictate", "voice", "dictation")

@complete("/dictate")
def _(so):
  """What stands behind the command. A word that is none of these is taught: with a colon it says how that word is often heard."""
  if so.strip() and not any(name.startswith(so) for name in GIVES): return [[so, "teaches it to write this word" if ":" not in so else "teaches it to write the first word where the others are heard"]]
  return [[name, about] for name, about in GIVES.items()] + [["kubectl: cubectl", "teaches a word, and how it is often heard"]]

begin()
