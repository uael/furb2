---
name: design-work
description: Use before you change or judge cargo xtask, how a check is declared or when it runs, a landing, the hook of a commit, xtask/check/lessons.toml, or what proves that furb is ready.
---
# Decisions: how furb is built

How to write a test stands in `testing`, how several agents share the work in `coordinate`, how a decision is taken in `design`.

## The one door for who works on furb

`cargo xtask` checks, lands, runs, measures, begins a kit and releases.

- **How each main reads its words.** clap by its derive, 93, in `xtask` and in `furb`: the type of each command is its form, its help and its refusal. By hand 35: it said one thing three times. `furb` ends a wrong word with 1, which its callers read, and a word that is no command stays one of `furb`, since `machine:folder` is one.
- **Where a check is declared.** In the head of its own file, which `uv run` reads too, 92. A table in Rust 58, one list in Python 40: nine of
  fourteen open branches had edited that one list, and all of them would conflict. A file of `xtask/check/` whose head is missing or wrong is
  red by itself, 90, and one with a dot in front is a try of its author and no check. To end the whole run there 25: many write in one folder, and one open file stopped the checks of all.
- **What runs.** Each check with no proof for the digest of all that it reads, 90. The paths of the diff 60: they forget what a merge brought, and
  run again what held. Everything each time 20. A proof stands in the git folder, so every working copy shares it. A check that does not say what
  it reads reads all, 95: a head that forgets one place would hold on a text that nobody proved, so it must say too much before too little.
- **What is Python.** The checks, what runs them and `land.py`, 84. Rust 55 for each of them: they start programs and read files, they play the texts of the agent, which are Python, and the wall of
  15,600 lines of Rust is for what a person runs.
- **What a landing waits for.** Git, a look at its names, each check of texts whose file it brings, and `cargo check` of Rust that no try built in the last hour, 92. The look refuses a name that is wrong and was right on main: played after the landing, it let such a name stand at the window of a person for two hours. Those that main has stop nobody. Every short check first 30: at a load of 50 to 100 a dozen branches waited for one landing. A build that fails moves nothing, since then nobody could use the rest.
- **How many land at once.** Each moves main by itself, in the second for which it holds `.git/main.lock`, 92. Then one at a time brings the main of now to `target/ready`, for all that landed until then: ten landings cost one trial. In one line, where the oldest took the others along, 40: whoever was slow held all, and a landing took 309 s in the middle at a load of 200.
- **What a landing may cost others.** 600 s for a build and 240 for a trial, 90. Past them it ends with all that it began and says where it stood, also in `.git/held`. Each landing keeps what its steps took in `.git/took`, so the slowest is known before anybody repairs one, 88.
- **What a landing takes.** In the folder that all share, the paths that its author names, as they stand at that moment, 90. It makes the commit on main of now with an index of its own and builds it in the tree of the landings, so a text that somebody has half written breaks no build. Commits by path in the shared folder 45: of 120 that eight owners made side by side 85 failed on the index. A hook refuses a commit by hand on main and names the command, 78. It lets a copy for a try alone, whose `origin` is none or a folder, 85: else agents skip hooks by hand.
- **What it takes of a file that two have open.** The open changes at the lines that its author names, as `src/a.rs:12-20`, 88, in a landing and in `try`: they stand in the shared folder already. A patch 70: he must cut out the lines of the other. His own copy of the file 45: it takes back what landed since. To wait for the other 40: experts made clones of 10 GB for one line.
- **Before you land open lines of another by their numbers**, look for the other half of his change: a key that he renamed in a list broke the program on main that reads it, until its line landed too.
- **What a landing refuses.** One that adds Rust, or Python outside of the kits, while more of it ships than main may hold, by `xtask/check/lines.py`, 88: a red check after it stopped nobody, and main grew by 5,000 lines in 17 hours. One that makes an `AGENTS.md` or a skill longer than it may be, or longer still, 85: told alone, 30, eight of them grew on for an afternoon, and to refuse each that is too long, 55, would hold back a typo. One that undoes in a file what a commit of the last day changed there, unless its title names that commit, 90: a draft copied over a newer main had taken out three changes of others, and a merge after such a copy names no conflict. A word that lets one through, 40: it would stand in each title.
- **How one tries his change beside others.** `cargo xtask try <path>.. -- <command>`, 88: main with these files over it, in a copy that each call makes anew and whose build stays, 7 s after an edit in place of 102 s. A copy that goes with its command 45: the experts made trees of their own beside it. One with a name 55: work lives in it once more.
- **What keeps work on main.** A hook that refuses a branch in the shared repository, 88, and `xtask/check/trees.py`, which is red at each branch and worktree that came by another way. A rule in words 20: ten branches and 21 trees stood beside it. The copies that `try` and a landing write have their git folder in `.git/tries`, since nobody works there.
- **When the checks run.** The whole suite at each push to main, at GitHub, spread over its machines, 92, and nobody waits for it. In rounds on this machine after each landing 45: they held its places for 300 minutes of a day. What takes many machines runs there four times a day, `rare`, 85: one check in 32 shares took half of them at each push, and the plays of all stood in the line for 20 minutes.
- **Who hears of a red check.** Those alone whose commits changed a file that its fault names, 88. All who changed what it reads 30: one that was only too slow was told to eight agents, and each read it whole. One that was stopped, that never held there, or that more than two could have broken goes to the owner of the check.
- **What runs on Linux.** All but what needs macOS or a login. Only a Mac builds the interpreter, so a release with the digest in its name holds it, and after a new `interpreter.lock` that run fails until the release stands.
- **What a check may not trust.** The names that git gives a hook, such as `GIT_DIR`, 95: `xtask/check/all.py` and `xtask/check/kills.py` drop them first. A `git init` of a check wrote
  `core.bare = true` into this repository, and no branch could land for 42 minutes.
