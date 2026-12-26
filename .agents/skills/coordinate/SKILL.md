---
name: coordinate
description: Use before you commit a change of furb, build or play a long check while others work here, or change what all of you work with.
---

# Several owners on furb

The skill `team` says how owners work in one tree, the table of the root `AGENTS.md` who owns what, and the head of `check/play.py` how a story is played. Load `where-it-stands` before you tell a person how far the work is.

## One tree, on main

- All edit in the main folder, which stands on main. Never stash, reset, check out or format there: each takes open edits of others.
- `git commit -m '<title>' -- <path>..` commits these paths alone as they stand at that moment, then push. A new file needs `git add` first. No build stands behind it, so see that yours holds before. Many commit at once: while another commit holds `.git/index.lock`, wait some seconds. Name each path that your change needs.
- **When another has open edits in a file of yours**, a commit by its path takes them along. Commit your lines alone: `python3 -B .agents/skills/draft/commit.py '<title>' <path>:<from>-<to>`. An entry of a table gets a line of its own between two that nobody changed. When both changed the same lines, he commits first and leaves the file closed until he sees your commit.
- Make no clone, no branch and no worktree to work in. When the open edit of another does not build, look at the real program in a copy for that look alone: `cp -Rc` of the tree and of `target/debug` takes 2 s, `touch` each `.rs` there, or cargo takes the old crates for fresh, and give the program to `check/play.py` in `FURB_PLAYED`, with the copy in `STILL` for its texts.
- **A program that all run from the main folder**, such as `check/play.py` or `check/bounds.py`, is changed and tried in a copy and written here whole, in one step: half edited there, it stops everybody.
- Finished changes of yours that meet in one file go in together.
- A story of `check/stories.toml` is committed by itself right after the Rust that it speaks of, since this file changes each few minutes.
- What the work taught, as a line in an `AGENTS.md` or a skill, is no commit of its own: name its file in your next one, also when open lines there are of another.
- A large move comes last and alone, since each open edit of another in its files stands in its way. Commit first what can stand without it.
- Change what others write too by `write()`, right after a read, and never by `cat >` or a script that holds an older text: `write()` keeps their lines, and the others take them back with no word. Tell another agent of a change after the write, never before: a write can be refused.

## A fault on main

- All checks play at GitHub after a push, on both systems. Read the run of yours, by `gh run list --workflow prove.yml --limit 5`, and repair what it turned red before you go on.
- One that is red there and holds here on the same commit is a fault of the check, and `dx` has it.
- A fault in the folder of another: read `git log -5 origin/main -- <file>` after a fetch and say one word to its owner, both before the first edit. When several of you mend, say by name who has which, and look on `main` of now. Else two repair the same line.
- One that raises in each agent costs all of them until its repair is in the furb that they run in. A kit `$FURB_HOME/kits/mend-x` with `default = true`, whose `agent.py` binds the broken name anew, reaches each open session within seconds. Take its folder away once `release/ready.py` brought the repair.

## From a commit to the furb in which all work

- `release/ready.py` builds and packs what is committed, plays the stories without which a person or an owner stands before a closed door, and installs it. What is red says why and reaches nobody. An open edit reaches nobody either.
- What no build reads, as a kit, the engine, a widget, a check, `docs/` or a skill, is committed apart from Rust and `crates/furb-agent/interpreter/`, wherever each holds alone.
- When nobody can commit, see who holds the lock by `lsof .git/index.lock` before you name the load as the cause. A commit that asks a person something waits with it in its hand.
- A commit that was cut can stand in main all the same: look by `git log -3 main` before you commit again.

## The wall of lines

- Above a bound the hook of `check/bounds.py` refuses a commit that adds, and one that takes away never. Under the bound that the owner set no cut is owed.
- What is counted: the tokens of each file that git holds, and the lines that ship, where a comment counts, a blank line and a test do not, and a line over 140 signs counts as often as it fills 140. This asks what the hook will say of some paths, before a long proof and not after it: `export GIT_INDEX_FILE=$TMPDIR/idx; git read-tree HEAD; git add -- <paths>; sh check/hooks/pre-commit`. `git diff -- <path>` shows whether another has open lines at yours.
- Free lines are gone within minutes, so let one program play the proof, ask the hook on main of now, and commit when it held.
- Look for a cut in the files that you change anyway: a function with one caller, a value turned around twice, one step that two ends of a `match` each do.

## Places and builds

- One build of Rust runs at a time, in the one `target`, and a second waits for its lock. All walls share nine places of the machine, so split a longer check by the names of its stories: it then ends between the plays of a whole wall.
- What you would start one after the other goes behind one wait: one command, a file for the output of each part, and an end at the first failure.
- GitHub plays each push on macOS and on Linux, while you go on. Play here what needs only the Python of your change, or your own stories.
- A crate is a border: its `lib.rs` is its contract. When others need a signature of yours, commit it first with its text and a `todo!()` or the old behavior behind it. Prove your crate alone by `cargo test -p <crate>`, then build the whole once by `cargo build`.
- Never start a second `cargo build`. Keep a program to play with by `rm -f KEPT/furb; cp target/debug/furb KEPT/furb`, since macOS kills one that was written over, and name it in `FURB_PLAYED` for each further case. Its file bears the name `furb`, or each play calls another one.
- A count over the repository takes one `git` for all files, as `git grep -I -c '' HEAD -- '*.rs'`, and never one for each.

## The session of all

- Every session runs in the furb that `release/ready.py` installed, with the texts that came with it, so nothing half written in this folder stops anybody. `check/look.py` shows your texts in a window of its own.
- One job of several GB at a time. End what you started by the pid that you noted: `pkill furb` also ends the daemon of the person.
- An ask goes into the past of its owner at once. Look at what he does by `await agents()` before you send one more: what can wait is a story of `check/stories.toml`. When a third ask would go first, the part has two subjects: its owner tells `product`, and the second one gets an owner who stays, by the word of a person.
- An hour in a program of yours is UTC, also in `datetime.now()`. Compute how many seconds are left from the hour that your turn says.
- Who talks with people awaits nothing long in a program, since nothing that such a program waits for is told meanwhile. Start the call and end the reply.
