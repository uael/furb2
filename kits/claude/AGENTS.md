# The kit claude: the program of Claude answers

What holds for each provider of models stands in the skill `design-providers`. A number behind a way is its weight, and the skill `design` says how one is taken back.

How the program of Claude serves an ask, where it differs from the extension of Pi that it replaces:

| Option | Weight | Why |
|---|---|---|
| **A new process for each ask, which brings the whole past** | 88 | No state to lose: a kill, another account and a copy of an agent are the same case. Its first word comes 0.7 to 0.8 s later than that of an open process. |
| A process that stays open for each agent | 62 | Faster at the first word, but a kill of it ends the reply in flight, and what it holds is a second truth. |
| A process that starts before the ask is known | 55 | It would win that time back, but no job owns it, and each stop and each change of model must find it. |

Sonnet at high effort, 6 asks each: after the first one the first word came after 2.3 s here and 3.1 s in Pi, and each wrote about 1,060 tokens to the cache here and 1,455 in Pi, which sends no thought
back. Both read all of the past from the cache, also after a kill. A kill in the middle of a reply lost it in Pi, and here the job goes on. `HISTORY` in `try.py` names each old fault and what shows it gone.

The kit counts what the API says: on 618 replies `total_cost_usd` was the price of the four numbers of `done` to $0.00002, and a proxy saw one request
for each process, each write for 5 minutes. A read costs 1/25 of a write with Opus and Sonnet, and 2/25 with Haiku. The longest rest that still found its cache was 259 s, the shortest that lost it 328 s.
**When requests write their past again**, `check/cached.py` says how much and why, and `python3 -B wire.py` here shows in 2 s, for nothing, whether the real Claude Code sends two requests of one past alike: put what you suspect into its `history`.
To put a proxy there, copy the program and set `ANTHROPIC_BASE_URL` after `CLEAN` in `environment()`, which drops the one of the person. Ask the proxy for `accept-encoding: identity`, and keep the headers out of what it writes, since one holds the token.

The cache is asked for 5 minutes: on 12,580 replies of three real records an hour cost 457 M of input, 5 minutes 412 M, and 5 minutes with
a compaction of each agent at rest from 150,000 tokens on 383 M. How an agent at rest keeps its past, by the real rests of
760 replies, in thousand tokens of input: its last ask once more before the 5 minutes end, twice at most (`keep`, 14,006, weight 84), 5 minutes alone (14,616, 55), an hour for all
(18,321, 0). That ask is a `reply` with the part `keep`, stopped at its first word, so its tokens count, and a true ask stops it.

## Accounts and their limits

A limit is told by its words alone, since Claude gives a busy host and an account with no money left the same status, 429: each form that Claude Code can say, such as a usage limit, a spend limit or no credits left, stands in
`CLASSES` (90). Refused: each 429 as a limit (30), since a busy host would park a good account.
A reply that began before an account was full can still say its first words after another one was refused, so its answer proves nothing: `answers()` asks when it began (90). Without that, one ask more went to the full account each time. Each change of `limits.json` goes through `changes()`, one ask at a time, since each reads, changes and writes the whole file.
In `limits.json` the time in `until` is at most half an hour on, since a full account is tried again so soon. When it really opens stands in `windows`: show that one to a person.
`window.py` reads these files below `~/.local/state`, whatever `XDG_STATE_HOME` says. So a scenario that writes limits names its files as the third part of its entry in `WINDOWS`, and gets a `HOME` of its own.
`try.py` runs on the `python3` of macOS, 3.9, and plays `window.py` too, so that file has no `match`. `try.py window` plays it alone in 0.3 s, and the whole takes 45 s.
To see it by `check/eye.py`, give that a `HOME` with `.cache/furb-v2` linked, the files of the accounts, and a stand-in named `claude` first on the `PATH`, with `UV_CACHE_DIR` and `UV_PYTHON_INSTALL_DIR` at the real ones and `ANTHROPIC_BASE_URL` at a closed port.
Each build that runs shares these files, the half written one of this tree too. So a new form gets a file of a new name, as `payer.json` beside `who.json`.

When an open conversation leaves the account that has it in its cache:

| Option | Weight | Why |
|---|---|---|
| **With `list` as soon as an account before it in the list is free, with `reset` never while the cache lasts** | 86 | A list is an order of a person, such as to use what a week still holds before it ends. Each move writes the past once at 1.25 times the input, and an account opens a few times a day. With `reset` nobody chose, so the cheaper one goes first. |
| Once, when the list itself changed | 72 | It saves that write when a full account opens again, but a conversation that never rests then leaves the first account unused for good. It also needs a memory of the list for each conversation. |
| Never while the cache lasts | 0 | Work that never rests for 5 minutes stayed on its account through each change of the list. |

Before the first message the program says who will answer. While every account is at its limit it says that instead, and what goes on at once: another account by one line when none is named (82).
Refused: to offer files of tokens that it found (45), since nobody named them to furb.

A person or an agent switches the account with `/account NAME`, and `/account` says what each one has left and when it opens:

| Option | Weight | Why |
|---|---|---|
| **It writes the list anew with that account first, sets `order` to `list` and forgets the limit that was known** | 85 | The order stands in one place, so a later edit of the list counts, each session follows, and a kill changes nothing. The next ask tries that account, so a reset by hand is seen at once. |
| A setting `first` that wins over the list | 70 | One key in place of a list, but it hides each later change of the list in silence. |
| A state beside the limits | 55 | `furb config` could not say why an account answers. |
| A paid ask that tries the account at once | 30 | The next ask finds out the same for nothing. |

`claude auth login` signs in with no terminal: it opens the browser by `BROWSER` or `open`, prints the address between signs of a link, takes the code on stdin when the browser stands on another machine, ends with 1 and says why when the code is wrong, and `CLAUDE_CONFIG_DIR` gives each account a login of its own. To play it, set that folder, a `BROWSER` that writes its words into a file, and a wrong code: nobody is signed in then.

It adds an account with the file of its token, since the first screen offers that when the login is full. A reply says who gave it and why those before it did not, and the window says it in one line where that changed (84): a line
of the agent (50) would stand in the past of the model and cost each later request, and the foot alone (20) says no reason.

What a person sees of it is a list in the window, `/account` or a press on the shares in the foot, by the names that he gave:

| Option | Weight | Why |
|---|---|---|
| **A view of `window.py` from the settings and the files of the limits** | 88 | It opens at once, costs no reply, asks nobody, and shows what another session used too. A press sends the command of `agent.py`, so one place changes the order. |
| The words of `account()` as an answer in the talk | 50 | No bar, no order to see, old after a minute. An agent still gets them. |
| A look that asks Claude for each account | 20 | It spends what it measures. |

The number of an organization is told to nobody, and its name only when the login names it.

## What proved false

- **The cache of Claude is worth an hour.** The kit asked for one, and each write cost 2 times the input. A compaction makes each later request shorter, so 5 minutes and a compaction at rest cost 16% less.
- **What one process says of the login holds for all.** One "Not logged in" stopped each session of the Mac for a minute at a time, while the same login served others. Each ask now finds out for itself.
- **Credits are one entry of an ask.** One flag said that a reply was billed, so the reply of one account was told as paid by the credits of another. The program now keeps the names of the accounts that are billed.
- **The account that holds the cache is always the best one.** Five asks in a row went to it while the first one of the list was free, and what was left of that week was about to end. A read of the cache saves tokens, and a person who gives an order wants something else.
