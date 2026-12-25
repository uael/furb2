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
- A question to the log at each event, and a look at a file for each job and client in each round, cost with all of them. Ask after the events that can change the answer, by an index. What only others read, as the file `stands`, is made at a look (`looks` in `due`), and `rest` wakes for it: at each row it took half of the work of a message. What the line `agents` tells is asked again by `know()` alone, so a new field of `works()` needs its event in `stepped`.
- An error that goes up by `?` out of a look or a help for later ends the daemon, and the next one at the next look: `note` it and go on.
- A client has eight looks and 1 MB unread at most (`LOOKS`, `UNREAD` in `src/client.rs`), and is heard all the same. A page of the past is a look (`deaf`). macOS gives a socket 8 KB at a time and each part waits for a round, so `ROOM` holds a whole page (`onepage`).
- An agent has no `life` until something comes to it, and none again after `STAYS`, also while its reply or command is open, so who must know what it has wakes it. A changed text of furb reaches it as it wakes, and what is said before stands in front of that text (`doubt` in `src/host/change.rs`).
- What must count for a word is known before it is queued, as `early` holds the first words until the model is known. Two calls that change one thing end in the order in which they were said (`think`, `lists`).
- Who judges an agent after a wait asks first whether it still lives.
- What an agent needs to wake is read on the loop, by `snapshot` in `src/session.rs`, so nothing there may grow with its past. The log keeps the texts that stood at one row (`ran`, 88; the last row of each kit 70, since a kit that came back then stands at another place).
- `clock` says nothing of a person's work, since a kit sets one too. What his words began and only sleeps has no open call either: `waits` names it as `room`, and `busy` in `src/session.rs` goes by that.
- What comes due for an agent by itself stands in `next` of `src/session.rs`: `due` acts by it and `rest` sleeps by it, and a test in `src/host/counts.rs` holds both together. What comes due for the host needs its moment in `rest` of `src/host.rs` under the condition of `due`: without it, it comes up to a minute late, and one on which `due` may not act makes the loop turn for ever and hear nothing.
- The ask of a person is no open call of the agent, so what must happen at its answer stands before the look at `open` in `answer`. What a command gives goes by `say` too, about its own call: count only what is about another as a word to people.
- A call that was stopped leaves `open` of its session with no row in the log, and `synced` moves only while somebody reads. So what is computed anew once something changed looks at `row` and at how many calls are open.

## What was decided

- What an agent was given names no build, or each landing gives it all kits again. A kit is told its folder below `.build` (90), and all sessions share one first snapshot (90).
- A window gets the last rows of what it shows (88), in the call that sets its place in each log, so no row is lost or twice.
- With no `TERM` the daemon asks the login shell for its PATH, once, on the thread that lays the first job (84; always 70).
- A furb is one folder, program and texts, and `build.json` names the one that serves and the one before (93). A newer one begins by `exec` between two steps. When an agent does not open in it, or its own text fails at a step, the session goes back, whole, says why once and takes it no more. To open a copy of each agent first (30) took 15 to 35 minutes.
- The one to go back to is 1 to 2 hours old, whatever landed since (88), and `later` is next in its place. The last one before (60) had the fault too in 88 of 100 plays.
- Before it takes over, a newer furb runs once as `furb warm`: its interpreter and one agent (90; without 60). What fails in the one before too is the fault of the event, by `events` in the note (86; one mark 40).
- `held` of `furb-machine` gives nobody a lock whose last signer lives, since an `exec` lets go of it (90; a wait in who looks 45).
- Who deletes a furb leaves each folder that a `build.json` or a `.build` names: `clear` in `land.py`, `sweep` in `install.sh`. With none before, the failed step is undone. A landing of texts alone keeps the build (92).
- A text outside of that folder, or changed in place, is tried in an agent that lived nothing, then given to all (84). One that fails is left out until its file changes.
- Of a new text an agent reads the lines that changed, as a turn, so the cache holds (90). A new field of what stays needs a value on its class, since `__init__` runs no second time (82).
- A session that nobody needs ends its process after ten minutes, the setting `close` (85). `needs_nothing` says what needs it, and in `src/host.rs` each client does. A paused agent does not. What a command left behind goes on.
- `"end": "rest"` lets the sandbox go and keeps all else (91). What wakes it stands in `uses`.
- What a start asks of each log it asks in `opened` of `src/host.rs` first, on 16 threads: on a cold disk the loop alone took 30 s.
- A save asks the system which pages were written (`written` of furb-machine, 90), and a wake takes the prints beside the file (`told` in `src/work.rs`, 88): to hash whole memories read 250 MB/s for 60 agents.
- 12 sandboxes stay open (`OPEN`, 88; 32 60), together a part of the machine, and an idle one goes after 10 s (`STAYS`). Each way to open one goes through `waits_for_place`, or it holds gigabytes.
- The words of a person open an agent that ended, and it plays its past (88, 72). An agent, a question and a command open nothing.
- An agent has no future of its own (84; 48), and its call is a client with the number `CALL` (88).
- A way back opens the old moment first and stops what came later once that stands (92). Meanwhile no save, sleep or tick, as `way` says.
- Kept at a cut of code: `lose` (90), the four forms of `again` (80), and a second supervisor for a command whose own was killed (80).
- Behind `@` `nucleo-matcher` seeks in a list that stands in memory (88). A kit in the window (0) takes 94 ms for a key. What can do without the list goes to `opens`, since a new daemon has none for seconds.

How to find a fault, such as a silent socket, a window that loads for long, a large memory or a log that grows, stands in `src/AGENTS.md`.
