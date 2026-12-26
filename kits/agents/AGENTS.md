# The kit agents: all of how agents work together

No part of how agents work together leaks into the Rust: a session is one agent and knows no other. The daemon alone maps a name to an open file: it brings a line there, copies the file and ends it. This kit stands on one call, `call("furb", {"do": .., "in": name})`, which says the lines that any client says.

## Who begins, rests and ends

| Decision | Weight, and the strongest other |
|---|---|
| A verb for each intent: `start_agent` fresh, `fork` a copy, `consult` one answer. In the furb before also `handover`: my work goes on without me | 90. One `start_agent(label, source, model, keep, first_programs)` (64): half of the words fit only half of the calls |
| Many at once is asyncio alone: a pipeline, a panel and a race are `gather`, `as_completed` and a loop over `consult()`, `start_agent()` and `fork()` | 90. A verb for each form (35): Sonnet wrote each right from the text. |
| One that another agent began ends after the seconds of `rest` in which nothing of it ran and it owed nothing. A word or an ask opens it as it was. One that a person began stays | 91. To end it (30): a judge that is asked again is gone |
| `most` bounds how many agents that one began stand at once, and one more is refused with their names. In the furb before it counted those that owed an answer, and `consult()` waited for a place | 84. A place for the whole session (72): the daemon must then know what an agent is for |
| `deep` bounds how many stand one below the other. What a person begins stands at the top | 88. `most` alone (0): a chain came to 428 agents in 16 minutes |
| An agent for which nobody named a model takes each new one of the settings from its next reply on, and never the effort max | 88. Each agent (40): a judge on a cheap model becomes a dear one |

A `consult` that is stopped while its agent begins leaves that agent here. In the furb before it ended it, since nobody else knows its name.

## A pause is a state and no question

| Decision | Weight, and the strongest other |
|---|---|
| It holds all that this agent began, and `/resume` goes the same way | 84. Only what came with it goes on (70): one act must wake all that he paused |
| A command goes on through a pause of its agent, and no statement and no reply begins | 86. To stop it and begin it again at the end (30): a command that sends or deletes would do so twice, and only its agent knows which may. `stop()` ends one |
| Who asks a paused one reads so at once. Its end is told to nobody | 86. Each at once (50): the key of a person cost a reply of each one that waited. Silence (0) |
| `step()` lets one reply go, and the pause stands again a second later | 85. After its end (60): no window says meanwhile that it is paused |

## What a person asks

| Decision | Weight, and the strongest other |
|---|---|
| `/recap` asks no model: his last wish with the last word of this session as what came of it, each session with what it does, also one at work with nothing new, what is paused, what still runs, and what is not committed or pushed. Without a moment it begins at the last time that he asked | 88. A model that reads what each did (40): it is asked most often when a limit is reached |
| Its last row says whether the session can be closed, or what is still open | 86. A command of its own (62): he has to know one more |
| `/recap red door`: words that are no moment seek who has that work, in each session | 86. A word `about=` (60) |
| `/btw`: a copy answers and ends, the agent goes on, and nothing of it stays in the past | 88. The agent answers between two steps (40): it can turn the work |

- What reads logs is asked while a machine is busy, so no query goes over all rows of one: a `min(at)` took a minute on a long session.
- After a change of a verb here play the `check.py` of each kit that calls it, by `grep -l 'kits\["agents"\]'` over `kits/` and the kits in repositories of their own: `agents()` broke on the stand-in of another one.
- A look at all agents brings 1 kB for each that ever was, into the log too: one before each try to rest made 28 MB.

## A long wait

- `_late` is the one timer of this kit, for a command that runs long and for an agent that nobody needs. One more reason to wake is one more line there, since a second timer asks a second time.

## What the furb before did, and this kit does otherwise

Each had its reason, and most were measured. Weigh one again before you bring it back.

| What the furb before held | Weight, and the strongest other | Here |
|---|---|---|
| Each agent reads `start_agent`, `fork` and `consult` alone. `models`, `handover`, `pause` and `resume` stand below the line of `agent.py`, as verbs and commands: a start prints who can answer | 80. All seven in the text (50): 167 tokens of each reply for what few agents do | Each def with a docstring is read by every agent, and one without works unshown |
| Ready filters such as `take()` or `quiet()` are none: one lambda over `history` says each | 88. A name for each (45): tokens in every agent | `fork()` takes no filter: a copy has the whole past |
| `bare=True` for a judge: no instructions, no skills, nothing that a kit says at a start. Each kit sees `me.given["bare"]` | 87. For each fresh agent (35): one that works in a repository needs its rules | There is none: a judge begins with the rules, the skills and the words of each kit |
| Agents that begin with the same `first_programs` are forks of the first, whose past they read from the cache | 88. Each fresh (30): 69 in one day each wrote 47,000 tokens anew | Each begins fresh, and `first` runs in it |
| An open ask to people holds the next reply, with `[{"state": "paused", "who", "why", "until", "wake"}]` beside its type. Any kit can tell a state so | 88. A flag in the engine (45): a second way to stand still, of which nobody is told | `held` of the engine says it, with `""` for the agent itself, and `stop`, `pause` and `resume` take any name (88, in `docs/design.md`) |
| A person who paused it through another agent stands as `for ada:` before the reason of that agent. The first agent of a session is paused by a person alone | 85. A word that names the person (40): an agent could say it of one who did nothing | The agent reads `pause()` as a program by the hand of who paused it: of the person, or of the agent that began this one |
| A word of a person ends it, for that agent alone, which says that the others stay paused. The word of another agent ends none | 90. `/resume` alone (55): he had to know a command | His word waits until `/resume` |
| A row says `no news 48m` after 20 minutes of work with no change, answer, word to a person or landing in its log | 85. What the window itself saw (45): it holds the past of one agent. `no result` (40): a person could not tell it from a failure | A row says since when the session stands so, as `works for 48 min` |
| What an agent is for, as the opened list, its tip and ctrl+p say it (`begun` of `look.py`): the first sentence of its first task that no other agent was given too, without who it is. The row of one that works or waits says what it does now, and its time alone where that has no room, since a bright name with nothing beside it tells no work. An expert is there for the paths that it owns | 88. The first sentence (45): of 14 agents of a real session four read `You go on with the work of the session of that name` and five the same quote of a person. A word that who begins one must write (55): those that stand have none | A row says the question that waits, else the last word of the agent, else its first task |
