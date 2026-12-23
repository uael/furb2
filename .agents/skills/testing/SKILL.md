---
name: testing
description: Use before you write, change or delete a test, a check, a case, a scene or a planted fault, before you repair a fault, and when a check is red or fails only sometimes.
---
# Testing
A test that breaks one of these three is no good test, whatever it catches. Repair it, or take it away.

1. **It goes through the public surface**, so it stands when all behind it is written again: a word at the door, a function that others call, a file or a screen that a person sees.
   - Good: the test of the names that an input completes makes a folder with four files, asks for `s` and reads which path comes first.
   - Bad: the same test once asked for `LOOK` and wanted `src/look.rs` of its own crate. To move a file of the code broke it.
2. **It is deterministic.** No sleep, race, deadlock or time decides, nor does what its caller leaves in the environment. It waits for the event, such as a row of the log, a file or a word on the screen.
   - Good: `retired` in `check/breaks.py` stops a command that would last 600 s and wrote its number, and waits until that process is gone: `s.dies("begun")`.
   - Bad: it once ran `sleep 2; echo ran > late`, slept for 2.2 s and wanted no `late`. A slow machine has no such file either while the command still runs.
3. **It says exactly what it proves and why it exists**, in its first line, so the next one can throw all the rest away and keep that. Each law says what was wrong in words.
   - Good: "Half a character, as an emoji cut in two, ended the daemon at each start."
   - Bad: "Tests unicode." Nobody can tell which part of it may go.

**Who may change one.** Whoever owns the folder says what its tests prove. How they prove it, anyone may change, such as to make one faster or shorter, with no question, once two things hold: its first line and
its laws say the same as before, and its planted fault is still seen. The plant stands beside the check, or with the law in `check/lessons.toml`, where `python3 check/lessons.py --plant <case>` plays it. A test with
none gets one first. When the sentence must change, what is proved changes, so ask the owner.

A test protects a rule that a caller can see. It is worth what it catches, so you have a test only once you saw it fail for the fault that it names.
Take the decisions in this order.

## 1. Is there a rule that a caller sees?
Say in one sentence the rule, the fault that breaks it, and why no type, lint or other test holds it. With no fault to name there is no test to write.
- What leaves furb is a result as much as what stays in it. The walks held the past of an agent right and never looked at the turns with which a model was asked, so it was asked with a past that the agent had forgotten.
- Follow a thing to the end of all that it started, not to the end of its own event. A command woke no model at its event, and the end of what it had left to run did.
- Delete a test that breaks when behavior stays, or that proves a rule again. Name what still holds the rule.

A repair begins here too: first the case that fails as the person met it, then the change.

## 2. Which is the first step that can see the fault?
Each step costs far more than the one above it and says less of where the fault is. Take the first that can see it.

| Step | It sees | It never sees |
| --- | --- | --- |
| A type, with a `compile_fail` twin | A use that is wrong each time | A value that is wrong |
| A unit test in the crate | A pure rule, tried on each order up to a bound | Processes, the disk, Python |
| A scene in the `check.py` of a kit or in `check/orders.py` | What an agent asks, says and waits for at each event | A real shell, a real provider, the window |
| The `try.py` of a kit | A script or a program of the kit against the real tool | How furb asks for it |
| A case in `check/cases/` or `check/breaks.py` | The real program with a script as its model: the log, jobs, kills | What a person sees |
| A scenario of `check/window.py` | What a person sees and presses | Why it is so |
| Random kills, `check/kills.py` | A moment that nobody thought of | A window of a millisecond, a loss of power |

- A program that raises breaks no law of the random walks: 200 walks held while each verb of a new kit raised. So give each verb a scene that asserts what it changed.
- A kit that holds in the simulated world can still have a call that the daemon does not answer. Play each new kind of call once on the real program.

