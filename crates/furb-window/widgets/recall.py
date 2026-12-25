"""recall: what he wrote comes back. The rest of a line stands in grey, the arrows go through what he sent, and a draft is saved aside."""

by = state("put by", text="", python=False)  # the draft that he put aside, and whether it is Python
now.sought, now.missed = [], 0.0  # what the arrows go through, and until when the row says that nothing fits
SECRET = me.secret = re.compile("|".join((  # a line with one of these is for once, and no file should hold it
  r"\b(?:sk|pk|rk|hf|npm|glpat|gh[pousr]|github_pat|xox[abprs])[-_](?=[\w-]*\d)[\w-]{12,}", r"\b(?:AKIA|AIza|eyJ)[\w-]{12,}", r"-----BEGIN [A-Z ]*PRIVATE KEY",  # a key by its form
  r"(?i:\b(?:api[_-]?key|token|secret|password|passwd|bearer)\b)[\"']?\s*[:=\s]\s*[\"']?(?=[^\s\"']*\d)[^\s\"']{8,}",  # a word that names one, and what follows it
  r"(?<![\w/.])(?=\w*[a-z])(?=\w*[A-Z])(?=\w*\d)\w{32,}(?![\w/.])", r"://[^/\s:@]+:[^/\s@]+@")))  # a key, and a login in an address
MOST = 200_000  # letters of all that is kept, since the state is written again at each pause of his hand

def keeps(said):
  """Remember what he sent, or let go of, as the newest."""
  if not said.strip(): return
  if SECRET.search(said): return notice("a line with a key or a password in it is not saved", "dim", 5)
  those, left = [said], MOST - len(said)
  for p in reversed(past.said[-2000:]):
    if p == said: continue
    if (left := left - len(p)) < 0: break
    those.append(p)
  past.said = those[::-1]

@on("open")
def _(about, old, *others):
  """What he sent from windows that are closed stands before what he sent here, and each draft that waited there as the newest."""
  for one in sum(others, []):
    own_, aside_ = one.get("draft", {}), one.get("put by", {})
    python_, held_ = own_.get("python", False), one.get("chips", {}).get("held", {})
    waits_ = [(aside_.get("text", ""), aside_.get("python", False)), (own_.get("other", ""), not python_), (whole(own_.get("text", ""), held_), python_)]
    before_ = [p for p in one.get("past", {}).get("said", []) if p not in past.said] + past.said
    drafts_ = ["/run " * runs_ + said.strip() for said, runs_ in waits_ if said.strip()]
    past.said = before_ + [p for p in dict.fromkeys(drafts_) if p not in before_]

def sent_(said):
  """What he sent of the kind that he writes now, the newest last: Python that he ran, or words. After a slash, both."""
  return [p[5 * draft.python:] for p in all_sent() if draft.python == p.startswith("/run ") or said[:1] == "/" and not draft.python]
def all_sent(): return show("all sent") or dict.fromkeys(past.said, "")  # each with the id of its session. A kit brings those of the others

failed_ = state("failed", lines=[])  # the commands of his whose last run failed
@on("ran")
def _(line, bad): failed_.lines = [p for p in failed_.lines if p != line][-199:] + [line] * bad

PATHS_IN = re.compile(r"""(?<!\S)@?"?((?:[~.\w-]*/)+[\w.-]*\.\w{1,8})\b""")
def fails(p):
  """Whether a line that he sent is a command that failed, or names a file that is gone. One that is still looked for counts as gone."""
  if ("/run " + p if draft.python else p) in failed_.lines: return True
  if me.may != "command" or not me.linked: return False
  return any(not look(files=[path], most=1) for path in PATHS_IN.findall(p)[:4])

@once
def rest():
  """What followed the last time that he began so, in the newest line that still leads somewhere. One with his very capitals goes first."""
  text_, low, n = draft.text, draft.text.lower(), len(draft.text)
  if not n or draft.caret < n or draft.back or draft.start is not None or now.seek is not None or turned() or found(): return ""
  those = [p for p in reversed(sent_(text_)) if len(p) > n and p[:n].lower() == low]
  return next((p[n:] for p in sorted(those, key=lambda p: p[:n] != text_)[:9] if not fails(p)), "")  # each look at a file costs
def ghost():
  """That rest as one row can hold it."""
  first, _, more_ = rest().partition("\n")
  return first + f" …+{more_.count(chr(10)) + 1}" * bool(more_)

def fits_it(said): return [p for p in sent_(said) if said.strip().lower() in p.lower() and p != said]
def reached():
  """What the arrows go through. A window that began anew works it out again from the draft that waits, which the state keeps."""
  if draft.back > len(now.sought): now.sought = fits_it(draft.held)
  return now.sought
