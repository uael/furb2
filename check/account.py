"""account: does no mistake of furb-land come back, and is nothing lost that was good there?

Each entry of the two accounts, 50 mistakes and 43 good parts, names here what proves it in v2, or why it is open:
  breaks:x   a case of check/breaks.py          window:x   a scenario of check/window.py       here:x    a case of this file
  plant:x    a fault that orders.py, replies.py, shows.py or a check of a kit plants and must see
  rust:x     a test of the program              file:x     check/x.py, which has a run of its own in all.py or in accept.py
  never:x    it cannot happen, and why          open:x     nothing shows it yet, and why

  uv run --no-project -p 3.14 --with pyte python -B check/account.py mistakes|good [--list]

It proves that each named thing stands, runs the cases, the scenarios and the walks, and fails while an entry is open or a proof is gone.
Its control is a proof with no such name in each form, which it must find missing."""
import collections, inspect, json, os, pathlib, re, socket, subprocess, sys
import breaks, window
from breaks import Play, law

ROOT = pathlib.Path(__file__).resolve().parent.parent
MISTAKES = {
  "live-state-is-not-data": "file:again file:kills", "replay-reads-the-present": "file:again", "update-cuts-running-work": "file:kills breaks:build breaks:newer",
  "history-held-in-memory": "file:open", "open-replays-everything": "file:open", "compaction-makes-another-chain": "plant:a compaction loses the rules; plant:a second compaction leaves two lists of names",
  "next-speaker-is-derived": "file:silent plant:a prompt with no act rests; plant:an open prompt is forgotten", "switch-before-proof": "open:the branch `change` brings the trial of a new build on a copy",
  "daemon-added-after": "never:from the first commit one daemon holds the log, and the window and `furb say` speak at its door", "kits-added-partway": "file:alone file:apart plant:a kit that is off still gives its verbs",
  "people-added-partway": "breaks:wrong window:people", "provider-history-rebuilt": "plant:the past of a model changes", "record-loses-an-accepted-fact": "file:sent file:kills",
  "one-fault-stops-the-rest": "breaks:undone breaks:bad breaks:itself", "failure-with-no-next-step": "file:silent plant:a mind that is stuck is not told", "one-text-four-jobs": "file:size file:commands",
  "many-judges-of-a-word": "file:replies plant:words after a program refuse it", "private-fork-of-the-interpreter": "never:the guest is CPython as python.org publishes it, and guest/build.sh applies no patch",
  "close-means-two-things": "plant:a close ends what was left to run", "await-that-cannot-end": "breaks:itself plant:a program waits for itself; plant:a call that nobody awaits is silent",
  "asks-with-no-end": "file:sent breaks:twice breaks:people", "meaning-computed-twice": "open:the window and `furb say` each read the facts by code of their own, and no check compares them",
  "look-that-changes-the-world": "here:look", "protocol-refuses-other-versions": "here:protocol", "partial-identity": "breaks:who breaks:again breaks:message", "work-with-no-owner": "breaks:keeper breaks:orphan file:run",
  "wait-on-an-outside-program": "file:silent", "bill-tied-to-a-finished-turn": "open:no check counts the cost of a reply that was cut", "what-the-model-holds-is-guessed": "breaks:older plant:a text is taken as held while the one that gave it changes",
  "interface-that-wastes-replies": "open:it needs the comparison of `cheaper`, which waits for the owner", "input-acts-on-what-nobody-sees": "window:draft window:asks", "screens-with-no-system": "window:sizes rust:rows_that_do_not_fit_are_counted_and_the_caret_stays",
  "slow-to-show": "window:keys", "feature-before-its-base": "file:kills file:alone", "proof-on-a-toy": "file:open file:kills", "second-fix-of-one-rule": "open:nothing counts the repairs of one law",
  "correction-that-comes-back": "open:the kit improve writes the scenario, and `improves-itself` has no check yet", "orders-in-conflict": "file:accept", "coordinator-beside-the-facts": "never:no program conducts: a mind asks others with chain() and prompt(), and both are facts of the log",
  "slow-loop": "file:steady", "complexity-with-no-wall": "file:lines file:size", "landed-before-the-whole-check": "file:land", "tests-on-time": "file:steady", "checks-that-prove-nothing": "file:orders file:commands file:breaks",
  "ambient-settings-and-copied-names": "file:settings", "systems-differ-everywhere": "open:only `check/run.py --linux` runs another system, and no gate calls it", "real-sessions-as-fixtures": "here:records",
  "promise-never-measured": "open:the comparison of `cheaper` waits for the owner", "surface-that-nobody-uses": "open:no check finds a part that nobody uses", "good-parts-lost-at-a-rewrite": "file:account",
}
GOOD = {
  "a-reply-is-a-program": "file:kills plant:an awaited result is told again", "every-life-lived-twice": "file:again plant:another kernel loses what runs", "the-engine-is-the-prompt": "breaks:newer file:size",
  "names-and-work-outlive-the-reply": "file:kills breaks:young", "a-write-lands-on-what-it-read": "breaks:older breaks:writes breaks:between", "one-conversation-only-grows": "plant:the past of a model changes",
  "cold-audit-of-the-real-record": "file:again", "seeded-kill-and-tear": "file:kills", "a-judge-that-the-model-never-sees": "open:the tasks of check/teach.py cost a model, and no gate asks for them when a text changes",
  "promises-outlive-the-machine": "file:orders", "window-behaviours-before-deletion": "open:the list of what the old window did is work of `takes-over`", "a-trial-needs-no-build": "open:the branch `change` brings trial()",
  "friction-asked-while-warm": "open:the kit improve has no check that costs nothing", "a-proof-counts-once-it-was-red": "file:breaks file:orders", "corpus-of-old-records": "breaks:build file:again",
  "answers-as-values": "breaks:wrong plant:a person answers with a value of another shape", "kits-through-one-door": "file:alone plant:a kit that is off leaves its acts", "one-record-many-readers": "never:the log is one table, and the page, the state of a mind and the view `fact` are made from it",
  "the-exit-code-tells-the-truth": "here:pipe", "audit-that-writes-lives": "file:orders", "count-work-not-seconds": "open:kills, silent and window wait for events, but some of their bounds are seconds", "scripted-model-at-the-real-door": "file:kills",
  "a-line-is-paid-once": "plant:the rules are told twice; plant:a read that is shown is told whole too", "a-fork-costs-only-its-new-part": "breaks:copy plant:the past of a model changes", "a-frame-is-a-pure-function": "rust:the_second_frame_writes_only_what_changed window:sizes",
  "window-lit-means-click": "open:no scenario clicks on each thing that lights", "a-view-is-a-value": "window:pi window:part", "window-picker-off-the-key": "window:signs window:keys", "window-code-block": "open:it was a suspicion in furb-land, and the form of work in the window is for the owner to judge",
  "one-check-by-reach-with-a-log": "file:all file:steady", "act-matched-by-its-place": "file:again", "what-he-sees-is-what-landed": "window:draft window:once", "finished-work-has-a-name": "breaks:stops file:kills",
  "gate-before-the-word-runs": "file:replies", "untyped-rows-and-one-fold": "file:alone", "a-limit-outside-the-loop": "file:land", "an-answer-cites-its-proof": "open:nothing asks an answer for the act that proves it",
  "window-context-box": "open:the window shows how much a model reads, and not of what kind", "a-correction-is-kept-at-once": "open:the kit improve asks for it, and no check shows that it does", "a-session-runs-the-build-it-began-with": "breaks:newer",
  "other-systems-checked-on-this-machine": "open:no gate compiles for another system", "window-place-in-the-message": "file:doors", "window-core-without-drawing": "file:sent",
}
COUNT = {"mistakes": (MISTAKES, 50), "good": (GOOD, 43)}
HERE = {}
def here(f): HERE[f.__name__] = breaks.CASES[f.__name__] = f

