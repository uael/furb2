---
name: coordinate
description: Use before you begin a second agent, hand work to one, change a folder that another agent owns, open a branch or a worktree, land what others wait for, or tell a person where the work stands.
---

# Many agents in one worktree

Agents are cheap. Builds, memory, merges and the patience of the person are not. So the work is cut by folder, and everything here serves one number: the time from a wish to its landing.

## Owners, and no leader

- Each folder has one owner: each crate, `text/` with `interpreter/`, the window, each group of kits, `check/`, `xtask/`, `AGENTS.md` and `.agents/skills`. He alone writes there, keeps his agent for the whole work and becomes its expert. A folder with no owner decays while all others improve: the skills of this repository did.
- Name the agent by its folder, so that `agents()` is the table of owners and no file repeats it.
- Owners talk to each other directly, and nobody passes a question on. A decision that touches several folders belongs to their owners: each weighs the options from his side, they agree on one, and one of them writes it into the skill `design`.
- The agent that talks with the person owns no folder. It passes his words on as they stand, to the one who must act and to nobody else, removes what blocks, and stays free to answer him at once.
- Judge a part with an agent that did not make it, on a real run. The owner of the part calls that judge again himself, once his repairs stand in main.

## Give a folder to an owner

```python
owner = await start_agent("furb-log", first_programs=['await skill("rust")', 'await skill("rust-io")', 'print(await read("crates/furb-log/src/lib.rs", span()))'])
work = ask(str, f"""You own crates/furb-log, and you alone write there.
What the person said, word for word: {words}
It is done when: python3 -B check/kills.py 100 holds.
Others wait for the signature of `Log::copy`: land that first.
Answer with your commit on main and what is left.""", owner)
```

- The brief holds the exact words of the person, the skills of the craft, what stands and is liked, the run that proves the work, and who waits for what. An agent that starts with less does the least.
- Look after each compaction whether the skills of the craft still stand in the past of an owner, and load them again. One lane lost those of design so, worked on for hours, and made a window that the person refused at first sight.
- Give the next item together with the end of the last one. An item that nobody was asked for is worked on by nobody, whatever a table says.
- Look that a message arrived: the agent that got it acts, or its ask is open. A tool that prints "sent" proves nothing.

## One tree

- All owners edit in the main folder, which stands on main. Commit nothing there by hand: `cargo xtask land '<title>' <path>..` takes your paths as they stand at that moment, commits these alone, builds them with no open edit of
  the others, and moves main. Many can call it at once, and you can edit on while it runs. Name each path that your change needs: the build fails on one that you forgot, and then nothing moved. What is half done stays open, and lands with nobody else.
- Never stash, reset, check out or format there, since that takes the open edits of others.
- A contract goes first. When others need a new signature in your crate, change it and its text at once, with a `todo!()` or the old behavior behind it, and they go on while you write the rest.
- A change that cannot stand half done beside the others, such as a new type that each crate uses, gets a worktree of its own, which goes with its landing. Each one costs 4 to 10 GB of build, and each day apart costs a merge: with a tree for each agent, 28 files were in conflict at once and the disk was full twice in one hour.
- Rename across folders with a program, in a commit that holds nothing else, once no other branch is open.

## What breaks the one tree

The rule of one tree stood in writing from the morning of 23 December 2026. That evening 21 trees stood beside the main folder: 15 of them were made after the rule, five in one minute, and 536 of the 1,024 commits of the work were merges. The briefs and the tools left no other way. So a cause has to go from a tool, since the rule alone did not hold.