## 3. Which command answers your question?
| You ask | Run |
| --- | --- |
| May this land? | It may once the checks of your part hold: `check/kit.py NAME` for a kit, as the skill `kits` says, `cargo test -p <crate>` for a crate, or a case by its name, as in the next rows. The landing builds the whole, and all other checks play on main after it |
| What does the tree break as it stands? | `cargo xtask check`. It plays what differs from main, the open edits of the others too, and skips what held on the same files |
| Does this one hold? | `cargo xtask check lint window:mouse,rewinds! breaks:slow`, all in one call. It builds first, and plays nothing when the build fails |
| The same, when I changed only `text/`, `interpreter/kernel.py` or a kit | No build: `uv run --no-project check/orders.py <words of the scene>`, or `FURB=<main>/target/ready/furb FURB_BIN=$FURB FURB_ROOT=$PWD python3 check/breaks.py back` |
| Does it hold with my files on main, whatever others have open? | `cargo xtask try <path>.. -- <command>`, and `--and <command>` plays one more beside it. Without a word before `--` it takes all that is open |
| Does my case fail without my repair? | `cargo xtask try <path>.. --without <file> -- <command>`. When the repair is in Rust: `python3 check/breaks.py --broke <revision> <case>`, or `check/accept.py --broke <revision> <criterion>` |
| Does a check see this fault? | `cargo xtask try <path>.. --plant <file> <old> <new> -- <command>` |
| What in this function does no check see? | `mutants.py <file> <function>... -- <command>` |
| Is this red mine or main's? | `cargo xtask try main -- <command>`. With no build it is `FURB=$PWD/target/ready/furb FURB_ROOT=$PWD/target/ready python3 check/breaks.py <case>`, which plays what landed last. Look at `git log -- <case>` too: words that a landing changed stay in a case that nobody played |
| Do two branches break it only together? | `cargo xtask try main <one> <other> -- <command>` |
| Since when does this walk break? | `cargo xtask try --since '3 hours ago' -- uv run --no-project check/orders.py --walk <number> <seed>` |
| What happens in this walk? | `check/orders.py --walk <number> <seed> '--see=me.used'`: each event, its calls, and that value after each |
| What does the real program do when ...? | `probe.py <cases>`: one function for each question, with no build |
| What did this session do, and what does it wait for? | `python3 check/log.py <folder>` |
| Does the session that broke go on with my repair? | Copy its home and its room into the folders of a `Session` of `check/kills.py`, with a script as its model, and start the daemon there |

`cargo xtask try`, which is `trial.py`, and `mutants.py` and `probe.py` stand in `.agents/skills/testing/`, and each says its words when you call it with none. They work on a copy, so nobody who shares your tree is disturbed. Whether a fault is gone in what people use says the `probe.py` of the main folder: one in a clone plays the texts of the clone, whatever `FURB_ROOT` says. `try` keeps what it built for the next call: the first build of Rust in a copy takes two minutes, and one after an edit some 10 s.
A build joined to its checks by `;` once failed, and eight scenarios held on the program from before the change. So let `cargo xtask check` build, or join them by `&&`.

## 4. See it fail, for the right reason
- **Without the repair it fails.** Else it proves nothing of the repair, however right both look.
- **It fails by its own law.** A crash, or another law that breaks, proves nothing on this one. A planted fault names the law that must see it, and a runner that takes each exception for a fault that was seen counts what never played: three of five faults of `kits/store/try_live.py` were "seen" since their folders made the path of the socket longer than the 104 bytes of macOS.
- **The good case comes first.** A broken setup refuses each bad case too, so a check of a judge ends when the good one is refused.
- **What is judged is there first.** A check that nothing wrong shows also passes on an empty screen, an empty log and a refusal by another guard than the one that is meant.
- **A retry eats a fault that is planted once.** Fail each request of the step, and cut the work in its middle.
- **A race says that it came.** End with a law such as "a stop stood in the log and no mark in the folder at the kill", whose fault reads "this proves nothing". A random run counts what each kind of fault met, and fails when it never met one, at the size that the check really runs.
- **Each planted fault has a scene.** The random walks change with each new kit, program or event, so a fault that they alone see is missed one day. That stopped the landing of a kit twice.
- **Play a new planted fault of a race eight times at once**, with `&` and `wait`, which costs as much as two. One was seen in 1 of 3 runs, since chance chose the order. When several look at one thing each second, let the stand-in hold it for longer than that, so that two always meet. One on a file that changed in the second of a commit landed, and then 3 of 8 runs did not see it: give such files their times by `os.utime`, long ago, and never hope for one second.
- **"Each of them says it" also says how many.** `all()` of nothing holds, so a wait went on before one of three agents had written its file.
- `CARGO_BUILD_WARNINGS=warn` lets a fault that also warns reach the test.
- The faults that an author plants show what his check sees, never what it misses. `mutants.py` makes each single edit. For each one that survives, add the law that it lacks, or take the code away when no rule asks for it. In `kits/ceiling` the whole guard against a second question could go, and each scene held.