@here
def protocol(s):
  """A client of another version was refused whole, and lost its link."""
  got = s.send({"key": "a", "to": "main", "sing": "loud"}, {"key": "b", "to": "main", "say": "hello", "colour": "red"}, {"key": "c", "to": "main", "say": "still here"})
  kinds = [next(iter(one)) for one in got]
  law(kinds.count("refused") == 1 and got[kinds.index("refused")]["refused"] == "a" and kinds.count("kept") == 2, "an unknown request, an unknown field and a message give", got)

@here
def look(s):
  """A look wrote into the folder of a person, or held a lock of his git."""
  git = lambda *words: subprocess.run(["git", *words], cwd=s.work, capture_output=True, text=True)
  git("init", "-q"); (s.work / "seen.txt").write_text("text\n"); git("add", "seen.txt")
  state = lambda: {str(p.relative_to(s.work)): (p.stat().st_mtime_ns, p.stat().st_size) for p in s.work.rglob("*") if p.is_file()}
  was, door = state(), socket.socket(socket.AF_UNIX)
  door.connect(str(s.place / "door")); door.settimeout(20)
  door.sendall("".join(json.dumps(line) + "\n" for line in ({"who": "eve"}, {"look": 1, "files": ["*.txt"], "most": 10}, {"look": 2, "paths": "seen"}, {"look": 3, "models": True})).encode())
  got = b""
  while got.count(b'"seen": ') + got.count(b'"seen":') < 3 or got.count(b"\n") < 3: got += door.recv(65536)
  door.close()
  law(b"text" in got and state() == was and s.quiet(), "after three looks the folder is", state(), "and was", was, got[:300])

