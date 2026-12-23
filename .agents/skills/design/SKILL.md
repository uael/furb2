---
name: design
description: Use when you design, change or judge a part of furb v2, or when one of its criteria fails.
---
# The design of furb v2

A session is a room. People and agents talk and work in it. An agent is a model with a living Python: each of its replies is a
program, and the names that it binds stay. One daemon owns every session, and each client reads and speaks through one door.

This is the best answer so far to `AGENTS.md`, and nothing more. The criteria hold and the design moves: when a decision keeps one of
them from passing, the decision goes, however much was built on it. The last section holds what already proved false.

The decisions that could fall first, with what would show it:

| Decision | It falls when | Then |
|---|---|---|
| Python in a WebAssembly interpreter | A session of real size opens slowly after a new interpreter, many live agents take too much memory, or our own build does not repeat | One native process for each agent |
| Each ask sends the whole conversation to the program of Claude | Less than 95% of the input comes from its cache | A provider that keeps its process open |
| The rules live in Python that the model reads | A model works better on real tasks with a description of the verbs | A shorter text, and the rules in the kernel |
| The window is a sandbox of its own | A key needs more than a frame of 16 ms at a real size | A widget runs in Rust, and kits fill places |

Each decision below stands with its options and a weight from 0 to 100. When two options are close, the one that leaves fewer classes of
bugs possible wins.

## Decisions

### 1. The interpreter

| Option | Weight | Why |
|---|---|---|
| **Stock CPython as a WebAssembly interpreter in the daemon** | 86 | No clock, chance, file or address enters but by a recorded event, so a past program cannot read the present. Programs that wait survive a KILL. A copy of an agent takes its running programs too. A step that goes wrong is undone. An open runs no past program again. |
| One native CPython process for each agent, which outlives the daemon | 72 | Native speed. In the sketch, 21 of 27 plain reads gave another value in a new process, so it needs a guard, and the guard had a hole. A lost process runs every past program again. |
| One native process for each agent, a child of the daemon | 68 | One path for each start, but its cost grows with the past. |
| Monty as published | 45 | Parts of Python are missing. |
| Lua | 30 | Models know Python better [inferred]. |

The price: on one mixed computation, the interpreter took 82 ms and native Python 36 ms. A program has no compiled package such as numpy.
A sandbox loads only in the interpreter that made it, so a session names its interpreter by digest and keeps it. It moves to another interpreter by a
replay from its first event, when each call comes out equal.

The project before furb, sabre, also ran stock CPython in WebAssembly with fuel, and left it for Monty. Its interpreter was kept shut by
patches from inside, where here the host gives each import of the interpreter. Read that machine before the host of v2 is written.

### 2. The one truth

One SQLite file for each agent. Its log holds each event that the agent heard, and each call that this event caused. The memory of its
sandbox stands in the file `pages` beside it as a cache: it can be thrown away, and a check compares it with the log byte for byte. A long text stands
once in a file, by its digest. Everything else derives from the log.

One transcript for each agent simplifies more than any other choice: the core is one agent on one file, and the kit alone builds several.

| Option | Weight | Why |
|---|---|---|
| **One file for each agent. One daemon serves the folder, and each session in it is one agent** | 92 | No row, table or function of the log names an agent. An agent that nobody uses goes with its folder. A fork is a copy of a file and owes its source nothing. |
| One file for a session, with three doors in the core: begin, deliver, end | 75 | The core still knows several agents, under other names, and what is unused stays in the file. |
| One file for a session, with facts named by agent and row | 55 | It frees the clients of a number over all agents, and simplifies nothing below them. |
| One daemon for each agent | 45 | Each one has a socket, a lock and a start of its own, and a list of agents has to ask all of them. |

| Question | Taken | The strongest other |
|---|---|---|
| How a word reaches another agent | As the line of a client, whose name is the agent, with the key of the call, inside the daemon: 88. The call stays open in the log of the sender until the receipt or the answer. A start says it again, and a known key gives the same receipt | `furb ask` through `bash`: 80. A judge gave it 90, since it takes each door out of the core. It costs a process for each open ask, of 1.5 to 3.7 MB, and the key does the same work in both |
| Where `ask(to=)` and `say(to=)` stand | In the engine, since `to` is an address, as `@people` is: 85 | The kit says both verbs again: 75. Two forms of one verb |
| How a fork is made | The WAL goes into the file, then the file is cloned: 90. When a reader holds that up, `vacuum into` makes the copy | Always `vacuum into`: 60. It writes the whole past again |
| A log from before | It is refused with what to do, and stays as it is: 80 | A step that cuts one file into many: 60. It is used once, and no session of a person rests on it yet [inferred] |
| What `agents()` lists | Those that live, and those that have ended when asked: 85 | All, with a mark: 60. The list of a long session grows for ever in the turns of who reads it |

The file carries the version of its tables (93). It refuses a log of a newer furb, and each older one: that held a whole session, or says nothing of what its replies cost. Each stays as it is. Refused: to look at each start which column is missing (45), since an older furb then writes into a log that it does
not understand.

furb writes over no file that it did not make, and deletes none that it cannot read.

| What stands in the place of a file of furb | What furb does | Weight, and the strongest other |
|---|---|---|
| No log, an empty one, or a file of another program | With a spare of the log it goes on from there, and what stood in the place gets the name `log.lost<time>`. With none it refuses the start before SQLite opens the file for writing, and names the file and what to do | 94. An empty file is a new log (0): a torn one would be, too |
| A log is gone, and its jobs or its last writes still stand | With no spare it refuses. A new log is made beside its place and then takes its name, so furb never leaves a half one | 92. Begin anew (0): new calls would take the names of old jobs |
| Something else than a file that furb can make again, such as a snapshot, or a part of one | It gets another name, `<name>.aside1`, and furb makes its own anew | 90. Refuse (55): nothing of the session is lost with it |
| No socket in the place of the socket | It refuses and names it | 90. Delete it (0) |

The log carries `furb` as the `application_id` of SQLite. Each other file that furb keeps for itself has a first line with its kind, version
and length (90). A snapshot also carries its digest, since a wrong byte in the memory of an agent shows nowhere else (88). Without one (60), an open reads that memory once less.

#### When the log itself is lost

A log that another program wrote over, cut or deleted, or that the disk damaged, was the end of its agent.

| Question | Taken | Weight, and the strongest other |
|---|---|---|
| From what an agent goes on | From `spares`, two whole copies beside its log, the last at most ten minutes old while rows come. A copy is a clone between two steps, so it takes no time | 92. A second log that is written along (45): it doubles each full sync, and what damages one can damage both. `vacuum into` (60): it writes the whole past each time |
| When a copy counts as a spare | Once another thread has read it whole. So damage is found while an older good one stands | 92. Untested (20): both spares are copies of the damage |
| Who finds the damage | One function reads the log whole when something went wrong, at a start or as the loop ends, and gives a damaged one another name. Nothing else happens then: from there a damaged log is a log that is gone, and an open knows that one case | 90. To repair at each place that reads (40): each has an order of its own that a kill can cut |
| How the agent hears of it | By an event with the name of the lost log as its key, so it comes once. It names what was set aside, what people said since and which jobs ran since | 90. A row written into the spare (35): it plays again as no step |
| How no name is given twice | The row of that event is a million on. The jobs, the other agents and the windows know names from after the copy | 92. To search the jobs for the highest one (50): other agents hold names too |
| A command that the spare holds as open, with no folder of its job | It ends with the reason that nobody knows whether it ran | 85. To run it (10): it can be done twice |
| What a person said since the copy | In `words.jsonl`, one line for each word before the log keeps it | 88. In the spares alone (30): ten minutes of his words are gone |
| An agent that is deleted | Its folder goes to `.gone` in one step, and is deleted there | 90. Deleted in its place (15): a kill half way leaves spares with no log, and it comes back |
| A handle on the open log | The one that `Log` keeps. A process that closes a file loses each lock that it has there, those of SQLite too | 85. `fs::copy` (45): the lock of the log was gone after the first fork. No lost row was seen from it, but SQLite calls it a way to corrupt a file |

Refused: a sandbox as the only truth (20), since nobody can read it. A text file of lines (58), since it has no transaction and no key.

### 3. A step

An event, the calls that it caused and the state of each open ask stand in one transaction, or none of them does. The changed pages
follow when the events since the last save pass a bound, or when the agent rests (88, against 60 for a save at each step).
What a program does between two awaits is thus one step. When a step runs past its limit or breaks a law of the door, its transaction
goes back, the log keeps the event as cut, and the agent hears why. The sandbox then opens again from its pages and the few events after
them, as at each start, so the undo has no path of its own. A replay skips an event that was cut, so no limit of time enters it.

A save goes to a file of its own, which another thread writes over a clone and then puts in the place of the last one (92). The thread that
serves the session wrote it into the log before (0): 6 to 9 MB for each agent, during which no command began and no end was heard, for up
to 4.4 s on a busy machine. A second file of SQLite (70) also lets the thread go, but no sandbox can map it. A save that fails costs only
time, so the agent goes on and the next one takes each page (85, against 40 for the end of the daemon).

A sandbox maps that file, or the snapshot where nothing was saved yet (92). An agent then has for itself only the pages that it changed:
0.07 MB at rest and 5.5 MB after a step, where a copy takes 19.2 MB. So no file of furb is ever changed in place.

After a cut the same agent goes on, in steps that each take more away: the program that ran is stopped and the event comes again, then the
event comes as a fault, then it comes as it was and each program is let go with none of its code run, then what the kits run too. Only an
agent that cannot step after all that stands still, and the window says why (85). Refused: to let the programs go at once (60), since one
bad event would then cost all that runs. To halt after two tries (10), since one bad wait then ends a session.

An agent knows an entry once a step of it took the event that brings it (95). That step alone ends the delivery of a stop, and it alone gives the
right to write over a file whose text the event brought. What a write may replace is fixed at the step that made the write. Refused: the
moment when the daemon puts the event in the queue (10), since a kill or a long word then stands between the log and the agent.

Chance comes from a number that the log draws for each session, with the row and the time (92), so a session plays again the same and no
two sessions draw the same. Refused: an event for each draw (70), since it costs a row and tells nothing more. The time alone (60), since
who knows the hour knows the number. A log of an older build keeps the chance of its row, or its past would not play again.

The collector of Python runs only while code of a program or of a kit runs, never in a loop of the kernel or in `ask_model()` (88). It runs the
cleanup of lost programs at any line, and that can start a call in the middle of a loop over the calls. What a program calls copies its list first.
Refused: such copies alone (50), since the next loop forgets one. No collector (30), since the sandbox then only grows.

A program that waits for itself, or in a ring with others, is refused at once by the kernel (90), where it costs a model no word to read.
Refused: `running` leaves out the program that reads it (55), since two programs that do so still wait for each other, and a list that
hides one of its parts lies to `stop()` and to a count. A stop of a program that waits for others ends that program alone (90). As asyncio
has it (35), one stop ended all that it waited for, and the program itself went on.

### 4. The name of a call

The place of its row in the log of its agent (90). No counter exists, so two calls of one agent can never share a name. Outside its log a
call is named with its agent, as the key of a word to another agent is.
Refused: a counter in the sandbox (70), since a copy repeats it. The word, the task and the place (60), since it is long and only needed
where programs run again.

A call that makes an agent stays open until the creation of that agent stands in its log, and the creation is the first event that the agent hears.
A kill between the two says the call again at the next start, and its key finds the file that was made. So one call makes one agent, and no
copy ever takes itself for its source.

### 5. Where the rules of a session live

In the Python text that the model reads and that runs in its sandbox (82). An agent can read the rule that wakes it, and change it with no
build. Rust checks what comes out at the socket: each step must give each open ask exactly one state, and a wait must name a call that is
still open after that step, or a moment (92). A step that leaves an ask with neither is undone.
Refused: all rules in Rust (68), since agents could then be no kit and each change would need a build. A judge process beside the
agent (55), since it is one more truth.

