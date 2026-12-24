"""openai in the window: /openrouter signs him in to OpenRouter on a page of his browser, and says where his key stands."""
KEYS = "https://openrouter.ai/settings/keys"
own = state("openrouter", on="")  # the lit row, by what it does

def router(): return next((s for one in me.config["keys"] if one["key"] == "kits.openai.services" for s in one["value"] or [] if s.get("name") == "openrouter"), {})

signing = types.SimpleNamespace(key=None, last=None)
def signs():
  """The last sign-in: the call that runs it, or one that ended not long ago."""
  key = len(calls), len(running())
  if key != signing.key: signing.key, signing.last = key, max((a for a in calls.values() if a.kind == "bash" and "/openai.py sign_in " in a.words[0]), key=lambda a: a.at, default=None)
  return signing.last if signing.last and (signing.last.end is None or signing.last.end > me.now - 1800) else None

def failed(a):
  """Why a sign-in that ended got no key."""
  if a.error or not a.value: return a.error or "it was stopped"
  return next((row for row in reversed(a.value[1].split("\n")) if row.strip() and row[0] != "["), "") if a.value[0] else ""

def pages(a):
  """The address that comes back to furb, and the one that shows a code."""
  return [row for row in (live[a.agent, a.name].text if (a.agent, a.name) in live else "").split("\n") if row.startswith("http")]

def known(): return next((m for m in look(models=True) if m["name"] == "openrouter/*"), {})

def stands():
  """How it stands now: a word, its ink, a sentence, and what he can do, each as what it does, its words and what is good to know beside them."""
  a, one = signs(), router()
  if a and a.end is None:
    if len(pages(a)) < 2: return "signing in", "accent", "Your browser opens, unless a key stands here already.", [("stop", "Stop", "")]
    return "signing in", "accent", "Allow a key for furb on the page that your browser shows. The rest goes by itself.", [("again", "Open the page again", ""), ("away", "Use a browser on another machine", "its page shows a code"), ("code", "Write the code", ""), ("stop", "Stop", "")]
  no, key = failed(a) if a else "", one.get("key") or {"env": "OPENROUTER_API_KEY"}
  refused = any("OpenRouter refuses the key" in str(q.words) for q in questions())
  found = "" if not a or no or not a.value[1].startswith("Your key stands in ") or known() else a.value[1].partition(". /openrouter")[0] + "."  # the sign-in itself saw it, before the session said which models he has
  if a and not no and not found and a.end > me.now - 5 and not one.get("signed"): return "signing in", "accent", "Your key came.", [("sign", "Sign in anew", "")]
  if not refused and (one.get("signed") or found or known().get("ready")):
    where = key.get("file") or (f"the variable {key['env']}" if "env" in key else f"the keychain, as {key.get('keychain')}")
    return "signed in" if one.get("signed") else "ready", "good", found or f"Your key stands in {where}" + (f", since {one['signed'][:16]}." if one.get("signed") else "."), [("model", "Choose a model", "of any maker"), ("keys", "See your keys and your credit", "at OpenRouter"), ("sign", "Sign in anew", "for another key")]
  why = f"Nobody signed in: {no}." if no else "OpenRouter refuses your key." if refused else "One key there gives furb the models of all makers. You pay OpenRouter for what they use."
  return "not signed in", "bad" if no or refused else "warn", why, [("sign", "Sign in again" if no or refused else "Sign in", "on a page of your browser")]

def chosen(acts): return own.on if own.on in [does for does, *_ in acts] else acts[0][0]

@wrap("room")
def shown(room):
  """/openrouter: whether furb has a key there, and what he can do."""
  if panel not in dialogs: return room
  word, ink, said, acts = stands()
  a, on, rows = signs(), chosen(acts), []
  for n, (does, words, beside) in enumerate(acts, 1):
    o = dict(on=f"openrouter {does}", fill="mark" if does == on else "", rest=" ")
    rows.append(text((words, "bold" if does == on else ""), (f"  {beside}" if beside else "", "dim" if does == on else "faint"), lead=(f"{n:>3}  ", "faint"), cut=True, **o))
    if does == "away" and me.height >= 20: rows.append(text((pages(a)[1], "dim" if does == on else "faint"), lead="     ", char=True, most=3, **o))
  return column(paged(column(text(("OpenRouter  ", "bold"), (word, ink), cut=True), "", text((said, "bad" if ink == "bad" else ""), measure=READS), "", *rows)), middle(""))

