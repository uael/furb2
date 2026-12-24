"""openai in the window: /openrouter_login signs him in to OpenRouter on a page of his browser, and says where his key stands."""
KEYS = "https://openrouter.ai/settings/keys"
own = state("openrouter", on="", no="")  # the lit row, by what it does, and why his last code was not taken

def router(): return next((s for one in me.config["keys"] if one["key"] == "kits.openai.services" for s in one["value"] or [] if s.get("name") == "openrouter"), {})

signing = types.SimpleNamespace(key=None, last=None, sent=-99, was=None)
def signs():
  """The last sign-in: the call that runs it, or one that ended not long ago."""
  key = len(calls), len(running()), next(reversed(calls), None)  # an old call that goes as a new one comes leaves the same number
  if key != signing.key: signing.key, signing.last = key, max((a for a in calls.values() if a.kind == "bash" and "/openai.py sign_in " in a.words[0]), key=lambda a: a.at, default=None)
  return signing.last if signing.last and (signing.last.end is None or signing.last.end > me.now - 1800) else None

def asked():
  """Whether a sign-in was asked for and has not begun. A busy session takes seconds for it."""
  a = signs()
  return me.now - signing.sent < 20 and (a and a.name) == signing.was

def begins(anew):
  """Ask for a sign-in, once. The view says so with the press: three presses in nine seconds had each ended the sign-in of the one before."""
  if asked(): return
  a = signs()
  own.on, own.no, signing.sent, signing.was = "", "", me.now, a and a.name
  again(20)
  return send(command="/openrouter_login" + " anew=yes" * anew, to=view.agent)

def failed(a):
  """Why a sign-in that ended got no key."""
  if a.error or not a.value: return a.error or "it was cancelled"
  return next((row for row in reversed(a.value[1].split("\n")) if row.strip() and row[0] != "["), "") if a.value[0] else ""

def pages(a):
  """The address that comes back to furb, and the one that shows a code."""
  return [row for row in (live[a.agent, a.name].text if (a.agent, a.name) in live else "").split("\n") if row.startswith("http")]

def known(): return next((m for m in look(models=True) if m["name"] == "openrouter/*"), {})

def stands():
  """How it stands now: a word, its ink, a sentence, and what he can do, each as what it does, its words and what is good to know beside them."""
  a, one = signs(), router()
  if asked(): return "signing in", "accent", "furb begins the sign-in. Your browser opens then, unless there is a key already.", []
  if a and a.end is None:
    if len(pages(a)) < 2: return "signing in", "accent", "Your browser opens, unless there is a key already.", [("stop", "Stop", "")]
    return "signing in", "accent", own.no or "Allow a key for furb on the page in your browser. The rest happens by itself.", [("again", "Open the page again", ""), ("away", "Sign in on another device", "such as a phone: its page shows a code"), ("code", "Enter the code", "36 signs, from that page"), ("stop", "Stop", "")]
  no, key = failed(a) if a else "", one.get("key") or {"env": "OPENROUTER_API_KEY"}
  refused = any("OpenRouter refuses the key" in str(q.words) for q in questions())
  found = "" if not a or no or not a.value[1].startswith("Your key is in ") or known() else a.value[1].partition(". /openrouter_login")[0] + "."  # the sign-in itself saw it, before the session said which models he has
  if a and not no and not found and a.end > me.now - 5 and not one.get("signed"): return "signing in", "accent", "Your key has arrived.", [("sign", "Sign in again", "")]
  if not refused and (one.get("signed") or found or known().get("ready")):
    where = key.get("file") or (f"the variable {key['env']}" if "env" in key else f"the keychain, as {key.get('keychain')}")
    return "signed in" if one.get("signed") else "ready", "good", found or f"Your key is in {where}" + (f", since {one['signed'][:16]}." if one.get("signed") else "."), [("model", "Choose a model", "of any provider"), ("keys", "See your keys and your credit", "at OpenRouter"), ("sign", "Sign in again", "for another key")]
  why = f"Sign-in did not finish: {no}." if no else "OpenRouter rejected your key." if refused else "One key gives furb the models of every provider. You pay OpenRouter for what they use."
  return "not signed in", "bad" if no or refused else "warn", why, [("sign", "Sign in again" if no or refused else "Sign in", "in your browser")]

def chosen(acts): return own.on if own.on in [does for does, *_ in acts] else acts[0][0] if acts else ""

@wrap("room")
def shown(room):
  """/openrouter_login: whether furb has a key there, and what he can do."""
  if panel not in dialogs: return room
  word, ink, said, acts = stands()
  a, on, rows = signs(), chosen(acts), []
  for n, (does, words, beside) in enumerate(acts, 1):
    o = dict(on=f"openrouter {does}", fill="mark" if does == on else "", rest=" ")
    rows.append(text((words, "bold" if does == on else ""), (f"  {beside}" if beside else "", "dim" if does == on else "faint"), lead=(f"{n:>3}  ", "faint"), cut=True, **o))
    if does == "away" and me.height >= 20: rows.append(text((pages(a)[1], "dim" if does == on else "faint"), lead="     ", char=True, most=3, **o))
  return column(paged(column(text(("OpenRouter  ", "bold"), (word, ink), cut=True), "", text((said, "bad" if ink == "bad" or said == own.no else ""), measure=READS), "", *rows)), middle(""))

@wrap("input")
def waits(box):
  """What he began to write stays, and the view says so."""
  if panel not in dialogs: return box
  said = state("draft").text
  return text(("your draft  ", "faint"), (short(said), "dim"), lead="  ", cut=True) if said else None

