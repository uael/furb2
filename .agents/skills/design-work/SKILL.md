---
name: design-work
description: Use before you change or judge cargo xtask, how a check is declared or when it runs, a landing, the hook of a commit, xtask/check/lessons.toml, or what proves that furb is ready.
---
# Decisions: how furb is built

How to write a test stands in `testing`, how several agents share the work in `coordinate`, how a decision is taken in `design`.

## The one door for who works on furb

`cargo xtask` checks, lands, runs, measures, begins a kit and releases.

- **How each main reads its words.** clap by its derive, 93, in `xtask` and in `furb`: the type of each command is its form, its help and its refusal. By hand 35: a table, a
  match on the words and a usage in prose for each command said one thing three times. It costs 0.1 ms of a start of 4 ms, 1.2 MB of a debug build of 34 MB and 14 small crates more. clap ends a wrong
  word with 2, and `furb` keeps 1, which its callers read. A word that is no command stays one of `furb`, since `machine:folder` is one.
- **What of clippy repairs itself.** `cargo xtask lint --fix`, 85, then says what is left.
- **Where a check is declared.** In the head of its own file, which `uv run` reads too, 92. A table in Rust 58, one list in Python 40: nine of
  fourteen open branches had edited that one list, and all of them would conflict. A file of `xtask/check/` whose head is missing or wrong is
  red by itself, 90, and one with a dot in front is a try of its author and no check. To end the whole run there 25: many write in one folder, and one open file stopped the checks of all.
- **What runs.** Each check with no proof for the digest of all that it reads, 90. The paths of the diff 60: they forget what a merge brought, and
  run again what held. Everything each time 20. A proof stands in the git folder, so every working copy shares it. A check that does not say what
  it reads reads all, 95: a head that forgets one place would hold on a text that nobody proved, so it must say too much before too little.
- **What is Python.** The checks, what runs them and `land.py`, 84. Rust 55 for each of them: they start programs and read files, they play the texts of the agent, which are Python, and the wall of
  12,000 lines of Rust is for what a person runs.
- **What a landing waits for.** Its build, and beside it the look at its names, which refuses one that is wrong and was right on main, 95: it takes 2 to 4 s, and played after the landing it let such a name stand at the window of a person for two hours. Those that main has stop nobody. To prove all before each landing costs more time than the faults do, and what stands in main teaches
  sooner. Every short check first 30: at a load of 50 to 100 a dozen branches waited for one landing. A build that fails moves nothing, since then
  nobody could use the rest.
- **How landings that wait go in.** Together, 90: the oldest takes along those behind it with one build, one trial and one push, and one that does not build or meets another holds back itself alone. One after the other 40: ten stood in the line for up to 14 minutes, though none took over two.
- **What a landing may cost those behind it.** 300 s until main moves, 600 for one that compiles, and 240 after it, 90. Past them it ends with all that it began, says where it stood, also in `.git/held`, and the next one goes on. It looks for 30 s at who waits, so the length of the line never decides when main moves. To make each step fast alone 55: a look by one call of git for each file and commit held 28 landings for 37 minutes, and the next slow step will be another one. To let somebody watch the line 40: he sees it late. Each landing says what each of its steps took and keeps it in `.git/took`, so the slowest one is known before anybody repairs one, 88.
- **What a landing takes.** In the folder that all share, the paths that its author names, as they stand at that moment, 90. It makes the commit on main of now with an index of its own and builds it in the tree of the
  landings, so it holds no open edit of another, a text that somebody has half written breaks no build, and no two ever meet at the index of git. A folder whose owners commit by path on main, and a landing
  that builds what stands there 74: one commit that does not build stops each landing, and main has it before the build. A branch of that folder, landed whole 0: it brought the unfinished commits of others. A
  branch for each author, made beside the folder 55: the same commit, with a name to keep and to remove. A hook refuses a commit by hand on main and names the command (78), since an agent follows its habit. It lets a copy for a try alone (85), whose `origin` is none or a folder: on 23 December 2026 ten agents skipped the hooks by hand in 150 commands, to merge main into such copies, and only 5 of the 27 had a hook at all. A hook that only tells, 45: of 120 commits by path that eight owners made side by side 85 failed on the index, and one that went through took along what others had staged.
