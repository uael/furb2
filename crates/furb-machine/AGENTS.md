# furb-machine: what runs outside, and a machine that fails

How to write its Rust stands in the skill `rust-io`.

## What runs outside

A command, a reply of a model and a program of a kit are jobs. A job is a folder, and a supervisor runs it: a process of its own that no end of
the daemon can cut. It holds the lock of the folder, counts the limits, hears a stop, and puts the end into place whole. When the supervisor
itself is killed, the daemon starts another one, which takes over what runs and starts nothing again. The command writes its own id into
`claim` between its fork and its exec (92), so no moment lies between its beginning and the word of it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Whether a command lives whose supervisor was killed | Its number in `claim`, with the birth that the system tells of it | 92. The lock `alive` that it inherits (0): a command can close it. The number alone (50): after a restart it can be a stranger's |
| How a stop reaches the supervisor | By the mark in the folder, at most 250 ms later | 88. A signal beside it (60): it can reach the number of one that is gone |
| What is born while a command is ended | Its group gets KILL again until the system finds nobody there who can get it, ten times at most, and one of another user, as behind `sudo`, is told as left. What left the group and holds too much memory is halted first, all that shows up by then too, and then ends | 90. One KILL (0): on macOS a process that is born at that moment gets none, and ran on |
| What memory a command may hold | The setting `memory`, half of the machine, and a third of that while macOS says critical or Linux has a twentieth left. Past it all gets KILL | 88. A limit of the system for each process (0): macOS holds none, and many small ones pass it |
| What is known of it after the machine went down | The most that it held, written into its claim by a thread of its own at each tenth more, past 256 MB. An agent whose command was cut reads it | 88. A look by a kit (40): it sees only the commands that a setting names. A write at each look (30): a full sync each second for each command |
| Whose memory counts | All that it started, by parent and by group, each kept once seen, once a second for 0.6 ms | 90. Its process group (0): of a check that held 2.7 GB only 0.3 stood there. What lost its parent and its group between two looks is missed |
| Which number | The footprint on macOS, the share of `smaps_rollup` on Linux | 88. The resident size (40): it falls as the system presses memory together, and counts what is shared again for each |
| What a command past its limit gives | What it wrote, with the code 124 that the program `timeout` gives, and a last line that names the limit. Its program set that limit, so with `ok=None` it goes on | 88. An error (45): who tried a server for ten seconds lost his whole program for its first lines. No code (30): `if out.code` takes it for a good end |
| What one gives that a stop, its memory, the disk or a lost supervisor ended | An error, also with `ok=None`: no program foresaw it, and what follows can rest on work that was cut. The words say what helps | 85. A code for each (55): the program goes on, and nobody reads why |
| Both outputs apart | Never: they come as one text, and the shell parts them, `{ tool; } 2>"$TMPDIR/warns"`, which agents wrote 7,000 times in 58 logs | 86. A field `err` (50): each agent pays for its words at each reply, and the order of the lines is lost |
| Input for a command that runs | By a pipe of the shell, `mkfifo "$TMPDIR/in"; tool <> "$TMPDIR/in"`, and another command writes there. What wants a terminal runs in a pane | 84. A verb that writes (52): one word more for all, and of 58 agents none ever sought it |

A command runs with `pipefail`, so a pipe whose first part failed is told as failed, and an end by SIGPIPE, as before a `head`, is none (86). Without `-e` (52):
an agent often looks at several things in one command, and a `grep` that finds nothing would end it before the rest.

Each agent has a scratch folder of its own, `tmp` beside its log, which its commands get as `TMPDIR` (90). Agents name a folder there by
their ask, such as `ask8`, so two of them met in the one of the machine, and would in one of the session (55). It stays over
a restart and goes with the agent. `read()`, `write()`, `files()` and `me.cwd` take a path that begins with `$TMPDIR/` as a command does (88): an agent
asked a command for that folder first and wrote 70 letters for each path. A program that answers for a model keeps the folder of the machine, where it may keep what outlives an agent (80).

A stop is an entry before it is done. A call that was told to stop stays open until its job has ended, and a job that has no folder yet never
starts, since only the loop of the session starts one, after it read that no stop stands. The log is the truth of a stop, and the mark in
the folder is its trace: a start of the daemon writes a mark that a kill kept back, and never runs that job. A stopped ask to another
agent stays open until the step in which that agent hears so, and a start says the stop again.

A command that wrote over 1 MB gives its two ends. The program reads in `kept_at` where all of it stands, and the agent reads so in its next
turn (88). The attribute alone leaves the agent believing the ends (60).