def older(step):
  """Go through what he sent that holds what he typed. His draft waits at its end, and what he changed on the way is his new draft."""
  if step > 0 and not draft.back and not draft.text and not draft.python and (i := next((i for i in reversed([*items, *unsent()]) if i.sort == "talk" and i.who == "@" + me.who and not getattr(i, "answers", False) and i.text[:1] != "/" and (i.key in state("sent") or queued(i))), None)) and show("called back", i):
    return fill(f"@{i.agent} " * (i.agent != view.agent) + i.text)
  if 0 < draft.back <= len(reached()) and whole(draft.text) != now.sought[-draft.back]: draft.back = 0  # in a new window what he sent elsewhere comes a moment later
  if not draft.back: draft.held = whole(draft.text); now.sought = fits_it(draft.held)
  if not now.sought: now.missed = me.now + 2 if step > 0 else 0.0; return
  back = min(max(draft.back + step, 0), len(now.sought))
  if back != draft.back: fill(now.sought[-back] if back else draft.held); now.shut = "".join((word() or "")[:2])  # or it takes arrows
  draft.back = back

@widget("brings")
def brings(p):
  """Put one of those that he sent into the input. His draft waits as it does for the arrows, which go on from there."""
  older(0); now.sought = sent_("/"); fill(p); draft.back = len(now.sought) - now.sought.index(p)
def leaves_by():
  """What he wrote went out, so the draft that waited has its place again."""
  draft.back = 0
  fill("")
  if by.text and by.python == draft.python: lays_by()
def lays_by():
  """Put the draft aside, or take the one that waits. When both are there they change places."""
  if by.text and by.python != draft.python: switch()  # it goes where it was written, and the draft of each kind stays
  text_, by.text, by.python = by.text, whole(draft.text), draft.python
  fill(text_)
  draft.back = 0
  save()

def quiet():
  """One word at the end of the row under the input, on what he can bring back."""
  if 0 < draft.back <= len(reached()):
    of = (from_ := all_sent().get("/run " * draft.python + whole(draft.text))) and show("session name", from_) or ""
    return (f"{draft.back} of {len(now.sought)}" + f"  from {short(of, 24)}" * bool(of), "faint")
  if now.missed > me.now: again(now.missed - me.now); return ("nothing you sent fits" if draft.text else "you sent nothing yet", "faint")
  if rest(): return [("→", "dim", "key right"), (" accept", "faint", "key right")]
  if by.text: return [("draft saved  ", "faint", "aside"), (keyed("ctrl+s"), "dim", "aside")]

def unread(i):
  """Whether a message waits for the next reply of its agent, which works on something else until then."""
  a = calls.get((i.agent, agents.get(i.agent, {}).get("last")))
  if not a or i.at <= a.at or hasattr(i, "got") or i.to[:1] == "@" or not running(i.agent): return False
  if me.now - i.at < 1: again(1 - me.now + i.at)  # most are read in a moment, and a word for that is a flash
  return me.now - i.at >= 1

def queued(i):
  """Whether nobody reads a message before its agent goes on."""
  return unread(i) or any(at <= i.at for _, at in states(i.agent)) or i.at > heard_until(i.agent)

@widget("called back")
def called_back(i):
  """Whether his message that no agent read leaves the queue as the arrow brings it into the input. With no kit for that he gets a copy."""
  return False

@wrap("offers")
def _(those):
  if draft.back: return [("esc", "your draft", "esc"), *(those or [])]
  return [*(those or []), *[("ctrl+s", "save the draft", "ctrl+s")] * bool(draft.text and not turned())]

@key("right")
def _():
  if leveler(1): return
  got, at = found(), word()
  if got and at[0] == "@" and got[now.pick % len(got)][3:] == ["agent"]: name = got[now.pick % len(got)][0]; change(at[2] - 1, draft.caret); go(name)  # the work of the agent that is lit, as a press on its row in the side
  elif more_ := rest(): change(draft.caret, draft.caret, more_)
  else: draft.caret = beside(draft.text, draft.caret, 1)
@key("alt+right", "ctrl+right", "alt+f")
def _():
  if more_ := rest(): change(draft.caret, draft.caret, more_[:jump(more_, 0, 1)])
  else: draft.caret = jump(draft.text, draft.caret, 1)
@key("ctrl+s")
def _():
  if draft.text or by.text: lays_by()
@key("esc")
def _():
  if not draft.back or found(): return False
  fill(draft.held); draft.back = 0

@click("aside")
def _(_): lays_by()
@tip("aside")
def _(_): return [(short(by.text), ""), ("   click to bring it back", "faint")]

past.said = [p for p in past.said if not SECRET.search(p)]