- **What it takes of a file that two have open.** The open changes at the lines that its author names, as `src/a.rs:12-20`, 88, in a landing and in `try`: they stand in the shared folder already. A patch 70: he must cut out the lines of the other. His own copy of the file 45: it takes back what landed since. To wait for the other 40: experts made clones of 10 GB for one line.
- **Before you land open lines of another by their numbers**, look for the other half of his change: a key that he renamed in a list broke the program on main that reads it, until its line landed too.
- **What a landing refuses.** One that adds Rust, or Python outside of the kits, while more of it ships than main may hold, by `xtask/check/lines.py`, 88: a red check after it stopped nobody, and main grew by 5,000 lines in 17 hours. What main may hold only falls to what the owner allows, and a cut that landed is room for the next one. One bound for the sum 60: lines that go from one language into the other would count as a cut. A word that lets one through, 40: it would stand in each title. One that undoes in a file what a commit of the last day changed there, down to one line, unless its title names that commit, 90. Of 200 landings it refuses three: a draft copied over a newer main, which had taken out three changes of others with nobody told, one that was meant, and one that nobody judged. A merge after such a copy names no conflict, since the loss looks like an edit, so neither the hour nor the base of a draft shows it. Each landing that removes lines of the last day, 40: one in twenty, nearly all right.
- **How one tries his change beside others.** `cargo xtask try <path>.. -- <command>`, 88: main with these files over it, in a copy that each call makes anew and whose build stays, 7 s after an edit in place of 102 s. A copy that goes with its command 45: the experts made trees of their own beside it. One with a name 55: work lives in it once more.
- **Who names the trees beside the main folder.** `xtask/check/trees.py`, at `cargo xtask land --look` and `--after`, 84, by files whose content main never had. By commits that main lacks 30: a landing takes files, so nearly each tree has some.
- **When the checks run.** All of them on main after a landing, 92, in rounds of a minute by `land --after`: what was played longest ago goes first, and a fault is played alone by the next call before anybody is told, with what changed since that check last held. All in one run 45: 52 checks, each inside of a bound of its own, held the machine for 91 minutes. As many at once as the cores and the memory that others leave have room for, 86. Three at once 60: too many on a busy machine, and too few on a free one.
- **What runs on Linux.** The checks of a change by `gh workflow run whole`, 80, in `.github/workflows/whole.yml`. No work waits for it. Once a day
  85, as soon as main holds each check there: until then it is a red mail each morning that says what is known. At each push 45:
  each minute there counts for a private repository, and this one has a hundred pushes a day. Only a Mac builds the interpreter, so a release of the repository with the
  digest in its name holds it. After a new `interpreter.lock` that run fails until the release stands, and says the command that makes it.
- **What a check may not trust.** The names that git gives a hook, such as `GIT_DIR`, 95: `xtask/check/all.py` and `xtask/check/kills.py` drop them first. A `git init` of a check wrote
  `core.bare = true` into this repository, and no branch could land for 42 minutes.
- **What a commit says.** What the quick checks find wrong that the commit before did not have, in 3 s of processor, 88. It refuses nothing, and the push goes
  beside it. All checks of a change 45: 60 s of processor at each commit. `xtask/check/all.py`
  puts the hook in its place, since git takes none from a clone.
- **What a landing builds.** The release build, 90, since a person uses it. Beside our crates with no optimization the window draws 100 frames a second under the wheel in place of 51, a step takes 2.3 to 3.3 ms of processor in place of 4.0, and the
  program 18 MB in place of 38. Our crates at level 2 in the build of the checks 80: as fast to use, but 3.9 s and 10.7 to build. The quick one
  at once and the optimized one after it 45: two takeovers of each session, to save 1 s. Only the first landing, and one that changes a crate from outside, takes a minute more. The checks build with no optimization, and see a broken `debug_assert`.
- **What a check plays with.** The debug build costs a session no more than the one that landed, 0.21 against 0.18 s of processor at its start, so to play the other one saves nothing but its build.
- **What makes a build fast.** Cargo alone, and a new working copy that takes `target` by `cp -c`, 88: all that is built is there in 30 s, and a build after an edit took
  6.4 s. A store beside cargo, mr-boxington 2.4.0, 40: a build after an edit took 12.2 s with it.
- **What keeps it fast.** A check has 60 s by the clock, on main too. Then it is stopped with all that it started, as red, and says where it stood, what it used and whose it is, 86. One that needs more says `split` in its head and plays as several. Four times as long on main 40, and a list of those that may take longer 30: nobody waited for them, so nobody made one shorter. One clock for a whole run with its builds, 70: a red that names no test teaches people to pass over red. The processor alone 45: one that waits uses none. A build is told apart and has 300 s. What was stopped is no verdict on the files, so a busy machine leaves no false fault behind.
- **Which program others use.** `target/ready/furb` of the main folder, the newest that lives, 90. Each landing puts it there whole, by one rename, so a kit and
  the window are tried on it with no build. The newest that was proved 35: it stands still while a check is red.