**The awareness rule** decides where each piece of code lives. Code that helps a model to understand itself, and that can run in the sandbox,
is Python in the text that the model reads. The kernel and Rust keep only what cannot run there, or what would teach a model nothing.
What code can say, no prose says again: the instructions hold only the habits that no code can hold.

### 6. Who speaks next

Each open ask is exactly one of these: it is due, its program runs, it waits on named calls, or it waits on a person. One function gives
that state after each event. Its result is recorded, and each client shows that value and computes none.

### 7. What runs outside

A command, a reply of a model and a program of a kit are jobs. A job is a folder, and a supervisor runs it: a process of its own that no end of
the daemon can cut. It holds the lock of the folder, counts the limit, hears a stop, and puts the end into place whole. When the supervisor
itself is killed, the daemon starts another one, which takes over what runs and starts nothing again: each process of the command holds a
second lock, so it is known whether one still lives. The end is told once nothing runs, and it says that the exit code is lost. The command
writes its own id into `claim` between its fork and its exec (92), so no moment lies between its beginning and the word of it. A supervisor
that looks for it by the session that the killed one led needs `ps` and a guess (55).

A command runs with `pipefail`, so a pipe whose first part failed is told as failed, and an end by SIGPIPE, as before a `head`, is none (86). Without `-e` (52):
an agent often looks at several things in one command, and a `grep` that finds nothing would end it before the rest.

Each agent has a scratch folder of its own, `tmp` beside its log, and its commands get it as `TMPDIR` (90). Agents name a folder there by
their ask, such as `ask8`, so two of them met in the one of the machine, and `write()` refused the file of the other. A folder for each
session leaves its agents to meet, since each counts its asks from 1 (55), and a rule in the text leaves it to the model (25). It stays over
a restart and goes with the agent. A program that answers for a model keeps the folder of the machine, where it may keep what outlives an agent (80).

A stop is an entry before it is done. A call that was told to stop stays open until its job has ended, and a job that has no folder yet never
starts, since only the loop of the session starts one, after it read that no stop stands. The log is the truth of a stop, and the mark in
the folder is its trace: a start of the daemon writes a mark that a kill kept back, and never runs that job. A stopped ask to another
agent stays open until the step in which that agent hears so, and a start says the stop again.

A command runs at most once. When its supervisor was killed between its claim and the start of the command, nothing can tell whether it began,
so its end says that it may never have, and nobody starts it again.

A command that wrote over 1 MB gives its two ends. The program reads in `whole` where all of it stands, and the agent reads so in its next
turn (88). The attribute alone leaves the agent believing the ends (60), a larger bound only moves the fault (55), and a refusal fails each
long build of which only the end counts (40).

### 8. The room

Each message says who said it, to whom it goes, and what it is about: a call, a place in a file, or nothing. The daemon writes the
author from the connection. The sender names the reader, so people can talk without waking a model, and an agent hears that talk later as
one block. A thread is a kit that groups messages by what they are about (89 for the room, 38 for threads in the core).

### 9. The core and its kits

The core holds programs, calls, asks, crafted first replies, the room and who speaks next. Agents, compaction, memory, skills, each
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

#### Agents, all of them in the kit `agents`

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

### 10. Providers of models

A provider is a kit with a program, and an ask is a job: the turns come in as a file and the reply goes out as one. Claude has no
privilege. A reply survives a new daemon as a command does. The bytes sent are kept, and the next request must start with them, but
after a compaction.

Where the effort of a model stands, such as `high` in `opus/high`:

| Option | Weight | Why |
|---|---|---|
| **At the end of the name, with the efforts of each model in `kit.toml`, and the host splits both for the program** | 88 | One truth for `/model`, `/effort`, a task and a setting for some models. A wrong one is refused before the ask, with those that fit, and the window offers them. |
| A state of its own beside the model | 64 | Each place that names a model, such as a copy, a task and a record, needs a second word. |
| Each program parses the name, as before | 40 | Three programs held three rules, no window could offer an effort, and a wrong one failed only at the provider. |

How the program of Claude serves an ask, where it differs from the extension of Pi that it replaces:

| Option | Weight | Why |
|---|---|---|
| **A new process for each ask, which brings the whole past** | 88 | No state to lose: a kill, another account and a copy of an agent are the same case. Its first word comes 0.7 to 0.8 s later than that of an open process. |
| A process that stays open for each agent | 62 | Faster at the first word, but a kill of it ends the reply in flight, and what it holds is a second truth. |
| A process that starts before the ask is known | 55 | It would win that time back, but no job owns it, and each stop and each change of model must find it. |

Measured on Sonnet at high effort, two runs of 6 asks with each, on a busy Mac: after the first ask the first word came after 2.3 s
here and 3.1 s in Pi (medians of 10), and each ask wrote about 1,060 tokens to the cache here and 1,455 in Pi, which sends no thought
back. The first request had 1,830 tokens more in Pi. Both read all of the past from the cache, also after a kill. A kill in the middle of a
reply lost it in Pi, and here the job goes on. `HISTORY` in `kits/claude/try.py` names each old fault and what shows that it is gone.

What fails begins with its class. The program itself waits for a reset, a busy host, a lost network, a hung reply or a login, so a kill of
the daemon cuts no wait, and another model ends it. `too long` and `refused` end the ask, and `needs a person` asks one at once.
A reply that was cut in the middle is asked again by the program too, after a line with `again`, which takes back its text (85). When the
engine asked again (70), three cuts in a row of a network that comes and goes stopped a task and asked a person.
When the accounts, the credits or the fallback change, a reply that waits is asked again with them (80), since an ask holds the settings of its start.
A sign-out is never shared between asks, and a limit always is. A limit is tried again each half hour, since it can be lifted early.

One kit, `openai`, serves each service that speaks the form of OpenAI, with OpenRouter as one of them (85): a service is a line in
`kits.openai.services`, and no new program. A program says `done` before its own upkeep, so no slow disk or list of models holds back a reply.

The cache is asked for 5 minutes: on 12,580 replies of three real records an hour cost 457 M of input, 5 minutes 412 M, and 5 minutes with
a compaction of each agent at rest from 150,000 tokens on 383 M.

A task that cannot be done ends with `answer(Refused(why))`:

| Option | Weight | Why |
|---|---|---|
| **A last word of `close` that holds the reason** | 85 | Who asked raises it, as each call that fails. An older engine sends none, and nothing changes. |
| A call of its own | 60 | Each reader of `close` would need a second one. |
| The reason inside the value | 0 | A value can look like it. |

A model that writes on past its program makes up the results that it waits for. The provider ends the reply there, says so in a comment of
the program, and stops the model, so nothing is paid for the rest (86). A line inside a text of the program is none of it. Refused: a line of
the instructions alone (45), since models do it all the same. To run what follows (0), since it rests on a result that never was.

A provider says what a reply read as soon as the model tells it, so a reply that a fault or a person stops counts too, in the transaction that
ends it (88). What it had put out by then stays at what the provider last said: Claude tells it at the end alone. Refused: to guess it from the
length of the text (45), since the thinking stands in no text.

### 11. The socket

One socket. A client asks for the entries of each agent from a row on, and says events. Fields are only added, an unknown one is ignored, and an
unknown request is refused alone by its name. No version ends a connection. The socket carries entries and never a layout.

### 12. The window

| Option | Weight | Why |
|---|---|---|
| **The window is a sandbox of its own: its widgets are Python, and Rust lays out and draws** | 88 | The parts of furb and those of a kit are the same thing, so a kit can change all that a person sees. A fault ends one step and never the window. A new widget needs no build. |
| A view runs in a copy of the sandbox of the agent | 64 | It sees the names of the agent, but each key needs a copy and a way through the daemon. |
| Rust draws the window, and a kit fills named places | 48 | Safe and simple, but each new wish waits for a new place. |
| Code of the kit runs free in the client, as in Pi | 40 | The most freedom, but a fault stops the window, and a part can reach the whole machine. |

- Each window runs one sandbox in the interpreter of decision 1. Its events are the entries of the session, keys, clicks, the size and the time. It
  gives back a tree of widgets, and what the person sends.
- Each part has a public name, also each part of furb. A kit adds one beside it, wraps it, replaces it or hides it, by that name. When two
  kits replace the same part, a stated order decides, and the window names the other.
- A widget can hold keys and state, and it can be a command, a completion, an overlay, a dialog, a theme, the look of a call or a message,
  and the input itself.
- Rust keeps the layout, the width of a text, the terminal and images. One layout function alone hides rows, and it says how many.
- Only a step that a key or a click began can send something in the name of the person.
- A kit has one file for the agent and one for the window, since they run in two sandboxes. They speak by events, and by nothing else.

In the input, one sign opens each kind of name, and completes it as it is typed:

| Sign | What it names |
|---|---|
| `/` | A command, of furb or of a kit. It acts at once, and no model reads it |
| `$` | A skill. The agent reads it, with its code, before it answers the message |
| `@` | A person, an agent, or a file with its lines |

`$` counts only before the name of a skill that the agent can load, so a text such as `$HOME` stays a text.

A widget can start a program of its kit beside the window, where the person sits, since his microphone is there and the session can run
elsewhere (88). Refused: a job of the session (50), which runs on the machine of the session. Both speak in lines of JSON, and the end of what
it reads ends it. While it says that it is busy, no newer furb cuts it. A kit that came with a folder starts one only once the person turned
it on for that folder (86), since a folder that he only opened would else hear him.

Dictation is a kit on that door. The release of a key ends what a held space bar began, and a terminal that tells no release gets one press
to begin and one to end. The sound goes to the disk first, so a kill or a lost network loses no word. The models of OpenRouter write it, and
`local` alone turns on the speech of this Mac (86, model names in its place 70): Whisper turbo (84, Qwen 64, Cohere 55, none 45), which loads
at a press and ends after a rest (85), since it would hold memory all day. Each wait for it has a bound and says what is missing. macOS can
forget how the model fits the Mac, as after its disk ran full: a start that takes seconds then took 11 minutes. So each start that lasts past
3 s is told to who speaks (90, only the first one 0, a model that never leaves the memory 30).

Whisper goes on in the way of the text before. So it reads the names of the work, then one sentence in French and English with the words of this
craft (90, the sentence first 84, a list of both 60). Over 24 clips of synthetic voices that took the wrong words from 20.8 % to 12.8 % and the
right terms from 41 % to 62 %, and to 16.0 % and 60 % with the names that the kit found by itself. A short list of what a model writes in the
place of a word of the craft mends more (82, a match by sound 60, the language model of macOS 30, since it translates unasked and invents).
macOS keeps one translation model for each strategy and can hold one of them alone, so the kit tries the exact one, then the other.

Measured on the sketch, on a Mac at work: a step that draws 40 rows of 5 pieces took 0.19 ms at the median, 0.2 ms at the 95th
percentile and 0.37 ms at most, over 350 steps. If a key ever needs more than a frame of 16 ms at a real size, this decision opens again.
Only a key or a click of a person speaks in his name, and the host alone knows which step holds one: `sent.rs` lets a line out in such a step, or
when that very line began in one before (90). The state of the widgets as the proof (30) can be written by any widget. Words that come after
the key, as from a voice, go by `promise`: one event, its reader fixed, for 10 seconds, until he does something else (85). A pointer that
moves, a wheel, a focus or a key that goes up is no act of his.

What a person sees of an agent, settled on the session that the owner judged on 23 December:

