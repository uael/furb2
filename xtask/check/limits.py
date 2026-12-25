"""limits: when every account of Claude is full, does each agent wait with no model asked, and go on by itself as soon as one opens?

The real furb runs with the real kit claude, three agents and two accounts, against the stand-in of night.py. Nothing is asked of a real account.

  python3 xtask/check/limits.py           the scenes below, one after the other in one session
  python3 xtask/check/limits.py --plant   the control: each ask that waits tries a full account by itself, and the check must see it

  one     the account a is full for a week: b answers, and no agent hears of it
  all     both are full, one by its week and one by its spend of a month, in the middle of a reply too: nobody is asked, no agent gets a turn and no person a question
  minute  a minute later one ask in all tries each account
  again   the daemon is killed and comes back: nothing is asked
  lifted  a person lifts a limit: each agent goes on by itself, and each item is answered once
  sleep   the machine sleeps over a reset: each agent goes on as it wakes"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.limits]
# when = "after"
# builds = true
# [tool.furb.limited]
# when = "after"
# builds = true
# args = ["--plant"]
# ///
import json, os, pathlib, shutil, subprocess, sys, time

FAR = 500000  # a reset that this check never sees

def play(folder):
  """One process of Claude Code: the sky says for each account how it is full, or nothing."""
  words, sys.argv = sys.argv, sys.argv[:1]  # night.py reads them as it loads
  import night
  sys.argv = words
  account, sky = os.environ["CLAUDE_CODE_OAUTH_TOKEN"], json.loads((folder / "sky").read_text())
  with open(folder / "tries", "a") as tries: tries.write(f"{account} {time.time():.2f} {os.getppid()} {' '.join(sys.argv)[-160:]!r}\n")
  tell = lambda **event: print(json.dumps(event), flush=True)
  how, ends = sky.get(account, ("", 0))
  if not how:
    night.play(folder / "clear"); return
  time.sleep(1.2)  # longer than an ask that waits looks away, so that two would meet here
  if how == "middle":
    tell(type="stream_event", event={"type": "message_start", "message": {"usage": {"input_tokens": 9}}})
    tell(type="stream_event", event={"type": "content_block_delta", "delta": {"type": "text_delta", "text": "at = 1\nn"}})
  if how != "month":
    window = {"status": "rejected", "resetsAt": int(ends), "utilization": 1}
    tell(type="rate_limit_event", rate_limit_info={**window, "unifiedWindows": {"seven_day": window}})
  tell(type="result", is_error=True, result="You've hit your monthly spend limit" if how == "month" else "You've hit your weekly limit · resets Fri 8am", api_error_status=429)

if sys.argv[1:2] == ["play"] and sys.argv[-1] == "status": sys.exit(print("{}"))
if sys.argv[1:2] == ["play"]: sys.exit(play(pathlib.Path(sys.argv[2])))

from night import Night

class Limits(Night):
  def __init__(self, seed, plant):
    super().__init__(seed, False)
    home, claude = self.folder / "h/furb.toml", self.folder / "root/kits/claude/claude.py"
    home.write_text(home.read_text().replace(str(self.folder / "night.py"), os.path.abspath(__file__)).replace("minutes = 0.2", "minutes = 0")
      .replace("quiet = 0.5", "quiet = 20").replace("stall = 2.0", "stall = 20"))  # nothing hangs here: with the 2 s of the night a slow machine took a full account for a silent one, which is asked once more and parks nothing
    assert os.path.abspath(__file__) in home.read_text(), "the stand-in of night.py stands under another name"
    assert "stall = 20\n" in home.read_text(), "night.py says how long Claude may be silent in other words"
    (self.folder / "clear").mkdir(); (self.folder / "clear/sky").write_text('"clear"'); (self.folder / "tries").touch()
    if plant:
      text = claude.read_text(); wrong = text.replace("if account and not accounts.takes(account['name']):", "if False:")
      assert wrong != text, "the place of the planted fault is gone"
      claude.write_text(wrong)
    self.sky({}); self.started = 0

  def law(self, holds, *why):
    if not holds: raise AssertionError(" ".join(map(str, why)))

  def tries(self): return [row.split()[0] for row in (self.folder / "tries").read_text().splitlines()]
  def replies(self): return len(self.of_all("select 1 from entry where kind = 'reply'"))
  def waiting(self): return [name for _, name, _, call in self.open() if call[0] == "reply"]

  def give(self):
    """Each agent gets one more item."""
    for agent in "main", "east", "west":
      k = len(self.items) + 1; self.items[k] = agent
      self.send(key=f"item{k}", to=agent, ask=f"item {k}", answer_type="int")

  def goes_on(self, most):
    began = time.monotonic()
    while len(self.answers()[0]) < len(self.items) and time.monotonic() - began < most: time.sleep(0.1)
    self.law(len(self.answers()[0]) == len(self.items), "after", most, "s these are open:", [(agent, name, str(call)[:90]) for agent, name, _, call in self.open()], "and", self.said())

  def later(self):
    """A minute goes by, as the files of the limits tell it."""
    for path in self.folder.glob("state/furb/claude/accounts/*/limits.json"):
      known = json.loads(path.read_text()); known["asked"] = known.get("asked", 0) - 61
      new = path.with_name("later"); new.write_text(json.dumps(known)); new.replace(path)

  def said(self):
    """The last word of each reply that is open."""
    outs = [self.place / f"{agent}/jobs/{name}/out" for agent, name, _, call in self.open() if call[0] == "reply"]
    return [out.read_text().splitlines()[-1:] for out in outs if out.exists()]

  def settled(self):
    self.until("a word of each agent that waits", 20, lambda: len(self.said()) == 3 and all(said and "goes on by itself" in said[0] for said in self.said()))

  def still(self, seconds):
    """Nobody is asked for so long, and each agent waits in one reply that says until when."""
    before, turns = self.tries(), self.replies()
    time.sleep(seconds)
    self.law(self.tries() == before and self.replies() == turns, "while all were full there came the asks", self.tries()[len(before):], "and", self.replies() - turns, "turns")
    self.law(len(self.said()) == 3 and all(said and "goes on by itself" in said[0] and json.loads(said[0])["until"] > time.time() + 9000 for said in self.said()), "the open replies are", self.waiting(), "and say", self.said())

  def all(self):
    self.scene = "one"
    self.lines = [{"key": f"created {name}", "to": "main", "command": f"/start_agent {name}"} for name in ("east", "west")]
    self.start(); self.until("socket", 120, self.say).close()
    self.until("agents", 60, lambda: len(self.of_all("select 1 from entry where kind = 'created' and cause = 0")) == 3)
    week = lambda how="week", more=FAR: (how, time.time() + more)
    self.sky({"a": week()}); self.give(); self.goes_on(60)
    self.law(1 <= self.tries().count("a") <= 3, "the full account was asked", self.tries().count("a"), "times")
    self.scene, before = "all", len(self.tries())
    self.sky({"a": week(), "b": week("middle")}); self.give()
    self.settled()
    self.sky({"a": week(), "b": week()})  # whoever met it in the middle of a reply is refused at once from then on
    self.still(2)
    self.law(len(self.tries()) - before <= 3, "three agents met the limit in", self.tries()[before:])
    self.scene, before = "minute", len(self.tries())
    self.later(); self.until("a try of each account", 10, lambda: len(self.tries()) - before >= 2); time.sleep(1.5); self.settled()
    self.law(sorted(self.tries()[before:]) == ["a", "b"], "a minute later the accounts were asked", self.tries()[before:])
    self.still(1.5)
    self.scene = "again"
    self.end(); self.start(); self.until("socket", 60, self.say).close(); self.still(2)
    self.scene, before = "lifted", self.replies()
    self.sky({"b": week()}); self.later(); self.goes_on(60)
    self.scene = "sleep"
    self.sky({"a": week(more=5), "b": ("month", 0)}); self.give(); time.sleep(2.5)
    pids = subprocess.run(["pgrep", "-f", str(self.folder)], capture_output=True, text=True).stdout.split()
    subprocess.run(["kill", "-STOP", *pids]); self.sky({"b": ("month", 0)}); time.sleep(4); subprocess.run(["kill", "-CONT", *pids])
    self.goes_on(60)
    self.scene = "end"
    self.law(not (asked := self.of_all("select said from entry where kind = 'ask' and said like '%@people%'")), "a person was asked", asked)
    self.law(not (heard := [said[:300] for _, said in self.of_all("select said from entry where kind = 'reply' and said like '%at its %limit%'")]), "an agent read of it", heard)

def main():
  plant = "--plant" in sys.argv
  s, ends = Limits(1, plant), []
  try:
    s.all()
    if not plant: s.judge()
  except Exception as why:
    s.wrong.append(f"{s.scene}: {why}")
    # A run at GitHub keeps some 400 signs of each line, so each thing has its own
    ends = [f"It ended at {time.time():.2f}", *(f"{path.parent.name}: {[(key, one) for key, one in json.loads(path.read_text()).items() if key in ('until', 'asked', 'tried')]}" for path in s.folder.glob("state/furb/claude/accounts/*/limits.json")),
      *(f"it says {str(said)[-300:]}" for said in s.said()), *(row[:12] + row[-200:] for row in subprocess.run(["pgrep", "-lf", f"{s.folder}/h/sessions"], capture_output=True, text=True).stdout.splitlines())]
  finally:
    s.daemon.kill(); s.daemon.wait()
    subprocess.run(["pkill", "-KILL", "-f", str(s.folder)])
  print(f"{len(s.items)} items in 3 agents, {len(s.tries())} asks of the model")
  if s.wrong and not plant: s.wrong.append("\n".join(ends)); s.wrong.append("The asks, each with its account, its time, who began it and its words: " + (s.folder / "tries").read_text())
  if plant: s.wrong = [] if (seen := [why for why in s.wrong if why.startswith("minute")]) else [f"NOT SEEN: each agent tries a full account by itself. {s.wrong[:2]}"]
  print(*(s.wrong[:8] or [f"the control is seen: {seen[0]}" if plant else "no fault"]), sep="\n")
  if not s.wrong: shutil.rmtree(s.folder)
  return bool(s.wrong)

if __name__ == "__main__": sys.exit(main())
