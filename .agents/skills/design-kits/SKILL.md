---
name: design-kits
description: Use before you change or judge what a kit is or may do, how kits meet, turn on or off, or what of another harness furb should have.
---
# Decisions: the core and its kits

How a decision is taken stands in `design`.

## The core and its kits

The core holds programs, calls, asks, first programs, the room and who speaks next. Agents, compaction, memory, skills, each
provider and each view are kits, and they use the same door as the kit of a stranger. The core answers an ask with no kit loaded.

The core names none of them and works without any. A kit is a folder that holds all that it brings, and a built-in kit is no other thing:

| File | What it holds |
|---|---|
| `agent.py` | Its code in the Python of each agent, which is also what a model reads of it |
| `window.py` | Its widgets of the window |
| `skills/` | The texts that a model loads when a task needs them |
| a program | What answers its calls outside, such as a provider of models |
| `kit.toml` | What it is for, its program and its settings with their defaults |
| `check.py` | Its laws over random orders of events, with the faults that they must see |

No door of the core is made for one kit. A kit that needs files asks for files, and one that needs another agent asks for an agent.

A skill can bring code too. Its frontmatter names a file of its folder under `metadata`, as `furb: code.py`, and reading the skill on an
agent runs that code there from then on (86, against 60 for a skill that may only name a kit, which a person must install first). The list
of skills marks such a skill, so nobody loads code without seeing it. Other programs that read skills should pass over `metadata`.

## Kits that know each other

A kit can do something else while another kit runs, and that one can be turned off at any moment.

| Option | Weight | Why |
|---|---|---|
| **A kit asks at the moment of use, as `if "mcp" in kits:`, and reaches the other as `kits["mcp"].verb`** | 90 | Nothing is stored, so nothing is stale when the other goes, comes back or changes. |
| A kit hears when another one comes or goes | 74 | Needed only for what stands for long, such as a widget of the window. It comes beside the first, as the event `kit`. |
| `kit.toml` names what a kit needs, and both go together | 45 | One kit of 40 used it, for some 70 lines of Rust. Who needs another takes it at the moment of use, by `await kit("agents")`, which says who turned it off. |
| A kit takes a verb of the other when it loads | 12 | It goes on calling a kit that is off. |

What turning a kit off does, in one step:

- Its hooks, its verbs and its widgets of the window go. Its programs and its calls are stopped by name, as `stop()` does.
- What it kept in `me` stays under its name, so it finds that again when it comes back.
- Each agent is told in its next turn which verbs are gone. What it read stays in its past.
- A kit that uses it stays on, and what of it needs the other is refused with that reason.
- When two kits answer the same call, the order of the settings decides, and turning one off gives the call to the next.

The random orders turn kits on and off in the middle of each walk: every law of the core and of each kit that is on still holds.

`kits.<name>.on` is a setting like any other, so the file, the window, a command and an agent turn a kit on and off by one way. A kit that a
person turned off stays off, also when another one asks for it. A provider of models
answers only while its kit is on.

**A kit of a release goes on working.** `xtask/check/older.py` puts the kits of each tag `v*` one by one among those of now and plays the scenes that came with each on the engine of now (85). Before the first release it plays those of now, and `older.py REVISION` those of any commit: kits of nine hours and 500 commits before lost 3 of 115 scenes, each by what the scene itself took from the inside of another kit. A version of the interface that a kit names (40): the old one then has to live beside the new one for ever. A promise with no check (0): nobody knows when it is broken. The windows of older kits are not played by it.

## What comes from elsewhere

Each kit here reaches out by a command of its own program, so the core got no door for any of them, and `furb://kits/<name>` shows all of it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| The web and images | `page()` and `search_web()` give a `Text` with its shows, and `view_image()` an image in the next turn. All are off until asked for | 85. In the core (30): each agent reads them at its start |
| Other agents | `acp/<agent>` is a model, and `kits/acp/editor.py` lets an editor drive a session | 86 |