@wrap("foot")
def keys(foot):
  if panel not in dialogs or me.tip: return foot
  on = chosen(stands()[3])
  return hints(*[("↑ ↓", "move", ""), ("enter", TELLS.get(on), "enter")] * bool(on), ("esc", "close", "esc"))

TELLS = {"sign": "open the page", "again": "open the page", "away": "open that page and copy its address", "code": "enter the code", "stop": "stop the sign-in", "model": "choose a model", "keys": "open OpenRouter"}

def panel(key, *x):
  """The keys while the view is open."""
  acts = stands()[3]
  names = [does for does, *_ in acts]
  if not names:
    if key in ("esc", "ctrl+c"): dialogs.remove(panel)
    return
  here = names.index(chosen(acts))
  if step := {"up": -1, "wheelup": -1, "pageup": -9, "down": 1, "wheeldown": 1, "pagedown": 9}.get(key): own.on = names[max(0, min(here + step, len(names) - 1))]
  if key in ("esc", "ctrl+c"): dialogs.remove(panel)
  if key == "enter": return acts_on(names[here])
  if key == "type" and x[0].isdigit() and 0 < int(x[0]) <= len(names): return acts_on(names[int(x[0]) - 1])

@click("openrouter")
def acts_on(does):
  """Do what a row says."""
  own.on, a = does, signs()
  if does == "sign": return begins(stands()[1] != "warn")
  if does == "again" and a and pages(a): return do("open", pages(a)[0])
  if does == "stop" and a: return send(stop=a.name, to=a.agent)
  if does == "keys": return do("open", KEYS)
  if does == "code" or does == "away": return codes(does == "away")
  if does == "model":
    draft = state("draft")
    if draft.text: return notice("you have a draft: send it, then type /model openrouter/", "", 8)
    draft.text, draft.caret = "/model openrouter/", 18
    dialogs.remove(panel)
@tip("openrouter")
def tells(does): return [(f"click to {TELLS[does]}", "faint")]
@wheel("openrouter")
def turns(rows): panel("wheelup" if rows < 0 else "wheeldown")

async def codes(opens):
  """A page that cannot come back to the machine of furb shows a code. Its address is copied too, for a browser that this machine does not have."""
  a = signs()
  if opens and a and len(pages(a)) > 1: do("open", pages(a)[1]); copy(pages(a)[1])
  code = await ask("Enter the code of 36 signs that the page shows at the end", hint="the digits of a mail go into that page. The address of a page that did not load works too")
  if code and (a := signs()): own.no = ""; send(command=f"/openrouter_login code={''.join(code.split())}", to=a.agent)

@on("told")
def fails(line, said):
  """The view shows how the sign-in goes, so only what it does not show is said beside it."""
  if line.startswith("/openrouter_login"): signing.sent = -99  # it has its answer, so nothing is waited for
  if panel in dialogs and line.startswith("/openrouter_login code=") and (a := signs()) and a.end is None and not said.startswith("The sign-in has"): own.no, own.on = said[:1].upper() + said[1:] + ".", "code"
  elif panel in dialogs and line.startswith("/openrouter_login") and not said.startswith(("nobody is signed in", "The sign-in has", "Your key is in", "a sign-in is waiting for its page")): notice(said, "bad" if "no sign-in is waiting" in said else "dim", 8)

@command
def openrouter_login(code="", anew=False):
  """Sign in to OpenRouter in your browser, or see where your key there stands."""
  anew = str(anew) in ("yes", "on", "true", "True")  # the window gives each word as a text
  if panel not in dialogs: dialogs.append(panel); own.on = ""
  if code: send(command=f"/openrouter_login code={code}", to=view.agent)
  elif me.acting and not asked() and (anew or stands()[3][0][0] == "sign" or not known() and not (signs() and signs().end is None)): begins(anew or stands()[1] == "bad")  # who has a key gets no page: the sign-in looks for it

@wrap("deeds")
def named(below):
  """What ctrl+p calls it."""
  for one in below or []:
    if one.slash == "/openrouter_login": one.name, one.now = "Sign in to OpenRouter", stands()[0]
  return below

@wrap("mends")
def mends(below, model):
  """A model of OpenRouter that is not ready leads to the sign-in."""
  return "/openrouter_login" if model["name"].startswith("openrouter/") else below

@wrap("logins")
def login_(below):
  """OpenRouter in /login, as each other provider stands there."""
  a, word = signs(), stands()[0]
  on = a is not None and a.end is None
  own_page = pages(a) if on else []
  return [*(below or []), {"name": "OpenRouter", "state": word if word in ("signed in", "ready") else "", "run": "/openrouter_login" + " anew=yes" * (word == "signed in"), "about": "all providers, you pay each reply", "page": own_page[0] if own_page else "", "code": "/openrouter_login code=" if on else "", "stop": a.name if on else ""}]

@complete("provider")
def addable(_):
  """What /add_provider can add and does not answer yet, those whose key stands in his environment first."""
  got = look(kit="openai", said={"adds": True})
  addable.none = got.get("why") or "furb has each provider of models.dev already" if got else "Reading the list of providers at models.dev"
  own = {s.get("name") for one in me.config["keys"] if one["key"] == "kits.openai.services" for s in one["value"] or []}
  return [[name, f"your key is in {place}" if here else f"its key goes into {place}" if place else "say where its key is by key="] for name, place, here in (got or {}).get("adds", []) if name not in own]
addable.none = "Reading the list of providers at models.dev"
