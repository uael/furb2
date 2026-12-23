---
name: design-work
description: Use before you change or judge cargo xtask, how a check is declared or when it runs, a landing, the hook of a commit, how furb repairs itself, check/lessons.toml, or what proves that furb is ready.
---
# Decisions: how furb is built

How to write a test stands in `testing`, how several agents share the work in `coordinate`, how a decision is taken in `design`.

## The one door for who works on furb

People and agents who work on furb have one door. `cargo xtask` checks, lands, runs, measures, begins a kit and releases.

- **How each main reads its words.** clap by its derive, 93, in `xtask` and in `furb`: the type of each command is its form, its help and its refusal. By hand 35: a table, a
  match on the words and a usage in prose for each command said one thing three times. It costs 0.1 ms of a start of 4 ms, 1.2 MB of a debug build of 34 MB and 14 small crates more. clap ends a wrong
  word with 2, and `furb` keeps 1, which its callers read. A word that is no command stays one of `furb`, since `machine:folder` is one.
- **What of clippy repairs itself.** `cargo xtask lint --fix`, 85, then says what is left.
- **Where a check is declared.** In the head of its own file, which `uv run` reads too, 92. A table in Rust 58, one list in Python 40: nine of
  fourteen open branches had edited that one list, and all of them would conflict. A file of `check/` whose head is missing or wrong is
  red by itself, 90, and one with a dot in front is a try of its author and no check. To end the whole run there 25: many write in one folder, and one open file stopped the checks of all.
- **What runs.** Each check with no proof for the digest of all that it reads, 90. The paths of the diff 60: they forget what a merge brought, and
  run again what held. Everything each time 20. A proof stands in the git folder, so every working copy shares it. A check that does not say what
  it reads reads all, 95: a head that forgets one place would hold on a text that nobody proved, so it must say too much before too little.
- **What is Python.** The checks, what runs them and `land.py`, 84. Rust 55 for each of them: they start programs and read files, they play the texts of the agent, which are Python, and the wall of
  12,000 lines of Rust is for what a person runs.
- **What a landing waits for.** Its build alone, 95. To prove all before each landing costs more time than the faults do, and what stands in main teaches
  sooner. Every short check first 30: at a load of 50 to 100 a dozen branches waited for one landing. A build that fails moves nothing, since then
  nobody could use the rest.
- **What a landing takes.** In the folder that all share, the paths that its author names, as they stand at that moment, 90. It makes the commit on main of now with an index of its own and builds it in the tree of the
  landings, so it holds no open edit of another, a text that somebody has half written breaks no build, and no two ever meet at the index of git. A folder whose owners commit by path on main, and a landing
  that builds what stands there 74: one commit that does not build stops each landing, and main has it before the build. A branch of that folder, landed whole 0: it brought the unfinished commits of others. A
  branch for each author, made beside the folder 55: the same commit, with a name to keep and to remove. A hook refuses a commit by hand on main and names the command (78), since an agent follows its habit.
- **What it takes of a file that two have open.** The open changes at the lines that its author names, as `src/a.rs:12-20`, 88, in a landing and in `try`: the lines stand in the shared folder already, so nothing is copied and no landing of another is undone. A patch of his 70: he must cut the lines of the other out by hand. A folder with his text of the file 45: it takes back what landed there since he copied it. To wait for the landing of the other 40: experts made clones of 10 GB for one line.
- **How one tries his change beside others.** `cargo xtask try <path>.. -- <command>`, 88: main with these files over it, in a copy that each call makes anew and whose build stays, 7 s after an edit in place of 102 s. A copy that goes with its command 45: the experts made trees of their own beside it. One with a name 55: work lives in it once more.
- **Who names the trees beside the main folder.** `check/trees.py`, at `cargo xtask land --look` and `--after`, 84, by files whose content main never had. By commits that main lacks 30: a landing takes files, so nearly each tree has some.
- **When the checks run.** All of them on main after a landing, 92: those of a change by `land --after`, the others by `land --after --long`, each in a
  tree of its own. It says of each fault what changed since that check last held, and the owner of that repairs it before his next step. In one tree 45: a
  round took 36 minutes under load, so a fault that shows in one minute was told after forty. As many of the long ones at once as
  the cores and the memory that others leave have room for, each with the cores that it kept busy when it last ran, 86. Three at once 60: too many on a busy machine, and too few on a free one.
