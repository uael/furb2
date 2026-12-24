---
name: design-agent
description: Use before you change or judge crates/furb-agent/text/engine.py, the instructions or the kernel: who is asked next, when a reply runs, what a stop, an answer or a fault does, forget(), how an agent reads and writes files, or a name that a model reads.
---
# Decisions: how an agent runs

What stands in `crates/furb-agent/text/` is what each model reads, so a decision here is a word in each session. How a decision is taken stands in `design`.

## Who speaks next

Each open ask is exactly one of these: it is due, its program runs, it waits on named calls, or it waits on a person. One function gives
that state after each event. Each step sends to each client what each open ask waits for, and a client only puts it into words.

## How an agent runs

One loop runs all of an agent, one piece at a time, so between two awaits no other program changes a name.

| Question | Rule | Weight, and the strongest other |
|---|---|---|
| A reply | It is a program with a task of its own. It can wait for hours while later replies run beside it | 90. One program at a time (45): the model could answer nobody while it waits |
| Work in the background | A call starts when it is made. When no program awaits it, its end is told once, as soon as no program of its ask runs | 80. Told at once (58): a reply is paid for a result that the program was about to await |
| Who is asked | An ask with news, or one for which nothing runs. One reply at a time, and who was asked last waits longest. A person comes before all. When a print of its own programs is all that is new in the room, the turn of an ask shows it, and the room is asked once no ask is left | 88. Strict turns (70): a person waits behind the work. A turn of the room for its own print (60): the work went on in two chains |
| A message during work | The words of a person are asked at once, in a second reply beside the one under way, over the same past. The turn names the reply that goes on and `stop()` for it. What the first one says goes out at once, and each other statement of it waits until the second has run its first one, so "not that one" still holds back a deletion. Two replies run at most. The word of another agent waits for the next reply | 86. Let go a reply of which nothing came (84): 7 of 42 messages lost 47 s of thought. Two with nothing held (15): the deletion runs first. Never beside (66): a person waited 48 s |
| A stop | `stop(name)` ends one program, one call, or a whole ask with all that runs for it. A person can do the same | 88. Only a whole ask (50): a change of course then ends good work too |
| Several programs that await one call | Each has a wait of its own. The call belongs to the program that began it, then to one that still awaits it, and ends with the last of these | 93. One cancel that all share (20). Only a stop of the call ends it (45): the command of a stopped program runs on. The last that waits ends it (40): a timeout ends what another left to run |
| A stop of the room | It ends all that runs for the room, and the room stays | 88. Refuse it (72): a person then stops each thing by its name |
| An answer of an ask | It ends no work. What still runs goes on, and the room hears its end | 86. It ends what was started (40): work that was given away dies |
| An answer that names no ask, while another agent asked in the same turn for a value of that kind | It is refused once, names both, and keeps the value as `kept`. In a real session such an answer ended the wrong ask, and nobody can take one back | 88. To ask the newest one first (30): who ends older work in that turn then answers the wrong one more often. A name at each answer (40): 361 answers pay for one fault, and 26 of them stood in such a turn |
| A Refused for a task of a person | A reply that gives it is told once that size, or a plan that waits for a yes, blocks nothing. The same again ends the task, by `answer(kept)`. With few kits a small model gave up three of four features so in 40 s, before a line of code | 88. At once, as for another agent, which can answer back (75). A Refused never ends the task of a person (0): what truly blocks it would then be told by nobody |
| What wakes an ask | Three marks: `unread`, `now` for a message, `called` for a person. They stay, though one rank from 0 to 3 says the same | 60. The rank (40): eight kits, the kernel and 25 planted faults set these marks, for no power more |
| A fault | It ends its program alone, with the line and the cause. Names and other programs stay | 92 |
| A fault of a hook that comes at each event | It is told once, until it reads otherwise | 90. Each time (0): one name that a kit bound twice stood 98 times in two short sessions |
| A wait that nothing can end | The program is stopped and told why. One that waits so again after each stop is let go | 90. Wait for ever (0) |
| A statement that raises before it waited | Each call that it made is taken back, since the host starts none before the step is over, and the fault says that the statement is to be written whole again | 88. Only names are looked up first (60): a value of a wrong type raises just as late. The calls go on (20): `gather(bash("rm x"), raed("f"))` deleted twice |
| A value takes the name of a verb | It is told at once, with the line that brings the verb back | 80. At the call that fails (60): that can be hours later. Refuse it (30): a name is his |
| A call that nobody awaits | It is told at once, since the function did not run | 88. Silence (0) |
| A statement that only binds what it awaits, when that fails | The name takes what came all the same: the output, or the list of all that a gather waited for. Then the program ends there | 88. A failed command as a value like any other (60): a program goes on past a step that failed. The name stays unbound (55): one run paid a thought of 87 s twice |
| The name of a call | It is bound to the call, until its result leaves the past | 85. Only a call that the program named (50): what a later reply wants to await has no name there |
| A reply in words alone | It answers an ask for a text of which no program ran yet, and in the room it is what the agent says. Once a program ran for an ask, it is a fault that names answer() | 86. The answer also after work (40): a note between two steps ended the work of hours. A fault each time (60): a plain question is paid twice |
| A text that was shown or written, printed again | Nothing while all of it stands in the turn that comes, since each output that was looked at stood there twice. Else up to 1,000 characters the text, and one line in place of a longer one | 88. The line for each (65): Haiku took it for a text that is hidden |
| `create_task()` of a call | It gives the call, which runs since it was made | 90. The fault of Python (20): it took back a call that was right |
| Words of a person that wait while the agent owes an ask | The turn of the room names them, and a `say()` from any turn answers all that its program could have read | 88. The turn names none (45): Haiku lost a question in 9 of 14 runs, and in 2 of 20 with the words |
| A program that changes a text that it made by hand | It replaces what was read or written of that file | 84. A refusal (50): the model reads the file again and writes the same |
| The date, its name, the model with its effort, and the time that passed | In the line of a turn: the first one, again half an hour later, when another model takes over, and after a `forget()`, with how long the agent was away and the machine with its zone | 90. In the system text (0): the cache is lost. In each turn (62). A model with no effort in its name reads `at its default effort`: without that Haiku took three replies to say who it is and Sonnet up to three, and with it one and two. In a turn of a setup (30): agents that begin alike share no cache |
| A fault in a long line | The beginning of the line, with no marks below it | 86. The marks always (50): under 900 characters they cost more than the fault |
| A call that blocks | `time.sleep`, `input`, a thread or a process is refused with the form that works. An endless loop is cut by its fuel | 88 |
| A reply that goes round | It ends once up to four statements came five times in a row, or twenty did nothing | 90. Of 8,138 programs no useful one wrote a statement three times in a row. One statement alone (70): two that take turns run on |
| Which exit codes are no failure | A rule of the folder says it once, in words, and each agent writes `ok=` | 84. A setting for a command (45): the program that one reads then says nothing of a failure that it passes over |
| Replies that do nothing | After two that did nothing, or six that brought nothing new, who gave the task is asked: another agent, or the people | 80 |

