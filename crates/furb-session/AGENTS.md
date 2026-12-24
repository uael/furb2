# furb-session: the loop of a session

Its `lib.rs` says how a session goes on. The decisions behind it stand in the skills `design-log` for a step and what a kill leaves, and `design-people` for who may do what, and in `crates/furb-machine/AGENTS.md` for commands and a full disk.

## What must hold

- One thread runs everything here. What waits for the disk, a lock or a process holds up each agent, client and stop, so it goes to another thread or to a supervisor.
- Between what the log keeps and what acts on it a kill can come. For each new effect name what stands then and what the next start makes of it, and stop the process there in a case of `xtask/check/breaks.py`. A newer build takes over by `exec` (`yields` in `src/host/over.rs`), which cuts what another thread does, as a kill does.
- What a kill takes is what stands in memory alone, such as `queue` in `src/session.rs`: who is told that something ended is told what a start finds again.
- Each kind of call of an agent is answered in `src/call.rs`. `xtask/check/kit.py` plays a kit well with a call that nobody answers here: play each new kind once on the real program.
- An agent keeps the text of furb with which it began until it changes, and a value is told once. So the case in the engine lands before an event gets a new word. A closed set of words of a client is an enum: a kit says a new one only once the daemon shows that it knows it, as by the key `rests` of `agents()`.
- Each folder of the session that holds something named `log` is opened as an agent at the next start. What else stands there takes a name with a dot and has no `log` right below it.
- `main.write41` is a name in every session. A name for something outside of its folder comes from the path of the job.
- A question to the log at each event costs at each event of each agent. Ask it after the events that can change its answer, find the row by an index, and never read the JSON of many rows for one. What the line `agents` tells is asked again by `know()` alone, so a new field of `works()` needs its event in `stepped` too.
- An error that goes up by `?` out of a look ends the daemon, and the next one at the next look: play a look on a log with each kind of row that it reads. So does one of a help for later, such as the copy of a furb to go back to: `note` it and go on.
- While eight looks of a client run, or 1 MB waits for him, nothing more is looked up for him (`LOOKS`, `UNREAD` in `src/client.rs`), and what he says is taken all the same: once none of his lines was, and the words of a person stood as `sending` for eleven minutes behind what his busy window had not read. So one look of a kind that can take long runs at a time for each client. A page of the past is such a look too: left out of the list in `hear`, 80 lines that asked for one filled 400 MB (`breaks.py deaf`).
- An agent has no `life` until something comes to it, so `life.as_ref()` tells nothing of what it has. Who must know that wakes it first.
- A change of the settings goes to the end of the queue. What must count for a word is known before the word is queued, as `early` in `src/host.rs` holds the first words until the model is known, with who said each.
- The trial of a newer build (`take` in `src/host/over.rs`) runs only the kinds of `Job` that it names. A new kind that holds up the next step of an agent is named there too, or the build is refused.
- Who judges an agent after a wait asks first whether it still lives (`stand` in `src/trial.rs`).

## What was decided

- What an agent was given names no build and is the same to `lacks` after its birth, or each landing gives it all kits again. A kit is told its folder below `.build`, a link to the texts of the build that serves (90), and the first texts name no session, so all share one first snapshot (90). A path filled in as a command starts (35) leaves a kit with a name that it cannot read.
- A window gets a view at its start: the last rows of what it shows, merged over the agents by their time (88). The past goes out in the call that sets the place of the client in each log, so no row is lost or twice.
- A daemon with no `TERM`, as one that ssh or an app started, asks the login shell of the person for its PATH, once and on the thread that lays the first job (84). To ask always (70) costs a shell at each start, and gives a terminal another order than its own.
- A build is its program, and a landing of texts alone is no other build (92). A trial for each landing (25) opened a copy of each log.
- The process of a session that nobody needs ends by itself after ten minutes, the setting `close` (85). `needs_nothing` in `src/session.rs` says what needs it: work that runs, a timer, a question to a person, an agent that cannot go on. In `src/host.rs` each client does, so a window, a guest and a phone hold it. A paused agent does not, since only a person ends that. What a command left behind, such as a server, goes on. A word such as `furb close` (60) has to be learned and remembered.
- `furb.build` of a session is a copy (80). A session starts it only once another build stands at the path of its program, so a link to one file for all sessions (60), for a faster first start on macOS, saves nothing at a start.
- The trial has 300 seconds for each agent, and one that takes as long for one step stands still (88). 300 for all refused a good build on a busy machine, and a flat hour (80) is too short for the next larger session.
- `"end": "rest"` keeps the log, the names, the open calls and the saved memory of an agent, and lets its sandbox go until something comes (91). To end it and bring it back (62) gives up its calls and asks. What wakes it stands in `uses` in `src/session.rs`.
- Ten sandboxes stay open at once (`OPEN` in `src/host.rs`, 86), some 25 MB each, and the agent to which a person spoke comes before that bound. Each way in which one opens goes through `waits_for_place`: agents that had just begun passed it, and 428 of them held 6.4 GB. So did each reply that was not laid at a start, which woke its agent only to read its texts: `snapshot` gives these with no sandbox. A new call of `wake` is one more way past the bound. No bound (30) needs a larger machine for each larger session.
- The words of a person open an agent that ended (88): it hears `created` once more, so what ran stays over, and the mark of its end leaves the log in that step. A copy (30) makes two of one. An agent, a question and a command open nothing. The first word plays its past (72): its memory, kept, would hold some 10 MB for each.
- An agent stays in the loop and has no future of its own (84). With one (48) what the loop reads between its waits becomes messages or copies, and two that send to each other through full queues wait for ever. A call of an agent is no client: it has the number `CALL`, and an answer finds it by `agent.call` (88).
- A way back opens the sandbox of the old moment first, and stops what came later once that stands (92). Meanwhile it is not that of now: no save, no sleep and no tick, as `way` says.
- A word behind `@` is sought by `nucleo-matcher` in a list that stands in memory, a second old at most (88). On 99,999 paths it took 1.8 ms at the median and found as much as a matcher of our own (79). A daemon that is new, as after each landing, has no list, and reading it took 4.3 s on a busy machine: so what one folder answers, as `../`, waits for none (`opens`), and what else can do without it goes there too.

## How to find a fault

- The socket is silent and no row comes: does the daemon compute? `ps -o time -p <pid>` twice, then `sample <pid> 2` under that load, before you name the disk. One arm of the loop that is always ready stops all others.
- `ps` counts the mapped pages of files. The first line of `vmmap -summary <pid>` is what a process holds, and `MALLOC_LARGE (empty)` what macOS keeps of large buffers that were freed, so use one again. Whose the rest is says `malloc_history <pid> -callTree -ignoreThreads`, for a daemon that began with `MallocStackLogging=lite`: sum it by our deepest function, with more time for the sockets.
- A log grows: `select kind, count(*), sum(length(said)) from entry group by kind`, then the call of each end. Many rows of `kit` say that something changes what the kits are given.
- Stop a session in a test at the receipt of the socket, not at a stop row: it can come while the stops are still in memory. For a stopped write hold the folder lock until the session no longer calls it open.
- Check `context` between `forget()` and the next reply, since its turn counts need the row of `forget` itself.
- `SIGSTOP` plays no machine that sleeps, since the clock of the timers goes on.
