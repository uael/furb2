# furb v2: the design

A session is a room. People and chains talk and work in it. A chain is a model with a living Python: each of its replies is a
program, and the names that it binds stay. One daemon owns every session, and each client reads and speaks through one door.

Each decision below stands with its options and a weight from 0 to 100. When two options are close, the one that leaves fewer
classes of bugs possible wins. A decision changes only when a proof here turns out false, and then this file changes first.

## Decisions

### 1. The interpreter

| Option | Weight | Why |
|---|---|---|
| **Stock CPython as a WebAssembly guest in the daemon** | 86 | No clock, chance, file or address enters but by a recorded event, so a past word cannot read the present. Words that wait survive a KILL. A copy of a chain takes its running words too. A step that goes wrong is undone. An open runs no past word again. |
| One native CPython process for each chain, which outlives the daemon | 72 | Native speed. In the sketch, 21 of 27 plain reads gave another value in a new process, so it needs a guard, and the guard had a hole. A lost process runs every past word again. |
| One native process for each chain, a child of the daemon | 68 | One path for each start, but its cost grows with the past. |
| Monty as published | 45 | Parts of Python are missing. |
| Lua | 30 | Models know Python better [inferred]. |

The price: on one mixed computation, the guest took 82 ms and native Python 36 ms. A word has no compiled package such as numpy.
A heap loads only in the guest that made it, so a session names its guest by digest and keeps it. It moves to another guest by a
replay from its first event, when each act comes out equal.

### 2. The one truth

One SQLite file for each session. Its log holds each event that a chain heard, and each act that this event caused. The pages of a
heap stand beside it as a cache: they can be thrown away, and a check compares them with the log byte for byte. A long text stands
once, by its digest. Everything else derives from the log.

Refused: a heap as the only truth (20), since nobody can read it. A text file of lines (58), since it has no transaction and no key.

### 3. A step

An event, the acts that it caused, the state of each open prompt and the changed pages stand in one transaction, or none of them does.
What a word does between two awaits is thus one step. When a step runs past its limit or breaks a law of the door, its transaction
goes back, the log keeps the event as cut, and the chain hears why. A replay skips an event that was cut, so no limit of time enters it.

### 4. The name of an act

The place of its row in the log (90). No counter exists, so two acts can never share a name, also across chains and copies.
Refused: a counter in the heap (70), since a copy repeats it. The word, the task and the place (60), since it is long and only needed
where words run again.

### 5. Where the rules of a session live

In the Python text that the model reads and that runs in its heap (82). A chain can read the rule that wakes it, and change it with no
build. Rust checks what comes out at the door: each step must give each open prompt exactly one state, and a wait must name its acts.
Refused: all rules in Rust (68), since chains could then be no kit and each change would need a build. A judge process beside the
chain (55), since it is one more truth.

### 6. Who speaks next

Each open prompt is exactly one of these: it is due, its word runs, it waits on named acts, or it waits on a person. One function gives
that state after each event. Its result is recorded, and each client shows that value and computes none.

### 7. What runs outside

A command, a reply of a model and a program of a kit are jobs. A job is a folder. The daemon takes its lock and hands it to the job,
whose processes hold it, so the lock is free only when nothing of the job runs. Its end is a file that arrives whole. No job is a child
that an end of the daemon can cut. A job with no end and a free lock is told as cut, and it never starts again by itself.

### 8. The room

Each message says who said it, to whom it goes, and what it is about: an act, a place in a file, or nothing. The daemon writes the
author from the connection. The sender names the reader, so people can talk without waking a model, and a chain hears that talk later as
one block. A thread is a kit that groups messages by what they are about (89 for the room, 38 for threads in the core).

### 9. The core and its kits

The core holds words, acts, prompts, crafted first replies, the room and who speaks next. Chains, compaction, memory, skills, each
provider and each view are kits, and they use the same door as the kit of a stranger. The core answers a prompt with no kit loaded.

### 10. Providers of models

A provider is a kit with a program, and an ask is a job: the turns come in as a file and the reply goes out as one. Claude has no
privilege. A reply survives a new daemon as a command does. The bytes sent are kept, and the next request must start with them, but
after a compaction.

### 11. The door

One socket. A client asks for the facts from a number on, and says events. Fields are only added, an unknown one is ignored, and an
unknown request is refused alone by its name. No version ends a connection. The door carries facts and never a layout.