- **What runs on Linux.** The checks of a change by `gh workflow run whole`, 80, in `.github/workflows/whole.yml`. No work waits for it. Once a day
  85, as soon as main holds each check there: until then it is a red mail each morning that says what is known. At each push 45:
  each minute there counts for a private repository, and this one has a hundred pushes a day. Only a Mac builds the interpreter, so a release of the repository with the
  digest in its name holds it. After a new `interpreter.lock` that run fails until the release stands, and says the command that makes it.
- **What a check may not trust.** The names that git gives a hook, such as `GIT_DIR`, 95: `check/all.py` and `check/kills.py` drop them first. A `git init` of a check wrote
  `core.bare = true` into this repository, and no branch could land for 42 minutes.
- **What a commit says.** What the quick checks find wrong that the commit before did not have, in 3 s of processor, 88. It refuses nothing, and the push goes
  beside it. All checks of a change 45: 60 s of processor at each commit of each agent. Nothing 40: a fault was seen first on main, by another. `check/all.py`
  puts the hook in its place, since git takes none from a clone.
- **What a landing builds.** The release build, 90, since a person uses it. Beside our crates with no optimization the window draws 100 frames a second under the wheel in place of 51, a step takes 2.3 to 3.3 ms of processor in place of 4.0, and the
  program 18 MB in place of 38. Our crates at level 2 in the build of the checks 80: as fast to use, but 3.9 s and 10.7 to build. The quick one
  at once and the optimized one after it 45: two takeovers of each session, to save 1 s. Only the first landing, and one that changes a crate from outside, takes a minute more. The checks build with no optimization, and see a broken `debug_assert`.
- **What makes a build fast.** Cargo alone, and a new working copy that takes `target` by `cp -c`, 88: all that is built is there in 30 s, and a build after an edit took
  6.4 s. A store beside cargo, mr-boxington 2.4.0, 40: a build after an edit took 12.2 s with it.
- **What keeps it fast.** A check has 30 s by the clock from its own start. One that takes longer is stopped at once with all that it started, as red, and says where it stood, what it used and whose it is, 86.
  The checks of a change start together, so these 30 s hold for all of them. One clock for the whole run, with its builds, 70: a red that names no test teaches people to pass over red. The processor alone, 120 s for all, 45: it told of a slow
  check only after its end, and one that waits uses no processor. The build of what changed is told apart and has no bound. What was stopped is no verdict on the files, so a busy machine leaves no false fault behind. The checks that took longer
  when the bound came stand in `SLOW` of `check/all.py` with their seconds, each a debt of its owner, and `check/land.py` refuses a landing that adds a name or raises a number. `LONG` beside it names what only its name calls, such as a thousand kills or a model that is paid, and takes no other either. All of them red at once 30: main would be red for days, and nobody would look.
- **Which program others use.** `target/ready/furb` of the main folder, the newest that lives, 90. Each landing puts it there whole, by one rename, so a kit and
  the window are tried on it with no build. The newest that was proved 35: it stands still while a check is red.
- **When a build that landed reaches the others.** Once that very program, with its texts, started a daemon in a home of its own, opened its window and showed the answer to a message: `check/lives.py`, 90. It plays
  while main moves and is pushed, so it adds about 1 to 3 s to a landing. When it fails, main has moved and `target/ready` stays, and the landing says the fault and its owner and exits 1. Before main moves 55: a
  slow Mac would hold the work of all. Each window and each daemon tries the new build for itself, and no more, 60: each person then reads of the same fault.