| Question | Taken | Weight, and what lost |
|---|---|---|
| What a program shows | One row for each act: the act as its shortest Python, and at its right what came of it. Six rows at most, the last ones. A press on a row opens all of it there, and the arrow opens the whole source | 90. The source with each output under it (45): it filled 40 rows, and the answer stood below them. One folded row (70): he wants to see the program live |
| Where an answer is typed | Always in the input, which turns amber while a question has the keys. The card never changes its height | 88. In the card, with the input gone (40): the card moved under the pointer, so a second press missed |
| Where a notice stands | In the empty row under the room, while nothing runs | 85. A row of its own (50): the room moved for `copied 1 line` |
| What gets shorter at the end of the room | It leaves empty rows, which what comes next fills | 88. The rows above move down (30). A block that keeps its greatest height (60): empty plates stay for good |
| The list of agents | It stands once a second agent works, until a person says otherwise with ctrl+b | 82. Always (45): 35 columns for one line |
| A word of an answer that streams | It shows once it is whole | 84. Letter by letter (60): the part stands on a row that the whole does not fit, then leaves it |

Frames, plates and tables are Python in `window.py`, and Rust knows only texts, rows and columns (85). As shapes in Rust (55) each new look
needs a build, and a kit cannot change one. The setting `order` says which kit stands over which, in the window as for the agents (88).

The context stands at the right of the input, on the last rows of the screen, and never moves: its share, its counts and its bar (88). What fills
it opens above these rows (84, below them as in his picture 62), so the second press at one place folds it again. Under 110 columns it stands
in the top row. The session says how many bytes each part has, `{"look": k, "to": agent, "context": true}`, and the window scales them to the
tokens that the provider counted (86). A tokenizer for each model (40) is a table of its own that no provider keeps for us, and the size of the
turns alone, counted in the window (45), needs the whole past there. After a cut and before the first answer the number is an estimate, `≈`.

The price is about 32 MB for each window.

The window reaches each session through one command that speaks lines of JSON on its stdin and stdout: `furb socket` at home, and
`ssh <machine> furb socket` elsewhere (82 to 88, by the two who own its sides). It has the form of a program of a kit, so one piece of code starts,
reads and ends both. A thread that joins the socket at home, beside another way for what is far (60), is the same work twice. The caller of the
crate gives the command and the first line, so the window knows no machine and no path of a daemon. A link that ends starts again after 0, 1, 2, 4, 8
and then each 15 seconds, and one that says nothing to a sign each 10 seconds counts as ended.

### 13. How v2 improves itself

`test_on_past()` plays the log of a real session again on another text, in a sandbox that is thrown away, with no model and no command. `change()`
then gives that text to the open session and cuts no program. The kernel changes in an open sandbox too: `interpreter/renew.py` comes as an event that a
kernel of any age takes, and a call under way ends on the code that began it. So a session of an older build works under a new one. A fault becomes a cut of the log that fails before its repair. A new build
of the daemon opens a copy of the sessions first, and the last good build stays beside it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Which text runs | `texts.json` beside the agents names the text of furb, of its kernel and of each kit. The file and each agent follow from it, so a kill leaves only work that the next start does again | 90. Each agent takes the file as it finds it (45): two agents then run two texts. A row in each log (50): the logs are apart, so none speaks for all |
| When a text is taken | After it ran in a new agent and in a copy of each open one, where a person speaks and a model answers. Texts that come together are tried together, since those of a build fit each other | 88. When it compiles (40): an agent that hears nothing any more compiles too |
| Which is written first | The file, as a person does it, and `texts.json` after the text was tried. A text that an agent brings and that is refused leaves its file again | 86. The other order, with a mark that the file is behind (70): each start must then read which of the two is right |
| The text of an agent and that of a hand | One way for both: `change()` writes the file and waits for what becomes of it | 88. A trial before the file is written (66): a second way through the same states |
| A text that fails later | The text before is tried on the same event, and comes back in each agent and on the disk only when it does better | 84. Back at any fault (50): the fault of a program would undo a good text |
| A newer build | It opens copies of the logs in a process of its own and takes there each step that waits. Then the daemon becomes that build by `exec`, between two steps, and its texts go in at once | 90. A second daemon takes the lock (62): two processes hold the door and the jobs for a moment |
| A build that cannot | The one before goes on. Its copy stands in the folder of the session, and it comes back when the new one ends five times before the session is open | 88. The person puts the old one back (20) |
| What a model reads of it | The lines that changed, as a turn. The text before the turns stands in the log as it was sent, until the agent forgets, so the cache holds. New instructions come with that forget | 90. To make that text again from the changes (62): the instructions are no change, so they were lost. The new text at once (30): each change would pay for the whole past again |
| A name that a new text no longer has | It stays in an open agent, where a program that waits may still call it, and a new agent has it no more | 80. It goes at once (55): that cuts a program |
| A new field of a thing that stays, such as an ask | It needs a value on its class, since `__init__` does not run again. Without one the copy of each open agent refuses the text | 82. The kernel sets what misses (50): it cannot know the value |

`check/repair.py FOLDER` closes the loop with nobody there. A traceback that ends inside the text of furb is a fault, also one that a program caught, and so is a panic of the daemon. A session of its own writes
a case in `check/cases/` and the repair, the judge takes it, and `/reload` brings it to the open session.

- The judge works in a second copy that begins as the commit from before the repair, and takes only the case and the texts from the agent (90).
  Each copy is a repository of its own that reads the objects of the first (92). Worktrees (0) share one list, and two runs at once broke each other there. A second try (20) hides that.
  A look at whether the agent left `check/` alone (60) still runs what the agent wrote. The case must break there by a law of its own first.
- The loop stands beside the session (82). As a kit in it (70) it would run in what it repairs.
- It repairs the Rust too (88): the judge builds in its copy on a clone of `target`, and the session goes on under a daemon of the new build, as after any
  kill. To leave Rust to people (45) was right while a build took a minute.
- `sys.monitoring` shows the kernel each fault that a program caught inside furb or a kit, and the agent reads it once (86). A look at the programs for
  `except` (30) sees no fault, and a wrap of each function of furb (40) costs each call.
- A check that fails on the commit from before the repair too blames no repair (87), since main moves with no check.
- A repair that is refused three times goes to people alone. An agent that read of it left its own work and began to repair furb.

### 14. What stays out until the core holds

Old sessions, a second language, furb as a library, a sandbox for commands, MCP and web in the core, and Windows.
A shape carries its version from the start, so a reader for an older one has a place to stand later.

### 15. Time

| Option | Weight | Why |
|---|---|---|
| **Time is a value of each event, and a deadline is a call** | 91 | The core never reads a clock. A replay gets the same times, and a test moves time by a number. |
| Order alone, with no time in the core | 48 | The purest form. But `sleep`, a timeout and a retry at the reset of a limit then need a timer of their own in each part outside. |
| The core reads the clock where it needs it | 6 | A past program then reads the present, and a test must wait. |

Four rules follow:

- Order comes from the row of the log and never from a time, so a clock that moves back changes no order. The daemon gives no event an
  earlier time than the one before it.
- Only a deadline that a program or a person asked for can wake anything. No rule reads how old a thing is, so silence is never a signal.
- The limit of a command belongs to its job, which counts only while the machine is awake. A `sleep` names a moment, so it ends when that
  moment has passed, also after the machine slept.
- The limit of a step is fuel: a count of the instructions that the interpreter ran, never a time (87, against 62 for a clock of the daemon). A
  busy machine then never cuts a good step, the same step ends at the same instruction on each machine, and a test can bound the work of a
  step by a number. The computation of decision 1 took 1.56 times as long with fuel, and 1.3 times with a clock. The log still says
  that a step was cut, since another version of the engine may count otherwise.

The price: time stands still inside a step. A program that times a loop of its own reads zero, and it measures with a command instead.

### 16. Compaction

| Option | Weight | Why |
|---|---|---|
| **One door in the core, `forget(keep, text)`, and the policy in a kit** | 90 | The past of a model changes in one place only. What people said and what is still open stays by itself, whatever a kit asks. |
| All of it in a kit, which writes the list of turns | 52 | Each other kit could then change the past too, and nothing guards an open ask. |
| All of it in the core | 45 | When to compact and what to keep are matters of taste, and each change would be one of the core. |

The socket runs no program and changes no name, call or ask. Each kit hears that it happened, so memory knows which texts the model no longer
holds. The kit decides when, asks the model what to keep, and has its own parts in the window.

### 17. When a reply runs

| Option | Weight | Why |
|---|---|---|
| **Each statement runs as soon as it is complete, while the model still writes** | 86 | Commands start early, and a fault stops the reply before the model writes the rest. |
| The reply runs once it is whole | 64 | Simpler, and a reply with a fault of form runs nothing. But each long reply delays its own work. |

The parser of the interpreter alone says that a statement is complete (95): furb brings only the whole lines that came since (85), up to the
last one at the left edge that stands in no triple quote. One with a body, such as `if`, waits for the line that begins the next statement,
since an `else` can follow. The event carries its text and its place in the reply (88). All the text each time (30) grows with its square, and
a count of parts (70) cannot tell that one was lost. An event is committed with the effects of its step, so a restart goes on from the last
place, and no statement runs twice. Words that can still turn into comments, and a value alone, wait for the end of the reply (90), so a reply
gives the same result streamed or whole. To run them at once (40) made a fault of what the whole reply repairs.

The statements of a reply are one program, so an `await` that waits holds back those after it. A fault stops the model at once (88): letting it
write on (30) pays for a text that never runs. The turn then holds exactly what ran. Once a reply is whole, its turn never changes (always
cutting it to what ran: 20), since the model may have read it already, and its provider holds it in the cache.

### 18. Configuration

furb-land had three JSON files that win over each other, five more files beside them that furb wrote itself, a layer for each key that a
change goes to, and 37 commits that repair settings. A person could not say where a value came from.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Form | TOML, as the owner chose. Comments stay when furb changes a file | 95 |
| Files | `~/.config/furb/furb.toml` is yours. `.furb/furb.toml` is what a project shares in git. What you alone want for one project stands in your file, under `[project."~/src/name"]` | 85. A third file that git ignores (70): each worktree lacks it, and it is easy to lose |
| Who wins | Your part for the project, then the project, then your file, then the default. Tables join key by key, and a list replaces a list | 88. Lists that join (45): nobody can take one value out |
| No file | furb works with none: it finds the login of Claude, and each key has a default | 95 |
| How to change one | Say it to furb, use the window, run `furb config <key> <value>`, or edit the file. All four write the same line and show the file, the old value and the new one | 90 |
| Why a value is so | `furb config` lists each key with its value, the file and line that gives it, and what it does | 92 |
| A mistake | The key keeps its last good value and all others hold. furb names the file, the line, what it expects and the closest known key | 90. Refuse the file (40): one typo stops all |
| When it acts | At once, with no restart. The change is an event of the log, so a session that plays again never reads the file of today | 90 |
| Kits | `kit.toml` gives each setting its type, default and meaning, and the window makes the form from it. Your values stand under `[kits.<name>]` | 90 |
| For some models | `[models."opus*".kits.compact]` holds a value for the models that the pattern names. In one file it wins over the general one, and a later file wins over both. `on`, `model` and `order` are refused there. When the model of an agent changes, the daemon gives it each kit again with its settings, as an event of the log | 84. The sandbox resolves the patterns itself (78): a second place that knows them |
| For one session | `config(key, value, place="session")`, `/config ... place=session` or `furb config --session` writes the `furb.toml` in the folder of the session, which wins over all others | 88. In the log alone (60): a second way to read a value and to name its place |
| Secrets | Never a value: `{ file = "..." }`, `{ env = "..." }` or `{ keychain = "..." }` | 92 |
| What furb itself writes | State, such as the last window, goes to the folder for state. The folder of the config holds only what a person wrote | 93 |

One Rust type holds the keys. The defaults, `furb config`, the form, the messages and the schema for an editor come from it, so none can
differ. One function reads the files and gives a value. Nothing else looks for a setting, so a test gets its own.