## 5. Keep it quick, and quiet on a busy machine
- The bound of a wait is one that a busy machine never meets, such as 60 s for a session that begins. One close to the usual time breaks under load and says nothing of furb.
- To prove that something does not wait for a limit, set that limit to a minute in the check. Never count tenths of a second.
- Time is a value that the test gives, as `Sandbox::step` takes it. `compio` has no paused clock, so what waits for a process runs on the real one, in `Runtime::new().unwrap().block_on(...)`.
- A call that never ended has no exit code. Name the code that you expect: `if code` takes the `None` of a timeout for a good end.
- Each test has a folder, a server and a port of its own, and ends its processes and theirs: start it with `start_new_session=True` and send SIGKILL to the group until `ProcessLookupError`, as `kill` in `kits/rex/try.py` does. Wait for each, then remove its folder. Cases and planted faults of a `try.py` run at once.
- A check that runs others says each result as it ends, and gives each a limit. One that gathered them was silent for 20 minutes, and nobody could say which stood still.
- The planted faults of `check/orders.py` cost far more than its walks, so they play on main after a landing. Play yours before it: `uv run --no-project check/orders.py 600 1 <words of its name>`.

## 6. When it is red
A test that fails sometimes is a defect. Look for the race in the product first, then in the test.
1. **Is it yours?** `cargo xtask try main -- <command>`. Each new kit moves all walks, so a walk that breaks after your change may break on main too. Merge main first: twice in an hour the repair stood there already. To find the commit that broke it, play the tree of each commit with one build and then one tree with each build: the texts come from the tree, so when both changed at once a landing of Rust was blamed for a line of the window.
2. In a tree that others write in, a case reads their open changes too, and a merge with conflict marks stops each session that starts. `cargo xtask try <your paths> -- <command>` plays it without them.
3. **Make it small.** Take events out one at a time while the same law still breaks. Then read what is left.
4. A walk that held again is no repair, since any change draws another walk for the same number. The proof is a scene with that order in it.
5. After a change of the engine, the kernel or a kit, play new walks once: `check/orders.py 3000 <four new seeds>`. The check plays the same ones each time, and on a main that had passed them each of four other seeds broke a law.

6. **Before you raise the bound of a wait**, read what ran when it ended. A command that stood for eight seconds there is a stall to explain, and a longer bound hides it.
7. **Before you change what a check expects**, name the rule that says that the new behavior is right. In doubt the change broke it.
8. **Before you shorten code that a repair put there**, find its case (`git log -S'<the line>'`, `check/lessons.py <file>`) and see it fail on the old fault.

## What no check sees

The newest build is used as a person does, with no word from anybody. One expert who stays begins it, and only one:

```python
async def landed(): return await bash("python3 check/used.py")
await schedule(landed, every="30m")
```

That asks no model. It wakes him only when `target/ready` names a build that nobody used and that a person can tell from the one before, with a brief: what landed, what the last rounds tried, and which maker is next, since two models of different makers take turns. He lets one fresh model of that maker play for 15 minutes at most, by `check/eye.py` on `target/ready`: what landed, then what always worked. It tells what hinders, surprises or looks wrong, and not only faults. He ends its window, keeps its list by the command in the brief, and gives each finding to the expert of its part.

## A unit test: try them all, with values from the rule
`sent.rs` in `crates/furb-window` remembers what a person sent, so that a click works once and still works after a restart:

```rust
let mut sent = Sent::open(path.clone(), iter::empty());
assert!(!sent.takes(false, &one, 0.0).unwrap());
assert!(sent.takes(true, &one, 0.0).unwrap());
let mut sent = Sent::open(path.clone(), iter::empty());       // as after a restart
assert!(sent.takes(false, &one, 0.0).unwrap());
assert!(!sent.takes(false, &other, 0.0).unwrap(), "a known key lets no other words through");
```

It opens the file again in place of a restart, gives the time as a value, and each expected value is a literal from the rule.

```rust
assert_eq!(sent.keys.len(), 1);                               // bad: the map can go while the rule stays
assert_eq!(sent.takes(false, &one, now()), one["key"] == key); // bad: computes the answer as the code does
```