| What drives an agent out | Shown by | What holds it |
|---|---|---|
| His brief names a branch and a tree, or the program that begins him makes them | five trees in one minute, by one author of briefs | A brief names a folder and never a branch. What begins an owner makes no tree |
| Commits at the same moment fail on `index.lock` | 8 owners with 15 commits each: 85 of 120 failed, and none with a lock around each | A landing by path makes its commit with an index of its own, one after the other. In any other repository `commit()` of the kit git waits for the index |
| An open merge stops everybody: "cannot do a partial commit during a merge" | a run | No merge in the shared tree. It takes `main` by `git merge --ff-only`, and what does not go so is settled in the tree of the landing |
| A landing takes the whole branch, with what others left half done | a run: a commit "half" of one owner came into `main` with the landing of another | `cargo xtask land '<title>' <path>..` takes these paths and nothing else |
| An open edit in the main folder stops a landing: "Your local changes would be overwritten by merge" | a run, also with the same text on both sides | A landing by path passes it. That of a branch says before its build which files are open, and moves nothing |
| A check reads the open edits of others | a run: a half-written `kits/web/agent.py` failed the quick check of who changed `kits/rex` | `trial.py HEAD -- <command>` of the skill `testing` plays what is committed |
| A half-written `text/engine.py` stops each agent that begins | a run: `SyntaxError` for each new agent and session, while the open ones went on | `target/ready/furb` reads the texts that landed with it, which stand beside it. So the session runs from there |
| A change cannot stand half done beside the others | not counted: a new type that each crate uses | A tree of its own is right here. Its owner names what ends it, and it goes with its landing |
| Nobody counts the trees | an owner of the skills had five before anybody looked | `git worktree list` at each landing: a tree with no owner and no end goes |

What is not proved: builds of several owners at once in one `target`, and a whole day of a session in one tree. The first session that does it counts the trees and the merges as above. When a second tree appears, look for the cause in the brief and in the tools before you repeat the rule.

## Land small, and at once

- One demand or one fault for each landing, 300 lines or so. The small ones stood in main six minutes after their first commit. Branches of a thousand lines and more stayed open through a night, and a third of their commits only took main in.
- A landing waits for the build and for nothing else. `cargo xtask land <branch>` lands a worktree, and refuses while the main folder holds an open edit in one of its files. The checks run on main after it, and a fault goes to the owner of the folder that broke. When each of 17 agents proved the whole before each landing, they waited seven hours in sum.
- The owner of a crate or a kit tests it alone, at any time. One agent alone plays the checks of the whole.
- Nothing starts those checks by itself. That agent runs `cargo xtask land --after` each time that main moves, and `--after --long` beside it in a loop of its own, since a long round takes many
  minutes. Each fault comes with what changed since the check last held: send it to the owner of that, and look for the cause yourself when several owners share it.
- When branches meet in the same files, name one agent who settles that merge, and tell the others. Land it the moment that it builds, and take nothing more into it before.
- Before you hold or stop a job, name who waits for its end.

## Keep the machine

- Bound what is heavy, and never the number of agents: one place for each build or long check, for all agents together, and one job of several GB at a time. Look at the free disk and the memory before a build.
- The window, the kits and the texts need no build. They run on the newest program that landed, so no owner of them ever waits for a place. `target/ready/furb` alone reads the texts that landed with it, and `FURB_ROOT=$PWD target/ready/furb` those that you edit.
- End what you started, and remove the build of a tree that rests.

## Say where it stands

- One list holds each demand in the words of the person, its state, the run that shows it and what it lacks. Only a run through what a person uses changes a state. An exit 0 proves nothing until you have read the output, and a check that fails can be wrong itself: of 31 that failed in one sweep, 18 asked for names that were gone.
- Answer a person first and with what is true now: what he asked, then each part that is in work, then what is left. Take a doubt of his for a fault, and look before you defend.
- An order of his to do something now goes before all queued work.

## Change the way of work

After each round, look where the time went: waits for a place, merges, replies that did nothing, checks that ran twice. Remove the largest with code, not with a rule. These forms were tried and gave way:

| Tried | What it cost | Now |
|---|---|---|
| A leader who plans each step | each question passed through him, and the others waited for his next reply | owners decide, and he passes on the words of the person |
| A worktree for each agent | merges of 28 files, a full disk | one tree, cut by folder |
| All checks before each landing | seven hours of waits in a morning | the build before it, the checks after it |
| One builder for everybody | nobody could try his own folder | each his own folder, one agent the whole |
| A wall of lines that everyone cuts for | correct code went | a wall for what is dead, stands twice or is wrong |

## Hand over

Begin nothing new. Land what holds and write what you cut into the list. Put what the next owner must know into a check, a contract or a skill, since he has nothing of your past. Remove your processes, branch and worktree. The prompt of the next session is short: the goal, the words that bind it, where the list stands, and the first thing to do.