- **When a build that landed reaches the others.** Once that very program, with its texts, started a daemon in a home of its own, opened its window and showed the answer to a message: `xtask/check/lives.py`, 90. It plays
  once main has moved, while the next landing goes on, 92: before that it held the line for 28 to 300 s, and it never kept main from moving. A build that ends its trial after a newer one takes the place of that no more. When it fails, main has moved and `target/ready` stays, and the landing says the fault and its owner and exits 1. Before main moves 55: a
  slow Mac would hold the work of all. Each window and each daemon tries the new build for itself, and no more, 60: each person then reads of the same fault.
- **When a new text reaches the agents that live.** Once a copy of each one that works in this folder took it: `furb fits`, 90. It plays beside `xtask/check/lives.py` when the engine or an `agent.py` changed, and adds 4 to 8 s to such a landing at a load of 50. A fresh session proves nothing of this: twice a text stood on main that all agents at work refused. One agent that refuses the build of before too stops no landing, since it is no worse off.
- **When a new window reaches the others.** Once it stayed as fast as the one that they use, on the life of the session in which furb is made: `xtask/check/judged.py`, 88. It plays beside `xtask/check/lives.py` when `crates/furb-window/widgets/`,
  `crates/furb-window` or the `window.py` of a kit changed, and adds some 12 s to such a landing alone. A check after it 60: each open window takes the new widgets at once, and one stood at 450 ms for each frame while the check of a made up
  session held. The real one grows by itself, and a made one of its shape stands in where none runs. What counts is the instructions of a real window, 92: they stay within 2 % while the clock doubles beside other work (20). A bound and the
  build before on the same lines, 88. The bound alone 45: once the session outgrows it, all would stop. The build before alone 40: many small steps pass. A judge that cannot run stops no landing, 85, and that says so.
- **Which texts that program reads.** Those of its own commit, which stand beside it in `target/builds/<commit>`, and `target/ready` is a link that a landing moves by one rename, 88. A furb that
  began on the build of before keeps that whole until its daemon goes over to the new one, which it finds at the same link. The folder of a build goes once nobody runs it, no session begins again with it and none reads its texts there: a session runs a copy of its program, so who holds that file says nothing of its texts, and a landing that asked only this turned each kit of an open session off. The texts of the main folder 0: one half-written `crates/furb-agent/text/engine.py` there stopped each new
  agent and session, and a landing changed the kits under a daemon that could not read them. One folder that each landing fills again 40: a reader meets the program of one commit with the texts of another.
  A landing of texts alone keeps the time of the program, 92, since what is open knows another program by size and time: with a new time for each landing (20) each window and each session began again every few minutes. Another interpreter gives it a new time.
  To try an open edit on it, name its folder: `FURB_ROOT=$PWD target/ready/furb`. The checks do so by themselves.
- **When the planted faults of the random orders play.** Once on main after each landing, 92, and by name in the branch that adds one. In each check of
  each branch 35: 600 walks and 47 scenes took 16 s of processor, and 195 s with 126 planted faults. Never by themselves 10: a law that sees nothing
  any more would stand. That each one still has its place costs nothing, so the short check says it. It plays the first 250 walks, 84, and `walks_all` all 600 on main: these took 28 s in a whole run on a busy machine, so the bound would have stopped them there.
- **What is told of a check that failed.** On the same files its words come again at once, and its name plays it again, 88. To play it each time 45: a check that was red on main cost each author its 60 s at each run,
  and said what he knew. One that a signal ended is played again, since it says nothing of the files. `xtask/check/door.py` holds all this.
- **How long the folder of a check stays that broke.** An hour, 85, then the next check takes it away. For ever 0: in five hours 240 held 13 GB.
- **At which priority the checks run.** `nice -n 10`, 90. At 15 and more macOS keeps a program on its four slow cores: 600 walks took 11 s and 50 s of processor there, and 4 s and 27 s at 10. A person who types still goes first.
- **How many build at once.** As many as are asked for, 88: each working copy builds into its own folder, and cargo itself lets one build at a time
  into a folder. So the door builds into `target/door`, where its start takes 0.3 s beside a build in place of 7, and clippy into `target/lint`, for 410 MB and one long first run: neither shares anything with a build. One lock for all 30: one check
  held it for 187 s while five commands waited, at a load of 18 on 14 cores.

