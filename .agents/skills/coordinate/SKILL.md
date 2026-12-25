---
name: coordinate
description: Use before you land a change of furb, build or play a long check while others work here, begin the session in which all of you work, or tell a person where the work stands.
---

# Several experts on furb

How experts work in one tree stands in the skill `team`, who owns what in `.furb/furb.toml`, and how a check is played in `xtask/check/AGENTS.md`. Here stands what is so for furb alone.

## One tree, on main

- All edit in the main folder, which stands on main. Never commit, stash, reset, check out or format there: each takes open edits of others.
- `await land(title, paths)`, or `cargo xtask land '<title>' <path>..`, takes these paths as they stand at that moment, commits them alone, builds them with no open edit of others, and moves main. Many call it at once. Name each path that your change needs. When somebody should try what changed, put a blank line and `Try: <what to do and what to see>` behind the title: the next round of use reads it.
- What the work taught, as a line in an `AGENTS.md` or a skill, is no landing of its own: name its file in your next one, also when open lines there are of another.
- **When another has open edits in a file of yours**, name your lines: `crates/furb/src/main.rs:88-94` takes the open changes that touch them and leaves his. An entry of a table gets a line of its own between two that nobody changed. When both changed the same lines, he lands first and leaves the file closed until he sees your landing.
- **A change of one kind in many files, such as each sign by its name, is kept as a program and no branch**: pairs of old and new words that it applies to the files of `main` as they stand, and it ends at one that fits no more. A clone with such a change in 38 files met others at the same lines in each of three merges within an hour, and each took longer than the change itself. Land it in parts, the function first and then a few kits at a time.
- **A program that all run from the main folder**, such as `xtask/check/cloud.py` or `land.py`, is changed in a folder of your own and landed by `--over`. While one stood half edited there, each play at GitHub of everybody was refused for ten minutes.
- **A draft** is a folder that holds only the files that you change, each at its path, for what stays half done for long, or for a file in which another has open lines. Write a text of main into it by `git show main:PATH > FILE` or `read()`, never from the output of `bash()`, to which furb adds lines of its own. `cargo xtask try --over <folder> -- <command>` plays it and `await land(title, ["--over", "<folder, whole>"])` lands it, merged into main of now. In a clone merge `origin/main`: a merge from the path of the shared folder writes that path into its message, and a play at GitHub refuses it. Commit no merge before `git grep -nE '^(<<<<<<<|>>>>>>>) '` finds nothing: `git add -A` takes a file with its marks.
  - Where it meets open lines of another, nothing moves and the file is named, but only after the wait in the line, 528 s once: read his edit by `git diff` first, put a new row three unchanged lines away from it, since he may build the very same thing, and look there before you begin, too. A draft that has not landed stands in `<session>/<agent>/tmp`: name the agents whose part meets yours, since a `find` over the folders of all took 7 minutes.
  - A file that goes is deleted in the main folder and its path named before `--over`. List a draft with `--no-renames`: a kit came into main without its code, since a file that moved is no added one.
  - A file with open lines of yours in the main folder and another text in the draft is refused after the whole wait: write the draft into the main folder, name its path, and leave it out of the draft.
  - A landing is one new commit, so a clone that merges main after it meets its own lines as those of another: `git reset --hard origin/main` there first, once nothing is left in it.
  - When main changes your files within the hour, keep the draft as pairs of an old and a new text, and write it from `HEAD` right before each play.