- For a pure core, enumerate in place of examples: each order of calls up to a bound, with the store failing at each place, then a new process on what the store holds. Its law: at most once, nothing told is lost, the same state after a replay. Take the largest bound that runs in under a second.
- Compare whole values with `assert_eq!`.
- Fake only what is outside, such as a model, the network or a disk that fails, with the order and the errors of the real one.

## A `compile_fail` twin: when a refusal must stay
`Sandbox::said` lends its answer out of the memory of the agent. That nobody holds it over the next step is a rule that the compiler keeps, and an innocent `clone` or a new lifetime would end it in silence:

```rust
/// ```
/// # use furb_agent::{Sandbox, Stopped};
/// async fn count(agent: &mut Sandbox) -> Result<usize, Stopped> {
///   let count = agent.said()?.calls.get().len();
///   agent.step(0.0, 1, b"[]").await?;
///   Ok(count)
/// }
/// ```
/// ```compile_fail
/// # use furb_agent::{Sandbox, Stopped};
/// async fn count(agent: &mut Sandbox) -> Result<usize, Stopped> {
///   let said = agent.said()?;
///   agent.step(0.0, 1, b"[]").await?;
///   Ok(said.calls.get().len())
/// }
/// ```
```

Always both, and they differ in that one place: stable Rust does not check why it failed, so alone the second one also holds after a typing error. `cargo test --doc` runs them, and nextest does not.

## A scene and its planted fault
`bound` in `kits/ceiling/check.py`, cut to one of its rounds. `Walk` plays the engine with these kits and no process: `step` gives an event, `give` ends a call, and `open` holds what furb waits for.

```python
PLANTS = [("a ceiling holds nothing", "[], made=made, before_reply=True)", "[], made=made)")]

def bound(texts, Walk):
  """Each hold asks a person once, and his answer lets the agent go on."""
  w = Walk(texts, ["ceiling"]); w.step("ask", "ask99", "int", "work", [])
  open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
  w.give(open_("reply")[0], ["ceiling(5.0)\nprint(1)", 100, spends])
  w.give(open_("reply")[0], ["await bash('x')\nprint(2)", 100, spends])
  w.give(open_("bash")[0], [0, "x"])
  if open_("reply") or len(open_("ask")) != 1: return f"the open calls are {w.open}"
  w.give(open_("ask")[0], 5.0)
  if len(open_("reply")) != 1 or open_("ask"): return f"after the answer the open calls are {w.open}"
```

It looks at what leaves the agent: no reply is asked, one question is. Then it goes on to the answer, since a hold that never ends is a fault too. The planted fault takes the one word away that holds, and this law sees it.

```python
if w.furb.me.may != [5.0, 0]: return "no ceiling"             # bad: reads what the call before it wrote, and holds while nobody is held
("a ceiling holds nothing", "def _hold(", "def _held(")       # bad: it crashes, so any law sees it
```

- `check/orders.py <words of the scene>` plays that scene alone and prints all that the agent read. Read it: it shows the words that no law looks at.
- Let two hold one thing, then stop one. Where each call has one that awaits it, no order shows what a stop takes from others.

## A `try.py`: the script as furb runs it
furb runs a command with `bash -o pipefail -c`. The try of `kits/rewind` ran its script with `sh -c`. A `grep` that found nothing hid in a pipe, each case held, and in furb each going back lost its files.
- Take each form from the file that writes it, as `kits/acp/try.py` takes the words of an ask from `text/engine.py`.
- Before a check leaves out a part of what a program says, look whether furb leaves it out too. One dropped each line `note: `, and furb took those lines for the reason of the fault.
- A program of a kit runs on the `python3` of the person, which is 3.9 on macOS. Play it with `/usr/bin/python3` too: that one refused a page that had moved for good.
- A sign that several things can cause, such as the sound of work, counts only while the one thing that the case names runs. Hold that one until the case makes a file, as `works` in `kits/voice/try.py` does.
- To show what a program does when the other side is gone, stop it with `SIGSTOP`, send, close, and let it go on with `SIGCONT`, as `cut` there does.

## A case on the real program
A fault that a session met gets a file of its own, `check/cases/<name>.py` with one function of that name, so two branches never edit one list. Name it in `check/lessons.toml` by its cause.
`slow` in `check/breaks.py` proves that a slow disk under the save of an agent stops no command of its session:

```python
def slow(s):
  """While the disk was slow to take the memory of an agent, no command of its session began and no end was heard."""
  checkpoint(s)
  pages, pipe = s.place / "main/pages", s.place / "main/pipe"
  os.mkfifo(pipe); pipe.rename(pages)                         # who opens it waits, as for a disk that gives nothing
  for n in range(32): s.send({"key": f"slow{n}", "to": "main", "stop": "none"})
  law(s.answer(s.ask("a", "answer((await bash('echo on')).code)"), most=10) == 0, "the command did not end well")
  try: os.close(os.open(pages, os.O_WRONLY | os.O_NONBLOCK))
  except OSError: law(False, "no save waited, so this proves nothing")
