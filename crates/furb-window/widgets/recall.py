"""recall: what he wrote comes back. The rest of a line that he begins stands in grey behind the caret, the arrows go through what he sent, and a draft is saved aside."""

by = state("put by", text="", python=False)  # the draft that he put aside, and whether it is Python
now.sought, now.missed = [], 0.0  # what the arrows go through, and until when the row says that nothing fits
SECRET = re.compile("|".join((  # a line with one of these is for once, and no file should hold it
  r"\b(?:sk|pk|rk|hf|npm|glpat|gh[pousr]|github_pat|xox[abprs])[-_](?=[\w-]*\d)[\w-]{12,}", r"\b(?:AKIA|AIza|eyJ)[\w-]{12,}", r"-----BEGIN [A-Z ]*PRIVATE KEY",  # a key by its form
  r"(?i:\b(?:api[_-]?key|token|secret|password|passwd|bearer)\b)[\"']?\s*[:=\s]\s*[\"']?(?=[^\s\"']*\d)[^\s\"']{8,}",  # a word that names one, and what follows it
  r"(?<![\w/.])(?=\w*[a-z])(?=\w*[A-Z])(?=\w*\d)\w{32,}(?![\w/.])", r"://[^/\s:@]+:[^/\s@]+@")))  # a long word that nobody reads, and a login in an address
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

def sent_(said):
  """What he sent of the kind that he writes now: Python that he ran, or words. A line that begins with a slash finds what he ran too."""
  if draft.python: return [p[5:] for p in past.said if p.startswith("/run ")]
  return past.said if said[:1] == "/" else [p for p in past.said if not p.startswith("/run ")]

failed_ = state("failed", lines=[])  # the commands of his whose last run failed
@on("ran")
def _(line, bad): failed_.lines = [p for p in failed_.lines if p != line][-199:] + [line] * bad

PATHS_IN = re.compile(r"""(?<!\S)@?"?((?:[~.\w-]*/)+[\w.-]*\.\w{1,8})\b""")
def fails(p):
  """Whether a line that he sent leads nowhere now: it is a command that failed, or it names a file that is gone. While the session looks for the file it does too, so nothing shows and goes again."""
  if ("/run " + p if draft.python else p) in failed_.lines: return True
  if me.may != "command" or not me.linked: return False
  return any(not look(files=[path], most=1) for path in PATHS_IN.findall(p)[:4])

def rest():
  """What followed the last time that he began so: the newest line that begins with the draft and still leads somewhere, or else one that differs only in small and capital letters."""
  text_ = draft.text
  if not text_ or draft.caret < len(text_) or draft.back or draft.start is not None or now.seek is not None or turned() or found(): return ""
  low, near = text_.lower(), ""
  for p in reversed(sent_(text_)):
    if len(p) > len(text_) and p[:len(text_)].lower() == low and not (near and not p.startswith(text_)) and not fails(p):
      if p.startswith(text_): return p[len(text_):]
      near = p[len(text_):]
  return near

def ghost():
  """That rest as one row can hold it."""
  first, _, more_ = rest().partition("\n")
  return first + f" …+{more_.count(chr(10)) + 1}" * bool(more_)

def fits_it(said): return [p for p in sent_(said) if said.strip().lower() in p.lower() and p != said]
def reached():
  """What the arrows go through. A window that began anew works it out again from the draft that waits, which the state keeps."""
  if draft.back and not now.sought: now.sought = fits_it(draft.held); draft.back = min(draft.back, len(now.sought))
  return now.sought
def older(step):
  """Go through what he sent and that holds what he has typed. His draft waits at the end of it, and what he changed on the way is his new draft."""
  if step > 0 and not draft.back and not draft.text and not draft.python and (i := next((i for i in reversed([*items, *unsent()]) if i.sort == "talk" and i.who == "@" + me.who and not getattr(i, "answers", False) and i.text[:1] != "/" and (i.key in state("sent") or queued(i))), None)) and show("called back", i):
    return fill(f"@{i.agent} " * (i.agent != view.agent) + i.text)
  if draft.back and (not reached() or whole(draft.text) != now.sought[-draft.back]): draft.back = 0
  if not draft.back: draft.held = whole(draft.text); now.sought = fits_it(draft.held)
  if not now.sought: now.missed = me.now + 2 if step > 0 and past.said else 0.0; return
  back = min(max(draft.back + step, 0), len(now.sought))
  if back != draft.back: fill(now.sought[-back] if back else draft.held)
  draft.back = back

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
  if draft.back and reached(): return (f"{draft.back} of {len(now.sought)}", "faint")
  if now.missed > me.now: again(now.missed - me.now); return ("no message of yours has these words", "faint")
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
  """Whether a message of his that no agent read yet leaves the queue as the arrow brings it into the input. A kit that can take words back does it: with none he gets a copy."""
  return False

@wrap("offers")
def _(those):
  if draft.back: return [("esc", "your draft", "esc"), *(those or [])]
  return [*(those or []), *[("ctrl+s", "save the draft", "ctrl+s")] * bool(draft.text and not turned())]

@key("right")
def _():
  if more_ := rest(): change(draft.caret, draft.caret, more_)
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