- **A debt that is accepted for now** stands in its check as a number that may only fall, 88. As a red check (0) no whole run ends green, so its verdict says nothing.
- **Before you take a wait away**, say what it proves. One that proves nothing goes. One that guards an open session stays, and goes on beside the work.
- **A power that is new in the core**, or in a kit that is on for all, goes into the work that `xtask/check/kills.py` does, not beside it: what was proven before it came says nothing of a kill in the middle of it.
- **What people outside see**, such as `cargo xtask release`, a package or a post, waits for the word of the owner. npm refuses the name `furb`, so a package there is `@uael/furb`. The version stays below 1.0.0 until furb is given to others and advertised, and only from then on a release counts its number and lists its changes from the commits.
- **How furb reaches a stranger.** One line, `curl -fsSL <release>/install.sh | sh`, 90: `xtask/dist.py` makes the script with the sha256 of each archive in it, so both are always of one release. The same line updates, and `--remove` takes furb away and leaves the sessions. The script as a file of the repository 60: it is of another moment than the archive, and needs one more file for the sums. `cargo install --git` 30: it needs Rust, and brings no interpreter and no kit. A brew tap 55: a second place to keep, for later.
- **Where an install stands.** Each furb whole in a folder of its own, and `~/.local/bin/furb` as a link to the program in the newest, 88. A link `current` to the folder 50: `mv` puts a new link into the folder that the old one names, unless GNU gets `-T` and BSD `-h`. One folder that each update fills again 20: a session would read the texts of one furb with the program of another. An older one goes once no `.build` and no `build.json` of a session names it.
- **What runs the kits where no `python3` fits.** The installer brings a Python for furb alone, only on a machine that has none of 3.9 or newer, 88: he who installs in one line asks a model at once. It is the newest 3.14 of python-build-standalone on the day of the release, held to its sha256, 24 to 32 MB to fetch and 67 to 83 on the disk, so no release holds one more thing to keep safe. Several furbs share it. What runs for a session finds it behind all others, or before them where a stub of macOS or an older one stands, and his own terminal never does. In each archive 60: 25 MB more for all, and most machines have one. Words alone 72: a bare Linux, a Mac without the developer tools, Ubuntu 20.04 and RHEL 8 would each stop at the first message. The words stand for the case that it does not come.
- **What `--remove` does while furb is in use.** It names what is open or at work and takes nothing away, 88. To end the daemons first and look for windows after it 30: an open window needs a second and more on a busy machine to start its daemon again, so furb went under it. To end the work of a session by itself 40: he then learns of it when it is gone.
- **From what a release is built.** The last commit, in a clone below `target` that stays, 90. The shared folder with a refusal of open edits 30: with fifteen experts there is always one. A `cargo xtask try` 0: it ends a command after 60 s, and its copy has no address of GitHub.
- **Which notices go with a release.** All of what it holds, made at that moment by `xtask/notices.py` from Cargo.lock and the files of each crate, with those of Python, of the library of Rust and of the C on Linux, 88: 1.8 MB, and 85 KB in the archive. `cargo-about` 70: it knows the crates alone, so half of the file would be ours all the same, and it is one more program to install. A list kept by hand 0. `cargo xtask check licenses` refuses a crate whose license nobody has read, in half a second of processor.
- **What proves an install.** `xtask/check/installs.py`, 90: from an empty `HOME` on an archive of that moment, with a `python3` that is too old. `xtask/check/installer.py` plays each word of the script with stand-ins in 21 s at a load of 80. With a release and a system behind its name it plays the archive for Linux in a container, which nothing does by itself: play it before each release, since an update that no open session took showed there alone. One for x86_64 on a Mac of arm64 proves the start, the update and a program of an agent, and not how furb goes: each process there names Rosetta as its program: a Linux machine of x86_64 plays all of it with DIR alone. Before it nobody played `xtask/dist.py`, and the move of the folders had left it putting the interpreter where no furb looks. The compiled interpreter is kept below `~/.cache/furb-v2/for-others`, since it took 43 s at a load of 100.

## Where each part stands

Who comes new asks what runs, what can be turned off, what a person can do and how a change is proved. Each question is a folder. `cargo xtask check skills` refuses one at the top that no line here names.