## A write that something meets halfway

No text of someone else is ever removed: it goes back to its place, or gets the name `<name>.aside<n>` and is told.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| What tells after a kill what lies beside a file | Its name alone. `.<name>.<mark>.part` is ours and perhaps not whole, `.<name>.<mark>.new` is whole: ours, or the text whose place it took | 90. One name and the digests (0): with the same text before and after, a part was put over the whole file |
| Whose a neighbor is | `mark` names one write of this machine, and it is made only where nothing stands | 88. The digest of the new text (0): a file of someone else had that name |
| When a stop is asked | Once, under the lock of the folder and right before the text takes its place | 88. Before the write is sent off (0): it changed the file after the stop |

- `stopped` is asked at the tightest moment, so a test acts there as the other writer with no race.
- A look from outside meets no half written text on macOS: in 15 minutes of writes of 8 MB each, none saw a size between nothing and the whole, so a test that waited for one ran for ever. Let a fixed number of writes go on, judge each look at what stands beside the file, and want at least one that met something.

## What a session owes a machine that fails

A disk that is full, a folder that is gone, a client that is stuck and a pipe each ended a session of furb-land or made it hang.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where the texts that an agent began with stand | In its log. A snapshot is only a cache: it ends with its digest, and a missing or damaged one is made again | 92. In the snapshot alone (30): one lost file ended each agent that began from it |
| A disk that is nearly full | Under 1 GiB people are told, once a day. Under 64 MiB nothing new is kept. Who asks is refused, the agent is told and waits, and it goes on by itself once there is room | 88. To end the daemon (35): the work that runs is lost to a passing state |
| A command that fills the disk | It ends past 1 GiB, or past 16 MiB with less than 128 MiB of the disk left, and the first 16 MiB of its output stay | 86. A wall on its output with no look at the disk (55): it ends honest work on an empty one |
| A supervisor with no room for the end of its command | It waits for room | 85. Bytes reserved for each job (60): a file more for each command |
| The folders of jobs that ended | They go once the log holds their end, but the last 64 of commands and the last 4 of replies. One of which a part still runs stays until it ends | 85, by count: a person finds what went wrong, and an agent the whole of an output that was cut. All kept (0): replies held 64 of the 118 MB of one session. A cut output kept for ever (40): each can hold 1 GB. None kept (30): nobody finds a fault afterwards |
| The folder of a session that was moved or replaced | Its daemon ends, and the next open serves what stands there | 88. To write its open log out again (40): two logs then say that they are the session |
| A client that does not read | Past 1 MiB unread it is told nothing more until it reads, and what it says is heard all the same | 88. No bound (5): one stuck client took 1 GB. To hear nothing of it (0): the words of a person stood for eleven minutes behind what his busy window had not read. To cut its link (60): it only looks away, and asks again |
| A path that is no regular file | Refused by name | 90. A time limit for each read (50): the thread of a pipe never comes back |
| A line that asks for nothing known | Refused with the names of its fields. An unknown field beside a known event costs nothing | 88. Silence (10): the person believes that it went |
| Who may read what furb keeps | `sessions` has the mode 0700 | 90. The whole home (55): FURB_HOME can name a folder of the person |
| A log of another program | Refused by its `application_id` before anything is written into it | 90. By its version alone (40): each SQLite file has one |

## The children of a daemon that becomes another build

A newer build takes the place of the daemon by `exec`. The process keeps its children, the supervisors of all that runs, and the new program holds no handle of them, so each one stayed as a dead child: 550 after three hours, of the 6,000 processes that a user may have.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Who takes the end of a child that the program before started | `job::reap`, the first thing that a daemon does. It takes what is dead already, lists what lives, and one thread waits for each | 88. The id in the claim, asked while the lock is held (65): it misses a supervisor that ends between the two, and the looks of kits. A supervisor that forks twice, so that nobody is its parent (60): it needs `unsafe`, and hides from `ps` what the daemon runs |

- A signal waits until its process leaves the system, so one that is in `fork` bears a child after its STOP, and after a whole look that found nobody new: in 8 of 60 rounds at a load of 260 one ran on. So all stay halted until 20 looks in a row, 0.4 s, find nobody new (92): 100 of 100 at a load of 220. To find each child of the dead by the number of the parent that bore it, `PROC_PIDUNIQIDENTIFIERINFO`, and to end that again (40), took 45 lines and still missed 3 of 45.
- `waitpid(None, ..)` of rustix asks for the process group of the caller alone, and each supervisor leads its own. `wait` asks for any child.
