# furb-session: the loop of a session

Its `lib.rs` says how a session goes on. The decisions behind it stand in the skills `design-log` for a step and what a kill leaves, and `design-people` for who may do what, and in `crates/furb-machine/AGENTS.md` for commands and a full disk.

- One thread runs everything here. What waits for the disk, a lock or a process holds up each agent, each client and each stop, so it goes to another thread or to a supervisor, as a save of the memory does.
- Between what the log keeps and what acts on it there is always a moment at which a kill comes. For each new effect name what stands then and what the next start makes of it, and stop the process there in a case of `check/breaks.py`.
- Each kind of call that an agent can make is answered in `src/call.rs`. A kit plays well in `check/kit.py` with a call that nobody answers here: play each new kind once on the real program.
- An agent keeps the text of furb with which it began until it changes. So an event takes no new word that an older text would pass over.
- `cargo xtask check counts` bounds the calls of the allocator for a message and a call, from both sides.
- Each folder in that of the session that holds something named `log` is opened as an agent at the next start, also when that `log` is a folder. What else stands there takes a name with a dot, which no agent can have, and has no `log` right below it.
- When the socket gives no answer and no row comes, ask first whether the daemon computes: `ps -o time -p <pid>` twice, then `sample <pid> 2` on macOS. At full speed one arm of the loop is always ready, and nothing that the loop holds goes on, not even the check that it waits for. `Host::rest` at 0 for an agent that must not step was such an arm, and stopped a session for ever while a new kernel was tried.