- **Four at the top**, 88: `crates/`, `kits/`, `docs/` and `xtask/`. A part stands whole in the crate that runs it: the engine and the interpreter in `crates/furb-agent/`, the widgets in `crates/furb-window/`. They change together, and an edit of their Python still needs no build. A release holds the same paths, so one in a text is right in both.
- **Six, with the engine and the window at the top beside their hosts**, 70: a reader finds both at once, but Rust then stands in three places.
- **Three, with no `docs/`**, 60: who changes no code has no place of his own.
- **Nine, as it was until 24 December 2026**, 38: the texts of the engine, its kernel and its host stood in three of them, and what proves furb in three more.
- **What only who works on furb needs is in `xtask/`**, 82: the checks, the benchmark and the release beside the door that starts them. The checks at the top, 70: one step less to them, and a second place for the same people.
- **The proofs and the tools that serve them share `xtask/check/`**, 74: 15 of its 78 programs prove nothing, such as `land.py`, `log.py`, `cores.py` and `eye.py`, and six of these import what the checks import too, such as `kills.py`, on which 34 programs stand. A folder of their own for the tools, 58: those six need a line for the path of the other folder, and nobody finds one by looking at the folder, since `cargo xtask` names each tool and `cargo xtask check --list` each check. A folder for each subject, 40: one stand-in of a session serves all of them.
- **How a folder moves while all work**, 90: a program does it, with a row for each text that no rule finds, and stops before it moves anything when one is gone. It is rehearsed on a copy that holds the open edits of all, then builds and starts the new furb beside the old one. At the end each folder and a link change places in one step, `renameatx_np` on macOS, so no path is gone at any moment. What git ignores, such as `AGENTS.local.md`, goes only by `git add -f` in the copy. The step took 2 s for 256 files, with nobody's lines lost. Before the links for the old names go, look for what holds a path as text: the list of discussions, the commands that prove a wish, and what each agent keeps, such as the defs of its schedule. To wait until nobody has an open edit 0: with fifteen experts that never comes.
- **Kits stay at the top**, 95: a kit of furb, of a project and of a person have one form, so an outside kit is one of these folders copied.

## What furb-land teaches

`xtask/check/lessons.toml` holds each mistake of furb-land by its cause, with what makes it impossible here or the gap and who repairs it, and each good part. `xtask/check/lessons.py` proves it in `cargo xtask check`.

| Form | Weight | Why |
|---|---|---|
| A list in TOML that a check proves, asked by file or word | 85 | An agent reads the ten lines of its file. A dead reference, an empty law and a gap with no owner are faults |
| One check with a proof for each old symptom | 70 | It proves as much, but a new fault of an old cause finds no place in it |
| A tag at each test | 62 | The cause and the good parts have no home |
| A skill | 40 | It is read whole, and nothing proves it |

It is sorted by cause since one cause made many faults: the loss of a whole record is one case of "what matters stood where something else may delete it, and nobody had decided so". Four readers of 2,533 repairs gave seven causes that nobody had named: a check that is right and late, a rule that guesses by a proxy, a failure made final, an interaction with one side alone, a name that is unique in too small a place, code that ends all on another type, and a window with no rule for its look.

- **Refused**: a wall in lines for Python (35), since what a model reads has one in tokens and the rest is read by nobody at a start. A review by another model at each landing (40): it costs ten minutes for each of 100 landings a day, and it found its 13 faults on the whole, not on a change, so it runs by its name. A log of what a person looks at (20), since nobody asked for it and it is his own. Monty and Lua as interpreters, run again (15): `xtask/check/interpreter.py` runs the hard proof on the one that was chosen.

## What proves that furb is ready

`cargo xtask check` is quick and judges each change. `xtask/check/accept.py` runs the check of each criterion, for hours or against a model, and keeps what
it saw. `xtask/check/accept.py --ready` runs nothing: it fails while one criterion has no proof. `xtask/check/ready.py` plays a real task, by its name.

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

- **A build can hand over in two processes, or a text can be taken when it compiles.** An agent that hears nothing any more compiles too, and two daemons hold the door for a moment. A copy of each open agent now lives on before a text is taken, and one process becomes the next build.
- **What a model read first can be made again from the changes.** The instructions are no change, so new ones stood under the old past, or were lost. The log now holds that text as it was sent.
- **A trial has only a model to answer.** A kit held the model back until a command of its hook ended, so every text was refused as deaf. The trial now ends such a command too.
- **Random orders reach what a person can do.** They had no disk, no process and no second session, never stopped the room, and no program waited again after its stop. An outside review found 13 faults while every check was green. A stop of the room and such programs are now among the orders, and `xtask/check/breaks.py` plays the rest on the real program.
- **A brief with the code, the bounds and the proof is enough.** The window was built from such a brief and worked, and nobody had designed it by the rules of the craft, since the brief named no skill for that. The instructions teach what the best person of the craft would want in hand, and an ask brings each skill that it names with `$`.
- **A check that stands in a kit is run.** `kits/*/try.py` was in no list, so only its author ran it. `xtask/check/all.py` now runs each one.
- **A planted fault that a walk sees is seen by its law.** A change of a comment alone counted as seen: one walk of the later seeds broke on the right text too, and nobody had played those. A walk now proves a planted fault only when the right text holds in it, and `xtask/check/orders.py` names the one that does not.