### 12. The window

A terminal client in Rust that draws a tree of named parts. The parts of furb come from kits in the same way as those of a user, and
each has a public name to wrap, hide, replace or add beside. A view runs in a copy of the heap that has no door to act, so to look
changes nothing. One layout function alone hides rows, and it says how many.

### 13. How v2 improves itself

`trial()` plays the log of a real session again on another text, in a heap that is thrown away, with no model and no command. `change()`
then gives that text to the open session and cuts no word. A fault becomes a cut of the log that fails before its repair. A new build
of the daemon opens a copy of the sessions first, and the last good build stays beside it.

### 14. What stays out until the core holds

Old sessions, a second language, furb as a library, going back in time, a sandbox for commands, MCP and web in the core, and Windows.
A shape carries its version from the start, so a reader for an older one has a place to stand later.

### 15. Time

| Option | Weight | Why |
|---|---|---|
| **Time is a value of each event, and a deadline is an act** | 91 | The core never reads a clock. A replay gets the same times, and a test moves time by a number. |
| Order alone, with no time in the core | 48 | The purest form. But `sleep`, a timeout and a retry at the reset of a limit then need a timer of their own in each part outside. |
| The core reads the clock where it needs it | 6 | A past word then reads the present, and a test must wait. |

Four rules follow:

- Order comes from the row of the log and never from a time, so a clock that moves back changes no order. The daemon gives no event an
  earlier time than the one before it.
- Only a deadline that a word or a person asked for can wake anything. No rule reads how old a thing is, so silence is never a signal.
- The limit of a command belongs to its job, which counts only while the machine is awake. A `sleep` names a moment, so it ends when that
  moment has passed, also after the machine slept.
- The limit of a step is a clock of the daemon. Its result is a fact in the log, so a replay never measures again.

The price: time stands still inside a step. A word that times a loop of its own reads zero, and it measures with a command instead.

## The ladder of proof

A law is held at the first of these steps that can hold it:

1. No code exists where it could break.
2. A type, ownership or a token that a use consumes.
3. One check at the door.
4. A check of each order of events up to a bound, with no process, disk or clock.
5. The real program with real kills, after the landing.

| Law | Held by | Step |
|---|---|---|
| A past word reads nothing of the present | The guest links to no clock, chance or file | 1 |
| No act starts before it is committed | Only a commit makes `Kept<Act>`, and the World takes it by value | 2 |
| A heap steps only in a transaction | The step borrows the open transaction | 2 |
| One daemon writes a session | The lock gives the only value that opens the log | 2 |
| Nobody speaks for another | Only the login makes an author | 2 |
| The turns that a model read only grow | A list with no way to change its past, but for a compaction | 2 |
| An event counts once | A unique key of the log | 3 |
| No open prompt rests in silence | The state of each prompt is parsed at each step, and a wait with no act is refused | 3 |
| The function of decision 6 gives the right state | Each order of events up to a bound | 4 |
| The pages equal the log | A replay at each prefix, byte for byte | 4 |
| A change of the text cuts no word | A change at each prefix of a set of logs | 4 |
| A command runs once, and its stop reaches it | Kills at random moments | 5 |
| A loss of power loses no committed event | A full sync, tried on a real machine | 5 |

## Walls

- At most 10,000 lines of Rust that ship, the window included. Tests are counted apart and shown beside them.
- At most 5,000 tokens (o200k) for the engine with chains, compaction, memory and skills.
- One command checks everything. It fails past its own bound of work.

## Order of work

1. The log, the heap, the step, jobs and files in Rust, with a scripted model. The first test kills it at random moments.
2. One provider kit for Claude and a command line. From here v2 edits, checks and commits its own code.
3. In v2: the check of each order of events, then `trial()` and `change()`.
4. In v2: chains, compaction, memory and skills as kits.
5. In v2: people, the door and the window.
6. In v2: more providers, then other machines.

## What is shown, and what is not

Shown on a sketch of 215 lines of Python: 8 rounds with 4 kills had no fault, and the pages equalled the log byte for byte. A host that
starts a claimed job again failed in 2 of 9 rounds, so the test can see that fault. The maker of the sketch reports 60 rounds with 320
kills and no fault.

Not shown: any line of the Rust, a real model on this text, a session of real size, a loss of power, two people at once, a view, and
the undo of a step. The library of the guest comes from a build published by one person: v2 must build it from the source of CPython.
