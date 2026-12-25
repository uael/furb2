---
name: design-agent
description: Use before you change or judge crates/furb-agent/text/engine.py, the instructions or the kernel: who is asked next, when a reply runs, what a stop, an answer or a fault does, forget(), or a name that a model reads.
---
# Decisions: how an agent runs

What stands in `crates/furb-agent/text/` is what each model reads, so a decision here is a word in each session. How a decision is taken stands in `design`.

## Who speaks next

An agent has one talk, and an ask is an item in it that is owed. The talk is exactly one of these: it is due, its program runs, it waits on named calls, or it waits on a person. One function gives
that state after each event. Each step sends to each client what each open ask waits for, and a client only puts it into words.

## How an agent runs

One loop runs all of an agent, one piece at a time, so between two awaits no other program changes a name.

| Question | Rule | Weight, and the strongest other |
|---|---|---|
| A reply | It is a program with a task of its own. It can wait for hours while later replies run beside it | 90. One program at a time (45): the model could answer nobody while it waits |
| Work in the background | A call starts when it is made. When no program awaits it, its end is told once, as soon as no program of its ask runs | 80. Told at once (58): a reply is paid for a result that the program was about to await |
| Who is asked | The agent, and not one of its asks: one turn reads all that is new, and names what it owes, what people wait to hear and what runs, each with its ask. News of the work whose program still runs waits for its end, and news of other work is asked at once. What an ask of a kit holds first, such as the choice of a compaction, comes alone | 90. A turn for each ask (45): 27 of 90 replies of one run read the word of a helper in a turn of the room, looked where they were and did nothing |
| A message during work | The words of a person are asked at once, in a second reply beside the one under way, over the same past. The turn names the reply that goes on and `stop()` for it. What the first one says goes out at once, and each other statement of it waits until the second has run its first one, so "not that one" still holds back a deletion. Two replies run at most. The word of another agent waits for the next reply | 86. Let go a reply of which nothing came (84): 7 of 42 messages lost 47 s of thought |
| A stop | `stop(name)` ends one program, one call, or a whole ask with all that runs for it. A person can do the same | 88. Only a whole ask (50): a change of course then ends good work too |
| Several programs that await one call | Each has a wait of its own. The call belongs to the program that began it, then to one that still awaits it, and ends with the last of these | 93. Only a stop of the call ends it (45): the command of a stopped program runs on |
| A stop of the room | It ends all that runs for no ask, and the room stays | 88. Refuse it (72): a person then stops each thing by its name |
| An answer of an ask | It ends no work. What still runs goes on, and the talk hears its end | 86. It ends what was started (40): work that was given away dies |
| An answer that names no ask | It ends the question that the agent asked itself, for the rest waits for that one, else the only one that it owes. When it owes several it is refused, names them and keeps the value as `kept`: nobody can take an answer back | 90. A name at each answer (40): most agents owe one |
| A Refused for a task of a person | A reply that gives it is told once that size, or a plan that waits for a yes, blocks nothing. The same again ends the task, by `answer(kept)` | 88. At once, as for another agent, which can answer back (75): a small model gave up three of four features so in 40 s |
| What wakes an agent | Three marks of its one talk: `unread`, `now` for news that waits for no program, `called` for a person | 70. One rank from 0 to 3 (40): eight kits, the kernel and 25 planted faults set these marks, for no power more |
| An ask to an agent that itself waits for an answer of this one | It never counts as something that will wake it, so who owes the answer is asked. Two agents that ask each other then go on | 88. It counts as any other call (0): both wait for ever |
| A fault | It ends its program alone, with the line and the cause. Names and other programs stay | 92 |
| A fault of a hook that comes at each event | It is told once, until it reads otherwise | 90. Each time (0): one name that a kit bound twice stood 98 times in two short sessions |
| A wait that nothing can end | The program is stopped and told why. One that waits so again after each stop is let go | 90. Wait for ever (0) |
| A statement that raises before it waited | Each call that it made is taken back, since the host starts none before the step is over, and the fault says that the statement is to be written whole again | 88. Only names are looked up first (60): a value of a wrong type raises just as late |
| A value takes the name of a verb | It is told at once, with the line that brings the verb back | 80. At the call that fails (60): that can be hours later |
| A call that nobody awaits | It is told at once, since the function did not run | 88. Silence (0) |
| A statement that only binds what it awaits, when that fails | The name takes what came all the same: the output, or the list of all that a gather waited for. Then the program ends there | 88. A failed command as a value like any other (60): a program goes on past a step that failed |
| The name of a call | It is bound to the call, until its result leaves the past | 85. Only a call that the program named (50): what a later reply wants to await has no name there |
| A reply in words alone | It answers an ask for a text of which no program ran yet, and in the room it is what the agent says. Once a program ran for an ask, it is a fault that names answer() | 86. A fault each time (60): a plain question is paid twice. The answer also after work (40): a note between two steps ended the work of hours |
| A text that was shown or written, printed again | Nothing while all of it stands in the turn that comes, since each output that was looked at stood there twice. Else up to 1,000 characters the text, and one line in place of a longer one | 88. The line for each (65): Haiku took it for a text that is hidden |
| `create_task()` of a call | It gives the call, which runs since it was made | 90. The fault of Python (20): it took back a call that was right |
| Words of a person that wait while the agent owes an ask | The turn names them, and a `say()` answers all that its program could have read | 88. The turn names none (45): Haiku lost a question in 9 of 14 runs, and in 2 of 20 with them |
| A program that changes a text that it made by hand | It replaces what was read or written of that file | 84. A refusal (50): the model reads the file again and writes the same |
| The date, its name, the model with its effort, and the time that passed | In the line of a turn: the first one, again half an hour later, when another model takes over, and after a `forget()`, with how long the agent was away and the machine with its zone. A model with no effort in its name reads `at its default effort` | 90. In each turn (62). In a turn of a setup (30): agents that begin alike share no cache. In the system text (0): the cache is lost |
| A fault in a long line | The beginning of the line, with no marks below it | 86. The marks always (50): under 900 characters they cost more than the fault |
| A call that blocks | `time.sleep`, `input`, a thread or a process is refused with the form that works. An endless loop is cut by its fuel | 88 |
| A reply that goes round | It ends once up to four statements came five times in a row, or twenty did nothing. Of 8,138 programs no useful one wrote a statement three times in a row | 90. One statement alone (70): two that take turns run on |
| Which exit codes are no failure | A rule of the folder says it once, in words, and each agent writes `ok=` | 84. A setting for a command (45): the program that one reads then says nothing of a failure that it passes over |
| Replies that do nothing | After two that did nothing, or six that brought nothing new, who gave the task is asked: another agent, or the people | 80 |