- **When a new window reaches the others.** Once it stayed as fast as the one that they use, on the life of the session in which furb is made: `check/judged.py`, 88. It plays beside `check/lives.py` when `window/`,
  `crates/furb-window` or the `window.py` of a kit changed, and adds some 12 s to such a landing alone. A check after it 60: each open window takes the new widgets at once, and one stood at 450 ms for each frame while the check of a made up
  session held. The real one grows by itself, and a made one of its shape stands in where none runs. What counts is the instructions of a real window, 92: they stay within 2 % while the clock doubles beside other work (20). A bound and the
  build before on the same lines, 88. The bound alone 45: once the session outgrows it, all would stop. The build before alone 40: many small steps pass. A judge that cannot run stops no landing, 85, and that says so.
- **Which texts that program reads.** Those of its own commit, which stand beside it in `target/builds/<commit>`, and `target/ready` is a link that a landing moves by one rename, 88. A furb that
  began on the build of before keeps that whole until its daemon goes over to the new one, which it finds at the same link. The folder of a build goes once nobody runs it and no session begins again with it. The texts of the main folder 0: one half-written `text/engine.py` there stopped each new
  agent and session, and a landing changed the kits under a daemon that could not read them. One folder that each landing fills again 40: a reader meets the program of one commit with the texts of another.
  A landing of texts alone keeps the time of the program, 92, since what is open knows another program by size and time: with a new time for each landing (20) each window and each session began again every few minutes. Another interpreter gives it a new time.
  To try an open edit on it, name its folder: `FURB_ROOT=$PWD target/ready/furb`. The checks do so by themselves.
- **When the planted faults of the random orders play.** Once on main after each landing, 92, and by name in the branch that adds one. In each check of
  each branch 35: 600 walks and 47 scenes took 16 s of processor, and 195 s with 126 planted faults. Never by themselves 10: a law that sees nothing
  any more would stand. That each one still has its place costs nothing, so the short check says it. It plays the first 250 walks, 84, and `walks_all` all 600 on main: these took 28 s in a whole run on a busy machine, so the bound would have stopped them there.
- **What is told of a check that failed.** On the same files its words come again at once, and its name plays it again, 88. To play it each time 45: a check that was red on main cost each author its 60 s at each run,
  and said what he knew. One that a signal ended is played again, since it says nothing of the files. `check/door.py` holds all this.
- **How long the folder of a check stays that broke.** An hour, 85, then the next run of any check takes it away by the pid in it. For ever 0: in five hours 240 of them held 13 GB. Gone at once 30: nobody can read what broke.
- **At which priority the checks run.** `nice -n 10`, 90. At 15 and more macOS keeps a program on its four slow cores: 600 walks took 11 s and 50 s of processor there, and 4 s and 27 s at 10. A person who types still goes first.
- **How many build at once.** As many as are asked for, 88: each working copy builds into its own folder, and cargo itself lets one build at a time
  into a folder. So the door builds into `target/door`, where its start takes 0.3 s beside a build in place of 7, and clippy into `target/lint`, for 410 MB and one long first run: neither shares anything with a build. One lock for all 30: one check
  held it for 187 s while five commands waited, at a load of 18 on 14 cores.

- **A debt that is accepted for now** stands in its check as a number that may only fall, 88. As a red check (0) no whole run ends green, so its verdict says nothing.
- **Before you take a wait away**, say what it proves. One that proves nothing goes. One that guards an open session stays, and goes on beside the work.
- **A power that is new in the core**, or in a kit that is on for all, goes into the work that `check/kills.py` does, not beside it: what was proven before it came says nothing of a kill in the middle of it.
- **What people outside see**, such as `cargo xtask release`, a package or a post, waits for the word of the owner. The version stays below 1.0.0 until furb is given to others and advertised.

## How v2 improves itself