Not weighed yet: before people are asked, another model is asked once for the next step. An advisor called only when an agent repeats itself gained 5 to 15 points
([source](https://arxiv.org/abs/2608.06701v1)).

What the model must see of this, beside the code itself:

- The last line of each turn names what still runs for that ask and since when, and the newest program of another ask, whose output comes later. So it never has to guess or to ask.
- A path that starts with `furb://` reads any file that furb ships, the kernel too, so an agent can look up each thing that its text leaves out.
- A path that starts with `$FURB_HOME/` is in the folder that furb keeps for the person, set or not. 92.
- The criterion `self-aware` asks a model about these rules, and a wrong answer is a fault of the text.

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
| Its order | What all read first, the longest first. Its name, its ask and what only it is told come after the last of these programs | 94. The ask first (0): of 49,000 tokens a fresh agent of opus wrote 38,000 anew. With the order it read 15,159 and wrote 131, in a clone of this repository on haiku |
| What a compaction leaves of it | All of it, where it stood. A text that changed since stays there as it was, with one text of its changes behind it, only while it stands before the first part that goes, since the cache holds it there. Behind that part it comes once, as it is now | 92. Its changes behind it everywhere (45): no cache holds what stands behind the cut, and one start carried 16,000 tokens of changes that no compaction ever joined. The text anew everywhere (40): the cache ends there, and it is paid twice |
| Who waits for it | A person too, for some milliseconds: he waited for the same looks before | 86. He is asked first (0): then his agent has another past than all others |
| Several steps or one program | Steps, each from what the one before gave | 85, a ruling. One program (78): of 24 tasks of haiku 19 held and 16 with steps, 16 with none, which proves nothing |
| A kit that has a step for each beginning | It adds its program to `_START` when it loads | 84. A setting (50): each agent then has to be told |

In 24 tasks each haiku took as many replies with this beginning as without, and wrote 20 to 40 % fewer tokens, since it thought less. It put its thoughts before the program somewhat more often, so the first program says that a thought stands in a comment.

## Compaction

| Option | Weight | Why |
|---|---|---|
| **One door in the core, `forget(keep, text)`, and the policy in a kit** | 90 | The past of a model changes in one place only. What people said and what is still open stays by itself, whatever a kit asks. |
| All of it in a kit | 52 | Nothing then guards an open ask from another kit. |
| All of it in the core | 45 | When to compact is a matter of taste. |

`forget()` runs no program and changes no call or ask. It unbinds only the names of ended calls whose results leave. Each kit hears that it happened. The kit decides when, and asks the model what to keep.
The thinking of a reply is sent back only while all that stood before it is the same. So do a compaction or a change of the model before the hard question, or at a border of the work.
Before you lower a limit of the kit `compact`, play real tasks: another harness cost 1.7 times as much with a compaction at 100,800 tokens as at 167,000 ([HarnessTax](https://arxiv.org/html/2612.05657v1), table 34). State in a living Python lost 3 to 4 points where a summary lost 21 ([source](https://arxiv.org/html/2608.21690v1)). So keep parts word for word.

**What outlives a compaction by itself has one place, `stays` of the engine (90).** It maps a name to the part of the past that holds the text as it is now, and `forget()` keeps that part where it stands, so it stays in the cache. `stand(name, text)` is the one way to put a text there: whole once, then by its changes. Skills, agent files and what a kit says of its verbs go through it. Refused: each kit tells its own text again (55), a flag in the kit that says `on` (40), since a copy takes the text and leaves the flag, and all of it in the system text (45): one skill more then breaks the cache.

## Files in the hands of an agent

A wall never takes a power that models use: an engine of 6,000 tokens that empowers wins over a small one.

| Option | Weight | Why |
|---|---|---|
| **`Text` with its shows in the core** | 95 | The program holds the whole file, and the model reads the lines that it asked for. Each agent has it from its first line. |
| The same in a kit | 55 | An agent without that kit reads whole files again. |
| `print` of a file and `edit(path, pairs)` | 40 | Each look costs the whole file, and no change by lines is possible. |

- A show is a function from the lines to their numbers, so a model writes its own, and `bash(command, show=...)` takes the same ones.
- `write(text)` shows what changed since the read, and numbers alone for a change that the program spells, that an earlier one spelled over more than 80 letters, or that stands above it already (88): that echo was up to 9 % of all that an agent read. Numbers for each change (40): nobody has read what code made.
- A write says how many lines the file has and at which it changed, or that nothing changed (88). `0 of 44 lines` (20) was read as a write that did nothing.
- A write that makes a file of Python none says so at once, with its fault and the lines around it, also when the program spelled them (88). By the next run alone (45): it is a reply later, and that run can be minutes. For a new file or another language (40): a part or a template is no fault, and only Python has its parser here.
- It carries the digest of the text that it was made from, and is refused when the file is gone, or holds another one that differs at the same lines, which the fault then shows. When the file changed at other lines alone, the change goes onto it as it stands, and the agent reads so (88). Refused at each change (45): five of eleven refused replies of small models were this. A look at a part of a file gives no right to write it.
- Each write takes a lock on the folder of the file while the new text takes its place (92), so two sessions never lose a change of each other. A list in the session (20) no other session sees, and a file of locks in the home (65) is missed by another home.
- An editor of a person takes no lock. So the new file and the old one change places in one step, and a text that nobody expected there goes back.
- `write(path, text)` makes a file, and it is refused over one that the agent never read. What a command printed counts when all of the file stands in it (88): five of five Sonnet read by `cat`, and one more sentence in the docstring (30) changed none of them.
- A change whose `old` begins with an indent and stands there more than once takes the one place where a line begins so (84). To refuse it (50) cost a reply for a text that was no doubt.
- A show can be a pattern alone, so `show="error"` is `show=grep("error")` (90).
- What `await bash(..)` alone wrote is told although nothing printed it: up to 500 characters whole, and of more the count of its lines with the name that holds them (86). Silence (30): agents ran the command again to read it.
- `ok=None` takes each exit code, for a run whose failure is a result, as a test (88).
- `await bash12.so_far()` gives what a command wrote while it runs (88). In four of four runs of `teach.py gives` an agent named this gap, and with it four of four used it unasked. Its path in words (60) is longer. Each new line in the turn (20) is paid whether anybody wants it or not.
- **Exit 1 says that a search found nothing only when the last step is a search and nothing else in the line can have failed (88).** To forgive none (64) stopped 34 good programs of a day. A word of a search anywhere in the line (0) let a failed `npm test -w app` pass.
- A `Text` knows the folder in which it was read, and what it was made from, also through `+` (90). By its path alone (0) a program that changed `me.cwd` wrote into another file of that name.
- A change of a text that stays, such as an `AGENTS.md`, is told by its words where a long line kept half of them, and else by its lines (86). By lines alone (45) a day cost 723,000 letters in place of 417,000.
- Two kits that give one verb: the later one answers, and all are told once with the setting that turns one off (87). Refuse the second kit (50): all else that it brings is lost for one name.
- A change of a text that is not there names the nearest line, so the next program can be right with no second read.
- `defined` takes a name, its parameters and a brace for a method, and the headings of a file whose path ends as Markdown does (85). To guess Markdown from its lines (30) fails: `# word` is a comment in Python.
- One output holds 40,000 characters (88). A longer file comes in parts of whole lines, whose head says `A PART of` and the call for the next one. A command shows both ends, since its verdict stands last. A bound of 12,000 saves 2.0 % of what was read and costs 4.5 % in new looks, one of 20,000 saves 0.7 % and costs 1.2 %. A default by the kind of a command, as a test or a diff, was measured over 161 million letters of outputs and refused (30): no kind but a search passes 3 %, and like or repeated lines are 3 % of what commands write.
- A low count of uses cuts no power: `xtask/check/teach.py` gives a fresh model a real task and says which powers it used. It costs real use, so it runs only when it is named.

## The words

A name is one that an engineer knows from elsewhere (92). Names of our own (35) read well to who made them: shown alone, `trial` was read as a dry run and `mine` as the agent of the code. The skill `model-text` says how a name is tried.

| Now | Before | What decided |
|---|---|---|
| agent, `start_agent()` | was `mind, chain` | 95. The function of the kit has a verb (90): Haiku, Sonnet and gpt-6.1-terra wrote it first in 6 of 6. `spawn` (74) was taken for a task of asyncio, `agent()` (58) reads as a thing and an act. A person who types `/agent` sees `/start_agent` in the list |
| ask, `answer_type` | was `prompt, shape` | A ruling, so it stays. A type (60) hides whose it is |

A session from before calls names that are gone, so furb refuses it and says so (88). Old names beside the new ones (30) would teach a model both.

## What proved false

- **A mark in the middle tells that a text was cut.** An agent went past it, and noted that the file was read. So the head says it, and a text made by hand does not replace such a file.
- **A model that is asked for a program alone writes one alone.** Haiku put a sentence, a stray line or an indent before it. `crates/furb-agent/interpreter/kernel.py` makes such words comments, and words alone at the end of a task a `say()` in the room. `xtask/check/replies.py` holds it.
- **An agent that cannot go on asks who gave the whole task.** Its question names the ask of that part. Who has no answer either asks who gave him the whole (90), or the people. What it misses outside, such as a login, is asked of nobody (90): it says so as its state and goes on once that is there. As a question one missing kit gave a person 41 of them. To ask back who asked (5) let two agents ask each other for ever.
- **A loop of questions to oneself keeps a long task going.** In 884 replies nobody wrote it: an open ask with nothing that runs asks again by itself. A loop by a command stands in the skill `programs`.
- **A turn that waits for the newest program keeps two asks apart.** It took Sonnet 42 and 36 replies in place of 22. What helped: the turn names the words that wait and the program that runs, and a print that stands in one turn asks for no other.
- **A turn with nothing new is a reply for nothing.** Of 527 such replies of a day 328 did work: what they needed had been read in the turn of another ask, so to hold them all back is a standstill. Nor may `pass` of one ask wait for any program of another: two agents that ask each other then wait for ever.
- **A name that says less than it holds is read as more.** `out.whole` was where a long output stands, and a model printed it for the output. It is `out.kept_at`.
- **A fresh agent works better with programs of its own in its past.** With a look, with a solved task and with none, haiku and sonnet took 17 to 24 replies alike. They stand there for the cache, for the origin of each text and for the form of a reply. `first_programs` of `kits/agents` adds those of a person.
- **Who raised a fault writes the program again.** What ran stays, and the next reply goes on from there: 8 of 962 programs that raised were written again, so a call that runs one with only the wrong words changed has no use.
- **Each ask needs a `me.cwd` of its own.** An agent works on words of the room in turns of an ask too, and took the wrong folder: 5 of 8 runs of `owed` held on haiku. With one `me.cwd` it was 7 of 8.
