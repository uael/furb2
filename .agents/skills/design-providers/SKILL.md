---
name: design-providers
description: Use before you change or judge a program that asks a model, such as kits/claude or kits/openai: how the past is sent, the cache, a cut reply, a limit, a login, accounts, the effort of a model, or what a reply costs.
---
# Decisions: who answers for a model

What a kit is stands in `design-kits`, how a decision is taken in `design`.

## Providers of models

A provider is a kit with a program, and an ask is a job: the turns come in as a file and the reply goes out as one. Claude has no
privilege. A reply survives a new daemon as a command does. The bytes sent are kept, and the next request must start with them, but
after a compaction.

Where the effort of a model stands, such as `high` in `opus/high`:

| Option | Weight | Why |
|---|---|---|
| **At the end of the name, with the efforts of each model in `kit.toml`, and the host splits both for the program** | 88 | One truth for `/model`, `/effort`, a task and a setting for some models. A wrong one is refused before the ask, with those that fit, and the window offers them. It is wanted and not built: each program still splits the name itself. |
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

What fails begins with its class. A limit is told by its words alone, since Claude gives a busy host and an account with no money left the same status, 429:
each form that Claude Code can say, such as a usage limit, a spend limit or no credits left, stands in `CLASSES` (90). Refused: each 429 as a limit (30), since a busy host would park a good account. The program itself waits for a reset, a busy host, a lost network, a hung reply or a login, so a kill of
the daemon cuts no wait, and another model ends it. `too long` and `refused` end the ask, and `needs a person` asks one at once.
A reply that was cut in the middle is asked again by the program too, after a line with `again`, which takes back its text (85). When the
engine asked again (70), three cuts in a row of a network that comes and goes stopped a task and asked a person.
When the accounts, the credits or the fallback change, a reply that waits is asked again with them (80), since an ask holds the settings of its start.
A sign-out is never shared between asks, and a limit always is. A limit is tried again each half hour, since it can be lifted early.

When an open conversation leaves the account that has it in its cache:

| Option | Weight | Why |
|---|---|---|
| **With `list` as soon as an account before it in the list is free, with `reset` never while the cache lasts** | 86 | A list is an order of a person, such as to use what a week still holds before it ends. Each move writes the past once at 1.25 times the input, and an account opens a few times a day. With `reset` nobody chose, so the cheaper one goes first. |
| Once, when the list itself changed | 72 | It saves that write when a full account opens again, but a conversation that never rests then leaves the first account unused for good. It also needs a memory of the list for each conversation. |
| Never while the cache lasts | 0 | Work that never rests for 5 minutes stayed on its account through each change of the list. |

One kit, `openai`, serves each service that speaks the form of OpenAI, with OpenRouter as one of them (85): a service is a line in
`kits.openai.services`, and no new program. A program says `done` before its own upkeep, so no slow disk or list of models holds back a reply.

The cache is asked for 5 minutes: on 12,580 replies of three real records an hour cost 457 M of input, 5 minutes 412 M, and 5 minutes with
a compaction of each agent at rest from 150,000 tokens on 383 M.

Before the first message the program says who will answer. While every account is at its limit it says that instead, and what goes on at once: another account by one line when none is named (82).
Refused: to look for files of tokens and offer these (45), since furb would try secrets that nobody named to it.

A person or an agent switches the account with `/account NAME`, and `/account` says what each one has left and when it opens:

| Option | Weight | Why |
|---|---|---|
| **It writes the list anew with that account first, sets `order` to `list` and forgets the limit that was known** | 85 | The order stands in one place, so a later edit of the list counts, each session follows, and a kill changes nothing. The next ask tries that account, so a reset by hand is seen at once. |
| A setting `first` that wins over the list | 70 | One key in place of a list, but it hides each later change of the list in silence. |
| A state beside the limits | 55 | `furb config` could not say why an account answers. |
| A paid ask that tries the account at once | 30 | The next ask finds out the same for nothing. |

It adds an account with the file of its token, since the first screen offers that when the login is full. The verb stands below what a model reads at its start, and
one line above names it: 16 tokens in place of 110. A reply says who gave it and why those before it did not, and the window says it in one line where that changed (84): a line
of the agent (50) would stand in the past of the model and cost each later request, and the foot alone (20) says no reason.

A task that cannot be done ends with `answer(Refused(why))`:

| Option | Weight | Why |
|---|---|---|
| **A last word of the call `answer` that holds the reason** | 85 | Who asked raises it, as each call that fails. An older engine sends none, and nothing changes. |
| A call of its own | 60 | Each reader of `answer` would need a second one. |
| The reason inside the value | 0 | A value can look like it. |

A model that writes on past its program makes up the results that it waits for. The provider ends the reply there, says so in a comment of
the program, and stops the model, so nothing is paid for the rest (86). A line inside a text of the program is none of it. Refused: a line of
the instructions alone (45), since models do it all the same. To run what follows (0), since it rests on a result that never was.

A provider says what a reply read as soon as the model tells it, so a reply that a fault or a person stops counts too, in the transaction that
ends it (88). What it had put out by then stays at what the provider last said: Claude tells it at the end alone. Refused: to guess it from the
length of the text (45), since the thinking stands in no text.

- A reply that its provider lost after a statement ran ends there, and the model hears that what stands above did run (92), unless the new text begins
  with the same statements. To run the new text too (0) made one program of two. To hold back each statement until the reply is whole (35)
  gives up streaming for a rare fault.

## What proved false

Each was believed, and a run or a question showed it false.

- **The cache of Claude is worth an hour.** The kit asked for one, and each write cost 2 times the input. A compaction makes each later request shorter, so 5 minutes and a compaction at rest cost 16% less.
- **What one process says of the login holds for all.** One "Not logged in" stopped each session of the Mac for a minute at a time, while the same login served others. Each ask now finds out for itself.
- **Credits are one entry of an ask.** One flag said that a reply was billed, so the reply of one account was told as paid by the credits of another. The program now keeps the names of the accounts that are billed.
- **The account that holds the cache is always the best one.** Five asks in a row went to it while the first one of the list was free, and what was left of that week was about to end. A read of the cache saves tokens, and a person who gives an order wants something else.