- Finished changes of yours that meet in one file land together. Name no file in a second landing while a first one with it waits: it is refused with "main changed the same lines". A row of `xtask/check/lessons.toml` or `docs/stories.toml` lands by itself right after the Rust that it speaks of, since these files change each few minutes: one row of the stories held a proved repair out of its place in the line of the builds.
- A large move waits last and alone: each landing of another in its files refuses it, and all that you built above it waits too. So land first what can stand without it, such as a repair in another kit.
- Tell another agent that you changed something after the write, never before: one write was refused, and he landed a file that lacked it.
- A fault that landed and raises in each agent costs all of them until its repair has landed. `await make_kit("mend_x", text)` binds the broken name anew in each agent of this session, with `on("kit")` so that it holds after a reload. Take it back by `on=False` once `<session>/.build` has the repair.
- All checks but the build play at GitHub after a landing, and a fault comes to the expert of what changed. He repairs it before he goes on. When several of you mend such ones, say by name who has which before the first look, and look on `main` of now: two mended one scene of a wish at the same hour. One that is red there and holds here on the same commit is a fault of the check, and `dx` has it.
- Make no clone, no branch and no worktree: `cargo xtask try` plays your files alone and keeps its build. A draft of Rust with many cases goes to GitHub by its `--cloud`, each command on a machine of its own with a furb of that draft. What cannot stand half done beside the others, such as a new type in each crate, is a draft too, and it lands in steps that each hold. A hook refuses a new branch, and `cargo xtask check trees` names each branch and worktree that came by another way.
- Rename across folders with a program, in a landing that holds nothing else. First ask each expert what the move must know: they name what no search shows, such as a path that a program builds, and files that git ignores, as `.furb/wishes/list.toml`.

## A landing in the line

- One whose paths no build reads, as a kit, the engine, a widget, a check, `docs/` or a skill, stands in a line of its own and waits for no build: `TEXT` in `xtask/check/land.py` names them. So land these apart from Rust and `crates/furb-agent/interpreter/`, wherever each holds alone.
- It waits with no word. Give a command a `timeout` of 14400 and go on with other work. When main stands still, see who holds the line, by `lsof .git/land.lock .git/check.lock`, before you name the load as the cause.
- A program that is stopped ends the landing that it awaits, and one that had stood 17 minutes in the line went so: begin it by `asyncio.create_task` and await `asyncio.shield(it)`.
- One that was cut ends with 1 and can have moved main all the same: look by `git log -3 main` before you land again. The next one moves `target/ready` for both.
- One that adds Rust pays for it by a cut in the same draft: above the wall main takes no line more than the draft takes out, also none that a cut had just freed. Under the bound that the owner set no cut is owed: then take each cut out of the draft that the change does not need, since four in `host.rs` and `client.rs` met the open lines of three others and held a proved change for two hours. `ships(name, text)` in `xtask/check/lines.py` counts a file as the landing does, so ask it before the long proof, not after it: four lines of the engine refused a draft that had been proved for hours. What stands in `kits/` weighs nothing there, and a blank line and a `//` count, a `///` does not, a line over 140 signs counts twice. Look at the files that you change anyway: a function with one caller, a value turned around twice, one step that two ends of a `match` each do.

## Rust

- A crate is a border: its `lib.rs` is its contract. When others need a signature of yours, land it first with its text and a `todo!()` or the old behavior behind it. Prove your crate alone, `cargo test -p <crate>`: the whole is built by the landing.
- Four heavy commands run at once, for all. One whose `timeout` is 120 or less goes before a longer one, so name `timeout=120` for what surely ends in it, which a build after a change of a low crate does not. What you would start one after the other goes behind one wait, as one command that ends at the first failure.
- In `cargo xtask try` a command has 60 s beside the build of the try, whose program is `$FURB`: say `cp "$FURB" KEPT && ..`, never a second `cargo build`, and give clippy a try of its own. The Rust of another that has not landed is often built already, at `../.tmp/try*/target/release/furb`: copy it and play your part on it.
- A count over the repository takes one `git` for all files, as `git grep -I -c '' HEAD -- '*.rs'`, and never one for each.

## The session of all

- It runs from `target/ready/furb`, with the texts that landed with it. So nothing half written in this folder stops anybody. `xtask/check/eye.py bed` shows your texts.
- One job of several GB at a time: two took the machine down. End what you started by the pid that you noted: `pkill furb` also ends the daemon of the person.
- An ask goes into the past of its expert at once. Look at what he owes by `await agents()` before you send one more: what can wait is a line of `docs/stories.toml`. When a third ask would go first, the part has two subjects: its expert tells `product`, and the second one gets an expert who stays.
- Who talks with people awaits nothing long in a program, since no end of another call of the room is told meanwhile. Start the call and end the reply.
- `main` talks with people and gives no work: it brings `product` their words as they were said, and the pictures. `product` gives each wish to the one expert whose part it is, with those words and what was measured. What the person did not say, such as his device, stands in it as not known, and no line on when the work stands is added: a row that nobody wanted came so. Name no wish by its number where you speak of another subject. The expert decides what comes first in his part and tells the person himself. Between two wishes he takes the next line of `docs/stories.toml`.
- What waits names an event that comes while all work. "Once nobody has an open edit" never comes with 15 experts: ask the one of the edit at once whether it is whole and who takes it on.