`test_on_past()` plays the log of a real session again on another text, in a sandbox that is thrown away, with no model and no command. `change()`
then gives that text to the open session and cuts no program. The kernel changes in an open sandbox too: `interpreter/renew.py` comes as an event that a
kernel of any age takes, and a call under way ends on the code that began it. So a session of an older build works under a new one. A fault becomes a cut of the log that fails before its repair. A new build
of the daemon opens a copy of the sessions first, and the last good build stays beside it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Which text runs | `texts.json` beside the agents names the text of furb, of its kernel and of each kit. The file and each agent follow from it, so a kill leaves only work that the next start does again | 90. Each agent takes the file as it finds it (45): two agents then run two texts. A row in each log (50): the logs are apart, so none speaks for all |
| When a text is taken | After it ran in a new agent and in a copy of each open one, where a person speaks and a model answers. Texts that come together are tried together, since those of a build fit each other | 88. When it compiles (40): an agent that hears nothing any more compiles too |
| Which is written first | The file, as a person does it, and `texts.json` after the text was tried. A text that an agent brings and that is refused leaves its file again | 86. The other order, with a mark that the file is behind (70): each start must then read which of the two is right |
| The text of an agent and that of a hand | One way for both: `change()` writes the file and waits for what becomes of it | 88. A trial before the file is written (66): a second way through the same states |
| A text that fails later | The text before is tried on the same event, and comes back in each agent and on the disk only when it does better | 84. Back at any fault (50): the fault of a program would undo a good text |
| A newer build | It opens copies of the logs in a process of its own and takes there each step that waits. Then the daemon becomes that build by `exec`, between two steps, and its texts go in at once | 90. A second daemon takes the lock (62): two processes hold the door and the jobs for a moment |
| A window that finds no daemon meanwhile | It waits up to 3 s while `build.json` says that a newer build comes, and reads that with the lock held, since the lock is free for a moment during the `exec` | 90. The lock goes over with the `exec` (70): a build from before that change waits for a lock that it holds itself, so there is no way back to it. A second daemon starts (45): no work is lost, but it has the environment of the window, and the first one ends with a fault after 10 s |
| A build that cannot | The one before goes on. Its copy stands in the folder of the session, and it comes back when the new one ends five times before the session is open | 88. The person puts the old one back (20) |
| What a model reads of it | The lines that changed, as a turn. The text before the turns stands in the log as it was sent, until the agent forgets, so the cache holds. New instructions come with that forget | 90. To make that text again from the changes (62): the instructions are no change, so they were lost. The new text at once (30): each change would pay for the whole past again |
| A name that a new text no longer has | It stays in an open agent, where a program that waits may still call it, and a new agent has it no more | 80. It goes at once (55): that cuts a program |
| A new field of a thing that stays, such as an ask | It needs a value on its class, since `__init__` does not run again. Without one the copy of each open agent refuses the text | 82. The kernel sets what misses (50): it cannot know the value |

The two verbs stand in the kit `improve`. What of this the daemon does already, `crates/furb-session/src/call.rs` says, which lists each kind of
call that it answers, and the row `survive-build` of `AGENTS.md` for a new build.

`check/repair.py FOLDER` closes the loop with nobody there. A traceback that ends inside the text of furb is a fault, also one that a program caught, and so is a panic of the daemon. A session of its own writes
a case in `check/cases/` and the repair, the judge takes it, and `/reload` brings it to the open session.

- The judge works in a second copy that begins as the commit from before the repair, and takes only the case and the texts from the agent (90).
  Each copy is a repository of its own that reads the objects of the first (92). Worktrees (0) share one list, and two runs at once broke each other there. A second try (20) hides that.
  A look at whether the agent left `check/` alone (60) still runs what the agent wrote. The case must break there by a law of its own first.
- The loop stands beside the session (82). As a kit in it (70) it would run in what it repairs.
- It repairs the Rust too (88): the judge builds in its copy on a clone of `target`, and the session goes on under a daemon of the new build, as after any
  kill. To leave Rust to people (45) was right while a build took a minute.
- `sys.monitoring` shows the kernel each fault that a program caught inside furb or a kit, and the agent reads it once (86). A look at the programs for
  `except` (30) sees no fault, and a wrap of each function of furb (40) costs each call.
- A check that fails on the commit from before the repair too blames no repair (87), since main moves with no check.
- A repair that is refused three times goes to people alone. An agent that read of it left its own work and began to repair furb.

## What furb-land teaches

`check/lessons.toml` holds each mistake of furb-land by its cause, with what makes it impossible here or the gap and who repairs it, and each good part. `check/lessons.py` proves it in `cargo xtask check`.