```

It makes the slowness and does not wait for it, it acts through the door, and at the end it shows that the save did stand there. Bad: fill the disk with writes, sleep for three seconds, and assert that the command took less than one.
- When you change a limit, begin work under the old one that stands past the new one already, change it, kill and go on: a check that begins fresh under the new one never meets that.
- A stop can fail, since the system refuses the signal or the command left its group. Play that too: the log says no end while the command lives, and the person reads why.
- To prove that a model computed a result, play its unchanged program again with other values. One that stays the same was written from its past.
- Say the fault in the first line, as it stood. A case that breaks prints the last rows of its log.
- A random kill seldom meets a short window. Name each place between a store and its effect, and stop the process there: `stops` kills once the stop stands in the log, and counts how often the mark was still missing.
- To hold a program at a read, make the file a named pipe with a second hard link. An open of the link with `O_NONBLOCK` holds once the reader waits, and what you write there is what it reads.
- A phrase that the case looks for in what an agent read is split in its program, as `'holds all ' + 'of it'`, since the agent reads that program too.
- To play a command of a kit, call `furb(s, "say", "/page <address>")` in `probe.py`: it gives furb a home of its own.
- To keep an agent busy while an event waits behind it, send it several commands as `/run sum(i * i for i in range(4_000_000))`. One loop of three times that runs out of the fuel of a step, which is then undone.
- When you write a crate again, lay the old one beside it under another package name, and let one program play the same calls through both, in the same folder in turn.

## A scenario of the window
`mouse` in `check/window.py` proves that what can be pressed says so, and that nothing else does:

```python
prose = w.fills(py)
w.point(px, py); w.rest(0.6)
assert w.fills(py) == prose, "words that nobody can press light up"
w.point(x, y); w.rest(0.15)
assert w.fills(y) != still, "nothing shows what the pointer is on"
```

Its planted fault is a hook of a kit that takes the `on` from each part: `check/window.py 'mouse!'` plays it, and must see it by one of these sentences.
- Ask for what a person sees, a word, a color, a place, and never for the tree that draws it. Then look at an image of it, as the skill `window-judge` says: no law sees that it is ugly.
- Wait for a mark that only the wanted state draws, such as the bar of a card. A program shows while the model still writes it, so its words stand there before anything ran.
- To say that a part is gone, name words that this part alone shows. One that looked for "waits for", which a row of the room says too, failed on a good main.

## A run of kills
`check/kills.py <kills> <seed>` ends the daemon at random moments, starts it again and says the task again under its one key. At the end each line of the work stands once.
- It prints the line that plays the same moments again. Keep it with the fault.
- `--plant` is its control: a command that ended is made to run again, and the run must see it.
- Few run before a landing, many in the background after it, also between two builds.
- A kill leaves what the kernel still holds, so it proves nothing on a loss of power. Name that gap, or drop the writes that were not synced.

## Sources
Facts taken in our own words, with no text copied. A copy of their text must keep their notice.
- [shenli/distributed-system-testing](https://github.com/shenli/distributed-system-testing/blob/bd60bf10c82fe1c2ff70dc04d0a91039920f961c/skills/executing-distributed-system-tests/SKILL.md), MIT: loss of power, faults that met nothing, small cases.
- [theimpostor/distributed-system-testing](https://github.com/theimpostor/distributed-system-testing/blob/0e85a76d184953ed8ba5afdf07e42bb3be034a97/skills/designing-distributed-system-tests/SKILL.md), MIT: the window between a store and its effect.
- [antithesishq/antithesis-skills](https://github.com/antithesishq/antithesis-skills/blob/e69e5722f9e860d7bdd7314c7e5de130e462b76d/antithesis-mutation-testing/SKILL.md), Apache-2.0: the law that a planted fault names.