**`loop` owns the way in which all of you work**, as the skill `team` says of that one. What he changes in your texts, your tools or who works with you stands without a yes. When it breaks something, show him the run.

## Say where it stands

- `python3 xtask/check/stories.py` shows what a person can do and what is left. Only a run through what a person uses makes a line hold. An exit 0 proves nothing until you have read the output, and a check that fails can be wrong itself.
- What holds on one commit is told by GitHub: `git fetch -q origin '+refs/verdicts/*:refs/verdicts/*'`, then `git show <ref>:verdicts` for each group, with the commit in `sha`. `gh workflow run suite.yml -f checks='<names>'` plays some checks on main at once.
- **What your landing turned red**: GitHub cancels the run of most pushes, so compare the first finished run whose commit has yours with the last one whose commit lacks it, by the names in `found`. Between the two stand the landings of others too. Play one that is red now and then on main, and again with your files undone by `--over`, four times each on machines of GitHub: `changes` looked like the fault of a landing, and hung more often without it.
- Something is in use only once the session that he looks at runs it. `cmp` of `<session>/.build/furb` and `diff -rq` of its `kits` and `crates` with those of `target/builds/*` name its build, and `git merge-base --is-ancestor <commit> <build>` ends with 0. A new setting goes into his `furb.toml` only after that.
- Answer a person first and with what is true now: what he asked, then what is in work, then what is left, each in his own words for it, with who works on it, what it waits for or where its result is. A condition comes with what it means for him, who brings it about, and what he can do meanwhile. When much is broken at once, say first what and in which order you repair it. A cost or a bound that he knows is told again only when something can be made better. What he wants now goes before all queued work.
- Before you stop, say unasked in two sentences whether the goal is reached and what is left. A count of crashes or faults stands beside the usual count for the same time, so that he sees whether it is much.
- Take a doubt of his for a fault, also as a question, and play the thing in a copy of his session before you answer: one read in the code that a list holds files, while 30 agents stood before them in his.
- A bound that he set is told to him in the hour in which a check sees it passed, with the count and who brings it back.
- What an expert lists for him to undo is held, row by row, against what he was told and his own settings, before you call the work told: a cut was told by its file, and not that his guard rules went with it.
- When he says that a look is wrong, hold the result against each of his sentences, in a picture of his own terminal, and measure what can be measured. An older picture that he called right can hold the same fault.
- When all agents fall silent at once, ask the machine before you name a cause. `sysctl -n kern.boottime` says whether it restarted. `log show --style compact --start '<day hour>' --end '<day hour>' --predicate 'process == "configd" AND eventMessage CONTAINS "network changed"'` says when its network was gone: a line that ends with `DNS-` is the loss, and one with an address the return.

## What was tried

The rule of one tree stood in writing one morning, and that evening 21 trees stood here. A rule alone does not hold, so take its cause out of a tool.

| Tried | What it cost | Now |
|---|---|---|
| A worktree for each agent, since a landing took a whole branch | half of 1,024 commits were merges, and the disk was full | one tree, and a landing takes the paths of its author |
| A tree of one's own for each try | 25 trees and 100 GB of builds in one evening | `cargo xtask try`, which keeps its builds and no work |
| Briefs that name a branch and a tree | five trees in one minute | an ask names the wish and never a tree |
| A leader who plans each step | the others waited for his next reply | `product` gives a wish and plans no step of it, and experts decide with those whom it touches |
| All checks before each landing | 17 agents waited seven hours in sum in one morning | the build before it, the checks after it |
| Tools that anybody changes and nobody owns | 39 changes of one program in seven hours, and no landing for 42 minutes | `dx` owns them, and is told what costs the most |
| An expert who forgets his craft at a compaction | seven of ten replies on Rust came after its skills had gone | his skills stand whole after it until he turns them off |