- **What a commit says.** What the quick checks find wrong that the commit before did not have, in 3 s of processor, 88. It refuses nothing, and the push goes
  beside it. All checks of a change 45: 60 s of processor at each commit. `xtask/check/all.py`
  puts the hook in its place, since git takes none from a clone.
- **What a landing builds.** Nothing: it asks `cargo check` whether its Rust compiles, 90, and one release build in the trial serves all that landed until then. A release build in each landing 30: they stood 1,084 s behind each other, for a main that nobody then had. People get the release build, 90, since with our crates not optimized the window draws 51 frames a second under the wheel in place of 100.
- **How often `target/ready` moves.** Once in 30 minutes, 88, and at once by `--now` for a title of `fix`, `perf` or `revert` that says what a person cannot do without it, 75: with the title alone, 50, three landings in 37 minutes took it for what stopped nobody. Each move stops a large session for up to a minute, and at each landing, 20, that was five times in six minutes. The bound goes once a session of 17 GB is taken over in under 3 s.
- **What makes a build fast.** Cargo alone, and a new working copy that takes `target` by `cp -c`, 88. A store beside cargo, 40: a build after an edit took 12.2 s with it in place of 6.4.
- **What keeps it fast.** A check has 60 s by the clock, on main too. Then it is stopped with all that it started, as red, and says where it stood, what it used and whose it is, 86. One that needs more says `split` in its head. A list of those that may take longer 30: nobody waited for them, so nobody made one shorter. One clock for a whole run with its builds, 70: a red that names no test teaches people to pass over red. A build has 300 s. What was stopped is no verdict on the files.
- **Which program others use.** `target/ready/furb` of the main folder, the newest that lives, 90. Each landing puts it there whole, by one rename, so a kit and
  the window are tried on it with no build. The newest that was proved 35: it stands still while a check is red.
