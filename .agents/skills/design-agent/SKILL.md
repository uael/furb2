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
| Who is asked | An ask with news, or one for which nothing runs. One reply at a time, and who was asked last waits longest. A message of a person comes before all. The room gives way when a print of its own programs is all that is new there: the turn of the ask shows that print and says so, and the room is asked once no ask is left | 88. Strict turns (70): a person waits behind the work. A turn of the room for its own print beside that of the ask (60): the work went on in two chains |
| A message during work | The words of a person are asked at once, in a second reply beside the one under way. Both read the same past, and the new turn names the reply that goes on and `stop()` for it. What the first one says goes out at once, and each other statement of it waits until the second has run its first one or is over, so "not that one" still holds back a deletion. Words that come before anything of the second is written join it, so two replies run at most. Each program goes on. The word of another agent waits for the next reply | 86. Let go a reply of which nothing came, and ask once with both (84): 7 of 42 messages did so, 47 s of thought were lost, and the first answer came later. One writer that is cut at a statement (75): the first message is then answered after the second. Two replies with nothing held (15): the deletion runs before "not that one" is read. Never cut and never beside (66): a person waited 48 s for a thought about other work, and in 268 replies of one evening 79 % of the time passed before the first statement. Wait for the programs (10) |
| A stop | `stop(name)` ends one program, one call, or a whole ask with all that runs for it. A person can do the same | 88. Only a whole ask (50): a change of course then ends good work too |
| Several programs that await one call | Each has a wait of its own. The call belongs to the program that began it, then to one that still awaits it, and ends with the last of these | 93. One cancel that all share (20): a stop of one program ends the others and the call. Only a stop of the call ends it (45): the command of a stopped program runs on. The last that waits ends it (40): a timeout of one program ends what another left to run |
| A stop of the room | It ends all that runs for the room, and the room stays | 88. Refuse it (72): a person then stops each thing by its name |
| An answer of an ask | It ends no work. What still runs goes on, and the room hears its end | 86. It ends what was started (40): work that was given away dies |
| A fault | It ends its program alone, with the line and the cause. Names and other programs stay | 92 |
| A wait that nothing can end | The program is stopped and told why. One that waits so again after each stop is let go | 90. Wait for ever (0) |
| A statement that raises before it waited | Each call that it made is taken back, since the host starts none before the step is over, and the fault says that the statement is to be written whole again | 88. Only names are looked up first (60): a value of a wrong type raises just as late, and a name behind an `if` is refused though nothing would read it. The calls go on (20): `gather(bash("rm x"), raed("f"))` deleted, and the repaired program deleted again |
| A value takes the name of a verb | It is told at once, with the line that brings the verb back | 80. At the call that fails (60): that can be hours later. Refuse it (30): a name is his |
| A call that nobody awaits | It is told at once, since the function did not run | 88. Silence (0) |
| A statement that only binds what it awaits, when that fails | The name takes what came all the same: the output of the command, or the list of all that a gather waited for. Then the program ends there | 88. A failed command as a value like any other (60): a program goes on past a step that failed. Only a note that the name is not bound (55): the model has read the result, so it takes the name for bound, and one run paid a thought of 87 s twice |
| The name of a call | It is bound to the call, until its result leaves the past | 85. Only a call that the program named (50): what a later reply wants to await has no name there |
| A reply in words alone | It answers an ask for a text of which no program ran yet, and in the room it is what the agent says. Once a program ran for an ask, it is a fault that names answer() | 86. The answer also after work (40): of 236 answers in the sessions of one day one came so, and it was a note between two steps, which ended the work of hours. A fault each time (60): a plain question is paid twice for the same words |
| A text that was shown or written, printed again | Up to 1,000 characters the text, and one line in place of a longer one | 85. The line for each (65): Haiku took it for a text that is hidden, with what it had picked right above. The text again (40): it stands twice in the past |
| Words of a person that wait while the agent owes an ask | The turn of the room names them, and a `say()` from any turn answers all that its program could have read | 88. The turn names none (45): Haiku lost a question in 9 of 14 runs, and in 2 of 20 with the words |
| A program that changes a text that it made by hand | It replaces what was read or written of that file | 84. A refusal (50): the model reads the file again and writes the same |
| The date, the model, and the time that passed | They stand in the line of a turn: in the first one, again half an hour after they were told, when another model takes over, and after a `forget()`, with how long the agent was away and the machine with its zone. A turn of a setup holds none | 90. In the system text (0): each request then begins with other words, and the cache is lost. In each turn (62): tokens for a time that did not change much. While the setup runs too (30): agents that begin alike share no cache |
| A fault in a long line | The beginning of the line stands there, with no marks below it. A short line keeps them | 86. The marks always (50): under a command of 900 characters they cost more than the fault, and the model wrote the line just before |
| A call that blocks | `time.sleep`, `input`, a thread or a process is refused with the form that works. An endless loop is cut by its fuel | 88 |
| A reply that goes round | It ends once up to four statements came five times in a row, or twenty did nothing | 90. Counted over 8,138 programs: no useful one wrote a statement three times in a row, and each of the nine that did went on for 39 to 9,504. One statement alone (70): two that take turns run on |
| Which exit codes are no failure | A rule of the folder says it once, in words, and each agent writes `ok=` | 84. With `sh audit` that ends with 3 no program of haiku and sonnet raised in 6 runs with the rule. A setting for a command (45): the program that one reads then says nothing of a failure that it passes over |
| Replies that do nothing | After two that did nothing, or six that brought nothing new, who gave the task is asked: another agent, or the people | 80 |