What the build added:

- `furb config <key> <value>` writes where the value comes from now: your file, or the part of it for this project. `--here` names that part,
  and `--project` names the file that the project shares. The word `default` takes a value out of the file.
- `FURB_HOME` moves `furb.toml` with all else that furb keeps, so a check never touches the file of a person.
- `furb config --schema` prints the JSON Schema of the folder where it runs, with each kit that stands there, on or off. In the part of
  another project any name of a kit passes, since that folder can hold kits of its own.
- The file of the person that furb makes begins with `#:schema ../../.furb/furb.schema.json`, which Taplo and Tombi follow from the place of
  the file. furb keeps that schema in its home: it writes it before the file, and again when a session opens or a kit or a setting changes.
  A file there that lacks the title of its schema is not of furb: it stays, and is told as a wrong setting is.
  Weight 88. An address (0) needs the network and knows no kit of this machine, and a whole path (0) holds on one machine alone.
- The file of a project has no such comment: no path leads from there to the home of each person. A copy of the schema in the project (35)
  would put the kits of one person into git. A file that a person made is never given the comment, since furb changes only the key asked for.
- The daemon looks at the files each 0.5 s while someone looks on or work runs, and it reads them again when one has changed.
- A secret reaches the program of a kit as its place, and only that program reads it. A command that holds the secret itself is refused before
  the log has it. A program or a message that spells a secret out stands in the log, since the log keeps each word: give the place.

### 19. How an agent runs

One loop runs all of an agent, one piece at a time, so between two awaits no other program changes a name. In furb-land the rules below were
spread over local state: 55 repairs concern who speaks next, 10 a wait that cannot end, and 9 a close that ended work.

| Question | Rule | Weight, and the strongest other |
|---|---|---|
| A reply | It is a program with a task of its own. It can wait for hours while later replies run beside it | 90. One program at a time (45): the model could answer nobody while it waits |
| Work in the background | A call starts when it is made. When no program awaits it, its end is told once, as soon as no program of its ask runs | 80. Told at once (58): a reply is paid for a result that the program was about to await |
| Who is asked | An ask with news, or one for which nothing runs. One reply at a time, and who was asked last waits longest. A message of a person comes before all | 88. Strict turns (70): a person waits behind the work |
| A message during work | The model reads it at its next reply, also while programs run. It cuts neither the reply that is written nor a program | 84. Cut the reply (52): what was written is paid and lost. Wait for the programs (10) |
| A stop | `stop(name)` ends one program or one call. A person can do the same, or stop a whole ask with all that runs for it | 88. Only a whole ask (50): a change of course then ends good work too |
| Several programs that await one call | Each has a wait of its own. The call belongs to the program that began it, then to one that still awaits it, and ends with the last of these | 93. One cancel that all share (20): a stop of one program ends the others and the call. Only a stop of the call ends it (45): the command of a stopped program runs on. The last that waits ends it (40): a timeout of one program ends what another left to run |
| A stop of the room | It ends all that runs for the room, and the room stays | 88. Refuse it (72): a person then stops each thing by its name |
| A close | It is an answer and ends no work. What still runs goes on, and the room hears its end | 86. It ends what was started (40): work that was given away dies |
| A fault | It ends its program alone, with the line and the cause. Names and other programs stay | 92 |
| A wait that nothing can end | The program is stopped and told why. One that waits so again after each stop is let go | 90. Wait for ever (0) |
| A call that nobody awaits | It is told at once, since the function did not run | 88. Silence (0) |
| A statement that only binds what it awaits, when that fails | The name takes what came all the same: the output of the command, or the list of all that a gather waited for. Then the program ends there | 88. A failed command as a value like any other (60): a program goes on past a step that failed. Only a note that the name is not bound (55): the model has read the result, so it takes the name for bound, and one run paid a thought of 87 s twice |
| The name of a call | It is bound to the call, until its result leaves the past | 85. Only a call that the program named (50): what a later reply wants to await has no name there |
| An answer in words alone | It is the answer when a text was asked, or what the agent says in the room, once nothing runs | 82. A fault of form (45): the reply is paid again for the same words |
| A text that was shown or written, printed again | One line in place of the text | 85. The text again (40): it stands twice in the past |
| A program that changes a text that it made by hand | It replaces what was read or written of that file | 84. A refusal (50): the model reads the file again and writes the same |
| A call that blocks | `time.sleep`, `input`, a thread or a process is refused with the form that works. An endless loop is cut by its fuel | 88 |
| Replies that do nothing | After three, a person is asked, with what is open | 80 |

What the model must see of this, beside the code itself:

- The last line of each turn names what still runs for that ask and since when, so it never has to guess or to ask.
- A path that starts with `furb:` reads any file that furb ships, the kernel too, so an agent can look up each thing that its text leaves out.
- A path that starts with `$FURB_HOME/` is in the folder that furb keeps for the person, set or not. 92. Before, each agent started a process at its creation to ask where that folder is (45).
- The criterion `self-aware` asks a model about these rules, and a wrong answer is a fault of the text.

Each of these rules stands in the code. `check/orders.py` says which ones the random orders hold.

**The code of what an agent calls: `inspect.getsource` (92).** It is what a model types unasked, it needs no path, and it gives what runs now, also after a kit or furb changed.
`read("furb:kits/x/agent.py", defined("f"))` has 60: the agent must know the file, and reads the file and not what runs. It stays for whole files. The texts of furb, of the
kernel, of each kit and of the library stand where Python looks for them, so a traceback has source lines too. To keep faults short, the agent reads the lines of its own
programs and of kits, and the place itself only when furb did not refuse (85). Before, the last three frames stood there, so a fault inside `json` hid the line of the agent.

**What Python cannot do in a sandbox is refused with the form that works (88).** `os`, `glob`, `pathlib`, `urllib` and `sys` are bound from the start, for their paths. Bound alone (55),
`glob.glob("*")` gave `[]` and `os.path.exists(path)` gave False for a file that stands: a wrong fact that nobody told. Left out (30), a model imports them and meets the same.
The library itself still calls the real ones, since `inspect` and others ask for files that they do without.

### 20. Kits that know each other

A kit can do something else while another kit runs, and that one can be turned off at any moment.

| Option | Weight | Why |
|---|---|---|
| **A kit asks at the moment of use, as `if "threads" in kits:`, and reaches the other as `kits["threads"].verb`** | 90 | Nothing is stored, so nothing is stale when the other goes, comes back or changes. |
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

### 21. One action, two doors

What a person can do, an agent can do, and the other way round. furb-land had verbs for the model, slash commands for the person, keys and
clicks for the window, and each list lacked something of the others.

| Option | Weight | Why |
|---|---|---|
| **An action is one Python function, and a command is another way to call it** | 92 | `reload()` and `/reload` are the same code. The name, the arguments and the help come from its signature and its first line, so no second list exists. |
| Two lists, and a check that compares them | 55 | Each action is written twice, and the check comes after the fault. |
| Commands for people alone | 0 | It is what he refused. |

- `/stop reply12` calls `stop("reply12")`, and `/start_agent reader source=me` calls `start_agent("reader", source="me")`. A word takes the type that the
  signature gives, and the last text takes the rest of the line, so `/bash cargo test` needs no quotes. `/run` takes any Python.
- A command is an event of the log with its author, and the answer goes to him. The model is told in its next turn what he ran, and is not
  woken by it.
- A kit adds an action by defining a function. A key, a button and an entry of a menu name that function too, so the window can do nothing
  that has no name.
- What belongs to furb as a whole, such as `reload`, a model, an account, a setting, a session or an update, is a function as well.
- An agent can open, arrange and change a window as a person can. One thing stays apart: nobody speaks in the name of another, so what an agent
  does is signed by the agent.
- What a command left to run belongs to its person to the end: he is told each end under the name of the command, and it wakes no model, which reads it in its next turn. 93, against the room as its owner (10): each background command of a person then paid for a reply.
- What a person types after a name reaches the argument that it means. Each argument takes one word while another must follow, and so does a name or a number before a text. Else it takes all that is left. The signature says so, with an argument called `id`, `name`, `key` or `label` as a name, 86. A mark in each signature (70): a kit that forgets it loses words and says nothing. Only the arguments that must be there (0): `/drop wish3 not blue` lost the reason. `LINES` of `check/commands.py` and of each kit holds what a line means, and a function with several words and no line fails.
- The rights of a person hold for a command as for a message.

The check takes each function that an agent can call, runs it once as a function and once as a command, and compares the events. A function
with no first line fails, since a person could not be offered it. A word with no type takes the type of its default, else a text.

- An unknown command is refused at the socket with the nearest names, so no log holds it and no model reads it.
- A function of a kit whose name begins with `_`, and a hook, is no action.
- A word that no text can be, such as the show of `read`, is offered through `/run` alone. The check lists each one.

### 22. Files in the hands of an agent

A wall never takes a power that models use: an engine of 6,000 tokens that empowers wins over a small one. In 16,333 programs of models in furb-land from 19 to 22 December, `span` stands in 5,875, `read` in 5,842, `write` in
3,332, `Text` in 2,281, `grep` in 886, `defined` in 418 and `differs` in 59.

| Option | Weight | Why |
|---|---|---|
| **`Text` with its shows in the core** | 95 | The program holds the whole file, and the model reads the lines that it asked for. Each agent has it from its first line. |
| The same in a kit | 55 | An agent without that kit reads whole files again. |
| `print` of a file and `edit(path, pairs)` | 40 | Each look costs the whole file, and no change by lines is possible. |

- A show is a function from the lines to their numbers, so a model writes its own, and `bash(command, show=...)` takes the same ones.
- `write(text)` shows what changed since the read. It carries the digest of the text that it was made from, and it is refused when the file
  holds another one, whoever wrote it, or is gone: `write(path, str(text))` makes a file that is gone anew. A look at a part of a file gives
  no right to write it.
- Each write takes a lock on the folder of the file while the new text takes its place (92), so two sessions never lose a change of each other,
  also those of two homes. Refused: a list in the session (20), which no other session sees. A file of locks in the home (65), since two homes
  miss each other. The check before a write takes no lock, so a write that hangs keeps no other from the file.
- An editor of a person takes no lock. So the new file and the old one change places in one step, and a text that nobody expected there goes
  back. Of two writes of one text that nobody awaited, one holds and the other is told.
- `write(path, text)` makes a file, and it is refused over one that the agent never read. Over one that it read it shows nothing, since the
  program holds the whole text.
- A show can be a pattern alone, as in furb-land, so `show="error"` is `show=grep("error")` (90). A wrong type at the call (40) teaches the
  same thing for one more reply.
- A change of a text that is not there names the nearest line, so the next program can be right with no second read.
- `defined` takes a name, its parameters and a brace for a method, and the headings of a file whose path ends as Markdown does. The lines of a
  `Text` keep its path for that (85). Refused: to guess Markdown from its lines (30), since `# word` is a comment in Python, and wrapped prose
  can begin with `class`. The patterns stand below the line that a model does not read at its start.
- `edit(path, pairs)` is gone: `write((await read(path)).replace(old, new))` does the same in one line, and shows the change.
- What a program printed stands under the name of its reply, so `forget` can let it go.
- A low count cuts no power, since a power can be taught badly. The instructions teach each one by the moment to use it, and a fresh model on a
  real task proves that. `check/teach.py` gives such tasks to a model and says which powers it used. It costs real use of that model, so
  it runs only when it is named.

### 23. The crates

A crate is for a person who reads: each is one subject, and there are few.

| Option | Weight | Why |
|---|---|---|
| **Eight, one for each subject that a reader looks for** | 90 | The name says the subject, and the dependencies give the order in which to read them. A crate can reach only what the contract of another one offers. |
| Twelve, one for each job | 68 | He asked for fewer. Files and commands, or a door and its keys, are one subject to a reader. |
| Four by layer: core, daemon, window, program | 60 | A name such as core says nothing, and it holds five subjects. |
| One crate with the same contracts as modules | 42 | Nothing stops one module from reaching into another. |

