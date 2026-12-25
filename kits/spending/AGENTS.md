# The kit spending: what the replies of all sessions cost

| Question | Taken | Weight, and the strongest other |
|---|---|---|
| Where the numbers come from | `look.py` reads the log of each agent of each session, 32 side by side, since a log waits for the disk and not for the processor: 4,000 replies took 7.3 s at a load of 265 and 2.6 s later, and 26.7 and 8.0 s with eight. It reads no text that a model was asked with but one between two changes of its model, which halves that again. What it read stands in `state/spending-1.db` of the home of furb, so the next look reads only the rows after it, and a look that its time cuts gets further each time. It passes over each log whose files are older than the seven days, or did not change | 91. Nothing kept (20): it was the way until 304 logs with 17 GB took 82 s on 25 December 2026, so each look began from the first and the view stayed empty. A table by day in `crates/furb-log` (55): a step for each older log, and it knows no other session. A file that each provider writes (45): the provider of a stranger writes none |
| Whose limit is told | The share of an agent is of what furb spent on that account since the limit began | 90. Of all use of the account, beside what other programs spend there (0): Claude and ChatGPT tell a share of the whole limit alone, rounded to 1 %, so other use hides in the same step, and the transcripts of Claude Code name no account. A guess that looks like a number is worse than none |
| What a price means | What a subscription covers, what is to pay and what has no price stand apart, and a price that nobody told is never zero | 92. One sum (10): he takes a list price for a bill |
| What stands first in the view | What is to pay, alone in bold, `nothing to pay` when it is none, and after it in dim what subscriptions cover at list price | 92. The whole sum in bold (20): with a subscription it reads as a bill |
| What a feature takes, `by="wish"` | The minutes from the words of a person until a proof, from the list of the kit `wishes`, with the median first, and the tokens of all agents of the folder divided by what was finished | 84. The tokens of each wish alone (55): most work is handed on by asks that name no wish, and one agent works on several at once, so such a number is made up. The first edit until a landing (40): `pace()` tells that, and he waits longer than that |
| Its name | `spending`, and not `costs`: `xtask/check/apart.py` counts the word `cost` of the core as a name of the kit | 85. An exception there for each place (60) |

- The log of a copy begins with the whole past of its source, so a sum over logs counts those replies again for each copy: 674 dollars were 584. Only what stands after the row whose key is `made` of the table `life` is its own.
- A reply that was stopped stands in no row. Its price is in the table `spent` alone, with no time: 1 % of a day of work.
- A limit that a person lifted keeps its end while its share falls. So what was spent before a fall of more than 5 hundredths counts no more.
- What the sum lacks stands in its first line. At its end, below 30 rows, a sum of $419 in place of $1,424 was read as the whole.
- `try.py` makes its logs with the tables of `crates/furb-log/src/tables.sql`. `log()` there fills the home of an image or of a scenario too.
- **Where the dollars go**, and not only whose they are, says `python3 xtask/check/tokens.py`. On 24 December 2026, 18,113 replies of Claude for $1,588: 32 % what programs print and later replies carry, 27 % texts that stand in each past, 23 % output, half of it thought. Looked at and no cause: the limit of a compaction, since 215,000 tokens in place of 250,000 save under 2 %, and a text that stands twice in one past, $2.
- **What is kept is never a truth of its own**: another log at the same place, by its birth and its inode, is read anew, and a file that is torn or refused costs time and changes no number. `kits/choose/look.py` keeps what it read by the same means, since furb writes no row a second time.
- **A look ends within 7 s, whatever a disk does** (90): the session gives it 10, and one passed them at a load of 230, 24 minutes after a landing that had bounded the reads alone. Which step took the time is not known: it was not seen again, and a warm look took 1 to 3 s at a load of 115. So the wait for each log has its bound, and the program does not wait for its own threads at its end. What was not read is told in the view, which asks again after 10 s, and only a look that reached all rests for a minute.
- In a narrow window the names have their room before the bar (88): cut at 14 letters, `recipes-qa-images` and `recipes-qa-imports` read alike.

## The budget: a bound on what an agent may spend

- **At its end** it asks a person with a call that comes first, so no model is asked and each window shows who can act (90). To hold an agent for another reason is `pause()` of the kit `agents`. A state `paused` in the engine (45) is a second way to stand still, with a silence of its own. To tell the model its budget in place of that (30) lets it pass it, so it is told beside the bound: at half and at nine tenths, since a line at each reply (45) costs tokens in each later request.
- **Who has a bound from another can only make it smaller** (88): since it reads how near the end is, `budget(100)` of its own would be its way out. A bound that it gave itself is its own.
- **`name` binds another agent by `/run` there** (86), since the kit can be off in it. A share of the window that a model reads (0) is no unit here: the kit `compact` holds each agent below 0.6 of it, and one that stopped there would stand still for a night.
- **A bound in dollars and one in tokens hold side by side** (88): `budget()`, an answer and a press change the one that they name, and what was spent of the other stays. Who answers 0 to the question for more gives nothing, so it stays open (85): 0 as `no bound` (0) let an agent spend without end after a person had said no more.
- **What is used of it** stands beside the model of the agent that he talks to, and a press gives another bound:

| Option | Weight | Why |
|---|---|---|
| **One open call to people with the state `budget`, made anew after each reply** | 86 | A window reads it as it reads a pause, a kill keeps it, and it says what the kit itself counts. It costs two small rows of the log for each reply of an agent with a bound. |
| The window counts the prices of the replies | 40 | It holds a part of the past alone, so its sum is too small in a long session, and it knows no bound that an agent gave itself. |
| A row among the limits in the side | 55 | Those belong to accounts, and this one to the agent that he looks at. |
