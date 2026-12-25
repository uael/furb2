---
name: coordinate
description: Use before you land a change of furb, build or play a long check while others work here, or begin the session in which all of you work.
---

# Several experts on furb

The skill `team` says how experts work in one tree, `.furb/furb.toml` who owns what, and `xtask/check/AGENTS.md` how a check is played. Load `draft` for a change that cannot land at once, and `where-it-stands` before you tell a person how far the work is.

## One tree, on main

- All edit in the main folder, which stands on main. Never commit, stash, reset, check out or format there: each takes open edits of others.
- `await land(title, paths)`, or `cargo xtask land '<title>' <path>..`, commits these paths alone as they stand at that moment, builds them with no open edit of others, and moves main. Many call it at once. Name each path that your change needs.
- When somebody should try what changed, put a blank line and `Try: <what to do and what to see>` behind the title. The next round of use reads it.
- **When another has open edits in a file of yours**, name your lines: `crates/furb/src/main.rs:88-94` takes the open changes that touch them and leaves his. An entry of a table gets a line of its own between two that nobody changed. When both changed the same lines, he lands first and leaves the file closed until he sees your landing.
- Make no clone, no branch and no worktree: `cargo xtask try` plays your files alone and keeps its build. A hook refuses a new branch, and `cargo xtask check trees` names each one that came by another way.
- **A program that all run from the main folder**, such as `xtask/check/cloud.py` or `land.py`, is changed in a draft and landed by `--over`: half edited there, it stops everybody.
- Finished changes of yours that meet in one file land together. Name no file in a second landing while a first one with it waits, or it is refused with "main changed the same lines".
- A row of `xtask/check/lessons.toml` or `docs/stories.toml` lands by itself right after the Rust that it speaks of, since these files change each few minutes.
- What the work taught, as a line in an `AGENTS.md` or a skill, is no landing of its own: name its file in your next one, also when open lines there are of another.
- A large move waits last and alone, since each landing of another in its files refuses it. Land first what can stand without it.
- Tell another agent that you changed something after the write, never before: a write can be refused.

## A fault on main

- All checks but the build play at GitHub after a landing, and a fault comes to the expert of what changed. He repairs it before he goes on.
- One that is red there and holds here on the same commit is a fault of the check, and `dx` has it.
- A fault in the folder of another: read `git log -5 origin/main -- <file>` after a fetch and say one word to its expert, both before the first edit. When several of you mend, say by name who has which, and look on `main` of now. Else two repair the same line.
- One that raises in each agent costs all of them until its repair has landed. `await make_kit("mend_x", text)` binds the broken name anew in each agent of this session, with `on("kit")` so that it holds after a reload. Take it back by `on=False` once `<session>/.build` has the repair.

## A landing in the line

- What no build reads, as a kit, the engine, a widget, a check, `docs/` or a skill, stands in a line of its own and waits for no build: `TEXT` in `xtask/check/land.py` names these paths. So land them apart from Rust and `crates/furb-agent/interpreter/`, wherever each holds alone.
- It waits with no word. Give a command a `timeout` of 14400 and go on with other work. When main stands still, see who holds the line by `lsof .git/land.lock .git/check.lock` before you name the load as the cause.
- A program that is stopped ends the landing that it awaits. Begin it by `asyncio.create_task` and await `asyncio.shield(it)`.
- A check that is red on main by the fault of an agent holds the landings of that agent and of its copies. Look at `uv run -q --no-project xtask/check/suite.py reds` before you wait, and ask him for the repair or take it.
- One that was cut ends with 1 and can have moved main all the same: look by `git log -3 main` before you land again. The next one moves `target/ready` for both.

## The wall of lines

- Above the wall main takes no more Rust than the same landing takes out, also none that a cut had just freed. Under the bound that the owner set no cut is owed.
- What is counted: a blank line and a `//` count, a `///` does not, a line over 140 signs counts twice, and what stands in `kits/` weighs nothing. `fits.py`, beside this file, counts as the landing does.
- Free lines are gone within minutes, so let one program play the proof, count by `ships()` on main of now, and land when it held.
- Look for a cut in the files that you change anyway: a function with one caller, a value turned around twice, one step that two ends of a `match` each do.

## Places and builds

- Four heavy commands run at once, for all. One whose `timeout` is below 120 goes before a longer one, so give 118 to what surely ends in it, and split a longer check by the names of its cases. A build after a change of a low crate does not end in it.
- What you would start one after the other goes behind one wait: one command, a file for the output of each part, and an end at the first failure.
- **A draft in Rust** goes to GitHub by itself while a machine is free there. By `--cloud` it always goes: take it at a load over 100, where a build here waits long and is cut at its bound. Put its clippy, its tests, `lessons.py` and the cases that it can break into one play, each a command with a `timeout` of 1800, and go on beside it.
- The first line of the output there says how many machines are taken. Queue no second play behind your first: lay several drafts over each other for one build, and land each thing of it apart.
- Each `lessons.py --plant` builds anew, so it gets a play of its own. Leave lines of `lessons.toml` out of a draft in Rust.
- Play here meanwhile what needs only the Python of the draft, or macOS.
- A crate is a border: its `lib.rs` is its contract. When others need a signature of yours, land it first with its text and a `todo!()` or the old behavior behind it. Prove your crate alone by `cargo test -p <crate>`: the landing builds the whole.
- In `cargo xtask try` a command has 60 s beside the build of the try, whose program is `$FURB`. Never start a second `cargo build`, and give clippy a try of its own. Keep the program by `sh -c 'rm -f KEPT; cp "$FURB" KEPT'`, since macOS kills one that was written over, and play each further case with it.
- The Rust of another that has not landed is often built already, at `../.tmp/try*/target/release/furb`: copy it and play your part on it.
- A count over the repository takes one `git` for all files, as `git grep -I -c '' HEAD -- '*.rs'`, and never one for each.

## The session of all

- It runs from `target/ready/furb`, with the texts that landed with it, so nothing half written in this folder stops anybody. `xtask/check/eye.py bed` shows your texts.
- One job of several GB at a time. End what you started by the pid that you noted: `pkill furb` also ends the daemon of the person.
- An ask goes into the past of its expert at once. Look at what he owes by `await agents()` before you send one more: what can wait is a line of `docs/stories.toml`. When a third ask would go first, the part has two subjects: its expert tells `product`, and the second one gets an expert who stays.
- An hour in a program of yours is UTC, also in `datetime.now()`. Compute how many seconds are left from the hour that your turn says.
- Who talks with people awaits nothing long in a program, since no end of another call of the room is told meanwhile. Start the call and end the reply.
