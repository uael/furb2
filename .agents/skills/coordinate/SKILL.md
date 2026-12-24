---
name: coordinate
description: Use before you land a change of furb, build or play a long check while others work here, open a branch or a worktree, begin the session in which all of you work, or tell a person where the work stands.
---

# Several experts on furb

How experts work in one tree stands in the skill `team`, and who owns what in `.furb/furb.toml`. Here stands what is so for furb alone.

## One tree, on main

- All edit in the main folder, which stands on main. Commit nothing there by hand: `await land(title, paths)`, or `cargo xtask land '<title>' <path>..`, takes your paths as they stand at that moment, commits these alone, builds them with no open edit of the others, and moves main. Many can call it at once. Name each path that your change needs: the build fails on one that you forgot, and then nothing moved. When somebody should try what changed, put a blank line and `Try: <what to do and what to see>` behind the title: the next round of use reads it. What the work taught, as a line in an `AGENTS.md` or a skill, is no landing of its own: name its file in your next one, also when the open lines there are of another.
- A landing takes whole files. When another has open edits in one of yours, name your lines: `crates/furb/src/main.rs:88-94` takes the open changes that touch these lines and leaves his open, in a landing and in `cargo xtask try`. When you only added something to a line that he changed, as an entry of a table, give yours a line of its own between two that nobody changed, and name that one: no wait. When both changed the same lines, ask him to land them first and to leave the file closed until he sees your landing. Meanwhile write yours as a draft.
- **A draft** is a folder of yours that holds only the files that you change, each at its path, as `$TMPDIR/draft/crates/furb-agent/text/engine.py`. Take one for a file in which another has open lines, for several changes of one file side by side, and for what stays half done for long. `cargo xtask try --over $TMPDIR/draft -- <command>` plays it, and `await land(title, ["--over", "<the folder, whole>"])` lands it. Both merge it into main of now by three ways, so no landing since is taken back. The open lines of others in the main folder stay, and where they meet yours nothing moves and the file is named. So nobody needs a clone, nor a commit in one to merge main.
- Tell another agent that you changed something in the line after the write, and never before it: one said it first, the write was refused, and he landed a file that did not hold it.
- All but its build plays on main after a landing: `dx` runs `cargo xtask land --after`, and sends each fault to the expert of what changed since that check last held. He repairs it before he goes on with the item that he is at. A check that takes long is a fault of that check, for `dx` to repair: nobody plays `--after --long` to wait for it.
- Never stash, reset, check out or format there, since that takes the open edits of others.
- Make no clone and no worktree to try something: `cargo xtask try`, as the `AGENTS.md` at the top says, plays your files alone, and keeps its build for your next call. No window and no session reads what you save here either: each runs on the texts that landed with its program, and `xtask/check/eye.py bed` shows yours.
- `cargo xtask land --look` names each tree that stands beside this folder, how old it is and what it holds that main never had. One that holds nothing goes at once, by its owner.
- Rename across folders with a program, in a landing that holds nothing else.

## Rust

- A crate is a border: its `lib.rs` is its contract. When others need a signature of yours, land it first with its text and a `todo!()` or the old behavior behind it.
- Prove your crate alone, `cargo test -p <crate>`. A build of the whole is what the landing does.
- Four heavy commands run at once, for all, and one whose `timeout` is 120 or less goes before a longer one that came up to five minutes before it. The default of `bash` is 600, so name `timeout=120` for a short check: one of 1 s waited 122 s without it, and 4 s with it. So two or three experts of Rust work at full speed, and as many others as have work: `crates/furb-agent/text/`, `kits/` and `crates/furb-window/widgets/` need no build, and `FURB_ROOT=$PWD target/ready/furb` runs what you edit there.
- What cannot stand half done beside the others, such as a new type in each crate, gets a worktree of its own. It costs 4 to 10 GB and a merge for each day, so its owner names what ends it, and it goes with its landing. In a clone, take main by its objects and not by `git fetch`, which fails with `bad object worktrees/<name>/HEAD` while a try is being made: write `<the main folder>/.git/objects` into `.git/objects/info/alternates` once, then merge what `git -C <the main folder> rev-parse main` names. In a worktree `.git` is a file, so the objects stand in the repository that it belongs to.

