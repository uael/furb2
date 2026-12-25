---
name: draft
description: Use when a change of furb cannot land at once, meets open lines of another, touches many files in one way, renames or moves folders, or waits in a clone.
---

# A change that waits beside main

A draft is a folder that holds only the files that you change, each at its path. Take one for what stays half done for long, for a file in which another has open lines, and for what cannot stand half done beside the others, such as a new type in each crate. It lands in steps that each hold. How a draft is played stands in `xtask/check/AGENTS.md`, and the line of the landings in the skill `coordinate`.

## Make and land it

- Write a text of main into it by `git show main:PATH > FILE` or `read()`, never from the output of `bash()`, to which furb adds lines of its own.
- `cargo xtask try --over <folder> -- <command>` plays it, and `await land(title, ["--over", "<folder, whole>"])` lands it, merged into main of now.
- A file that goes is deleted in the main folder, and its path named before `--over`. List a draft with `--no-renames`: a file that moved is no added one, and a kit came into main without its code.
- A file with open lines of yours in the main folder and another text in the draft is refused after the whole wait. Write the draft into the main folder, name its path, and leave it out of the draft.
- Leave out each file that is as main has it, since a landing refuses it as an older copy once main moves, and each cut that the change does not need, since it meets the open lines of others.
- A draft of another stands in `<session>/<agent>/tmp`. Name the agents whose part meets yours: a `find` over the folders of all takes minutes.

## Before its long proof

- Ask what a landing would refuse: `uv run -q --no-project -p 3.14 python -B .agents/skills/coordinate/fits.py <folder>` tells in seconds a text over its bound, lines with no room under a wall, and open lines of another at yours.
- Read his edit by `git diff`, also before you begin, since he may build the very same thing. Put a new row three unchanged lines away from it.
- What plays for minutes, such as a planted fault, goes beside the short play that lets the draft land, and not before it.

## While main moves

- When main changes your files within the hour, keep the draft as pairs of an old and a new text, and write it from `HEAD` into a new folder right before each play and the landing. The age of the folder says from which text of main yours came.
- One that holds whole texts of main keeps the `git rev-parse main:FILE` of each and refuses when one differs: else it takes back what others landed.
- After "main changed the same lines" merge each file by `git merge-file` with its text at the commit from which the draft came.

## One change in many files

- Keep a change of one kind, such as each sign by its name, as a program: pairs of old and new words that it applies to the files of `main` as they stand. It ends at one that fits no more.
- Land it in parts, the function first and then a few kits at a time.
- Right after each landing look for the old word by `git grep <word> main`: a kit that moved meanwhile can still use it, and an option that nobody knows does nothing and says nothing.

## A rename or a move across folders

- A program does it, in a landing that holds nothing else.
- First ask each expert what the move must know. They name what no search shows, such as a path that a program builds, and files that git ignores, as `.furb/wishes/list.toml`.
- Make the clean tree and its draft before `alone()`, and play the program on a clone with the open edits of all, so that the others sleep for seconds.
- That play does not show what the landing refuses. A check that reads `main` by the new path, as `git archive main <new folder>`, finds nothing there: search the checks for it.
- A file that lands as new has no older text, so each open line in it meets the whole file. Lay the open texts of the moved files aside inside of the step, put those of the draft in their place, and bring them back after the landing, also after a failed one.
- An open window reads its widgets by their path in `target/ready`, so `placed` in `land.py` leaves a link under the older name.

## In a clone

- Give it the name of its agent, `$TMPDIR/<agent>-<work>`: copies of one agent work in one folder and think of the same names.
- Merge `origin/main`: a merge from the path of the shared folder writes that path into its message, and a play at GitHub refuses it. Play first and merge last, right before the landing.
- Commit no merge before `git grep -nE '^(<<<<<<<|>>>>>>>) '` finds nothing: `git add -A` takes a file with its marks.
- A landing is one new commit, so a clone that merges main after it meets its own lines as those of another. `git reset --hard origin/main` there first, once nothing is left in it.
- One that builds on the commits of another before they land merges main, then applies `git diff $(git merge-tree --write-tree <what it had of him> main) <his one commit>`, then `git merge -s ours <his one commit>`. A plain merge of that commit meets conflicts.
- In a clone that made the same move already, a hunk whose side of main is the base with the new name keeps your side.