| Form | Weight | Why |
|---|---|---|
| A list in TOML that a check proves, asked by file or word | 85 | An agent reads the ten lines of its file. A dead reference, an empty law and a gap with no owner are faults |
| One check with a proof for each old symptom | 70 | It proves as much, but a new fault of an old cause finds no place in it |
| A tag at each test | 62 | The cause and the good parts have no home |
| A skill | 40 | It is read whole, and nothing proves it |

It is sorted by cause since one cause made many faults: the loss of a whole record is one case of "what matters stood where something else may delete it, and nobody had decided so". Four readers of 2,533 repairs gave seven causes that nobody had named: a check that is right and late, a rule that guesses by a proxy, a failure made final, an interaction with one side alone, a name that is unique in too small a place, code that ends all on another type, and a window with no rule for its look.

- **Refused**: a wall in lines for Python (35), since what a model reads has one in tokens and the rest is read by nobody at a start. A review by another model at each landing (40): it costs ten minutes for each of 100 landings a day, and it found its 13 faults on the whole, not on a change, so it runs on main at each `ready`. A log of what a person looks at (20), since nobody asked for it and it is his own. Monty and Lua as interpreters, run again (15): `check/interpreter.py` runs the hard proof on the one that was chosen.

## What proves that furb is ready

`cargo xtask check` is quick and judges each change. `check/accept.py` runs the check of each criterion, for hours or against a model, and keeps what
it saw. `check/accept.py --ready` runs nothing: it fails while one criterion has no proof. The tag `ready` waits for the checks after a landing and for `check/ready.py`, not for it.

| Question | Taken | Weighed against |
|---|---|---|
| What a proof belongs to | The tree of git, 92 | The commit (70): a merge that changes nothing would end each proof. The day (0) |
| Where it stands | Beside the working copies, under the name of the tree, 88 | In the repository (30): to commit it makes another tree |
| A check that ends well and shows no control | Proves nothing, 95 | Trust it (0): a check that never failed shows nothing |
| A fault, then a run that holds, on one tree | The fault stays, 85 | The last run counts (25): a fault that chance shows would go once it is run again |
| A criterion that a person judges | His words are its proof, for that tree, 90 | Leave it out of the verdict (20) |
| A check that takes the whole machine | Runs by its name alone, while nobody else works, with one minute of load, 90 | With the rest (0): one run held each other lane for nine minutes |
| What the control of a found fault is | The build on which it was found, 90 | A planted fault for each (60): it shows less than the real one |

A proof is a file that any program of this machine can write. So it shows what a run saw, and stops no one who wants to cheat.

## What proved false

Each was believed, and a run or a question showed it false.

- **A build can hand over in two processes, or a text can be taken when it compiles.** An agent that hears nothing any more compiles too, and two daemons hold the door for a moment. A copy of each open agent now lives on before a text is taken, and one process becomes the next build.
- **What a model read first can be made again from the changes.** The instructions are no change, so new ones stood under the old past, or were lost. The log now holds that text as it was sent.
- **A trial has only a model to answer.** A kit held the model back until a command of its hook ended, so every text was refused as deaf. The trial now ends such a command too.
- **Random orders reach what a person can do.** They had no disk, no process and no second session, never stopped the room, and no program waited again after its stop. An outside review found 13 faults while every check was green. A stop of the room and such programs are now among the orders, and `check/breaks.py` plays the rest on the real program.
- **A brief with the code, the bounds and the proof is enough.** The window was built from such a brief and worked, and nobody had designed it by the rules of the craft, since the brief named no skill for that. The instructions teach what the best person of the craft would want in hand, and an ask brings each skill that it names with `$`.
- **A check that stands in a kit is run.** `kits/*/try.py` was in no list, so only its author ran it. `check/all.py` now runs each one.
- **A planted fault that a walk sees is seen by its law.** A change of a comment alone counted as seen: one walk of the later seeds broke on the right text too, and nobody had played those. A walk now proves a planted fault only when the right text holds in it, and `check/orders.py` names the one that does not.