What other harnesses have, by the lists of pages of Claude Code and Codex, and what stands here. The weight is of building what lacks.

| They have | Here | Weight |
|---|---|---|
| Work on a schedule, such as `/loop` | The kit `schedule`: `/schedule every=weekdays at=09:00 Read the new issues`. What needs no model is a def, which costs none | done |
| `/goal`, which goes on until a judge says that it is met | The kit `wishes`: `/goal cargo test` goes on until that command ends well, and no model judges it | done |
| A plan mode, in which nothing is changed before a person agrees | The kit `plan`: ctrl+t or `/plan`, and the agent thinks and answers alone until he takes it back. No command runs either, and it says what it would do in its answer, so no form of a plan has to be filled in | done |
| Errors of a language server after an edit | A command of the project, which the agent runs | 45 |
| Import of what another harness holds | Skills, `CLAUDE.md` and the servers of MCP are read where they stand. Commands and settings are not | 40 |
| A library | One file of `clients/` for Python, TypeScript or Rust, which runs `furb` and links nothing. `furb say` in a script, or ACP from any other language through `kits/acp/editor.py` | done |
| A browser, or the whole screen | A server of MCP, such as chrome-devtools | 20. A kit of our own would say the same again |
| Bots on pull requests, and machines in a cloud | Nothing: they are services of a company | 15 |

No check shows a finished sign-in, since only a person can sign in: `kits/mcp/try.py` and `kits/codex/try.py` play it on stand-ins.

## What proved false

- **A kit can remember what the model has read.** Random orders broke it three times: after a copy, after a compaction, and when a change was told and its base was gone. `stand()` of the engine now looks at the turns themselves, for each kit.
- **What a kit says of its verbs is read once.** A compaction took it, so an agent that had loaded a kit no longer knew its verbs, and a change of what they take was told to nobody. It now stays, by `stand()`.
- **The core can have a door for each built-in kit.** It had a call for memory, one for skills and one for compaction, so it knew all three. Those doors are gone: files, an agent and `forget()` serve any kit. `xtask/check/apart.py` holds it.
- **A copy can cancel the programs that it took from its source.** A cancel runs their `finally`, so the cleanup ran twice, and what the collector of Python found ran too. A copy now holds them for ever, and no wake reaches them.
- **A kit that is off ends when its hooks are gone.** Its programs still ran and its calls still came home to nobody. It now ends each of them by name, and the random orders hold it with a planted fault.
- **A text that still stands in what a model reads stands there with its changes.** The rules of a folder stood whole, their change waited to be read, and a copy of the agent lost it: the copy took the new rules for known. A compaction can take the base and leave the change. The engine now holds which part of the past gave each text, and trusts one only while that part stands.
- **No text of a kit is longer than a turn takes.** All that came into a turn was cut at 40,000 characters, so an agent file or a skill longer than that lost its middle, and a skill of 85,000 more than half. A text that stays is now whole.
- **A path of an agent counts from where it works.** Once `me.cwd` was another folder, the agent files of the first one were looked for below the second, and none was found. These kits now give each path from the folder of the session.
- **A task that a kit runs outlives a step back of its agent.** `files`, `read` and `config` of a kit are asked again, and each other call of it is dropped with the hook that awaited it. A skill that a message named was lost so while the machine was asked for its plugins. A kit now keeps what it still owes in `me`, and takes it up on `back`.
- **A write waits until its agent has read each change of an agent file.** An owner that kept a ledger in its folder changed that file itself, so each later write was refused. Only a file of which it read nothing holds a write.
- **A kit can follow a call by `add_done_callback`.** Each callback on a call counts as a program that awaits it, so a stop left the question open and told its end to nobody. A kit that must not count as one wraps `made` and `cancel` instead, as `choose` does.
- **The words of `consult()` were enough for a race of models.** Sonnet found no way there to name a model, made its agents by hand and left all three alive when the race was won. The text now gives `start_agent("judge", "haiku")` as who answers, and each run since ended its agents.