In the order in which to read them. Each one uses only those above it. A crate with two parts has a public module for each, with a contract
of its own.

| Crate | Its subject |
|---|---|
| `furb-machine` | What furb does on the machine: files that a kill leaves whole, and commands that go on without furb |
| `furb-log` | The one truth of a session, on the disk |
| `furb-agent` | What runs an agent: its Python in a closed box, how it goes on from its pages and its events, and a trial of another text on its past |
| `furb-config` | Each setting, each kit, and the texts that furb and its kits bring |
| `furb-protocol` | What a client and a session say to each other, and how a person gets in |
| `furb-session` | The loop that owns a session: who may do what in it, and which build of furb serves it |
| `furb-window` | What a person sees |
| `furb` | The commands of the program |

How each ring opens:

| Ring | Way out | Weight, and the strongest other |
|---|---|---|
| files and call | `files` has a type of its own for what is sought, and the session fills it from the call | 86. The calls below the files (55): files would then know what an agent says |
| config and shipped | One crate, since the texts that an agent runs on are those of the kits that the settings turn on | 84. Two crates with the places of furb below both (66) |
| config and call | `furb-config` has a type of its own for a wish to change a setting | 86. As above (55) |
| protocol and session | The name of the main agent and what a client can ask to see go to the protocol | 88. A crate for the words that both use (50) |
| session and trial | What opens a sandbox goes down to `furb-agent`, where both find it | 85. The trial inside the session (62): that crate is the largest already |
| job and build | A job is given the program of its supervisor as a value | 86. The builds below the jobs (60): a job would then know of builds |
| window and main | The window is given where its session stands as a value | 85. The places of furb in a crate below both (60) |

- Each crate has a small error of its own (82), with the cases that can happen there. One error for all at the bottom (58) brings SQLite into
  each crate and tells no reader what can fail.
- `check/contracts.py` reads the code with tree-sitter (85). The JSON of rustdoc (55) knows each type, but only a nightly compiler writes it.

### 24. What a person wants

Nobody should have to ask twice. The kit `wishes`
keeps each thing that a person asked for, in his words, until a proof ends it. The core knows nothing of it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where the list stands | A file of the folder, `.furb/wishes/list.toml`, which git ignores | 85. The sandbox of one agent (70): it goes with its session, and no other agent or window reads it |
| Two write at once | Each write names the text that it was made from, and is made again on a newer one | 88. A lock (40): an undone step or a copy holds it for ever |
| What may stand there | Only words that a person said, which the kit finds in what the agent read. A person is free | 90. What the agent makes of them (35): his meaning goes with his words |
| What he said elsewhere, as by voice | `wish(words, source="notes.txt")` takes words that stand in that file, and the list keeps its name | 84. Only what he said in this session (55): he would have to say the rest again |
| What ends a wish | A command with exit 0, kept with what it printed, or the word of who wished it | 92. The word of the agent (10): this is what made him repeat |
| What takes it back | His words, or his own `/drop` | 90. A reason of the agent (20) |
| A message that an agent passed over | It is told once, with the next turn that something else asks for | 88. A reply of its own when the agent comes to rest (30): 1.3 s and its tokens after each plain answer. A second model that sorts each message (25): it costs a reply each time |
| An agent that rests with open wishes | It is asked once for each state of the list, and `kits.wishes.push` turns that off | 82. Until all are done (30): a wish that waits on a person costs replies without end |
| A new session in the folder | It is told what is open, what holds always and that more was done, and waits for a word | 80. It goes on by itself (40): opening a window would spend |
| Worktrees | All of a repository have the list of its main folder, and each agent goes on with what was asked in its own | 86. A list for each worktree (45): what he asked in one is unknown in the next |
| What holds in all his projects | `rule1` in `$FURB_HOME/wishes/rules.toml`, only when he says that it holds everywhere | 84. Each rule everywhere (30): a rule of one project binds another |
| All that he said of one thing | Each message is a file in `.furb/wishes/said`, and `messages("wish3")` gives them whole, also from sessions that are gone | 88. The words on the list alone (50): what stood around them is lost |
| Who proves a wish that he did not hear | An agent, once it read `messages()` of it | 82. Any agent at once (40): it proves the few words that it knows |
| Who is a person | A name with `@`, but for `@furb`, which is furb itself | 95. Each name with `@` (0): a notice of furb became a wish |
| What the window shows | Under his message what is done, dropped or a rule. Over the input one line, when more than one is open or no message in the room says the one that is. A name such as `wish3` only on the chosen row of `/wishes` | 88. A line only for more than one (70): it hides what an earlier session left open. All of it at each place (20): one request stood there four times |
| Its name | `wishes`, with `wish`, `prove`, `drop` and `reopen` | 80. `tasks` (45): asyncio has that word, and a task is what an agent makes of a wish |

- `prove()` with no name runs each kept proof again, and a wish whose proof fails is open again.
- The exit code is read from the `Out`, never from a refusal: `bash()` raises nothing for a search that finds nothing or a pipe that was cut, and `test -f a.txt` once proved a file that was not there.
- A wish that is over is told with all the words that were added to it. Without them a new session left out half of what he had asked.
- A file that a person broke by hand is never written over, and the agent and the window say what is wrong in it.
- A part `hides` of the window says which acts are housekeeping of a kit, so its own files are no work that a person must look at.
- `check/ready.py sonnet wishes` shows it on a real model, and `check/window.py wishes` in the window through a lost session.

### 25. A choice put to people

The kit `choose` does it, through the doors of any kit. It makes no new call: a choice is an ask to people, so the log, the room, the rights and
the first right answer are those of each ask.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where the answers stand | In the type, as `Literal[...] \| str`. Any client can offer them, also one without the kit, and his own words always pass | 85. In the text, as Markdown that the window parses (45) |
| Where the look of each stands | What it does, its preview, what is recommended and the deadline go beside the type, in the place of the first replies | 85. A new kind of call (30), which Rust would have to know |
| Several questions | Several calls, awaited together. The window shows all that is open as one card with a tab for each | 90. One call with a list (60): a second form for the same thing |
| The name | `choose` | 84. `question` (60), a word that the core needs for other things |
| When the card takes keys | Only after tab or a click. A person who types a message never answers by accident | 95. As soon as it shows (0): it takes keys that he types |
| What a digit does | It moves, and enter sends. A second click on the same answer sends too | 85. It sends at once (60): a slip cannot be taken back |
| When an answer goes out | One by one, so the agent goes on with the first at once | 85. All at the end (60) |
| Nobody answers | The agent waits. With `within`, its recommendation holds after that time, and both sides are told | 80. Always a time limit (30) |
| An answer with several parts, such as `{"ok": bool, "why": str}` | One part after another in the same card, with those already given above it. Backspace goes back | 88. All parts at once (70): more keys to learn, and a second form of the card |
| What moves when the card takes the keys | Nothing: the card and the input keep their height, so two presses at one place choose and answer | 90. A line of help that comes and goes (30): the second press met another choice |
| Another person was faster | The card stays until he goes on, and says who answered what. The words that he typed become his message | 88. The card goes (20): his next keys land in the message |

### 26. The words

A name is one that an engineer knows from elsewhere (92). Names of our own (35) read well to who made them: shown alone, `heir` was read as a successor, `craft` as
skills or tools, `trial` as a dry run and `mine` as the agent of the code. Each name and two or three others went to gpt-6.1-terra and to Sonnet with no other text, twice,
and the one that both read right stayed. A close call went to the more common word.

| Now | Before | What decided |
|---|---|---|
| agent, `start_agent()` | was `mind, chain` | 95. The core says agent of what it runs, so the function of the kit has a verb (88). `agent()` (55) reads as either |
| ask, `answer_type` | was `prompt, shape` | The owner chose ask. A type (60) hides whose it is |
| answer, say | was `close, tell` | 92. They name what a person does |
| call, `finish()` | was `act, done()` | 85. It is made, runs outside and ends |
| history, inbox, unread | was `turns, news` | 90. Every model knows them |
| `first_programs` | was `craft` | 90. `setup` (60) and `first_replies` (55) hide that programs run |
| `hearer()`, asking, `to_inbox()` | was `heir(), mine, say()` | 80. Helpers that a model reads but never calls |
| `cancel_deadlocked()`, `in_history()`, `shorten()` | was `free(), holds(), cut()` | 88. Each says its whole effect |
| `test_on_past()`, `compact()` | was `trial(), shrink()` | 85. `replay()` (70) does not say that nothing changes |
| entry, record, undone | was `fact, took, cut` | 85. As every log says it |
| sandbox, snapshot, interpreter | was `heap, image, guest` | 90. The first two are what others call the same things |
| supervisor, socket, instructions, widget | was `keeper, door, doctrine, part` | 90. One known word for each |
| the kit agents | was `chains` | 88. `team` (72) says less of what it starts |
| kit | the same | The owner likes it |

A session from before cannot be played, since its programs
call names that are gone, so furb refuses it and says so (88). To keep old names beside the new ones (30) would teach a model both.

### 27. The one door for who works on furb

"and a xtask crate for optimal DX (agents and humans) ?". `cargo xtask` checks, lands, runs, measures, begins a kit and releases.

- **Where a check is declared.** In the head of its own file, which `uv run` reads too, 92. A table in Rust 58, one list in Python 40: nine of
  fourteen open branches had edited that one list, and all of them would conflict. A file of `check/` with no head is a fault that names it.
- **What runs.** Each check with no proof for the digest of all that it reads, 90. The paths of the diff 60: they forget what a merge brought, and
  run again what held. Everything each time 20. A proof stands in the git folder, so every working copy shares it. A check that does not say what
  it reads reads all, 95: a head that forgets one place would hold on a text that nobody proved, so it must say too much before too little.
- **What is Python.** The checks, what runs them and `land.py`, 84. Rust 55 for each of them: they start programs and read files, they play the texts of the agent, which are Python, and the wall of
  12,000 lines of Rust is for what a person runs.
- **What a landing waits for.** Its build alone, 95. The owner: "vouloir tout le temps prouver et vérifier, on perd énormément de temps" and "il vaut mieux
  ship fast to learn". Every short check first 30: at a load of 50 to 100 a dozen branches waited for one landing. A build that fails moves nothing, since then
  nobody could use the rest.
- **When the checks run.** All of them on main after a landing, 92: those of a change by `land --after`, the others by `land --after --long`, each in a
  tree of its own. It says of each fault what changed since that check last held, and the owner of that repairs it before his next step. In one tree 45: a
  round took 36 minutes under load, so a fault that shows in one minute was told after forty. Three of the long ones at once at most, since they wait by the clock.
- **What runs on Linux.** The checks of a change by `gh workflow run whole`, 80, in `.github/workflows/whole.yml`. No work waits for it. Once a day
  85, as soon as main holds each check there: until then it is a red mail each morning that says what is known. At each push 45: the
  repository is private, so each minute there counts, and it has a hundred pushes a day. Only a Mac builds the interpreter, so a release of the repository with the
  digest in its name holds it. After a new `interpreter.lock` that run fails until the release stands, and says the command that makes it.
- **What a check may not trust.** The names that git gives a hook, such as `GIT_DIR`, 95: `check/all.py` and `check/kills.py` drop them first. A `git init` of a check wrote
  `core.bare = true` into this repository, and no branch could land for 42 minutes.
- **What a commit says.** What the quick checks find wrong that the commit before did not have, in 3 s of processor, 88. It refuses nothing, and the push goes
  beside it. All checks of a change 45: 60 s of processor at each commit of each agent. Nothing 40: a fault was seen first on main, by another. `check/all.py`
  puts the hook in its place, since git takes none from a clone.
