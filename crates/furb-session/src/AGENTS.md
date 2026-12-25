# How to find a fault of a session

What must hold here and what was decided stands in the `AGENTS.md` above.

- **The socket is silent**: does the daemon compute? `ps -o time -p <pid>` twice, then `sample <pid> 2`. At GitHub: `sudo gdb -p <pid> -batch -ex 'thread apply all bt'`. One arm of the loop that is always ready stops all others. Rows still come: sample the window and its `furb socket`: `__sendto` of the relay in each look means that the daemon does not read.
- **A window says `loading the session`**: put its processor beside the clock. One that computes is behind: a client that names its rows gets each later one of all agents.
- **The load**: with more work than cores 30 ms take 240 in a usual thread, and 30 with `goes_first`, number 37 in `ps -M`.
- **Many agents begin at one moment**, as after a start: count the threads that a `sample` shows in `__psynch_mutexwait` below `folder::make`: 900 kept an answer back for 40 s. When the loop itself stands in `__open`, too many write folders at once.
- **Agents go on late while the loop waits**: write down for each its first row, its reply and each time of `pages` before you turn a constant.
- **Which build runs** say `.build`, and `good`, `opened` and `left` in `build.json`, never `ps`, which shows the first one for days. The times of a copy are those of its source.
- **Memory**: the first line of `vmmap -summary <pid>` counts, not `ps`. Whose it is says `malloc_history <pid> -callTree` with `MallocStackLogging=lite`. Look 45 s after the last agent began: 20 of them held 294 MB after 20 s and 115 then.
- **A log grows**: `select kind, count(*), sum(length(said)) from entry group by kind`.
- **Does the whole past of a real session still play?** `xtask/check/again.py`, each agent in one go, and one alone by `Past(..).proves()`.
- In a test stop a session at the receipt of the socket, not at a stop row, and for a stopped write hold the folder lock. `SIGSTOP` plays no machine that sleeps. Look at `context` between `forget()` and the next reply.
- **All answers are late while many agents work**: `python3 .agents/skills/measure/loop.py <pid>` says what the loop did and who asked. At a load of 250 it was busy 62% of the time, a third of that with Python and the rest with the disk.
- **The disk is read all the time**: `sample <pid> 4`, and look whose `pread` it is on the threads beside the loop. `proc_pid_rusage` counts what the process read, and a mean needs minutes, since a proof of the spares comes in waves. A wake that hashes a whole saved memory and a save that hashes it again cost more than all logs.
- **A take-over is slow**: what the loop does before `opened` is in `build.json` as `took`. Sample it from its first second on: a question to each log that is quick on a warm one waits there for the disk, once for each agent. The daemon is the pid of `furb serve <folder>` in `ps`, never the first of `lsof -t`, which can be a reader.
