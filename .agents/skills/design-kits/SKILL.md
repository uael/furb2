---
name: design-kits
description: Use before you change or judge what a kit is or may do, how kits meet, turn on or off, how one agent starts, copies or asks another, or how a kit, a server of MCP or another agent comes in from elsewhere.
---
# Decisions: the core and its kits

The core names no kit and works without any. How a decision is taken stands in `design`, and each kit for a person has its own in `design-feature-kits`.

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

### Agents, all of them in the kit `agents`

No part of how agents work together may leak into the Rust, and forks and filters are powers of a program. A session is one agent and knows no other. The host of the
daemon alone maps a name to an open file: it brings a line there, copies the file and ends it. What several agents are for stands in the kit alone,
over one verb of the engine, `talk(to, ...)`, which says the lines that any client says.

| Option | Weight | Why |
|---|---|---|
| **A verb for each intent: `start_agent` fresh, `fork` a copy, `consult` one answer, `handover` my work goes on without me** | 90 | A reader sees the powers at the names. A filter beside a fresh agent cannot be written. |
| One `start_agent(label, source, model, keep, first_programs)` | 64 | Each power hides behind a word, and half of the words fit only half of the calls. |
| `consult` with the words of both | 58 | Six words, and each new word of an agent comes twice. It takes an agent instead: `consult(bool, question, fork(keep=...))`. |
| `take()`, `latest()` and `quiet()` as ready filters | 45 | One lambda over `history` says each, and a name for it costs tokens in every agent. |

| Power of furb-land | Its place here |
|---|---|
| A fork with a filter | `fork(keep=lambda history: ...)`, or a list of names. It runs once, in the source, so its fault stands at the line that called it |
| A fork of another agent | `fork(source="reader")`: one agent reads much, and each fork of it starts from that for the price of a cached read |
| Setup turns | `first_programs=[...]`, programs that run before anybody asks. A person who calls comes first all the same |
| A jump to a fresh agent | `forget(keep, text)` in place: names, asks and programs stay, so nothing has to move. `handover()` when someone else goes on |
| Names, and who made it | The name is given once in a session and never again. `agents()` gives the source and the maker |
| Answers to who asked | `ask(type, message, name)`: who waits hears the answer, or that the agent ended or cannot go on |
| An ask on another agent with another model | `start_agent(label, "haiku")`. A fork keeps the model of its source unless told |
| The past of an agent, also of one that ended | `read("agent:reader", show)` |

A `consult` that is stopped before its agent is created still ends that agent, since nobody else knows its name. `check/apart.py` holds that no
Rust spells a verb of a kit.

**Many agents at once: asyncio alone (90).** A pipeline, a panel of judges and a race are `asyncio.gather`, `asyncio.as_completed` and a loop over `consult()`,
`start_agent()` and `fork()`. A verb for each form has 35: Sonnet wrote each form right from the text alone, and each word costs tokens in every session.
In furb-land most programs that made a chain asked one, and those with several used `gather`. `check/teach.py` holds the three forms as `pipeline`, `judges` and
`race`: each has a proof that fails before the work, and a judgment of how the log says that it went, such as that a race leaves no agent alive.

## Kits that know each other

A kit can do something else while another kit runs, and that one can be turned off at any moment.

| Option | Weight | Why |
|---|---|---|
| **A kit asks at the moment of use, as `if "mcp" in kits:`, and reaches the other as `kits["mcp"].verb`** | 90 | Nothing is stored, so nothing is stale when the other goes, comes back or changes. |
| A kit hears when another one comes or goes | 74 | Needed only for what stands for long, such as a widget of the window. It comes beside the first, as the event `kit`. |
| `kit.toml` names what a kit needs, and both go together | 72 | Right for a kit that is nothing without the other. It comes beside the first, as `needs`. |
| A kit takes a verb of the other when it loads | 12 | It goes on calling a kit that is off. |

What turning a kit off does, in one step:

- Its hooks, its verbs and its widgets of the window go. Its programs and its calls are stopped by name, as `stop()` does.
- What it kept in `me` stays under its name, so it finds that again when it comes back.
- Each agent is told in its next turn which verbs are gone. What it read stays in its past.
- A kit that needs it goes too, and the person sees that list before he says yes.
- When two kits answer the same call, the order of the settings decides, and turning one off gives the call to the next.

The random orders turn kits on and off in the middle of each walk: every law of the core and of each kit that is on still holds.

`kits.<name>.on` is a setting like any other, so the file, the window, a command and an agent turn a kit on and off by one way. A kit that a
person turned off stays off, also when another one needs it: that other one then goes too, and `furb config` says why. A provider of models
answers only while its kit is on.

## What comes from elsewhere