## The session of all

- It runs from `target/ready/furb`, which reads the texts that landed with it. So a half-written `crates/furb-agent/text/engine.py` stops nobody.
- One job of several GB at a time: two took the machine down, with each session on it.
- An ask goes into the past of its expert at once, and he has one list. Look at what he owes by `await agents()` before you send one more. What can wait is a line of `docs/stories.toml`, which he takes when he is free. When a third ask would go first, the part has two subjects: tell its expert so with the count, and he decides who takes the second one whole, another expert whose craft it is or a new one who stays. A repair that a person wanted first landed 100 minutes late, behind nine other asks for one expert.
- Who talks with people awaits nothing long in a program: while one runs for the room, no end of another ask or call of the room is told. Five answers of experts waited so behind one `await prove()` of 18 minutes. Start the call, end the reply, and its end wakes you.
- Who talks with people brings an expert their words as they were said, what he measured and the pictures. What comes first, what goes, what it becomes and who helps is decided by the expert of that part, also when it is urgent, and he tells the person himself. One who set the order, began a helper and announced what would come had to take all of it back.
- What waits names an event that comes while all work. A move of the folders stood ready for hours behind "once nobody has an open edit", which never comes with 15 experts. An open edit of another in your file is no event either: ask him at once whether it is whole and who takes it on. One waited 28 minutes for lines that did not work and that their author had left for other work.
- End what you started by the pid that you noted. `pkill furb` also ends the daemon of the person.

## Say where it stands

- `python3 xtask/check/stories.py` shows what a person can do and what is left, in its order. Only a run through what a person uses makes a line hold. An exit 0 proves nothing until you have read the output, and a check that fails can be wrong itself: of 31 that failed in one sweep, 18 asked for names that were gone.
- Main holds a landing before people have it, since its judge can hold the build back. Say that something is in use only once `git merge-base --is-ancestor <commit> $(basename $(readlink target/ready))` ends with 0.
- Answer a person first and with what is true now: what he asked, then what is in work, then what is left. Each thing stands there in his own words for it, with who works on it, what it waits for or where its result is, so that he needs nothing else open. A condition, such as "once this has landed", comes with what it means for him, who brings it about, and what he can do meanwhile. When much of what he uses is broken at once, say first what is broken and in which order you repair it. A cost or a bound that he knows is told again only when something can be made better. Take a doubt of his for a fault, and look before you defend. What he wants now goes before all queued work.

## What was tried

The rule of one tree stood in writing from the morning of 23 December 2026. That evening 21 trees stood here, 15 of them made after the rule, and 536 of the 1,024 commits were merges. A rule alone does not hold, so take its cause out of a tool.

| Tried | What it cost | Now |
|---|---|---|
| A worktree for each agent, since commits met at `index.lock` and a landing took a whole branch | merges of 28 files at once, a full disk, half of all commits merges | one tree, and a landing takes the paths of its author |
| A tree of one's own for each try, since a check broke on a half-written line of another, and a build had to stay for the next round | 25 trees in one evening of eleven experts and 100 GB of builds, while the program that makes a copy was called five times in 1,560 commands | `cargo xtask try`, which keeps its builds and no work |
| Briefs that name a branch and a tree | five trees in one minute | an ask names the wish and never a tree |
| A leader who plans each step | each question passed through him, and the others waited for his next reply | experts ask each other, and decide with those whom it touches |
| All checks before each landing | 17 agents waited seven hours in sum in one morning | the build before it, the checks after it |
| Tools that anybody changes and nobody owns | the program for places changed 39 times in seven hours by four agents, and the landings stood still for 42 minutes | `dx` owns them, and is told what costs the most |
| An expert who forgets his craft at a compaction | seven of ten replies on Rust came after the skills of Rust had gone | his skills are told as his, and each stands whole after a compaction until he turns it off |
