# furb-session: the loop of a session

Its `lib.rs` says how a session goes on. The decisions behind it stand in the skills `design-log` and `design-people`, and in `crates/furb-machine/AGENTS.md` for commands and a full disk.

## What must hold

- One thread runs everything here. What waits for the disk, a lock or a process goes to another thread or a supervisor. A mapped file is the disk too: to read a saved memory through its map held each word back for 8.6 s.
- Between what the log keeps and what acts on it a kill can come. For each new effect name what stands then and what the next start makes of it, and stop the process there in a case of `breaks.py`. A take-over (`yields` in `src/host/over.rs`) cuts other threads as a kill does. What stands in memory alone, such as `queue`, a start has to find again.
- A line of a client can come again hours late. What it changes outside of a log notes its key in the same file and step, also when it changed nothing (`turn` in `src/people.rs`, `nomain`).
- `src/call.rs` answers each kind of call. Play each new kind once on the real program: `kit.py` plays a kit well with one that nobody answers.
- An agent keeps the text of furb with which it began, and a value is told once: the case in the engine lands before an event gets a new word. A closed set of words is an enum.
- The words of a call in the log are `[kind, ask, ..]`, with null for work of a kit. Take them by a pattern that names each place.
- Each folder of a session that holds something named `log` is opened as an agent, so what else stands there has a dot in its name and no `log` right below it. `main.write41` is a name in every session: name what stands outside by the path of its job.
- A question to the log at each event, and a look at a file for each job and client in each round, cost with all of them. Ask after the events that can change the answer, by an index. What the line `agents` tells is asked again by `know()` alone, so a new field of `works()` needs its event in `stepped`.
- An error that goes up by `?` out of a look or a help for later ends the daemon, and the next one at the next look: `note` it and go on.
- A client has eight looks and 1 MB unread at most (`LOOKS`, `UNREAD` in `src/client.rs`), and is heard all the same. A page of the past is a look (`deaf`). macOS gives a socket 8 KB at a time and each part waits for a round, so `ROOM` holds a whole page (`onepage`).
- An agent has no `life` until something comes to it, so who must know what it has wakes it. A changed text of furb reaches it as it wakes, and what is said before stands in front of that text (`doubt` in `src/host/change.rs`).
- What must count for a word is known before it is queued, as `early` holds the first words until the model is known. Two calls that change one thing end in the order in which they were said (`think`, `lists`).
- Who judges an agent after a wait asks first whether it still lives (`stand` in `src/trial.rs`).

## What was decided

- What an agent was given names no build, or each landing gives it all kits again. A kit is told its folder below `.build` (90), and all sessions share one first snapshot (90).
- A window gets the last rows of what it shows (88), in the call that sets its place in each log, so no row is lost or twice.
- With no `TERM` the daemon asks the login shell for its PATH, once, on the thread that lays the first job (84; always 70).
- A furb is one folder, program and texts, and `build.json` names the one that serves and the one before (93). A newer one begins by `exec` between two steps. When an agent does not open in it, or its own text fails at a step, the session goes back, whole, says why once and takes it no more. To open a copy of each agent first (30) took 15 to 35 minutes and saw only what those had lived.
- The one to go back to is 1 to 2 hours old, whatever landed since (88), and `later` is next in its place. Played on the 1,630 landings of two days, with a fault that shows itself after 5 minutes in the middle: the fault stood in the last one before too in 88 of 100 times, and with one that had served for an hour itself going back undid 12 hours of landings (60).
- Before it takes over, a newer furb runs once as `furb warm`: its interpreter and one agent (90; without 60). What fails in the one before too is the fault of the event, by `events` in the note (86; one mark 40).
- `held` of `furb-machine` gives nobody a lock whose last signer lives, since an `exec` lets go of it (90; a wait in who looks 45).
- Who deletes a furb leaves each folder that a `build.json` or a `.build` names: `clear` in `land.py`, `sweep` in `install.sh`. With none before, the failed step is undone. A landing of texts alone keeps the build (92).
- A text outside of that folder, or changed in place, is tried in an agent that lived nothing, then given to all (84). One that fails is left out until its file changes.
- Of a new text an agent reads the lines that changed, as a turn, so the cache holds (90). A name that went stays in an open agent (80). A new field of what stays needs a value on its class, since `__init__` runs no second time (82).
- A session that nobody needs ends its process after ten minutes, the setting `close` (85). `needs_nothing` says what needs it, and in `src/host.rs` each client does. A paused agent does not. What a command left behind goes on.
- `"end": "rest"` lets the sandbox go and keeps all else (91). What wakes it stands in `uses`.
- 32 sandboxes stay open (`OPEN`, 86; none 30, ten 40), and together a part of the machine, since one holds 25 to 400 MB. Each way to open one goes through `waits_for_place`: each that passed it held gigabytes.
- The words of a person open an agent that ended, and it plays its past (88, 72). An agent, a question and a command open nothing.
- An agent has no future of its own (84; 48), and its call is a client with the number `CALL` (88).
- A way back opens the old moment first and stops what came later once that stands (92). Meanwhile no save, sleep or tick, as `way` says.
- Long, and kept at a cut: who loses a right loses what he began (`lose`, 90), a step comes again in four forms (`again`, 80), and a supervisor watches a command whose own was killed (80).
- Behind `@` `nucleo-matcher` seeks in a list that stands in memory (88). What can do without the list goes to `opens`, since a new daemon has none for seconds.

## How to find a fault

- **The socket is silent**: does the daemon compute? `ps -o time -p <pid>` twice, then `sample <pid> 2`. One arm of the loop that is always ready stops all others. When rows still come, sample the window and its `furb socket` too: `__sendto` of the relay in each look means that the daemon does not read.
- **A window says `loading the session`**: put its processor beside the clock. One that computes is behind: a client that names its rows gets each later one of all agents.
- **The load**: with more work than cores 30 ms take 240 in a usual thread, and 30 with `goes_first`, number 37 in `ps -M`.
- **The loop stands in `__open`**: count the threads in `folder::make`. What many agents begin at one moment goes to the disk a few at a time.
- **Agents go on late while the loop waits**: write down for each its first row, its reply and each time of `pages` before you turn a constant.
- **Which build runs** say `.build`, and `good`, `opened` and `left` in `build.json`, never `ps`, which shows the first one for days. The times of a copy are those of its source.
- **Memory**: the first line of `vmmap -summary <pid>` counts, not `ps`. Whose it is says `malloc_history <pid> -callTree` with `MallocStackLogging=lite`.
- **A log grows**: `select kind, count(*), sum(length(said)) from entry group by kind`.
- In a test stop a session at the receipt of the socket, not at a stop row, and for a stopped write hold the folder lock. `SIGSTOP` plays no machine that sleeps. Look at `context` between `forget()` and the next reply.
