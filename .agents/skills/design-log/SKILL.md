---
name: design-log
description: Use before you change or judge what furb keeps of an agent and how it goes on after a kill: the interpreter, its log, a spare, the saved memory, a step and its undo, the name of a call, time or chance.
---
# Decisions: the log and what plays it

One agent is one file, and all that it is comes from that file. How to change the tables stands in `sqlite`, how a decision is taken in `design`.

## The interpreter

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

`interpreter/build.sh` makes it from the source of CPython, and `check/interpreter.py` proves that two builds give the same bytes and that the
same events give the same memory. An earlier project ran stock CPython in WebAssembly too and left it: it kept the interpreter shut by patches from
inside, where here the host gives each import, so there is nothing to shut.

## The one truth

One SQLite file for each agent. Its log holds each event that the agent heard, and each call that this event caused. The memory of its
sandbox stands in the file `pages` beside it as a cache: it can be thrown away, and the events then make it again. A long text stands
once in the table `long`, by its digest. Everything else derives from the log.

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

The file carries the version of its tables (93). It refuses a log of a newer furb, and one from before each agent had a file of its own, and each stays as it is. A log between the two is brought up in the transaction that opens it (`tables.rs` of `furb-log`). Refused: to look at each start which column is missing (45), since an older furb then writes into a log that it does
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

### When the log itself is lost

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

## A step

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

## The name of a call

The place of its row in the log of its agent (90). No counter exists, so two calls of one agent can never share a name. Outside its log a
call is named with its agent, as the key of a word to another agent is.
Refused: a counter in the sandbox (70), since a copy repeats it. The word, the task and the place (60), since it is long and only needed
where programs run again.

A call that makes an agent stays open until the creation of that agent stands in its log, and the creation is the first event that the agent hears.
A kill between the two says the call again at the next start, and its key finds the file that was made. So one call makes one agent, and no
copy ever takes itself for its source.

## Time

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
  step by a number. The computation on which the interpreter was weighed took 1.56 times as long with fuel, and 1.3 times with a clock. The log still says
  that a step was cut, since another version of the engine may count otherwise.

The price: time stands still inside a step. A program that times a loop of its own reads zero, and it measures with a command instead.

## What proved false

Each was believed, and a run or a question showed it false.

- **The counter names a call wrongly after a restart.** Two later probes held with a counter, once results came back in the order of the record. The order carries the replay. A call now takes its name from its row in the log.
- **The changed memory of an agent can be saved at each step.** To find the changed pages alone took 8 ms. It is now saved after a number of events or at rest.
- **A save of the memory is cheap once the changed pages are found.** The search took 8 ms, and nobody measured the write. In five of seven samples of a slow command the thread of the daemon stood in that write, for up to 4.4 s. Another thread now writes it, and `slow` of `check/breaks.py` holds a command against a disk that gives nothing.
- **A clock can bound a step.** Seven runs of one endless loop stopped in seven different states. Fuel stopped each at the same instruction.
- **A step that raises can be answered with a fault in the place of its event.** The fault of a real session lay in what already waited, so each later event failed too, and the session stood still with nothing said. A step now takes away one thing more at each try.
- **The name of an agent and the row of an event are chance enough.** Each new session drew the same numbers, and a copy drew those of its source.
- **The last saved pages are what a copy begins from.** They were older when its source was computing. A copy now plays the events after them again, as each open does.
- **Only the code that we wrote runs in a step.** The collector of Python ran the cleanup of a lost program in the middle of a loop over the calls, which started a call and broke the loop. It now runs under programs and kits alone, and a scene of the random orders collects at each line.
- **An event in the queue is known to its reader.** A stop was over and a file counted as read before the agent had heard so. A kill then lost the stop, and a write replaced a text that nobody had read. Only the step that takes the event counts now.
- **What stands where furb keeps a file is a file of furb.** A window of furb-land wrote its state over a record of 966 MB, and the host took the rest for a torn new life and deleted it. v2 took an empty log for a new session and deleted whatever stood at its socket. Each file now says what it is, and any other one is refused or set aside.
- **A word between two agents needs one transaction over both.** That was the reason for one file for all of them. The old store already took two: one for the sender, one for the reader. In a probe of two files with 500 kills, the key of the call lost no word and doubled none. The same run without a key doubled 132. Each agent now has a file of its own.
- **A copy of an agent may keep the keys of its source.** A question to a new copy, with a key that the source had seen, got the answer of the source from before the copy was born. A copy now begins with no key of a client, and `check/breaks.py inherited` holds it.
- **What stands in the queue of an agent is heard.** A word of one agent to another lay in a queue that nothing woke, and three cases of `check/breaks.py` stood still. The daemon now steps each agent until none of them wants more.
