# The kit agents: all of how agents work together

No part of how agents work together may leak into the Rust, and forks and filters are powers of a program. A session is one agent and knows no other. The host of the
daemon alone maps a name to an open file: it brings a line there, copies the file and ends it. What several agents are for stands in the kit alone,
over one verb of the engine, `talk(to, ...)`, which says the lines that any client says.

| Option | Weight | Why |
|---|---|---|
| **A verb for each intent: `start_agent` fresh, `fork` a copy, `consult` one answer, `handover` my work goes on without me** | 90 | A reader sees the powers at the names. A filter beside a fresh agent cannot be written. |
| One `start_agent(label, source, model, keep, first_programs)` | 64 | Each power hides behind a word, and half of the words fit only half of the calls. |
| `bare=True` for one that judges what it is sent: no instructions, no skills and nothing that a kit says at a start, and `consult()` begins its own so. Each kit sees `me.given["bare"]` | 87 | Of the 31,900 tokens before the first word of a fresh agent, 19,500 served no judge. For each fresh agent (35): one that works in a repository needs its rules |
| An agent that another one began rests as soon as its last ask is answered, or after the minutes of the setting `rest`. It leaves the memory and the list of a window, and a word, an ask, the end of a call or a copy finds it as it was | 91 | To end it (30): a judge that is asked a second time is gone. The first agent, one that a person began or spoke with, and one with `me.kept = True`, such as an expert, stay |
| The setting `most` bounds how many agents that one began may owe it an answer: `consult()` waits for a place, and `start_agent()` and `fork()` are refused with the names of those that owe | 84 | Each agent counts its own, so no lock is possible. A place for the whole session (72): the daemon must then know what an agent is for |
| The setting `deep`, 5, bounds how many agents stand one below the other: each carries its number from its birth, also under another name, and `start_agent()`, `fork()` and `consult()` refuse past it. What a person begins stands at the top | 88. `most` alone (0): a chain in which each begins the next came to 428 agents in 16 minutes. A bound on all agents of a session (45): it refuses wide and honest work. A question to a person (30): nobody is there at night |
| An agent for which nobody named a model takes each new one of the settings from its next reply on, and never the effort max. One that got its own keeps it, and so does what it begins | 88 | Each agent takes it (40): a judge on a cheap model becomes a dear one |
| `take()`, `latest()` and `quiet()` as ready filters | 45 | One lambda over `history` says each, and a name for it costs tokens in every agent. |

| Power of furb-land | Its place here |
|---|---|
| A fork with a filter | `fork(keep=lambda history: ...)`, or a list of names. It runs once, in the source, so its fault stands at the line that called it |
| A fork of another agent | `fork(source="reader")`: one agent reads much, and each fork of it starts from that for the price of a cached read |
| Setup turns | `first_programs=[...]`, programs that run behind those of `_START`, with which each agent begins, and before anybody asks. A person who calls comes before these. Several with the same ones are forks of the first, whose past they read from the cache: 69 fresh ones in one day each wrote 47,000 tokens anew |
| A jump to a fresh agent | `forget(keep, text)` in place: names, asks and programs stay, so nothing has to move. `handover()` when someone else goes on |
| Names, and who made it | The name is given once in a session and never again. `agents()` gives the source and the maker |
| Answers to who asked | `ask(type, message, name)`: who waits hears the answer, or that the agent ended or cannot go on |
| An ask on another agent with another model | `start_agent(label, "cheap")`. A fork keeps the model of its source unless told |
| The past of an agent, also of one that ended | `read("agent://reader", show)` |

