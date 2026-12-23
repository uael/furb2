---
name: design
description: Use before you design, change or judge any part of furb, name something that others will read, weigh one way against another, or when a criterion fails. It says which skill holds the decisions on that part.
---
# The design of furb v2

A session is a room. People and agents talk and work in it. An agent is a model with a living Python: each of its replies is a
program, and the names that it binds stay. One daemon owns every session, and each client reads and speaks through one door.

This is the best answer so far to `AGENTS.md`, and nothing more. The criteria hold and the design moves: when a decision keeps one of
them from passing, the decision goes, however much was built on it.

## Where each decision stands

Load the skill of the part before you change it, and one more for each part that your change reaches. Each ends with what proved false there.

| You change or judge | Load |
|---|---|
| The interpreter, the log, a spare, the saved memory, a step and its undo, the name of a call, time, chance, going on after a kill | `design-log` |
| A command, its supervisor, a stop, the scratch folder, a full disk, a folder or a file that is not what furb expects | `design-jobs` |
| `text/engine.py` and the kernel: who is asked next, when a reply runs, what a stop or an answer does, `forget()`, `read()` and `write()`, the words that a model reads | `design-agent` |
| What a kit is and may do, kits beside each other, several agents at once, kits and tools from elsewhere | `design-kits` |
| The kits `wishes`, `choose`, `rewind`, `guard`, `git`, `learn` and `ceiling` | `design-feature-kits` |
| The socket, who may do what, an invitation, a message between people, a command that a person types | `design-people` |
| A setting, its file, its schema, a secret | `design-settings` |
| A program that asks a model, its cache, its limits, its accounts, what a reply costs | `design-providers` |
| What the window is made of, what a kit can do in it, its link to a session | `design-window` |
| Live talk from a phone, and dictation | `design-voice` |
| The crates and their contracts, where memory comes from | `design-crates` |
| `cargo xtask`, a check, a landing, how furb repairs itself, what proves that it is ready | `design-work` |

These hold decisions. How to write the thing stands in the skill of its craft, such as `rust`, `sqlite`, `window`, `kits` or `testing`. `AGENTS.md` names each with its moment.

## How a decision is taken

1. Say the question in one line, and which criterion of `AGENTS.md` it serves.
2. Look for what stands: `grep -rn '<word>' .agents/skills/design*` finds the decision that answers it already or that it meets, and
   `check/lessons.py <word>` the mistakes that it could bring back. Read the code of the part too. When the two differ, the code says what is and the
   decision what was wanted: find out which one is late, and repair that one.
3. Take each thing in it against each event: made, changed, turned off, failed half way, copied, two at once, restarted, replayed, gone back,
   grown too big. Each case with no answer is one more question.
4. List every way, with doing nothing. Weigh each from 0 to 100 on the criteria, on what is simple, and on how many classes of bugs it leaves
   possible. A way that breaks a criterion has 0. When two are close, the one that leaves fewer classes of bugs wins, and a probe of an hour goes before
   the code that rests on it.
5. Write it into the skill of its part, in the same commit as the code.

## How a decision is written

A row holds the question, what was taken, its weight, and the strongest other with its weight and the reason why it lost. The reason is what a later
reader needs: it tells him when the decision no longer holds.

Good, since who doubts it knows what he must show:

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where a rule about commands acts | At the event `call`, in the step that made it, so the command never began | 90. A wrapper of `bash()` (48): `call("bash")` and the verbs of other kits pass it |

Bad, since it can neither be checked nor taken back:

| Question | Decision | Weight |
|---|---|---|
| Where a rule about commands acts | In a robust hook | 90 |

- Keep the refused ways. One that is not named comes back as a new idea.
- Give the number that was measured, with what it was measured on. Say [inferred] where nobody measured.
- Name what holds it: a type, a check with the name of its case, or nothing.
- Write no count, line or state that the next commit changes. Name the constant or the function that says it.
- A decision that falls leaves its table. What was believed, what showed it false and what changed goes to `What proved false` of the same skill, in
  three sentences.

## What could fall first

