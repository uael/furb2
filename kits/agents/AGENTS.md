# The kit agents: all of how agents work together

No part of how agents work together may leak into the Rust, and forks and filters are powers of a program. A session is one agent and knows no other. The host of the
daemon alone maps a name to an open file: it brings a line there, copies the file and ends it. What several agents are for stands in the kit alone,
over one verb of the engine, `talk(to, ...)`, which says the lines that any client says.

| Option | Weight | Why |
|---|---|---|
| **A verb for each intent: `start_agent` fresh, `fork` a copy, `consult` one answer, `handover` my work goes on without me** | 90 | A reader sees the powers at the names. A filter beside a fresh agent cannot be written. |
| One `start_agent(label, source, model, keep, first_programs)` | 64 | Each power hides behind a word, and half of the words fit only half of the calls. |
| `consult` with the words of both | 58 | Six words, and each new word of an agent comes twice. It takes an agent instead: `consult(bool, question, fork(keep=...))`. |
| `bare=True` for one that judges what it is sent: it reads no instructions, no list of skills and nothing that a kit says at a start, and `consult()` begins its own so. Each kit sees `me.given["bare"]`, a copy too, and a step into a folder still brings its rules | 87 | Of the 31,900 tokens before the first word of a fresh agent, 19,500 served no judge. A list of what it reads (50) must be known by who calls. For each fresh agent (35): one that works in a repository needs its rules before its first step |
| An agent that another one began rests as soon as its last ask is answered, and the setting `rest` can give it minutes. It leaves the memory of the computer and the list of a window, and a word, an ask, the end of a call or a copy finds it as it was | 91 | Nothing of it is lost, so no time is needed: 62 agents for one job each stood in one session, and most had answered long ago. To end it (30): a judge that is asked a second time is gone, and its name is never given again. One with a command, an ask or a clock of a program is in use. The first agent, one that a person began or spoke with, and one for which a kit sets `me.kept = True`, such as an expert, are there to stay |
| The setting `most` bounds how many agents that one began may owe it an answer: `consult()` waits for a place, and `start_agent()` and `fork()` are refused with the names of those that owe | 84 | Each agent counts its own, so none waits for a place that its own maker holds, and no lock is possible. A place for the whole session (72): the daemon must then know what an agent is for. A look at all agents before each one (60): two that look at once both begin. `start_agent()` that waits (40): the program that would ask the six is the one that waits |
| An agent for which nobody named a model takes each new one of the settings, from its next reply on, and never the effort max. One that got its own, at its start or by `/model`, keeps it, and so does what it begins | 88 | One that lived already stayed on the old model, and nothing said so. Each agent takes it (40): a judge on a cheap model becomes a dear one. The engine decides it (55): it knows of no other agent |
| `take()`, `latest()` and `quiet()` as ready filters | 45 | One lambda over `history` says each, and a name for it costs tokens in every agent. |

| Power of furb-land | Its place here |
|---|---|
| A fork with a filter | `fork(keep=lambda history: ...)`, or a list of names. It runs once, in the source, so its fault stands at the line that called it |
| A fork of another agent | `fork(source="reader")`: one agent reads much, and each fork of it starts from that for the price of a cached read |
| Setup turns | `first_programs=[...]`, programs that run before anybody asks. A person who calls comes first all the same. Several with the same ones are forks of the first, whose past they read from the cache: 69 fresh ones in one day each wrote 47,000 tokens anew. A hidden copy made by `start_agent()` (60) would hold files as they were minutes before, and lack what a program wrote into `$TMPDIR` or left running. A fork of one that still begins does the rest of its programs itself |
| A jump to a fresh agent | `forget(keep, text)` in place: names, asks and programs stay, so nothing has to move. `handover()` when someone else goes on |
| Names, and who made it | The name is given once in a session and never again. `agents()` gives the source and the maker |
| Answers to who asked | `ask(type, message, name)`: who waits hears the answer, or that the agent ended or cannot go on |
| An ask on another agent with another model | `start_agent(label, "haiku")`. A fork keeps the model of its source unless told |
| The past of an agent, also of one that ended | `read("agent://reader", show)` |

**A pause is a state and no question.**

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| What holds the agent | An open ask to people that holds the next reply. It outlives a restart, and each client can end it | 88. A new kind of call (55): Rust must then know it. A flag in the engine (45): a second way to stand still, of which nobody is told |
| How a window knows that it is no question | Beside the type stands `[{"state": "paused", "who", "why", "until", "wake"}]`, where `choose` puts its looks. Any kit can tell a state so | 88. The window reads the words of the text (20) |
| Who paused it, when a person did so through another agent | That agent, with `for ada:` before the reason | 80. A word that names the person (40): one agent could then say it of a person who did nothing |
| What ends it | A word of a person to that agent, with one line that says so. Another agent's word ends none | 90. `/wake` alone (55): he spoke to an agent, read no answer and had to know a command |
| What it holds beside the agent | All that this agent began: each one passes it on, and `/wake` goes the same way, also to one that was paused by itself | 84. Only what came with it goes on (70): a command carries no origin, and one act must wake all that he paused |
| A word of a person to one that is paused with others | It wakes that one alone, which says that the others stay paused | 88. All of them (30): he pauses all to talk with one |
| Who waits for one that is paused | Another agent reads so once, also when it asks later. Its end is not told, since that would be a reply for nothing | 82. Silence (0) |
| The first agent of a session | A person alone pauses it, also through another agent, whose reason then begins with `for ada:` | 85. Each agent (30): the one that he speaks with is gone by the act of a helper |
| One step | `step()` lets one reply go, and the pause stands again as soon as that one is asked | 85. After its end (60): for that time no window says that it is paused |

**What happened since a moment.** `/recap` reads the logs by `look.py` and asks no model.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Who puts it together | A program over the logs, which knows each agent, also one that rests or ended | 88. A model that reads what each agent did (40): 245 agents in four hours, and it is asked most often when a limit is reached. Each agent keeps its own summary (45): one that ended or stands still writes none |
| What stands there | What waits for him first, then 12 agents by how much they ended, each with its last task and the first sentence of the answer, then the commits. The other agents are counted | 85. Each task (20): 579 rows. The newest first (60): one small task hides the work of a night |
| Which moment | One that he names, and else the last time that he asked, so he reads only what is new | 86. Since he last spoke (70): he speaks to one agent and asks what the others did |
| One word for where things stand | The same `/recap`: his last wish and what came of it, what waits for him, all that each agent has in work, then what ended | 85. A second command `/status` (60): he has to know which of the two holds what he seeks |

- The table `call` of a log holds what is open. A question that somebody stopped has a row `stop` and none that says `done`, so a look for the end of each told 42 old questions as waiting.
- The rows of a copy begin with the past of its source, up to the one that `made` of `life` names.

A `consult` that is stopped before its agent is created still ends that agent, since nobody else knows its name. `xtask/check/apart.py` holds that no
Rust spells a verb of a kit.

**Many agents at once: asyncio alone (90).** A pipeline, a panel of judges and a race are `asyncio.gather`, `asyncio.as_completed` and a loop over `consult()`,
`start_agent()` and `fork()`. A verb for each form has 35: Sonnet wrote each form right from the text alone, and each word costs tokens in every session.
In furb-land most programs that made a chain asked one, and those with several used `gather`. `xtask/check/teach.py` holds the three forms as `pipeline`, `judges` and
`race`: each has a proof that fails before the work, and a judgment of how the log says that it went, such as that a race leaves no agent alive.