**A pause is a state and no question.**

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| What holds the agent | An open ask to people that holds the next reply. It outlives a restart, and each client can end it | 88. A new kind of call (55): Rust must then know it. A flag in the engine (45): a second way to stand still, of which nobody is told |
| How a window knows that it is no question | Beside the type stands `[{"state": "paused", "who", "why", "until", "wake"}]`. Any kit can tell a state so | 88 |
| Who paused it, when a person did so through another agent | That agent, with `for ada:` before the reason | 80. A word that names the person (40): one agent could then say it of a person who did nothing |
| What ends it | A word of a person to that agent, with one line that says so. Another agent's word ends none | 90. `/resume` alone (55): he had to know a command |
| What it holds beside the agent | All that this agent began, and `/resume` goes the same way, also to one that was paused by itself | 84. Only what came with it goes on (70): one act must wake all that he paused |
| A word of a person to one that is paused with others | It wakes that one alone, which says that the others stay paused | 88. All of them (30): he pauses all to talk with one |
| Who waits for one that is paused | Another agent reads so once, also when it asks later. Its end is not told, since that would be a reply for nothing | 82. Silence (0) |
| The first agent of a session | A person alone pauses it, also through another agent, whose reason then begins with `for ada:` | 85. Each agent (30): the one that he speaks with is gone by the act of a helper |
| One step | `step()` lets one reply go, and the pause stands again as soon as that one is asked | 85. After its end (60): for that time no window says that it is paused |

**What happened since a moment.** `/recap` reads the logs by `look.py` and asks no model.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Who puts it together | A program over the logs, which knows each agent, also one that rests or ended | 88. A model that reads what each did (40): it is asked most often when a limit is reached. Each agent keeps its own summary (45): one that stands still writes none |
| What stands there | What waits for him first, then 12 agents by how much they ended, each with its last task and the first sentence of the answer, then the commits | 85. Each task (20): 579 rows. The newest first (60): one small task hides the work of a night |
| Which moment | One that he names, and else the last time that he asked, so he reads only what is new | 86. Since he last spoke (70): he speaks to one agent and asks what the others did |
| One word for where things stand | The same `/recap`: his last wish and what came of it, what waits for him, what each agent has in work, then what ended | 85. A second command (60): he has to know which of the two holds what he seeks |
| Whether the session can be closed | The last row of `/recap` says yes, or what is still open: commands of agents, tasks with no answer, questions, files not committed, commits since its birth that no remote has, and worktrees that it made | 86. A command of its own (62): he has to know one more, and each part of it stands in the recap already. A question to the model (35): it forgets the commits of another branch |
| Who has a piece of work | `/recap red door`: words that are no moment seek it in each session, in work, done and said, with who and since when | 86. A word `about=` (60): a command takes one word behind a `=`, and he has to know it. Another command (55) |
| When the row of an agent says `no result 48m` | After 20 minutes of work with no change, answer, word to a person or landing in its log. `look.py` is asked once a minute, and only while one works for so long | 85. What the window itself saw (45): it holds the past of the agent of the page alone, so each other one seemed to give nothing |

- The table `call` of a log holds what is open. A question that somebody stopped has a row `stop` and none that says `done`, so a look for the end of each told 42 old questions as waiting.
- The rows of a copy begin with the past of its source, up to the one that `made` of `life` names.

**A question aside, `/btw`.** A copy of the agent answers the person and ends, and the agent goes on (88). The agent answers it itself between two steps (40): the talk then holds it for good, and it can turn the work. A copy that stays for a second question (70): each one is one more row in his list, and `/fork` gives him one that stays. The question leaves the inbox of the agent before the copy is made, and what it brought is taken out again once he was told.

A `consult` that is stopped before its agent is created still ends that agent, since nobody else knows its name. `xtask/check/apart.py` holds that no
Rust spells a verb of a kit.

**Many agents at once: asyncio alone (90).** A pipeline, a panel of judges and a race are `asyncio.gather`, `asyncio.as_completed` and a loop over `consult()`,
`start_agent()` and `fork()`. A verb for each form has 35: Sonnet wrote each form right from the text alone, and each word costs tokens in every session.
In furb-land most programs that made a chain asked one, and those with several used `gather`. `xtask/check/teach.py` holds the three forms as `pipeline`, `judges` and
`race`: each has a proof that fails before the work, and a judgment of how the log says that it went, such as that a race leaves no agent alive.