- **What makes a build fast.** Cargo alone, and a new working copy that takes `target` by `cp -c`, 88: all that is built is there in 30 s, and a build after an edit took
  6.4 s. mr-boxington 2.4.0 40: a cold build with its store took 278 s in place of 349, and one after an edit 12.2 s. One run of each, on a busy Mac whose disk was so full that
  it dropped a part of its store: measure again before it is taken for cold builds.
- **What keeps it fast.** The checks of a change fail together when they take more than 120 s of processor, which is 30 s on four cores, 88. The owner: "this
  new command fail if it go above 60s, always". By the clock 40: at a load of 86 the same work took nine times as long, and each run would fail. What it showed
  first: the 11 planted faults of `commands` took 107 of its 117 s, and end now at the first fault that they show, in 11 s for all.
- **Which program others use.** `target/ready/furb` of the main folder, the newest that was built, 90. Each landing puts it there whole, by one rename, so a kit and
  the window are tried on it with no build. The newest that was proved 35: it stands still while a check is red.
- **When the planted faults of the random orders play.** Once on main after each landing, 92, and by name in the branch that adds one. In each check of
  each branch 35: 600 walks and 47 scenes took 16 s of processor, and 195 s with 126 planted faults. Never by themselves 10: a law that sees nothing
  any more would stand. That each one still has its place costs nothing, so the short check says it.
- **How many build at once.** As many as are asked for, 88: each working copy builds into its own folder, and cargo itself lets one build at a time
  into a folder. Three locks tried in turn 70: a second bound beside the one on all heavy commands, and code for it. One lock for all 30: one check
  held it for 187 s while five commands waited, at a load of 18 on 14 cores.

### 28. Memory

Every allocation counts: arenas and allocators fit to each need, and no global one of ours.

| Option | Weight | Why |
|---|---|---|
| **Borrow first, then memory that fits the work. The global allocator stays under what lives as long as a session, and under the crates of others** | 88 | A borrow needs no memory at all. What is left is of two kinds: all of it ends with a step, or it comes again and again. |
| Each value in an allocator of its own | 35 | On stable `String`, `HashMap` and `Rc` take none, and neither do SQLite, serde_json and wasmtime. A message would lose some 9 of its 28 calls, for a copy of each such type in our code. |
| Another global allocator | 0 | He refuses it, and it makes each call cheaper where the call itself should go. |

- What ends with a step of the window stands in an arena that the next step finds again. Nothing in it is freed alone.
- Its lists are those of `bumpalo` itself (86). An allocator of our own under the `Vec` of std (50) needs `unsafe`, and gives nothing more here.
- The work of the loop of a session takes a place that is free, so work that comes again takes no new memory.
- A row of the log goes from the page of SQLite into the bytes for the client. The answer of an agent is read where it stands in its memory, and
  a file that holds a memory is mapped into it.
- A test counts each call of the global allocator, also those of the crates, and holds it to a bound from both sides (90): more than three
  calls under the bound fail too, since a needless copy would pass there. A bound from above alone (55) lets the count grow back.

| Path | Calls at most | Counted | Of these in the crates of others |
|---|---|---|---|
| A message, from the socket to the log, the agent and back | 30 | 30 | 21 |
| A step with a call and its end | 67 | 67 | 46 |
| A key in the window | 13 | 12 | 12 |

- The second copy of what a person says takes 8 of the calls of a message. Each time that another program runs in an agent, the kernel tells the host its
  name for two calls, so what the kernel hangs on a task runs in the context of that task.
- An open is told and has no bound (74): some 38,400 calls and 8 MB, nearly all to read the settings and the kits. That number moves with each
  setting, so a bound (52) would fail for changes that waste nothing.
- `cargo xtask check counts` holds each path to its bound, and `cargo xtask check counts:key` tells also the lines that take the most for a key. It is
  a check of its own (85), since a kit or the engine moves a count as well, and the tests of the crates run only when Rust changed (60).
- A round of a message waits for the answer to its own line. When it waited for any entry, one that a kit said at the start let several lines
  arrive at once, so the count was 21 or 24 by chance.

### 29. What furb-land teaches

`check/lessons.toml` holds each mistake of furb-land by its cause, with what makes it impossible here or the gap and who repairs it, and each good part. `check/lessons.py` proves it at each landing.

| Form | Weight | Why |
|---|---|---|
| A list in TOML that a check proves, asked by file or word | 85 | An agent reads the ten lines of its file. A dead reference, an empty law and a gap with no owner are faults |
| One check with a proof for each old symptom | 70 | It proves as much, but a new fault of an old cause finds no place in it |
| A tag at each test | 62 | The cause and the good parts have no home |
| A skill | 40 | It is read whole, and nothing proves it |

It is sorted by cause since one cause made many faults: the loss of 22 December is one case of "what matters stood where something else may delete it, and nobody had decided so". Four readers of 2,533 repairs gave seven causes that the owner had not named: a check that is right and late, a rule that guesses by a proxy, a failure made final, an interaction with one side alone, a name that is unique in too small a place, code that ends all on another type, and a window with no rule for its look.

- **Learnings before a compaction**: the kit `learn` asks an agent what its past taught, while it is whole, through an event `shrink` of the kit `compact` (88). In the question of `compact` itself (55), it would pay each agent for it and know the texts of a project. After the compaction (10), the past is gone. It is off by default, since not each agent has something to teach.
- **A step back in the middle of work**: `learn` also asks after each 15 minutes of work which step cost the most, and wants a change and no report. Work that ends brings the question (90), so an agent at rest or a night that was off costs nothing. A timer (45) asks who does nothing, and keeps furb from ending a program that nothing can wake. A line in the text of each agent (25) is paid by all and forgotten in long work. A count of replies alone (60) knows no minutes. It counts from the end of the last question, so its own work brings no next one. Five replies must stand between two, and since a person spoke while the agent works. A copy begins its own count. One long program that waits brings no question, which is for `patience`.
- **A ceiling and a hold**: the kit `ceiling` asks a person with a call that comes first, so no model is asked and each window shows who can act (90). A state `paused` in the engine (45) is a second way to stand still, with a silence of its own. A model that is told its budget (30) can pass it.
- **Refused**: a wall in lines for Python (35), since what a model reads has one in tokens and the rest is read by nobody at a start. A review by another model at each landing (40): it costs ten minutes for each of 100 landings a day, and it found its 13 faults on the whole, not on a change, so it runs on main at each `ready`. A log of what a person looks at (20), since nobody asked for it and it is his own. Monty and Lua as interpreters, run again (15): `check/interpreter.py` runs the hard proof on the one that was chosen.

### 30. What comes from elsewhere

Each kit here reaches out by a command of its own program, so the core got no door for any of them, and `furb:kits/<name>` shows all of it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| A kit of a stranger | `/install owner/repo` clones its repository into the home of furb, links its folder into `kits/` and turns it on in the open session | 90. A copy of the folder (55): nobody can say which commit runs, or what you changed in it. A registry (30): one more service, for what git does |
| Its version | The commit of the clone runs until `/upgrade`, and a version that you named stays | 92. The newest at each start (15): code that nobody asked for runs with your rights |
| Your change in a clone | `/upgrade` leaves it alone and says so, and `/uninstall` keeps the clone | 95. Throw it away (0) |
| The name of a kit that comes with furb | The installed one takes its place, and `/install` says so | 82. Refuse it (50): a stranger could then not replace what is built in |
| Trust | `/install` says that the program of the kit runs with your rights. A sandbox waits, as decision 14 says | 75 |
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

### 31. Live talk

The kit `voice` lets a person talk with a session from his phone. The core and the other kits know nothing of it: its server is one more client of the
socket, so what is said stands in the log like what is typed.

| Question | Answer | Weight |
|---|---|---|
| Who answers | An agent of its own on a fast model, `voice`, which hands work to `main` by an ask that it does not await | 88. The main agent (40): he waits while it works |
| What runs the server | A `bash` of that agent, begun by a hook, again after each end. `kits.voice.on` is the one switch, and all of it goes with the kit | 90. A process of its own (60) outlives the kit |
| How a word of his enters | As a message to the room of `voice`, with what he did not hear in `about` | 88. An ask for each piece (55) answers one thought twice |
| When his turn ends | At once, after 0.8 s of quiet, when the model Smart Turn finds by his voice that he finished (over 0.97) and his words do not stop in the middle of a phrase. Else after 1.8 s, or 2.5 s when either says that he goes on. It runs on this machine, and until it is loaded the quiet and the words decide | 88. The quiet and the words alone (75) wait one second more each time. The model alone (45) cut 5 of 98 French pauses. `heard.jsonl` keeps what it found for each of his pauses, to set the bound on them |
| What he heard | What played by the clock. The phone has the sound long before that | 86. What the phone acknowledged (30) loses what he cut |
| Where words stand before the log has them | On the disk of the phone, then in one SQLite file of the session. A sound becomes a message in one transaction | 88. Files (60) |
| When a sound of work comes | Only after the daemon answered just then that an agent thinks or works for him | 92. A timer (5) sounds also when all stands still |
| What that sound is | A recording of a hand that types, in runs with a rest between them | 90. A plain tone (0): he refused it |
| How the voice plays | As a media stream through an `<audio>`, since WebKit takes only that out of what the microphone hears | 86. Straight from Web Audio (40): the phone can hear the voice and take it for him |
| How the phone reaches it | `tailscale serve` in the foreground, so nothing of it stays. Only the login that owns the machine may speak | 88. A setting of Tailscale that stays (40) |
| How he finds the page | `/voice` writes its address and a code for the camera, as text, so any window and any terminal shows it | 90. A part of the window (55): more code for the same text |
| What becomes of a lost connection | The page keeps each packet until the server has it, and sends it again. The server keeps the phone only as long as its connection, so an answer that nobody can hear waits in the log for his next call | 90. A phone that counts as there until 12 s of silence (30) reads the answer to nobody |
| When the machine starts again | The page answers once furb is opened | 80. A service of the system that opens it (0): he wants none |
| What another agent asks him | The server gives it to `voice` once, as a message about `question`, while he is in a call, with what `choose()` says of each answer. `voice` says it in his language, and gives his answer back to the server, which takes none before he spoke | 84. The text of the question read aloud as it stands (60): it can hold code, and another language. A hook of the agent that asks (55): it cannot know whether he is there |

`kits/voice/try.py` proves this with stand-ins, its `page` in two browsers and its `real` with a real model, and it pays nothing for speech. What it
cannot show needs his yes, since each call of speech is paid, and his phone: that he is understood in a car, that the voice comes soon enough, that an
iPhone gives its microphone back after a call and a lock, and that Tailscale serves the page. After such a talk, `voice/heard.jsonl` in the folder of
the session holds each piece with its `turn` and the quiet before it: set `FINISHED` in `voice.py` on that, and never on a feeling.

### 32. Going back

A person or an agent goes back to a message, with the files as they were or not, or begins a copy there. Nothing is lost by it.

| Option | Weight | Why |
|---|---|---|
| **The same agent, by an event in its log** | 88 | Its name, its open asks and its links stay. What was left stays in the log, so going back is undone by going back. |
| A new agent at that moment | 55 | Each link to the old one breaks, and the person has to follow to another name. |
| Cut the log there | 0 | It loses what was left. |

- What the agent began since is stopped first (80), then the sandbox plays the log again from its first event (65 for a saved snapshot of each
  moment: play took 0.06 to 0.6 ms an event, and 1.92 s for 30,012 events). It hears in an event what is over and what still stands.
- The programs of that time are let go, and what a kit does for itself goes on (88). To let go of all (40) lost a skill that a message named.
- An agent has no moment before its creation, and nobody goes back to before an ask of another agent without its asker hearing it (82).
- An agent whose past does not come out again takes `/back <row>` from a person, and the text of its halt names that row (90). The core does it,
  since no sandbox is there to run a command. A new agent in its place (45) loses its name and what others asked of it.