@here
def pipe(s):
  """A command whose first part failed told that all went well."""
  id = s.ask("a", "got = []\nfor c in 'false | true', 'false; true', 'exit 3':\n  try: await bash(c); got.append('well')\n  except Refused as why: got.append(str(why)[:6])\nclose(got)")
  law(s.answer(id)[0] != "well" and s.answer(id)[2] == "exit 3", "a pipe whose first part fails, and a plain failure, end as", s.answer(id))

@here
def records(s):
  """The record of a real session stood among the tests."""
  held = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True).stdout.split("\0")
  bad = [name for name in held if re.search(r"\.(jsonl|sqlite|db)$|(^|/)log$", name) or name and (ROOT / name).exists() and (ROOT / name).read_bytes()[:15] == b"SQLite format 3"]
  law(len(held) > 40 and not bad, "these files are records", bad)

def proofs(said):
  """The proofs of an entry as (form, name)."""
  if said.startswith(("open:", "never:")): return [tuple(said.split(":", 1))]
  return [(form, name.strip(" ;")) for form, name in re.findall(r"(plant|breaks|window|here|rust|file):((?<=plant:)[^;]+|[\w]+)", said)]

def gone(form, name):
  """Whether no such proof stands."""
  text = lambda *globs: "\n".join(p.read_text() for g in globs for p in ROOT.glob(g))
  match form:
    case "breaks" | "here": return name not in breaks.CASES
    case "window": return name not in window.SCENARIOS
    case "plant": return f'"{name}"' not in text("check/orders.py", "check/replies.py", "check/shows.py", "kits/*/check.py")
    case "rust": return f"fn {name}()" not in text("crates/**/*.rs")
    case "file": return not (ROOT / f"check/{name}.py").exists()
    case "never" | "open": return len(name) < 20
  return True

def main():
  which = sys.argv[1] if len(sys.argv) > 1 else "mistakes"
  account, count = COUNT[which]
  if "--list" in sys.argv: print("\n".join(f"{key}: {said}" for key, said in account.items())); return 0
  bad = [] if len(account) == count else [f"{len(account)} entries of {count}"]
  if any(not gone(form, "no such thing") for form in ("breaks", "here", "window", "plant", "rust", "file")): bad.append("the control is not seen")
  every = [(key, form, name) for key, said in account.items() for form, name in proofs(said) or [("nothing", said)]]
  bad += [f"{key}: {form}:{name} does not stand" for key, form, name in every if gone(form, name)]
  names = collections.defaultdict(set)
  for _, form, name in every: names[form].add(name)
  for key, case in [(n, breaks.play(n)) for n in sorted(names["here"] & HERE.keys())]:
    if case[1]: bad.append(f"{key}: {case[1]}")
  runs = [["check/breaks.py", *sorted(names["breaks"])], ["check/window.py", *sorted(names["window"])]]
  for words in runs + ([["check/orders.py", "200", "1"]] if names["plant"] else []):
    front = ["uv", "run", "-q", "--no-project", "-p", "3.15", "python"] if "orders" in words[0] else [sys.executable]
    got = subprocess.run([*front, "-B", *words], cwd=ROOT, capture_output=True, text=True)
    if got.returncode or "NOT SEEN" in got.stdout: bad.append(f"{words[0]}: {(got.stdout + got.stderr)[-500:]}")
  left = [f"{key} ({name})" for key, form, name in every if form == "open"]
  for one in bad: print("FAULT", one)
  if left: print(f"FAULT {len(left)} of {count} entries have no proof yet: {'; '.join(left)}")
  if not bad: print(f"{count - len(left)} of {count} entries have a proof that stands: {sum(form != 'open' for _, form, _ in every)} proofs")
  return bool(bad or left)

if __name__ == "__main__": sys.exit(main())