| Decision | It falls when | Then |
|---|---|---|
| Python in a WebAssembly interpreter | A session of real size opens slowly after a new interpreter, many live agents take too much memory, or our own build does not repeat | One native process for each agent |
| Each ask sends the whole conversation to the program of Claude | Less than 95% of the input comes from its cache | A provider that keeps its process open |
| The rules live in Python that the model reads | A model works better on real tasks with a description of the verbs | A shorter text, and the rules in the kernel |
| The window is a sandbox of its own | A key needs more than a frame of 16 ms at a real size | A widget runs in Rust, and kits fill places |

## Where a rule lives

In the Python text that the model reads and that runs in its sandbox (82). An agent can read the rule that wakes it, and change it with no
build. Rust checks what comes out at the socket: each step must give each open ask exactly one state, and a wait must name a call that is
still open after that step, or a moment (92). A step that leaves an ask with neither is undone.
Refused: all rules in Rust (68), since agents could then be no kit and each change would need a build. A judge process beside the
agent (55), since it is one more truth.

**The awareness rule** decides where each piece of code lives. Code that helps a model to understand itself, and that can run in the sandbox,
is Python in the text that the model reads. The kernel and Rust keep only what cannot run there, or what would teach a model nothing.
What code can say, no prose says again: the instructions hold only the habits that no code can hold.

## What stays out

Old sessions, a second language, furb as a library, a sandbox for commands, MCP and web in the core, and Windows.
A shape carries its version from the start, so a reader for an older one has a place to stand later.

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
| No call starts before it is committed | Only `Log::record` and `Log::open_calls` give an `Open`, which no other crate can build, and `Session::start` takes it by value | 2 |
| An event and its calls stand whole or not at all | `Log::record` keeps both in one transaction, after the step and before any call | 3 |
| One daemon writes the logs of a session | It holds the file `lock` of the session as long as it lives. `furb-log` does not check it, so who opens a log elsewhere breaks this | 3 |
| Nobody speaks for another | The daemon writes the author from the login of the connection, and passes over what a line says of it | 3 |
| The turns that a model read only grow | The law `grow` of `check/orders.py`: one function, `_leave()`, cuts a past | 4 |
| An event counts once | A unique key of the log | 3 |
| No open ask rests in silence | `Session::lives` reads what each ask waits for at each step, and undoes a step that leaves one with nothing that can come | 3 |
| The state of an ask is the right one | The laws `waits`, `due` and `fair` of the random orders | 4 |
| A saved memory equals its events | `check/interpreter.py` plays on from each snapshot, and `check/again.py` plays real sessions from their first event and compares each call | 4 |
| A change of the text cuts no program | Another text of furb and of its kernel is one of the events of the random orders | 4 |
| A command runs once, and its stop reaches it | Kills at random moments in `check/kills.py`, and each order that once broke it in `check/breaks.py` | 5 |
| A loss of power loses no committed event | A full sync of each commit. No check cuts the power, so this rests on SQLite and the disk | none |

## Walls

- At most 12,000 lines of Rust that ship, the window included. Correct code is never cut to meet that count: only what is dead, stands twice or is wrong goes. Tests and documentation, `///` and `//!`, are counted apart and shown beside them. A line of more than 140 characters counts as two, and `check/size.py` holds the wall in `cargo xtask check`.
- At most 6,000 tokens (o200k) for the engine with agents, compaction, memory and skills, and 2,000 more for the instructions.
- One command checks everything. It fails past its own bound of work.

## Why the design stands in skills

| Option | Weight | Why |
|---|---|---|
| **One skill for each part, and this one for all** | 90 | A skill loads by its description before the first edit, and again after a compaction. An agent reads the few thousand tokens of its part. |
| One skill for all | 45 | Each change of one part read 30,000 tokens, so agents skipped it or read it in slices. |
| A short skill with files beside it | 60 | The same cut, but nothing loads a file: it rests on a line that a model must follow, and a compaction takes the file away with no sign. |

## What proved false

Each was believed, and a run or a question showed it false.

- **The design can stand in Markdown files of its own.** Nothing gives such a file to an agent after a compaction. It now stands in skills, one for each subject, and the criteria in `AGENTS.md`.
