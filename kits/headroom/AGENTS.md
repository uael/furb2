# The kit headroom: one guard for the whole machine

Many sessions of several projects work on one computer that its owner uses at the same time. `headroom.py` sees each command of each session from outside, since it is a process `furb keep .../jobs/bashN`, so it needs no kit in the other projects.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Who looks | One program for the machine. The first agent of each session begins one, and all but one wait for a lock, so the next goes on when that one ends | 90. The places of `kits/team` for all repositories (45): a project with no such kit takes what it wants. A daemon of its own (50): one more thing to install and to end |
| How others are slowed | On macOS `setpriority(PRIO_DARWIN_PROCESS, pid, PRIO_DARWIN_BG)`: the slow cores, last at the disk, and `0` takes it back. On Linux `SCHED_IDLE` | 88. `nice` (30): only root takes it back. A share of the processor by STOP and CONT (40): a third of each second with nothing done on an idle core |
| Whom | Only what used 30 s of the processor, and nothing with a `git commit`, push, pull, merge or rebase | 90. Each command of the others (15): `git status` with 0.1 s of work stood for 190 s and held the lock of the repository for a commit that three waited for |
| How long | While the load is over 1.5 for each core, until it is under 0.8 | 84. Always (35): four slow cores for them while ten fast ones rest |
| That a slowed one still moves | A third of them goes at full pace at each look, in turn, each with all that it started | 88. The background class alone (20): at a load of 200 a typecheck stood for ten minutes and went on in the second in which that was taken back. One of all in every second look (35): with twenty of them at a load of 480 a browser test got 6 s in 18 minutes |
| What is held | The heaviest command of a project that nobody named, once less than the reserve is free or ten seconds ahead would be. One of those that go first only under half of the reserve. One heavy command always goes on | 90. End it (10): its work is lost. Swap as the sign (30): macOS makes more as it needs it, and says 85 % for hours with half of the memory free |
| Large ones of others | One over a sixteenth of the memory works at a time while the machine is full, in their order, each for ten minutes at most before the next has its turn | 86. All at once (30): two type checks of 5 and 7 GB pushed each other into 8 GB of swap, and half of the processor went to the system for it. By the name of the program (20): the next large one has another name. Wait before it begins (50): nobody knows then how large it gets |
| Its time | Stands still while the file `held` stands in the folder of its job: the supervisor of `crates/furb-machine` counts so, and `ran()` of `kits/team/team.py` sees that its own look came late | 92. Count on (0): each held command ends at once when it goes on |
| What is never touched | What asks a model, a daemon, a window, a program that a session keeps, and what a command left running when it ended | 90 |
| From the start | Off. The person names in his own `furb.toml` what goes first | 75. On (60): each session then keeps one more process on a machine with one project |

- A guard that got KILL leaves commands that stand still: the next one reads `now.json` and lets them go on. Where none follows, `kill -CONT` with the numbers in that file does it.
- `getpriority` says 0 for another process also when it is slowed: `ps -o pri=` says 4 then.
- `try.py` plays real commands under the real supervisor. The memory is what they really hold, on a machine that the test makes small, and a look of the guard is its clock: with times of its own it failed at a load of 250, where one `ps` takes 3 s.
- It sees `rss`, and macOS leaves out what it pressed together: a command that holds 2 GB of what repeats can show 100 MB.
- A command of a test session has its folder below that of the session that plays it, and the same form of path: only `ID/AGENT/jobs/bashN` right below the sessions is one of this machine. A guard that ran beside the test slowed its processes, and the test was red for that.
- A run whose test got KILL leaves commands that wait for a file for ever: each bounds itself by `signal.alarm`.
- Try a change on the real machine for some minutes, by a copy that runs from `$TMPDIR`, before it lands: the two faults that hurt others were seen there and in no play.