@wrap("input")
def waits(box):
  """What he began to write stays, and the view says so."""
  if panel not in dialogs: return box
  said = state("draft").text
  return text(("your message waits  ", "faint"), (short(said), "dim"), lead="  ", cut=True) if said else None

@wrap("foot")
def keys(foot):
  if panel not in dialogs or me.tip: return foot
  return hints(("↑ ↓", "choose", ""), ("enter", TELLS[chosen(stands()[3])], "enter"), ("esc", "closes", "esc"))

TELLS = {"sign": "opens the page", "again": "opens the page", "away": "opens that page, and copies its address", "code": "takes the code", "stop": "stops the sign-in", "model": "goes to the models", "keys": "opens OpenRouter"}

def panel(key, *x):
  """The keys while the view is open."""
  acts = stands()[3]
  names = [does for does, *_ in acts]
  here = names.index(chosen(acts))
  if step := {"up": -1, "wheelup": -1, "pageup": -9, "down": 1, "wheeldown": 1, "pagedown": 9}.get(key): own.on = names[max(0, min(here + step, len(names) - 1))]
  if key in ("esc", "ctrl+c"): dialogs.remove(panel)
  if key == "enter": return acts_on(names[here])
  if key == "type" and x[0].isdigit() and 0 < int(x[0]) <= len(names): return acts_on(names[int(x[0]) - 1])

@click("openrouter")
def acts_on(does):
  """Do what a row says."""
  own.on, a = does, signs()
  if does == "sign": own.on = ""; return send(command="/openrouter" + " anew=yes" * (stands()[1] != "warn"), to=view.agent)
  if does == "again" and a and pages(a): return do("open", pages(a)[0])
  if does == "stop" and a: return send(stop=a.name, to=a.agent)
  if does == "keys": return do("open", KEYS)
  if does == "code" or does == "away": return codes(does == "away")
  if does == "model":
    draft = state("draft")
    if draft.text: return notice("your message waits: send it, then write /model openrouter/", "", 8)
    draft.text, draft.caret = "/model openrouter/", 18
    dialogs.remove(panel)
@tip("openrouter")
def tells(does): return [(f"a press {TELLS[does]}", "faint")]
@wheel("openrouter")
def turns(rows): panel("wheelup" if rows < 0 else "wheeldown")

async def codes(opens):
  """A page that cannot come back to the machine of furb shows a code. Its address is copied too, for a browser that this machine does not have."""
  a = signs()
  if opens and a and len(pages(a)) > 1: do("open", pages(a)[1]); copy(pages(a)[1])
  code = await ask("Which code does the page show?", hint="the address of a page that found nobody will do too")
  if code and (a := signs()): send(command=f"/openrouter code={''.join(code.split())}", to=a.agent)

@on("told")
def fails(line, said):
  """The view shows how the sign-in goes, so only what it does not show is said beside it."""
  if panel in dialogs and line.startswith("/openrouter") and not said.startswith(("nobody is signed in", "OpenRouter looks at", "Your key stands in", "a sign-in waits for its page")): notice(said, "bad" if "no sign-in waits" in said else "dim", 8)

@command
def openrouter(code="", anew=False):
  """Sign in to OpenRouter on a page of your browser, or see where your key there stands."""
  anew = str(anew) in ("yes", "on", "true", "True")  # the window gives each word as a text
  if panel not in dialogs: dialogs.append(panel); own.on = ""
  if code: send(command=f"/openrouter code={code}", to=view.agent)
  elif me.acting and (anew or stands()[3][0][0] == "sign" or not known() and not (signs() and signs().end is None)): send(command="/openrouter" + " anew=yes" * (anew or stands()[1] == "bad"), to=view.agent)  # who has a key gets no page: the sign-in looks for it

@wrap("deeds")
def named(below):
  """What ctrl+p calls it."""
  for one in below or []:
    if one.slash == "/openrouter": one.name, one.now = "Sign in to OpenRouter", stands()[0]
  return below

@wrap("mends")
def mends(below, model):
  """A model of OpenRouter that is not ready leads to the sign-in."""
  return "/openrouter" if model["name"].startswith("openrouter/") else below