Not weighed yet: before people are asked, another model is asked once for the next step. An advisor called only when an agent repeats itself gained 5 to 15 points
([source](https://arxiv.org/abs/2608.06701v1)).

What the model must see of this, beside the code itself:

- A path that starts with `furb://` reads any file that furb ships, the kernel too, so an agent can look up each thing that its text leaves out.
- A path that starts with `$FURB_HOME/` is in the folder that furb keeps for the person, set or not. 92.

Each of these rules stands in the code. `xtask/check/orders.py` says which ones the random orders hold.

**The code of what an agent calls: `inspect.getsource` (92).** A model types it unasked, it needs no path, and it gives what runs now. What `exec()` makes keeps its source too, so `exec(inspect.getsource(f).replace("a", "b"))` changes a function by its words (88). A verb of its own for that has 40, and `read("furb://kits/x/agent.py", defined("f"))` 60: it reads the file and not what runs. A traceback has the lines of its own programs and of kits, and the place itself only when furb did not refuse (85).

**What Python cannot do in a sandbox is refused with the form that works (88).** `os`, `glob`, `pathlib`, `urllib` and `sys` are bound for their paths. Bound alone (55), `os.path.exists(path)` gave False for a file that stands: a wrong fact that nobody told.

**Nothing happens to an agent in silence (90).** What furb or a kit adds to a turn, and each change of a name or of the past, is told under the name of who did it. Of a text from nowhere a model makes a wrong picture of what runs it.

## When a reply runs

| Option | Weight | Why |
|---|---|---|
| **Each statement runs as soon as it is complete, while the model still writes** | 86 | Commands start early, and a fault stops the reply before the model writes the rest. |
| The reply runs once it is whole | 64 | Simpler, and a reply with a fault of form runs nothing. But each long reply delays its own work. |

The parser of the interpreter alone says that a statement is complete (95): furb brings the whole lines that came since (85). One with a body, such as `if`, waits for the line that begins the next statement, since an `else` can follow. The event carries its text and its place in the reply (88), and is committed with the effects of its step, so no statement runs twice after a restart. Words that can still turn into comments, and a value alone, wait for the end of the reply (90), so a reply gives the same result streamed or whole.

The statements of a reply are one program, so an `await` that waits holds back those after it. A fault stops the model at once (88), and the turn holds exactly what ran. Once a reply is whole, its turn never changes (always cutting it to what ran: 20), since its provider holds it in the cache.

## How an agent begins

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| What a fresh agent begins with | Programs that furb wrote, sent as replies of its own, each of which really ran: it waits for the kits, looks at the folder, asks who can answer beside it, and answers its setup. So nothing stands there without its origin, and it reads what a reply looks like | 92, a ruling. Texts of the kits before the ask with no program (45): they came from nowhere, and nothing showed the form of a reply |
| Its order | What all read first, the longest first. Its name, its ask and what only it is told come after the last of these programs | 94. The ask first (0): a fresh agent wrote 38,000 of 49,000 tokens anew |
| What a compaction leaves of it | All of it, where it stood. A text that changed since stays there as it was, with one text of its changes behind it, only while it stands before the first part that goes, since the cache holds it there. Behind that part it comes once, as it is now | 92. Its changes behind it everywhere (45): one start carried 16,000 tokens of changes that no compaction ever joined |
| Who waits for it | A person too, for some milliseconds: he waited for the same looks before | 86. He is asked first (0): then his agent has another past than all others |
| Several steps or one program | Steps, each from what the one before gave | 85, a ruling. One program (78) |
| A kit that has a step for each beginning | It adds its program to `_START` when it loads | 84. A setting (50): each agent then has to be told |

It stands there for the cache, for the origin of each text and for the form of a reply: with a look, with a solved task and with none, haiku and sonnet took 17 to 24 replies alike. Haiku put its thoughts before the program somewhat more often, so the first program says that a thought stands in a comment.

## Compaction

| Option | Weight | Why |
|---|---|---|
| **One door in the core, `forget(keep, text)`, and the policy in a kit** | 90 | The past of a model changes in one place only. What people said and what is still open stays by itself, whatever a kit asks. |
| All of it in a kit | 52 | Nothing then guards an open ask from another kit. |
| All of it in the core | 45 | When to compact is a matter of taste. |

`forget()` runs no program and changes no call or ask. It unbinds only the names of ended calls whose results leave. Each kit hears that it happened. The kit decides when, and asks the model what to keep.
The thinking of a reply is sent back only while all that stood before it is the same. So do a compaction or a change of the model before the hard question, or at a border of the work.
Before you lower a limit of the kit `compact`, play real tasks: another harness cost 1.7 times as much with a compaction at 100,800 tokens as at 167,000 ([HarnessTax](https://arxiv.org/html/2612.05657v1), table 34). State in a living Python lost 3 to 4 points where a summary lost 21 ([source](https://arxiv.org/html/2608.21690v1)). So keep parts word for word.

**What outlives a compaction by itself has one place, `stays` of the engine (90).** It holds names alone, and `forget()` keeps the parts that brought the text of each where they stand, so they stay in the cache. `stand(name, text)` is the one way to put a text there: whole once, then by its changes. Skills, agent files and what a kit says of its verbs go through it. Refused: each kit tells its own text again (55), a flag in the kit that says `on` (40), since a copy takes the text and leaves the flag, and all of it in the system text (45): one skill more then breaks the cache.

**What an agent holds is read from the past itself (92).** Each part says which sources it brought, a file, a rule or a skill, and in which text, by `_give()`. `_knows()` reads that off the parts that stand now, and a change counts only while all that it builds on stands there too. Refused: a list beside the past (30), which each cut, copy and going back has to repair, and where one forgot, an agent took for read what it could read no more. A digest alone in the part (55): a change cannot be told from it.

## Files in the hands of an agent

The skill `design-files` holds these decisions.
## The words

A name is one that an engineer knows from elsewhere (92). Names of our own (35) read well to who made them: shown alone, `trial` was read as a dry run and `mine` as the agent of the code. The skill `model-text` says how a name is tried.

| Now | Before | What decided |
|---|---|---|
| agent, `start_agent()` | was `mind, chain` | 95. The function of the kit has a verb (90): Haiku, Sonnet and gpt-6.1-terra wrote it first in 6 of 6. `spawn` (74) was taken for a task of asyncio, `agent()` (58) reads as a thing and an act. A person who types `/agent` sees `/start_agent` in the list |
| ask, `answer_type` | was `prompt, shape` | A ruling, so it stays. A type (60) hides whose it is |

A session from before calls names that are gone, so furb refuses it and says so (88). Old names beside the new ones (30) would teach a model both.

## What proved false

- **A mark in the middle tells that a text was cut.** An agent went past it, and noted that the file was read. So the head says it, and a text made by hand does not replace such a file.
- **A model that is asked for a program alone writes one alone.** Haiku put a sentence, a stray line or an indent before it. The kernel makes such words comments, and words alone at the end of a task a `say()` in the room. `xtask/check/replies.py` holds it.
- **An agent that cannot go on asks who gave the whole task.** Its question names the ask of that part. Who has no answer either asks who gave him the whole (90), or the people. What it misses outside, such as a login, is asked of nobody (90): it says so as its state and goes on once that is there. As a question one missing kit gave a person 41 of them.
- **A loop of questions to oneself keeps a long task going.** In 884 replies nobody wrote it: an open ask with nothing that runs asks again by itself. A loop by a command stands in the skill `programs`.
- **A turn with nothing new is a reply for nothing.** Of 527 such replies of a day 328 did work: what they needed had been read in the turn of another ask, so to hold them all back is a standstill. Nor may `pass` of one ask wait for any program of another: two agents that ask each other then wait for ever.
- **A name that says less than it holds is read as more.** `out.whole` was where a long output stands, and a model printed it for the output. It is `out.kept_at`.
- **Who raised a fault writes the program again.** What ran stays, and the next reply goes on from there: 8 of 962 programs that raised were written again, so a call that runs one with only the wrong words changed has no use.
- **Each ask needs a `me.cwd` of its own.** An agent works on words of the room in turns of an ask too, and took the wrong folder: 5 of 8 runs of `owed` held on haiku. With one `me.cwd` it was 7 of 8.
