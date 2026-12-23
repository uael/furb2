# The kit claude: the program of Claude answers

What holds for each provider of models stands in the skill `design-providers`. A number behind a way is its weight, and the skill `design` says how one is taken back.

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

The cache is asked for 5 minutes: on 12,580 replies of three real records an hour cost 457 M of input, 5 minutes 412 M, and 5 minutes with
a compaction of each agent at rest from 150,000 tokens on 383 M.

## Accounts and their limits

A limit is told by its words alone, since Claude gives a busy host and an account with no money left the same status, 429: each form that Claude Code can say, such as a usage limit, a spend limit or no credits left, stands in
`CLASSES` (90). Refused: each 429 as a limit (30), since a busy host would park a good account.

When an open conversation leaves the account that has it in its cache:

| Option | Weight | Why |
|---|---|---|
| **With `list` as soon as an account before it in the list is free, with `reset` never while the cache lasts** | 86 | A list is an order of a person, such as to use what a week still holds before it ends. Each move writes the past once at 1.25 times the input, and an account opens a few times a day. With `reset` nobody chose, so the cheaper one goes first. |
| Once, when the list itself changed | 72 | It saves that write when a full account opens again, but a conversation that never rests then leaves the first account unused for good. It also needs a memory of the list for each conversation. |
| Never while the cache lasts | 0 | Work that never rests for 5 minutes stayed on its account through each change of the list. |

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

## What proved false

Each was believed, and a run or a question showed it false.

- **The cache of Claude is worth an hour.** The kit asked for one, and each write cost 2 times the input. A compaction makes each later request shorter, so 5 minutes and a compaction at rest cost 16% less.
- **What one process says of the login holds for all.** One "Not logged in" stopped each session of the Mac for a minute at a time, while the same login served others. Each ask now finds out for itself.
- **Credits are one entry of an ask.** One flag said that a reply was billed, so the reply of one account was told as paid by the credits of another. The program now keeps the names of the accounts that are billed.
- **The account that holds the cache is always the best one.** Five asks in a row went to it while the first one of the list was free, and what was left of that week was about to end. A read of the cache saves tokens, and a person who gives an order wants something else.
