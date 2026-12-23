# furb-machine: what runs outside, and a machine that fails

How to write its Rust stands in the skill `rust-io`. A number behind a way is its weight, and the skill `design` says how one is taken back.

## What runs outside

A command, a reply of a model and a program of a kit are jobs. A job is a folder, and a supervisor runs it: a process of its own that no end of
the daemon can cut. It holds the lock of the folder, counts the limit, hears a stop, and puts the end into place whole. When the supervisor
itself is killed, the daemon starts another one, which takes over what runs and starts nothing again: each process of the command holds a
second lock, but a command can close inherited descriptors. So a free lock alone is no proof of death. The command
writes its own id into `claim` between its fork and its exec (92), so no moment lies between its beginning and the word of it. A supervisor
that looks for it by the session that the killed one led needs `ps` and a guess (55).

A command runs with `pipefail`, so a pipe whose first part failed is told as failed, and an end by SIGPIPE, as before a `head`, is none (86). Without `-e` (52):
an agent often looks at several things in one command, and a `grep` that finds nothing would end it before the rest.

Each agent has a scratch folder of its own, `tmp` beside its log, and its commands get it as `TMPDIR` (90). Agents name a folder there by
their ask, such as `ask8`, so two of them met in the one of the machine, and `write()` refused the file of the other. A folder for each
session leaves its agents to meet (55), and a rule in the text leaves it to the model (25). It stays over
a restart and goes with the agent. A program that answers for a model keeps the folder of the machine, where it may keep what outlives an agent (80).

A stop is an entry before it is done. A call that was told to stop stays open until its job has ended, and a job that has no folder yet never
starts, since only the loop of the session starts one, after it read that no stop stands. The log is the truth of a stop, and the mark in
the folder is its trace: a start of the daemon writes a mark that a kill kept back, and never runs that job. A stopped ask to another
agent stays open until the step in which that agent hears so, and a start says the stop again.

A command runs at most once. When its supervisor was killed between its claim and the start of the command, nothing can tell whether it began,
so its end says that it may never have, and nobody starts it again.

A command that wrote over 1 MB gives its two ends. The program reads in `whole` where all of it stands, and the agent reads so in its next
turn (88). The attribute alone leaves the agent believing the ends (60), a larger bound only moves the fault (55), and a refusal fails each
long build of which only the end counts (40).

## A write that something meets halfway

No text of someone else is ever removed: it goes back to its place, or gets the name `<name>.aside<n>` and is told.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| What tells after a kill what lies beside a file | Its name alone. `.<name>.<mark>.part` is ours and perhaps not whole, `.<name>.<mark>.new` is whole: ours, or the text whose place it took | 90. One name and the digests (0): with the same text before and after, a part was put over the whole file |
| Whose a neighbor is | `mark` names one write of this machine, and it is made only where nothing stands | 88. The digest of the new text (0): a file of someone else had that name |
| When a stop is asked | Once, under the lock of the folder and right before the text takes its place | 88. Before the write is sent off (0): it changed the file after the stop |

- `stopped` is asked at the tightest moment, so a test acts there as the other writer with no race.

## What a session owes a machine that fails

A disk that is full, a folder that is gone, a client that is stuck and a pipe each ended a session of furb-land or made it hang.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where the texts that an agent began with stand | In its log. A snapshot is only a cache: it ends with its digest, and a missing or damaged one is made again | 92. In the snapshot alone (30): one lost file ended each agent that began from it |
| A disk that is nearly full | Under 64 MiB nothing new is kept. Who asks is refused, the agent is told and waits, and it goes on by itself once there is room | 88. To end the daemon (35): the work that runs is lost to a passing state |
| A command that fills the disk | It ends past 1 GiB, or past 16 MiB with less than 128 MiB of the disk left, and the first 16 MiB of its output stay | 86. A wall on its output with no look at the disk (55): it ends honest work on an empty one |
| A supervisor with no room for the end of its command | It waits for room | 85. Bytes reserved for each job (60): a file more for each command |
| The folders of jobs that ended | They go once the log holds their end, but the last 64 of commands and the last 4 of replies. One of which a part still runs stays until it ends | 85, by count: a person finds what went wrong, and an agent the whole of an output that was cut. All kept (0): replies held 64 of the 118 MB of one session. A cut output kept for ever (40): each can hold 1 GB. None kept (30): nobody finds a fault afterwards |
| The folder of a session that was moved or replaced | Its daemon ends, and the next open serves what stands there | 88. To write its open log out again (40): two logs then say that they are the session |
| A client that does not read | Past 1 MiB unread, none of its lines is heard until it reads, so what it asks for waits on its own side | 88. No bound (5): one stuck client took 1 GB. To cut its link (60): it only looks away, and asks again |
| A path that is no regular file | Refused by name | 90. A time limit for each read (50): the thread of a pipe never comes back |
| A line that asks for nothing known | Refused with the names of its fields. An unknown field beside a known event costs nothing | 88. Silence (10): the person believes that it went |
| Who may read what furb keeps | `sessions` has the mode 0700 | 90. The whole home (55): FURB_HOME can name a folder of the person |
| A log of another program | Refused by its `application_id` before anything is written into it | 90. By its version alone (40): each SQLite file has one |

## What proved false

Each was believed, and a run or a question showed it false.

- **A job with no end and a free lock was cut.** Only its supervisor was killed: the command went on past its limit while the log said that it had ended. Another supervisor now takes over.
- **A call that is stopped is over.** It ran after its stop, when the stop came before its folder. It now stays open until nothing of it runs.

## The children of a daemon that becomes another build

A newer build takes the place of the daemon by `exec`. The process keeps its children, the supervisors of all that runs, and the new program holds no handle of them, so each one stayed as a dead child: 550 after three hours, of the 6,000 processes that a user may have.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Who takes the end of a child that the program before started | `job::reap`, the first thing that a daemon does. It takes what is dead already, lists what lives, and one thread waits for each | 88. The id in the claim, asked while the lock is held (65): it misses a supervisor that ends between the two, and the looks of kits. A supervisor that forks twice, so that nobody is its parent (60): it needs `unsafe`, and hides from `ps` what the daemon runs |

- `waitpid(None, ..)` of rustix asks for the process group of the caller alone, and each supervisor leads its own. `wait` asks for any child.
- Nothing may be started before `reap`: it takes the end of each child, also of one that somebody waits for.