- **When a build that landed reaches the others.** Once that very program, with its texts, started a daemon in a home of its own, opened its window and showed the answer to a message: `xtask/check/lives.py`, 90, after main moved, while the next landing goes on, 92. When it fails, `target/ready` stays, and `.git/ready.json` holds the fault and its owners. Before main moves 55: a slow Mac would hold the work of all. Each window and each daemon tries the new build for itself, and no more, 60: each person then reads of the same fault.
- **What stops a new text that the agents at work refuse.** Nothing before it stands, 86: the first session that meets it goes back to the furb before, whole, says why and wakes the expert. A trial on a copy of each agent first 60: one more way through the same texts.
- **When a new window reaches the others.** Once it stayed as fast as the one that they use, on the life of the session in which furb is made: `xtask/check/judged.py`, 88, beside `xtask/check/lives.py`. A check after it 60: each open window takes the new widgets at once, and one stood at 450 ms for each frame while the check of a made up session held. It measures a second at rest, a key, the wheel and a restart. That a held key, a drag and a new size follow the hand is held by `smooth.py` after the landing, and no check measures a menu that opens yet: a new window is at least as fast in each of these too. What counts is the instructions of a real window, 92: they stay within 2 % while the clock doubles beside other work. A bound and the build before on the same lines, 88: the bound alone would stop all once the session outgrows it, and the build before alone lets many small steps pass. A judge that cannot run stops no landing, 85.
- **Which texts that program reads.** Those of its own commit, which stand beside it in `target/builds/<commit>`, and `target/ready` is a link that a landing moves by one rename, 88. The folder of a build goes once nobody runs it, no session begins again with it and none reads its texts there. The texts of the main folder 0: one half-written engine there stopped each new agent. One folder that each landing fills again 40: a reader meets the program of one commit with the texts of another. A landing of texts alone keeps the time of the program, 92, since what is open knows another program by size and time. To try an open edit on it: `FURB_ROOT=$PWD target/ready/furb`.
- **When the planted faults of the random orders play.** Once on main after each landing, 92, and by name in the branch that adds one. In each check of each branch 35: 195 s with 126 planted faults. Never by themselves 10: a law that sees nothing any more would stand. The short check plays the first 250 walks, 84, and `walks_all` all 600 on main.
- **What is told of a check that failed.** On the same files its words come again at once, and its name plays it again, 88. To play it each time 45: a check that was red on main cost each author its 60 s at each run. One that a signal ended is played again. `xtask/check/door.py` holds all this.
- **How long the folder of a check stays that broke.** An hour, 85, then the next check takes it away. For ever 0: in five hours 240 held 13 GB.
- **At which priority the checks run.** `nice -n 10`, 90. At 15 and more macOS keeps a program on its four slow cores: 600 walks took 11 s and 50 s of processor there, and 4 s and 27 s at 10. A person who types still goes first.
- **How many build at once.** As many as are asked for, 88: each working copy builds into its own folder, the door into `target/door` and clippy into `target/lint`, so neither waits for a build. One lock for all 30: one check held it for 187 s while five commands waited.

- **A debt that is accepted for now** stands in its check as a number that may only fall, 88. As a red check (0) no whole run ends green, so its verdict says nothing.
- **Before you take a wait away**, say what it proves. One that proves nothing goes. One that guards an open session stays, and goes on beside the work.
- **A power that is new in the core**, or in a kit that is on for all, goes into the work that `xtask/check/kills.py` does, not beside it: what was proven before it came says nothing of a kill in the middle of it.
- **What people outside see**, such as `cargo xtask release`, a package or a post, waits for the word of the owner. The version begins at 0.5.0, since the furb of before stands at 0.4.2 at PyPI and npm, and stays below 1.0.0 until furb is given to others and advertised, and only from then on a release counts its number and lists its changes from the commits.
- **How furb reaches a stranger.** One line, `curl -fsSL <release>/install.sh | sh`, 90: `xtask/dist.py` makes the script with the sha256 of each archive in it, so both are always of one release. The same line updates, and `--remove` takes furb away and leaves the sessions. `cargo install --git` 30: it needs Rust, and brings no interpreter and no kit. A brew tap 55: a second place to keep, for later. A package of pip, of npm (`@uael/furb`, since npm refuses `furb`) or of cargo, 84: it holds the script of its own release and nothing else, so each brings the same furb. The archives in each package 30: three registries with a bound on size.
- **Where an install stands.** Each furb whole in a folder of its own, and `~/.local/bin/furb` as a link to the program in the newest, 88. One folder that each update fills again 20: a session would read the texts of one furb with the program of another. An older one goes once no `.build` and no `build.json` of a session names it.
- **What runs the kits where no `python3` fits.** The installer brings a Python for furb alone, only on a machine that has none of 3.9 or newer, 88, held to its sha256 and shared by several furbs. His own terminal never finds it. In each archive 60: 25 MB more for all. Words alone 72: a bare Linux and a Mac without the developer tools would stop at the first message.
- **What `--remove` does while furb is in use.** It names what is open or at work and takes nothing away, 88. To end the daemons first 30: an open window starts its daemon again, so furb went under it.
- **From what a release is built.** Any commit, at GitHub, each system on a machine of its own, by `release.yml`, 90. The scripts are those of `main`, so a repair of them needs no new commit to build. On one Mac for all systems 30: an archive for another processor proved its start and its update alone.
- **Which notices go with a release.** All of what it holds, made at that moment by `xtask/notices.py`, 88. `cargo-about` 70: it knows the crates alone. `cargo xtask check licenses` refuses a crate whose license nobody has read.
- **What proves an install.** `xtask/check/installs.py` on the files of that run, on macOS, on Linux of both processors and in WSL 2, 90: from an empty `HOME`, with a `python3` that is too old. `xtask/check/installer.py` plays each word of the script with stand-ins.

