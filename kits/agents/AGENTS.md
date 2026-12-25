# The kit agents: all of how agents work together

No part of how agents work together leaks into the Rust: a session is one agent and knows no other, and `xtask/check/apart.py` holds that no Rust spells a verb of a kit. The host of the daemon alone maps a name to an open file: it brings a line there, copies the file and ends it. This kit stands on one verb of the engine, `talk(to, ...)`, which says the lines that any client says.

## Who begins, rests and ends

| Decision | Weight, and the strongest other |
|---|---|
| A verb for each intent: `start_agent` fresh, `fork` a copy, `consult` one answer, `handover` my work goes on without me | 90. One `start_agent(label, source, model, keep, first_programs)` (64): half of the words fit only half of the calls |
| Each agent reads `start_agent`, `fork` and `consult` alone. `models`, `handover`, `pause` and `resume` stand below the line of `agent.py`, as verbs and commands: a start prints who can answer | 80. All seven in the text (50): 167 tokens of each reply for what few agents do |
| Ready filters such as `take()` or `quiet()` are none: one lambda over `history` says each | 88. A name for each (45): tokens in every agent |
| Many at once is asyncio alone: a pipeline, a panel and a race are `gather`, `as_completed` and a loop over `consult()`, `start_agent()` and `fork()` | 90. A verb for each form (35): Sonnet wrote each right from the text. `xtask/check/teach.py` holds `pipeline`, `judges` and `race` |
| `bare=True` for a judge: no instructions, no skills, nothing that a kit says at a start. Each kit sees `me.given["bare"]` | 87. For each fresh agent (35): one that works in a repository needs its rules |
| Agents that begin with the same `first_programs` are forks of the first, whose past they read from the cache | 88. Each fresh (30): 69 in one day each wrote 47,000 tokens anew |
| One that another agent began rests once its last ask is answered, or after the minutes of `rest`. A word, an ask, the end of a call or a copy finds it as it was. The first agent, one that a person began or spoke with, and one with `me.kept = True` stay | 91. To end it (30): a judge that is asked again is gone |
| `most` bounds how many agents that one began may owe it an answer: `consult()` waits for a place, the others are refused with the names of those that owe | 84. A place for the whole session (72): the daemon must then know what an agent is for |
| `deep` bounds how many stand one below the other. What a person begins stands at the top | 88. `most` alone (0): a chain came to 428 agents in 16 minutes |
| An agent for which nobody named a model takes each new one of the settings from its next reply on, and never the effort max | 88. Each agent (40): a judge on a cheap model becomes a dear one |

A filter of `fork(keep=..)` runs once, in the source, so its fault stands at the line that called it. A `consult` that is stopped before its agent exists still ends that agent, since nobody else knows its name.

## A pause is a state and no question

| Decision | Weight, and the strongest other |
|---|---|
| An open ask to people holds the next reply, with `[{"state": "paused", "who", "why", "until", "wake"}]` beside its type. Any kit can tell a state so | 88. A flag in the engine (45): a second way to stand still, of which nobody is told |
| A person who paused it through another agent stands as `for ada:` before the reason of that agent. The first agent of a session is paused by a person alone | 85. A word that names the person (40): an agent could say it of one who did nothing |
| A word of a person ends it, for that agent alone, which says that the others stay paused. The word of another agent ends none | 90. `/resume` alone (55): he had to know a command |
| It holds all that this agent began, and `/resume` goes the same way | 84. Only what came with it goes on (70): one act must wake all that he paused |
| What runs goes on through a pause, and only the next reply is held | 86. To stop it and begin it again at the end (30): a command that sends or deletes would do so twice, and only its agent knows which may. `stop()` ends one |
| Who waits for a paused one reads so with the next thing that it is asked, and who asks it later reads so at once. Its end is told to nobody | 86. Each at once (50): the key of a person cost a reply of each one that waited. Silence (0) |
| `step()` lets one reply go, and the pause stands again as soon as that one is asked | 85. After its end (60): no window says meanwhile that it is paused |

## What a person asks

| Decision | Weight, and the strongest other |
|---|---|
| `/recap` is a program over the logs, `look.py`, with no model: what waits for him, his last wish, what is in work, what ended with 12 agents at most, the commits. Without a moment it begins at the last time that he asked | 88. A model that reads what each did (40): it is asked most often when a limit is reached |
| Its last row says whether the session can be closed, or what is still open | 86. A command of its own (62): he has to know one more |
| `/recap red door`: words that are no moment seek who has that work, in each session | 86. A word `about=` (60) |
| A row says `no news 48m` after 20 minutes of work with no change, answer, word to a person or landing in its log | 85. What the window itself saw (45): it holds the past of one agent. `no result` (40): a person could not tell it from a failure |
| `/btw`: a copy answers and ends, the agent goes on, and nothing of it stays in the past | 88. The agent answers between two steps (40): it can turn the work |
| What an agent is for, as the opened list, its tip and ctrl+p say it (`begun` of `look.py`): the first sentence of its first task that no other agent was given too, without who it is. The row of one that works or waits says what it does now, and its time alone where that has no room, since a bright name with nothing beside it tells no work. An expert is there for the paths that it owns | 88. The first sentence (45): of 14 agents of a real session four read `You go on with the work of the session of that name` and five the same quote of a person. A word that who begins one must write (55): those that stand have none |

- `look.py` is asked while a machine is busy: no query goes over all rows of a log, whose one index beside its rows is `kind`, and what asks git goes side by side. One `min(at)` took a minute on a long session.
- The table `call` of a log holds what is open. A question that somebody stopped has a row `stop` and none that says `done`.
- The rows of a copy begin with the past of its source, up to the one that `made` of `life` names.
- After a change of a verb here play `kit.py` of each kit that calls it, by `git grep -l 'kits\["agents"\]' kits`: `agents()` broke on the stand-in of another one. After a new key in `given` play the scenes of all kits by `xtask/check/orders.py 1 7`, at GitHub above a load of 100: that of the voice compares all of it.
- A look at all agents brings 1 kB for each that ever was, into the log too: one before each try to rest made 28 MB.

## A long wait, a limit and the graph

- `_watch` keeps one timer in `me.watch`, and `_next` says for what: a wait, a command that holds an agent, a model that is open again. One more reason to wake is one more row there, since a second timer asks a second time. An agent of an older build keeps its timer under the same name, so it has one after a landing too.
- `/graph` keeps its place and its chosen card in `state("graph")`, a name that outlives a restart. ctrl+z and `p` in the graph go by one `paused(agent)` and one `pauses(agent)` of `window.py`.
