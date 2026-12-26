---
name: draft
description: Use when a change of furb cannot be committed at once, meets open lines of another, touches many files in one way, or renames or moves files.
---

# A change beside the open work of others

All work in one folder, so what you change is open for all at once, and a half edit of yours stops their builds. This is for what stays half done for long, for a file in which another has open lines, for one change in many files, and for what cannot stand half done beside the others, such as a new type in each crate. It goes in by steps that each hold.

## A file in which another has open lines

- `python3 -B .agents/skills/draft/commit.py 'TITLE' PATH PATH:FROM-TO ..` commits the open changes that touch these lines, as they stand now, and leaves his open. `git commit -- PATH` would take his along. It has an index of its own, so it waits for nobody.
- Read his edit by `git diff`, also before you begin, since he may build the very same thing. Put a new row three unchanged lines away from it.
- Look for the other half of his change before you commit beside it: a key that he renamed in a list broke the program that reads it, until its line went in too.
- Leave out each cut that the change does not need, since it meets the open lines of others.

## Before its long proof

- Ask what the hook would refuse: `uv run -q check/bounds.py` tells in seconds what each part holds beside its bound, with the files that are open.
- `python3 -B .agents/skills/testing/trial.py PATH .. -- COMMAND` plays it on the last commit with these files alone.
- What plays for minutes, such as a planted fault, goes beside the short play that lets the change go in, and not before it.

## What waits for long

- Keep it in `$TMPDIR`, and not open in the tree, as pairs of an old and a new text. Write it from `git show HEAD:PATH` right before each play and the commit: a replace on the text of now needs no merge, and says by itself which pair no longer fits.
- One that holds whole texts keeps the `git rev-parse HEAD:FILE` of each and refuses when one differs: else it takes back what others committed.
- When both changed the same lines, merge each file by `git merge-file -p MINE BASE THEIRS`, with its text at the commit from which yours came as BASE. Commit nothing before `git grep -nE '^(<<<<<<<|>>>>>>>) '` finds nothing: `git add -A` takes a file with its marks.

## One change in many files

- Keep a change of one kind, such as each sign by its name, as a program: pairs of old and new words that it applies to the files as they stand. It ends at one that fits no more.
- Commit it in parts, the function first and then a few kits at a time.
- Right after each part look for the old word by `git grep WORD`, in the kits outside too, by `git -C ../furb-NAME grep WORD`: one that changed meanwhile can still use it, and an option that nobody knows does nothing and says nothing.

## A rename or a move across folders

- A program does it, in a commit that holds nothing else.
- First ask each owner what the move must know. They name what no search shows, such as a path that a program builds, and files that git ignores.
- Play it on a copy with the open edits of all, by `trial.py` with no path. Then ask those who have open lines in these files to commit them or to wait for your word, so that they wait for seconds: `git mv` carries their open lines along, and your commit by path would take them.
- That play does not show what the hook refuses: `check/bounds.py` counts a file where it lands, and one that fits no part takes from the reserve.
- List what moved with `git diff --no-renames --name-status`: a file that moved is no added one, and a kit was once committed without its code.