Not weighed yet: before people are asked, another model is asked once for the next step. An advisor called only when an agent repeats itself gained 5 to 15 points
([source](https://arxiv.org/abs/2608.06701v1)).

What the model must see of this, beside the code itself:

- The last line of each turn names what still runs for that ask and since when, and the newest program of another ask, whose output comes later. So it never has to guess or to ask.
- A path that starts with `furb://` reads any file that furb ships, the kernel too, so an agent can look up each thing that its text leaves out.
- A path that starts with `$FURB_HOME/` is in the folder that furb keeps for the person, set or not. 92.
- The criterion `self-aware` asks a model about these rules, and a wrong answer is a fault of the text.

Each of these rules stands in the code. `xtask/check/orders.py` says which ones the random orders hold.

**The code of what an agent calls: `inspect.getsource` (92).** It is what a model types unasked, it needs no path, and it gives what runs now, also after a kit or furb changed.
What `exec()` makes keeps its source too, so `exec(inspect.getsource(f).replace("a", "b"))` changes a function by its words, as often as one likes (88). A verb of its own for that (40) costs tokens in every session for what one line says.
`read("furb://kits/x/agent.py", defined("f"))` has 60: the agent must know the file, and reads the file and not what runs. It stays for whole files. The texts of furb, of the
kernel, of each kit and of the library stand where Python looks for them, so a traceback has source lines too. To keep faults short, the agent reads the lines of its own
programs and of kits, and the place itself only when furb did not refuse (85).

**What Python cannot do in a sandbox is refused with the form that works (88).** `os`, `glob`, `pathlib`, `urllib` and `sys` are bound from the start, for their paths. Bound alone (55),
`glob.glob("*")` gave `[]` and `os.path.exists(path)` gave False for a file that stands: a wrong fact that nobody told. Left out (30), a model imports them and meets the same.
The library itself still calls the real ones, since `inspect` and others ask for files that they do without.

**Nothing happens to an agent in silence (90).** Each thing that it reads as its past did run, or came from code that it can read. What furb or a kit
adds to a turn, and each change of a name or of the past, is told under the name of who did it. A text from nowhere teaches a model a wrong picture
of what runs it, and it then explains its own state wrongly.

## When a reply runs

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

## Compaction

| Option | Weight | Why |
|---|---|---|
| **One door in the core, `forget(keep, text)`, and the policy in a kit** | 90 | The past of a model changes in one place only. What people said and what is still open stays by itself, whatever a kit asks. |
| All of it in a kit, which writes the list of turns | 52 | Each other kit could then change the past too, and nothing guards an open ask. |
| All of it in the core | 45 | When to compact and what to keep are matters of taste, and each change would be one of the core. |

`forget()` runs no program and changes no call or ask. It unbinds only the names of ended calls whose results leave. Each kit hears that it happened, so memory knows which texts the model no longer
holds. The kit decides when, and asks the model what to keep.
The thinking of a reply is sent back only while all that stood before it is the same. So a compaction, another model or another account throws away
what was just thought: do each before the hard question, or at a border of the work, and never right after it.
Before you lower a limit of the kit `compact`, play real tasks: another harness cost 1.7 times as much with a compaction at 100,800 tokens as at 167,000
([HarnessTax](https://arxiv.org/html/2612.05657v1), table 34). A summary of the past nearly doubled the runs with a loop on a small model
([source](https://arxiv.org/html/2610.19376v1)), and state in a living Python lost 3 to 4 points where a summary lost 21
([source](https://arxiv.org/html/2608.21690v1)). So keep parts word for word, and let the text of a compaction say which name holds what [inferred].

**What outlives a compaction by itself has one place, `stays` of the engine (90).** It maps a name to the part of the past that holds the text as it is now, or to a word on a name that the agent remembers. `forget()` keeps
that part where it stands, so a provider still has it in its cache. `stand(name, text)` is the one way to put a text there: whole once, then by its changes, and whole again once a part of it went. Skills that are on, the
agent files of a folder, the list of skills and what a kit says of its verbs all go through it, so none keeps a note of what the model holds. Refused: each kit tells its own text again after each compaction (55), which paid
for it anew each time and wrote the same care four times. A flag in the kit that says `on` (40): a copy or a compaction takes the text and leaves the flag. All of it in the system text (45): one skill more then breaks the cache of the whole past. How the choice is asked stands in `kits/compact/AGENTS.md`.

## Files in the hands of an agent

A wall never takes a power that models use: an engine of 6,000 tokens that empowers wins over a small one.

| Option | Weight | Why |
|---|---|---|
| **`Text` with its shows in the core** | 95 | The program holds the whole file, and the model reads the lines that it asked for. Each agent has it from its first line. |
| The same in a kit | 55 | An agent without that kit reads whole files again. |
| `print` of a file and `edit(path, pairs)` | 40 | Each look costs the whole file, and no change by lines is possible. |

- A show is a function from the lines to their numbers, so a model writes its own, and `bash(command, show=...)` takes the same ones.
- `write(text)` shows what changed since the read. Of a change that the program spells word for word, or that stands above it already, it gives the numbers alone (88): that echo was up to 9 % of all that an agent read, it stays in the past for each later reply, and none judged anything by it. All lines (55) is what cost that. Numbers for each change (40): nobody has read what code made.
- It carries the digest of the text that it was made from, and it is refused when the file
  is gone (`write(path, str(text))` makes it anew), or holds another one that differs at the same lines, which the fault then shows. When the file changed at other lines alone, the change of the program
  goes onto it as it stands, and the agent reads so with the lines that came (88). Refused at each change (45): five of the eleven refused replies of small models were this, and a program that kept its older Text had to read and write all again. Lines that touch are one place, as in git. A look at a part of a file gives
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
- What a statement such as `await bash(..)` wrote is told although nothing printed it: up to 500 characters whole, and of more the count of its lines with the name that holds them (86). Silence (30): agents ran the same command again to read it. Only a statement that is that call alone tells it, since a name or a `print()` says what the program wants of it.
- `ok=None` takes each exit code, for a run whose failure is a result, as a test (88). `range(256)` does the same, and four of ten runs had to find it.
- `await bash12.so_far()` gives what a command wrote while it still runs (88). In four of four runs of the case `gives` of `xtask/check/teach.py` an agent that owed a word after a minute named this gap, and one told a count that it had read nowhere. The path of the file in words (60) is longer, and a model builds it wrong. Each new line of a command in the turn (20) is paid whether anybody wants it or not.
- **Exit 1 says that a search found nothing only when the last step is a search and nothing else in the line can have failed (88).** To forgive none (64) stopped 34 good programs of a day at an empty search. A word of a search anywhere in the line (0) let a failed build pass: `npm test -w app` holds `test -w`, and `src/diff/main.c` holds `diff`.
- A `Text` knows the folder in which it was read, and what it was made from, also through `+` (90). By its path alone (0) a program that changed `me.cwd` wrote into another file of that name. A text made by hand replaces what this program knew of the file, and none that another program brought while it ran.
- A change of a text that stays, such as an `AGENTS.md`, is told by its words where a long line kept half of them, and else by its lines (86). A line of prose is a paragraph, so by lines alone (45) one new word told it twice: played again over a day, 723,000 letters became 417,000. Who changes such a line reads it from the file.
- Two kits that give one verb: the later one answers, all are told once with the setting that turns one off, and the verb goes back to the other one when that goes (87). Refuse the second kit (50): all else that it brings is lost for one name.
- A change of a text that is not there names the nearest line, so the next program can be right with no second read.
- `defined` takes a name, its parameters and a brace for a method, and the headings of a file whose path ends as Markdown does. The lines of a
  `Text` keep its path for that (85). Refused: to guess Markdown from its lines (30), since `# word` is a comment in Python, and wrapped prose
  can begin with `class`. The patterns stand below the line that a model does not read at its start.
- `edit(path, pairs)` is gone: `write((await read(path)).replace(old, new))` does the same in one line, and shows the change.
- What a program printed stands under the name of its reply, so `forget` can let it go.
- One output holds 40,000 characters (88). A file that is longer comes in parts of whole lines: the head says `A PART of`, how many of the lines that were picked are not there, and the call for the next part. A command shows both ends, since its verdict stands last. Counted over 2,068 replies: a bound of 12,000 saves 2.0 % of what was read and costs 4.5 %, since two of three such middles were used later and each new look is one more request over the whole past. One of 20,000 saves 0.7 % and costs 1.2 %. Of 977 files shown after a write 42 were looked at again, so the changed lines are enough.
- A low count cuts no power, since a power can be taught badly. The instructions teach each one by the moment to use it, and a fresh model on a
  real task proves that. `xtask/check/teach.py` gives such tasks to a model and says which powers it used. It costs real use of that model, so
  it runs only when it is named.

## The words

A name is one that an engineer knows from elsewhere (92). Names of our own (35) read well to who made them: shown alone, `trial` was read as a dry run and `mine` as the agent of the code. The skill `model-text` says how a name is tried.

| Now | Before | What decided |
|---|---|---|
| agent, `start_agent()` | was `mind, chain` | 95. The core says agent of what it runs, so the function of the kit has a verb (90): Haiku, Sonnet and gpt-6.1-terra wrote it first in 6 of 6. `spawn` (74) was taken once for any task of asyncio, `new_agent` (72) nobody wrote, and `agent()` (58) reads as either. A person types `/agent` first in 3 of 6, and the list under the input shows `/start_agent` for it |
| ask, `answer_type` | was `prompt, shape` | A ruling, so it stays. A type (60) hides whose it is |
| answer, say | was `close, tell` | 92. They name what a person does |
| call, `finish()` | was `act, done()` | 85. It is made, runs outside and ends |
| history, inbox, unread | was `turns, news` | 90. Every model knows them |
| `first_programs` | was `craft` | 90. `setup` (60) and `first_replies` (55) hide that programs run |
| `hearer()`, asking, `to_inbox()` | was `heir(), mine, say()` | 80. Helpers that a model reads but never calls |
| kit | the same | A ruling, so it stays |

A session from before cannot be played, since its programs
call names that are gone, so furb refuses it and says so (88). To keep old names beside the new ones (30) would teach a model both.

## What proved false

- **A mark in the middle tells that a text was cut.** An agent went past it, and noted that the file was read. So the head says it, and a text made by hand does not replace such a file.
- **A model that is asked for a program alone writes one alone.** Haiku put a sentence, a stray line such as `= None` or an indent before it, and each cost a reply. `crates/furb-agent/interpreter/kernel.py` makes such words comments and moves the program to the left. Words alone at the end of a task become a `say()` in the room. `xtask/check/replies.py` holds it.
- **A reply that is no program raises.** A call of a tool written as JSON is a dict to Python: it did nothing, and its agent read no word. A value alone and an `<invoke>` tag are now a fault that says what to write.
- **An agent that cannot go on asks who gave the whole task.** Its question names the ask of that part. Who has no answer either asks who gave him the whole (90), or the people once the part is over, and a missing login goes to the people. He finds the part by who does it (85), since each agent counts its asks by itself. To ask back who asked (5) let two agents ask each other for ever.
- **The agent that takes an ask away tells who asked.** One that was stopped or cut told nobody. The daemon ends each ask that its reader heard and no longer waits for.
- **A loop of questions to oneself keeps a long task going.** The instructions gave one, and in 884 replies of ten agents and eight runs of the case `long` of `xtask/check/teach.py` nobody wrote it. Without it four more runs ended by their proof too: an open ask with nothing that runs asks again by itself. A loop by a command stands in the skill `programs`.
- **All that runs is text for the model.** The code of commands and of kits that come and go now stands below a line of `crates/furb-agent/text/engine.py`, and a model reads it when it asks.
- **An agent knows what it said.** It reads its programs, and a text that one works out stands in none, so asked for it, it ran the command again. It now reads such a text in its next turn.
- **One timer can stand for the patience of an ask.** Two calls at once left the first one behind, and `cancel_deadlocked()` then ended nothing. Each wait takes its own away.
- **A turn that waits for the newest program keeps two asks apart.** The output for one ask comes after the turn of another began, and agents took it for lost. To hold that turn for up to 5 s took Sonnet 42 and 36 replies in place of 22. What helped in the case `owed` of `xtask/check/teach.py`: the turn names the words that wait and the program that runs, and a print that stands in one turn asks for no other.
- **A reply asks with the turns that its agent has.** After a `forget()` that kept the first turn, a model was asked with its old past. The engine now counts the leading turns that are the same, and `xtask/check/orders.py` compares what each reply asks with, and not the past of the agent alone.
- **A thought that a new message ends was not wanted any more.** For 5 of 7 replies that one ended, the message was about something else, so what he had asked first was thought twice. Both are now asked at once.
- **An agent knows how its ask ends.** A weaker model printed its report some 40 times and never answered. The turn of an ask says what ends it, and the notice that nothing new came says that nobody reads a print.
- **A name that says less than it holds is read as more.** `out.whole` was where a long output stands, and a model printed it for the output. It is `out.kept_at`.
- **What Python prints of a type is a text that names it.** A date or `type(None)` broke the step of who was asked. `typed()` of the kernel writes each type that JSON holds, and refuses any other at the line that asks.
- **A fresh agent works better with programs of its own in its past.** With a look at the folder as its first program, with a look and a solved task, and with none, haiku and sonnet solved the same in `find`, `long` and `more` of `xtask/check/teach.py`, 3 runs each: 17, 20 and 19 replies on `long` with haiku, 21, 24 and 22 with sonnet, for some 1,600 tokens more in each session. The setting `first_programs` of `kits/agents` stays for who wants his own.
- **A loop with ask() is the cheap way through many judgments.** On ten short texts (case `sorts`) sonnet judged all in one look with 5 replies for $0.013, and with an ask() for each in 12 replies for $0.036, both right in 4 of 4. Haiku writes the loop by itself.
- **Who raised a fault writes the program again, so a call should run it with only the wrong words changed.** What ran before a fault stays, and the next reply goes on from there: 8 of 962 programs that raised in one session were written again, and 22 of 200 in runs of small models, under 1% of all that was written.
- **Each ask needs a `me.cwd` of its own.** An agent works on words of the room in turns of an ask too, and took the wrong folder there: 5 of 8 runs of `owed` held on haiku. With one `me.cwd`, and a path that is not there telling from where it was sought, it was 7 of 8.