- The event is in the core, since it cuts what is played. The files, the verb and the window are the kit `rewind`, so the core stays blind
  to them. The kit is not named back (40), since that is the word of the event.

The files, by git, in a store of its own beside that of the project (83). A commit or a stash of the project (58) changes what the person sees.

- They are kept from the moment that somebody speaks, and the model waits for that one second at most (88). What takes longer is read beside the reply,
  and counts when it is done before the first work: else that moment has no files, and who goes back reads why. To hold the first command (60) needs
  two kits that stop calls. Five seconds before each first answer (20) kept nothing in a folder with 55 repositories, whose files `du` walked.
- A repository inside is of its own: it is counted, and neither walked nor kept (90), as git leaves its files to it.
- Only what changed while the agent worked is taken back. What changed while it rested is of another hand and stays.
- What took long is tried again only after 20 times that time. With no git, or over 20,000 new files, the agent reads why nothing was kept.
- Each week has a store of its own, which needs that of no other week, and the four last that had work stay (82). So the oldest goes as a folder,
  with no count of what still uses it. One store with refs and `git gc` (68) packs better, and stops for good once the gc of the project took a
  file that a kept tree names. No collection (0) fills the disk. A return to what went is refused, and says so.
- A new file over 20 MB is not kept, since each change of a database would store it again (88). Its time and size are, so who goes back reads which
  of them changed and stay. A file that only git holds can go with the gc of the project.

A copy at a moment is the file of the agent up to that row. The agent itself goes back by an event and not by such a copy (88), since its name, its open asks and the way to undo it stay.

### 32. What a session owes a machine that fails

A disk that is full, a folder that is gone, a client that is stuck and a pipe each ended a session of furb-land or made it hang.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where the texts that an agent began with stand | In its log. A snapshot is only a cache: it ends with its digest, and a missing or damaged one is made again | 92. In the snapshot alone (30): one lost file ended each agent that began from it |
| A disk that is nearly full | Under 64 MiB nothing new is kept. Who asks is refused, the agent is told and waits, and it goes on by itself once there is room | 88. To end the daemon (35): the work that runs is lost to a passing state |
| A command that fills the disk | It ends past 1 GiB, or past 16 MiB with less than 128 MiB of the disk left, and the first 16 MiB of its output stay | 86. A wall on its output with no look at the disk (55): it ends honest work on an empty one |
| A supervisor with no room for the end of its command | It waits for room | 85. Bytes reserved for each job (60): a file more for each command |
| The folders of jobs that ended | They go once the log holds their end, but the last 64 of commands and the last 4 of replies. One of which a part still runs stays until it ends | 85, by count: a person finds what went wrong, and an agent the whole of an output that was cut. All kept (0): replies held 64 of the 118 MB of one session. A cut output kept for ever (40): each can hold 1 GB. None kept (30): nobody finds a fault afterwards |
| The folder of a session that was moved or replaced | Its daemon ends, and the next open serves what stands there | 88. To write its open log out again (40): two logs then say that they are the session |
| A client that does not read | Past 1 MiB unread, none of its lines is heard until it reads, so what it asks for waits on its own side | 88. No bound (5): one stuck client took 1 GB. To cut its link (60): it only looks away, and asks again |
| A path that is no regular file | Refused by name | 90. A time limit for each read (50): the thread of a pipe never comes back |
| A line that asks for nothing known | Refused with the names of its fields. An unknown field beside a known event costs nothing | 88. Silence (10): the person believes that it went |
| Who may read what furb keeps | `sessions` has the mode 0700 | 90. The whole home (55): FURB_HOME can name a folder of the person |
| A log of another program | Refused by its `application_id` before anything is written into it | 90. By its version alone (40): each SQLite file has one |

### 33. What proves that furb is ready

`cargo xtask check` is quick and judges each change. `check/accept.py` runs the check of each criterion, for hours or against a model, and keeps what
it saw. `check/accept.py --ready` runs nothing: it fails while one criterion has no proof, and the tag `ready` waits for it.

| Question | Taken | Weighed against |
|---|---|---|
| What a proof belongs to | The tree of git, 92 | The commit (70): a merge that changes nothing would end each proof. The day (0) |
| Where it stands | Beside the working copies, under the name of the tree, 88 | In the repository (30): to commit it makes another tree |
| A check that ends well and shows no control | Proves nothing, 95 | Trust it (0): a check that never failed shows nothing |
| A fault, then a run that holds, on one tree | The fault stays, 85 | The last run counts (25): a fault that chance shows would go once it is run again |
| A criterion that a person judges | His words are its proof, for that tree, 90 | Leave it out of the verdict (20) |
| A check that takes the whole machine | Runs by its name alone, while nobody else works, with one minute of load, 90 | With the rest (0): one run held each other lane for nine minutes |
| What the control of a found fault is | The build on which it was found, 90 | A planted fault for each (60): it shows less than the real one |

A proof is a file that any program of this machine can write. So it shows what a run saw, and stops no one who wants to cheat.

### 34. People

| Decision | Weight | Why, and what lost |
|---|---|---|
| **The rights and the presence of people stand in `people.json` beside the agents** | 90 | They act with no sandbox and no model, for each line of each client, and each agent has a log of its own that knows no other. A log of the people (45) is a second reader and writer of rows for ten names. The log of `main` (45) mixes what no agent hears into what one heard. A state of an agent (20) waits for its step |
| **Each window reaches its session through `furb socket`, at home and by ssh** | 88 | One way to a session, so the start of a daemon, a login and a lost link are written once. A socket at home beside ssh (55) is two ways that differ |
| **ssh lets a person in, and his key runs `furb socket <name>` alone** | 92 | The line in `authorized_keys` has `restrict,command=`, so the machine proves who he is and furb holds no secret. A login of furb (30) and a port of furb (25) are one more thing to keep safe |
| **Four rights in one order: nothing, read, speak, command** | 86 | Each holds those before it, so a person can say what a guest may do in one word. A right for each call (40) is a table that nobody reads |
| **An agent takes rights and gives none** | 90 | It does what each speaker asks, so a guest would get more than he has by asking for it. Only a command that a person typed gives a right, so the verb of the kit `invite` stands below the line of what a model reads |
| **First programs and a type that calls something need the right to command** | 93 | Both run as they stand, with no model between. To refuse them to everybody (35) takes a power from the owner |
| **A lost right ends at once what rests on it** | 89 | His windows, his commands, his asks and the questions that wait for him. To let them run out (40) leaves a guest at work who is out |
| **Who closes his window counts as gone after 10 seconds** | 80 | A link that breaks and comes back says nothing to the room. With no such time (45) each break is two lines |
| **The row of an ask names who asked, and the host writes him into the text that the agent hears** | 88 | An engine of any build takes it, and the model reads no code for it. A sixth word for the engine (0) stopped each agent that an older build began |
| **The kit `invite` writes the key, and the core knows no `authorized_keys`** | 88 | It looks at the key, gives the right by `allow()`, and only then writes the line, so a key never opens before its right stands. The same in Rust (55) was a file of its own for a thing that one kit does |
| **The session itself takes `/allow <name> <may>`** | 90 | It acts also while an agent computes for a minute. Through the sandbox of an agent (40) a lost right waits for the end of its step |
| **A key of somebody who is out stays until the next invitation** | 82 | It opens nothing, since `furb socket` asks `people.json` each time. To take it out at once (60) lets the daemon write in `~/.ssh` |
| **Each window keeps what it sent in a file of its own, and takes over that of a window which closed** | 88 | One file for each person (40): two windows of one person write over each other, and after a restart the host refuses what he did send. The files of closed windows go to the widgets, which merge them, and they are cleared only once that step held: a kill leaves an event twice, and its key makes it count once |
| **The daemon ends a window that says nothing for 35 seconds** | 85 | A machine that sleeps closes no link, so the others would read that its person is here. The keepalive of ssh (50) is a setting of the machine of the owner |
| **An answer stands in the turn of the agent under the name of who gave it** | 88 | Several people can answer the same question, and what a person said stays through a compaction. His name in the value (30) changes the type. A note with his name alone (70) loses his words at the next compaction |

A right to speak is worth the account of the owner, since an agent does what it is asked with his files and commands. The invitation says so.

### 35. A say in what commands do

A person needs a harness that he can trust with his machine and that waits for nobody without need. The kit `guard` holds both, and the core knows nothing of it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where a command is stopped | At the event `call`, in the step that made it, so it never began | 90. A wrapper of `bash()` (48): `call("bash")` and the verbs of other kits pass it. A rule of the core (40): the core then knows of guards |
| What a yes does | Another command begins in its place, and the first ends by what that gives, so the program that waited sees no difference | 84. The core holds the call until the yes (60): one more state of a call, in the log and at each restart |
| What a rule means | Its words anywhere in the command, with `*` for any text. A rule that lets run means the whole command, so nothing rides along | 86. A pattern language (55): a person reads it wrong. A parser of the shell (50): never whole, and it looks safe |
| A program that hides what it does | `writes` names folders, and macOS holds each command to them | 82. A container (45): another machine, with none of his tools. Rules alone (30): they stop a mistake and no more |
| Who waits | Only what an agent commands. What a person commands himself, and what kits do for themselves, runs | 88. All (35): he is asked for his own word |
| From the start | Off | 85. On (35): work then waits for a person who asked for no guard |

### 36. Changes as people read them

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| How a diff reaches a person | A file, `.furb/git/changes.diff`, that the window reads. Whoever calls `changes()` gets one line with its place, person or agent | 86. In a message (40): the model pays for each line that only a person reads |
| New files | An index of its own, so they show and nothing of his index changes | 90. `git add -N` in his (20): it changes what he staged |
| What he writes at lines | One message with all of it, when he sends it | 84. One message for each (55): each wakes the model |
| What a commit takes | The paths that the agent names, else all that changed | 85. Always all (30): several work in one folder |
| A pull request | The program `gh` | 80. The API of GitHub (55): a key and code of our own |
| The threads of its review | A file, `.furb/git/threads.jsonl`, that `threads()` writes and the window draws at the lines. GitHub holds the truth | 86. A copy that both sides change (35): two truths to settle |
| How an agent hears of a new word there | `threads(wait=True)`, one command that ends when a person said something new | 88. The agent looks again and again (40): a reply for each look |
| Who speaks on GitHub | 🤖 stands before what an agent wrote, and nothing before what a person wrote in the window | 85. All in the name of the account (30): nobody sees who spoke, and an agent wakes on its own words |
| A comment that GitHub refuses | It stays in the window, with the reason | 90. Lost with a notice (10) |
| What each agent reads of it at its start | One line that names its functions | 88. The functions whole (40): hundreds of tokens in each start, for what few sessions use |

## The ladder of proof

A law is held at the first of these steps that can hold it:

1. No code exists where it could break.
2. A type, ownership or a token that a use consumes.
3. One check at the socket.
4. A check of each order of events up to a bound, with no process, disk or clock.
5. The real program with real kills, after the landing.

| Law | Held by | Step |
|---|---|---|
| A past program reads nothing of the present | The interpreter links to no clock, chance or file | 1 |
| No call starts before it is committed | Only a commit makes `Kept<Call>`, and the World takes it by value | 2 |
| A sandbox steps only in a transaction | The step borrows the open transaction | 2 |
| One daemon writes the logs of a session | The lock gives the only value that opens the log | 2 |
| Nobody speaks for another | Only the login makes an author | 2 |
| The turns that a model read only grow | A list with no way to change its past, but for a compaction | 2 |
| An event counts once | A unique key of the log | 3 |
| No open ask rests in silence | The state of each ask is parsed at each step, and a wait with no call is refused | 3 |
| The function of decision 6 gives the right state | Each order of events up to a bound | 4 |
| The pages equal the log | A replay at each prefix, byte for byte | 4 |
| A change of the text cuts no program | A change at each prefix of a set of logs | 4 |
| A command runs once, and its stop reaches it | Kills at random moments | 5 |
| A loss of power loses no committed event | A full sync, tried on a real machine | 5 |

