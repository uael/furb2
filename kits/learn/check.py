"""What the past taught is asked while it is whole, once for each compaction, and no fault there keeps the past from shrinking. What cost the most is asked after each stretch of work, and never of an agent that did none."""
PLANTS = [
  ("a past shrinks before it is asked what it taught", '@on("compact")\n', ""),
  ("work goes on and nobody steps back", '@on("done", "rest")', '@on("rest")'),
  ("a question comes while one is open", "a.kit in kits for a in", "False for a in"),
  ("what the question itself took brings the next one", "  finally: me.steps = {}", "  finally: pass"),
  ("a night with no work brings a question", "< FEW: return", "< 1: return"),
  ("a person who waits comes after a question", '(now["spoke"] if id else 0)', "0"),
  ("short talks bring no question for ever", '(now["spoke"] if id else 0)', 'now["spoke"]'),
  ("a copy is asked about the work of its source", '.get("of") != me.name', '.get("of") is None'),
  ("0 minutes ask all the time", 'not settings["minutes"] or ', ""),
  ("a model that fails is asked one thing more", "  if error or id", "  if id"),
  ("the end of a question brings the next one", ' or id.startswith("ask")', ""),
  ("the question names no cost", ".append(loop().time() - a.since)", ""),
]

def before(texts, Walk):
  """Past its limit an agent is asked what it learned, and then what stays, also when the first question fails, and in a copy that begins between the two."""
  for ends in [["AGENTS.md"], None], [None, "ada stopped it"], None:
    w = Walk(texts, ["compact", "learn"]); w.step("ask", "ask9", "int", "work", [])
    asked = lambda: [(name, a[2][1]) for name, a in w.open.items() if a[0] == "ask"]
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('x')", 400_000, {"window": 1_000_000, "keeps": 300}])
    w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, "x"])
    if [answer_type for _, answer_type in asked()] != ["list[str]"]: return f"at the limit there is asked {asked()}"
    if ends: w.give(asked()[0][0], *ends)
    else: w.copy(); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["pass", 400_000, {"window": 1_000_000, "keeps": 300}])
    want = "{'keep': list[str], 'know': str}" if ends else "list[str]"
    if [answer_type for _, answer_type in asked()] != [want]: return f"after it learned with {ends} there is asked {asked()} and not {want}"

def worker(texts, Walk, **settings):
  """An agent with this kit, and work(n): n replies, each with a command of 100 seconds, until a question comes. It gives the minutes of all that work."""
  w = Walk(texts, []); w.kits["learn"] = ["learn", texts["learn"], {"skill": "", "minutes": 15, **settings}]; w.step("kit", *w.kits["learn"])
  w.first = lambda kind: next((n for n, a in w.open.items() if a[0] == kind), None)
  def work(n, end=""):
    for _ in range(n):
      if w.first("ask"): break
      w.give(w.first("reply"), ["await bash('build')" + end, 100]); w.now += 100; w.give(w.first("bash"), [0, f"after {w.now} s"])
    return w.now / 60
  w.work = work
  return w

def steps(texts, Walk):
  """Work of an hour: a question after 15 minutes with what took the longest, none while it is open, the next one 15 minutes after its end, and no timer in between."""
  w = worker(texts, Walk); w.step("ask", "ask9", "int", "work", [])
  if not 15 <= w.work(20) < 17: return f"the first question comes after {w.now / 60:.1f} minutes"
  if w.clock is not None: return "a timer runs"
  if "9 times `build`, 900 s in all" not in w.open[w.first("ask")][2][2]: return f"the question is {w.open[w.first('ask')][2]}"
  for _ in range(12): w.give(w.first("reply"), ["await bash('build')", 100]); w.now += 100; w.give(w.first("bash"), [0, f"after {w.now} s"])
  if (n := sum(a[0] == "ask" for a in w.open.values())) != 1: return f"{n} questions are open at once"
  w.give(w.first("ask"), []); ended = w.now / 60
  if not 15 <= w.work(20) - ended < 17: return f"the next question comes after {w.now / 60 - ended:.1f} minutes"
  w.give(w.first("ask"), None, "ada stopped it")
  if any("Traceback" in t[1] for t in w.furb.history + w.furb.inbox): return "a question that a person stops is told as a fault"

def quiet(texts, Walk):
  """No question after a night with no work, for a copy, with 0 minutes, and after a model that failed."""
  w = worker(texts, Walk); w.say(""); w.work(1, "; say('done')"); w.now += 36_000; w.say(""); w.work(1, "; say('again')")
  if w.first("ask"): return "after a night with no work there is a question"
  w = worker(texts, Walk); w.step("ask", "ask9", "int", "work", []); w.work(8); w.copy(); w.step("ask", "ask8", "int", "work", []); w.work(6)
  if w.first("ask"): return "a copy is asked about the work of its source"
  w = worker(texts, Walk, minutes=0); w.step("ask", "ask9", "int", "work", []); w.work(40)
  if w.first("ask"): return "with 0 minutes there is a question"
  w = worker(texts, Walk); w.step("ask", "ask9", "int", "work", []); w.work(8); w.now += 200; w.give(w.first("reply"), None, "needs a person: nobody is signed in")
  if (asked := [a[2][0] for a in w.open.values() if a[0] == "ask"]) != ["@people"]: return f"after a model that failed there is asked {asked}"

def talks(texts, Walk):
  """A person who speaks while the question is due has his answer first, and the question comes at rest, also when all the work is short talks."""
  w = worker(texts, Walk); w.step("ask", "ask9", "int", "work", []); w.work(8); w.say(""); w.work(3)
  if w.first("ask"): return "a person waits and a question comes before his answer"
  if not w.work(20) or not w.first("ask"): return "after his answer no question comes"
  w = worker(texts, Walk)
  for _ in range(12):
    if w.first("ask"): break
    w.say(""); w.work(1, "; say('done')")
  if not 15 <= w.now / 60 < 17: return f"with short talks alone a question comes after {w.now / 60:.1f} minutes, or never"

SCENES = {"a past that teaches": before, "an hour of work": steps, "no work": quiet, "a person talks": talks}