Each kit here reaches out by a command of its own program, so the core got no door for any of them, and `furb:kits/<name>` shows all of it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| A kit of a stranger | `/install owner/repo` clones its repository into the home of furb, links its folder into `kits/` and turns it on in the open session | 90. A copy of the folder (55): nobody can say which commit runs, or what you changed in it. A registry (30): one more service, for what git does |
| Its version | The commit of the clone runs until `/upgrade`, and a version that you named stays | 92. The newest at each start (15): code that nobody asked for runs with your rights |
| Your change in a clone | `/upgrade` leaves it alone and says so, and `/uninstall` keeps the clone | 95. Throw it away (0) |
| The name of a kit that comes with furb | The installed one takes its place, and `/install` says so | 82. Refuse it (50): a stranger could then not replace what is built in |
| Trust | `/install` says that the program of the kit runs with your rights. A sandbox for it waits, as the skill `design` says of what stays out | 75 |
| Tools of MCP | `await mcp("name")` gives a server whose tools are functions, and an agent reads what they take when it asks | 90. Each tool in the text of each agent (20): thousands of tokens before the first word |
| Servers that an editor names | `kits/acp/editor.py` gives them to kits/mcp for the agent of that session and its copies. They stand in a file of the session that only you can read, and the first reply waits up to 30 s for them and reads how many tools each has | 90. In the setting of the project (30): each other agent gets them, and the log holds their secrets. No wait (45): the first reply does not know them. Their tools in full (20), as for all of MCP |
| Servers of the plugins of Claude Code | Those of each plugin that is on, by the same files that Claude Code reads, with what a project turns on or off for itself. They come last, so a name of yours is never taken | 88. A setting that names them again (50): each update moves the folder of a plugin |
| A sign-in to a server | `mcp(name, sign_in=True)`, or `/mcp name sign_in=yes`, opens the browser of a person. furb registers there, keeps the token in a file that he alone can read, and makes the next one itself | 88. `npx mcp-remote` as the command (60): it wants Node, and a table for each server. The browser at the first refusal (35): an agent opens pages while nobody looks |
| A pane of Rex | The kit `rex`, off by default: `pane(command)` runs one beside the window for a person to see and use, `p.screen()`, `p.type()` and `p.ended()` drive it, and `reveal(file)` opens a file where the person sits. It calls the command `rex` | 86. The skill of Rex alone (60): each agent learns its words again, and reads that a pane is gone as a command that ended with 3. A copy of an agent in each pane, as the adapter of Pi (40): the window of furb shows them all |
| The web and images | `page()` and `web()` give a `Text` with its shows, and `see()` an image in the next turn. All are off until asked for | 85. In the core (30): each agent reads them at its start |
| Other agents | `acp/<agent>` is a model, and `kits/acp/editor.py` lets an editor drive a session | 86 |

What other harnesses have, by the lists of pages of Claude Code and Codex, and what stands here. The weight is of building what lacks.

| They have | Here | Weight |
|---|---|---|
| Work on a schedule, such as `/loop` | Nothing: an agent rests until somebody writes or a call ends | 74, as a kit |
| `/goal`, which goes on until a judge says that it is met | `prove(wish, command)` ends a wish by a command, but nothing asks again after a proof that failed | 60, in the kit wishes |
| Errors of a language server after an edit | A command of the project, which the agent runs | 45 |
| Import of what another harness holds | Skills, `CLAUDE.md` and the servers of MCP are read where they stand. Commands and settings are not | 40 |
| A library | `furb say` in a script, or ACP from any language through `kits/acp/editor.py` | 34 |
| A browser, or the whole screen | A server of MCP, such as chrome-devtools | 20. A kit of our own would say the same again |
| Bots on pull requests, and machines in a cloud | Nothing: they are services of a company | 15 |

No check shows a finished sign-in to a server of MCP, nor the models of ChatGPT on a real account, since only a person can sign in. `kits/mcp/try.py`
and `kits/codex/try.py` play both on stand-ins. The server of figma answers 403 to a program that it does not know.

## What proved false

Each was believed, and a run or a question showed it false.

- **A kit can remember what the model has read.** Random orders broke it three times: after a copy, after a compaction, and when a change was told and its base was gone. The kit now looks at the turns themselves before it trusts what it holds.
- **The core can have a door for each built-in kit.** It had a call for memory, one for skills and one for compaction, so it knew all three. Those doors are gone: files, an agent and `forget()` serve any kit. `check/apart.py` holds it.
- **A copy can cancel the programs that it took from its source.** A cancel runs their `finally`, so the cleanup ran twice, and what the collector of Python found ran too. A copy now holds them for ever, and no wake reaches them.
- **A kit that is off ends when its hooks are gone.** Its programs still ran and its calls still came home to nobody. It now ends each of them by name, and the random orders hold it with a planted fault.
- **A text that still stands in what a model reads stands there with its changes.** The rules of a folder stood whole, their change waited to be read, and a copy of the agent lost it: the copy took the new rules for known. A compaction can take the base and leave the change. `kits/memory` now holds which part of the past gave each text, and trusts one only while that part stands.
- **A kit can follow a call by `add_done_callback`.** Each callback on a call counts as a program that awaits it, so a stop left the question open and told its end to nobody. A kit that must not count as one wraps `made` and `cancel` instead, as `choose` does.
- **The words of `consult()` were enough for a race of models.** Sonnet found no way there to name a model, made its agents by hand and left all three alive when the race was won. The text now gives `start_agent("judge", "haiku")` as who answers, and each run since ended its agents.