## Where each part stands

Who comes new asks what runs, what can be turned off, what a person can do and how a change is proved. Each question is a folder. `cargo xtask check skills` refuses one at the top that no line here names.

- **Four at the top**, 88: `crates/`, `kits/`, `docs/` and `xtask/`. A part stands whole in the crate that runs it: the engine and the interpreter in `crates/furb-agent/`, the widgets in `crates/furb-window/`. They change together, and an edit of their Python still needs no build. A release holds the same paths, so one in a text is right in both.
- **`clients/` stands there as the fifth**, 84: a person copies one of its files into his own program, under terms of his own, so it is part of nothing that runs furb. In `docs/`, 62: a page shows them, and nobody looks for a program there. In `crates/furb-protocol/`, 40: they run the program `furb` and link no crate.
- **Weighed against**: six, with the engine and the window beside their hosts, 70; three, with no `docs/`, 60; nine, as until 24 December 2026, 38.
- **What only who works on furb needs is in `xtask/`**, 82: the checks, the benchmark and the release beside the door that starts them. The checks at the top, 70: one step less to them, and a second place for the same people.
- **The proofs and the tools that serve them share `xtask/check/`**, 74: six of the tools import what the checks import too, such as `kills.py`. A folder of their own for the tools, 58. A folder for each subject, 40.
- **How a folder moves while all work**, 90: a program does it, rehearsed on a copy that holds the open edits of all, and at the end each folder and a link change places in one step. To wait until nobody has an open edit 0: that never comes.
- **Kits stay at the top**, 95: a kit of furb, of a project and of a person have one form, so an outside kit is one of these folders copied.

## What furb-land teaches

`xtask/check/lessons.toml` holds each mistake of furb-land by its cause, with what makes it impossible here or the gap and who repairs it, and each good part, 85. `xtask/check/lessons.py` proves it: a dead reference, an empty law and a gap with no owner are faults. One check for each old symptom, 70: a new fault of an old cause finds no place in it. A skill, 40: it is read whole, and nothing proves it.

- **Refused**: a review by another model at each landing (40): ten minutes for each of 100 landings a day, and it found its 13 faults on the whole, so it runs by its name. A log of what a person looks at (20): it is his own.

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

- **A text can be taken when it compiles.** An agent that hears nothing any more compiles too, so it is tried in a new agent first.
- **A newer build must be tried on a copy of each agent before it serves.** That took 15 to 35 minutes, so people met each repair that late. It now begins at once, and the one before is the way back.
- **Random orders reach what a person can do.** An outside review found 13 faults while every check was green. `xtask/check/breaks.py` plays the rest on the real program.
- **A brief with the code, the bounds and the proof is enough.** The window was built so and worked, and nobody had designed it. A brief names the skills of the craft.
- **A planted fault that a walk sees is seen by its law.** A walk proves one only when the right text holds in it.