## Walls

- At most 12,000 lines of Rust that ship, the window included. Correct code is never cut to meet that count: only what is dead, stands twice or is wrong goes. Tests are counted apart and shown beside them. A line of more than 140 characters counts as two, and `check/size.py` holds the wall at each landing.
- At most 6,000 tokens (o200k) for the engine with agents, compaction, memory and skills, and 2,000 more for the instructions.
- One command checks everything. It fails past its own bound of work.

## Order of work

1. The log, the sandbox, the step, jobs and files in Rust, with a scripted model. The first test kills it at random moments.
2. One provider kit for Claude and a command line. From here v2 edits, checks and commits its own code.
3. In v2: the check of each order of events, then `test_on_past()` and `change()`.
4. In v2: agents, compaction, memory and skills as kits.
5. In v2: people, the socket and the window.
6. In v2: more providers, then other machines.

## What is shown, and what is not

Shown on a sketch of 215 lines of Python: 8 rounds with 4 kills had no fault, and the pages equalled the log byte for byte. A host that
starts a claimed job again failed in 2 of 9 rounds, so the test can see that fault. The maker of the sketch reports 60 rounds with 320
kills and no fault.

Not shown: any line of the Rust, a real model on this text, a session of real size, a loss of power, a view, and
the undo of a step. The library of the interpreter comes from a build published by one person: v2 must build it from the source of CPython.

Not shown either, since only a person can sign in: a finished sign-in to a server of MCP, and the models of ChatGPT on a real account. `kits/mcp/try.py`
and `kits/codex/try.py` play both on stand-ins. The server of figma answers 403 to a program that it does not know.

## What proved false

- **Who may only speak runs no code.** The first programs of an ask and a type that calls something ran with no model between. Both need the right to command now, and `check/breaks.py rights` holds it.
- **One more word at the end of an event hurts nobody.** An agent keeps the engine of the build that began it until it changes, and that engine passed over an ask with a sixth word, so nobody was ever answered. `check/breaks.py build` holds it.
One entry for each belief that a run or a question overturned: what was believed, what showed it false, what changed.

- **A build can hand over in two processes, or a text can be taken when it compiles.** An agent that hears nothing any more compiles too, and two daemons hold the door for a moment. A copy of each open agent now lives on before a text is taken, and one process becomes the next build.
- **What a model read first can be made again from the changes.** The instructions are no change, so new ones stood under the old past, or were lost. The log now holds that text as it was sent.
- **A trial has only a model to answer.** A kit held the model back until a command of its hook ended, so every text was refused as deaf. The trial now ends such a command too.
- **The counter names a call wrongly after a restart.** Two later probes held with a counter, once results came back in the order of the record. The order carries the replay. A call now takes its name from its row in the log.
- **The changed memory of an agent can be saved at each step.** To find the changed pages alone took 8 ms. It is now saved after a number of events or at rest.
- **A save of the memory is cheap once the changed pages are found.** The search took 8 ms, and nobody measured the write. In five of seven samples of a slow command the thread of the daemon stood in that write, for up to 4.4 s. Another thread now writes it, and `slow` of `check/breaks.py` holds a command against a disk that gives nothing.
- **A clock can bound a step.** Seven runs of one endless loop stopped in seven different states. Fuel stopped each at the same instruction.
- **A reply can run once it is whole.** This broke a rule of the owner that the design had missed. Each statement now runs as soon as it is complete.
- **A kit can remember what the model has read.** Random orders broke it three times: after a copy, after a compaction, and when a change was told and its base was gone. The kit now looks at the turns themselves before it trusts what it holds.
- **A model that is asked for a program alone writes a program alone.** Haiku put a sentence before it, or a stray line such as `= None`, or an indent before all of it, and each cost a reply. `interpreter/kernel.py` now turns such words into comments and moves the program to the left. At the end of a task it wrote words alone, three replies in a row, which the room now says as a `say()`. `check/replies.py` holds it.
- **A reply that is no program raises.** A call of a tool written as JSON is a dict to Python: it ran, did nothing, and its agent read no word. A value alone and an `<invoke>` tag are now a fault that says what to write, and each other reply that Python cannot read is told what a reply is.
- **An agent that cannot go on asks who gave the whole task.** The question of an agent that cannot go on with a part names the ask of that part. When who gets it has no answer either, he asks who gave him the whole (90), or the people once the part is over, and a missing login goes to the people. He finds the part by who does it, since each agent counts by itself (85): its number (10) is that of the other. To ask back who asked (5) let two agents ask each other for ever, and each reply is paid.
- **A text can tell a model to put what it thinks into comments.** With the line "What you think stands in a comment." Claude refused 13 of 15 asks on Haiku, and none of 45 without it. No text of furb asks a model for its thinking.
- **Wait for all that an ask started before it can close.** A close then ends work that was given away. A close is now only an answer.
- **The core can have a door for each built-in kit.** It had a call for memory, one for skills and one for compaction, so it knew all three. Those doors are gone: files, an agent and `forget()` serve any kit. `check/apart.py` holds it.
- **The design can stand in Markdown files of its own.** Nothing gives such a file to an agent after a compaction. It now stands in this skill, and the criteria in `AGENTS.md`.
- **A copy can cancel the programs that it took from its source.** A cancel runs their `finally`, so the cleanup ran twice, and what the collector of Python found ran too. A copy now holds them for ever, and no wake reaches them.
- **A job with no end and a free lock was cut.** Only its supervisor was killed: the command went on past its limit while the log said that it had ended. Another supervisor now takes over.
- **A call that is stopped is over.** It ran after its stop, when the stop came before its folder. It now stays open until nothing of it runs.
- **A step that raises can be answered with a fault in the place of its event.** The fault of a real session lay in what already waited, so each later event failed too, and the session stood still with nothing said. A step now takes away one thing more at each try.
- **The name of an agent and the row of an event are chance enough.** Each new session drew the same numbers, and a copy drew those of its source.
- **The agent that takes an ask away tells who asked.** A person who stopped it, or a step that was cut, left the asker waiting. After each step the daemon now ends each ask that its reader heard and no longer names in what it waits for.
- **The door can judge an answer of a person.** It knew no type, so any value passed. The agent that asked now checks it by the same function as `answer()`, and a value that does not fit is a step that is undone.
- **A key of a client is enough.** Two people could use the same one, and one key answered two questions. The log now holds it with the name of the person, and the same key with other words is refused.
- **The last saved pages are what a copy begins from.** They were older when its source was computing. A copy now plays the events after them again, as each open does.
- **A kit that is off ends when its hooks are gone.** Its programs still ran and its calls still came home to nobody. It now ends each of them by name, and the random orders hold it with a planted fault.
- **All that runs is text for the model.** The code of commands and of kits that come and go took room from what a model must know. It now stands below a line of `text/engine.py`: it runs and changes like the rest, and a model reads it when it asks.
- **An agent knows what it said.** Its program told a word that a command had printed, and the agent, asked for that word, ran the command again: it reads its programs, and a text that one works out stands in none. It now reads such a text in its next turn.
- **Only the code that we wrote runs in a step.** The collector of Python ran the cleanup of a lost program in the middle of a loop over the calls, which started a call and broke the loop. It now runs under programs and kits alone, and a scene of the random orders collects at each line.
- **An event in the queue is known to its reader.** A stop was over and a file counted as read before the agent had heard so. A kill then lost the stop, and a write replaced a text that nobody had read. Only the step that takes the event counts now.
- **What stands where furb keeps a file is a file of furb.** A window of furb-land wrote its state over a record of 966 MB, and the host took the rest for a torn new life and deleted it. v2 took an empty log for a new session and deleted whatever stood at its socket. Each file now says what it is, and any other one is refused or set aside.
- **One turn for each file in the session keeps its writes apart.** Two sessions in one folder lost a change of each other. The lock now stands on the folder itself.
- **Random orders reach what a person can do.** They had no disk, no process and no second session, never stopped the room, and no program waited again after its stop. An outside review found 13 faults while every check was green. A stop of the room and such programs are now among the orders, and `check/breaks.py` plays the rest on the real program.
- **A brief with the code, the bounds and the proof is enough.** The window was built from such a brief and worked, and nobody had designed it by the rules of the craft, since the brief named no skill for that. The instructions teach what the best person of the craft would want in hand, and an ask brings each skill that it names with `$`.
- **The cache of Claude is worth an hour.** The kit asked for one, and each write cost 2 times the input. A compaction makes each later request shorter, so 5 minutes and a compaction at rest cost 16% less.
- **What one process says of the login holds for all.** One "Not logged in" stopped each session of the Mac for a minute at a time, while the same login served others. Each ask now finds out for itself.
- **A check that stands in a kit is run.** `kits/*/try.py` was in no list, so only its author ran it. `check/all.py` now runs each one.
- **What shows in an open window shows in the next one.** A window that opens loads the kits by name, so a kit before `furb` was laid under it, and its part was gone. furb now always comes first, and a case opens the window again.
- **One timer can stand for the patience of an ask.** Two calls at once left the timer of the first behind, and since a timer can wake a program, `cancel_deadlocked()` never ended one that nothing could wake. Each wait now takes its own timer away.
- **Credits are one entry of an ask.** One flag said that a reply was billed, so the reply of one account was told as paid by the credits of another. The program now keeps the names of the accounts that are billed.
- **A text that still stands in what a model reads stands there with its changes.** The rules of a folder stood whole, their change waited to be read, and a copy of the agent lost it: the copy took the new rules for known. A compaction can take the base and leave the change. `kits/memory` now holds which part of the past gave each text, and trusts one only while that part stands.
- **A reply asks with the turns that its agent has.** The engine compared only the first turn with those that the provider had, so after `forget()` that kept the first one, a model was asked with its old past and did its last program again. It now counts the leading turns that are the same, and `check/orders.py` compares what each reply asks with. The walks had only compared the past of the agent.
- **A planted fault that a walk sees is seen by its law.** A change of a comment alone counted as seen: one walk of the later seeds broke on the right text too, and nobody had played those. A walk now proves a planted fault only when the right text holds in it, and `check/orders.py` names the one that does not.
- **A kit can follow a call by `add_done_callback`.** Each callback on a call counts as a program that awaits it, so a stop left the question open and told its end to nobody. A kit wraps `made` and `cancel` instead.
- **What Python prints of a type is a text that names it.** A date, a class or `type(None)` broke the step of the agent that was asked, and who asked read only that he was told to stop. `typed()` of the kernel now writes the text of each type that JSON holds, and refuses any other one at the line that asks.
- **A word between two agents needs one transaction over both.** That was the reason for one file for all of them. The old store already took two: one for the sender, one for the reader. In a probe of two files with 500 kills, the key of the call lost no word and doubled none. The same run without a key doubled 132. Each agent now has a file of its own.
- **A copy of an agent may keep the keys of its source.** A question to a new copy, with a key that the source had seen, got the answer of the source from before the copy was born. A copy now begins with no key of a client, and `check/breaks.py inherited` holds it.
- **What stands in the queue of an agent is heard.** A word of one agent to another lay in a queue that nothing woke, and three cases of `check/breaks.py` stood still. The daemon now steps each agent until none of them wants more.
- **The words of `consult()` were enough for a race of models.** Sonnet found no way there to name a model, made its agents by hand and left all three alive when the race was won. The text now gives `start_agent("judge", "haiku")` as who answers, and each run since ended its agents.
