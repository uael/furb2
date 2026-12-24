# The kit improve: an agent changes what runs under it

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Whether each agent has it from its start | No. One that needs it calls `await kit("improve")`, which the text that each agent begins with names, or a person turns it on | 88. On for all (35): some 250 tokens in each request of each agent for what hardly any work calls. One call puts a text under every agent of the session, also in a project that has nothing to do with furb, while what a person wants more of furb is a kit, which `make_kit()` makes with no change of the engine and takes back by one word |
| How furb repairs itself | `xtask/check/repair.py`, a program beside the session, with a judge that the agent of the repair cannot reach. It gives the session its new text by `/reload` and does not use this kit | 90. `replace_code()` by the agent that met the fault (30): it would judge its own repair |
| What `replace_code()` is for then | A text that is tried in the open session before it stands in a file, by who works on furb. `test_on_past()` comes first: it plays what really happened on the new text | 80 |

What is missing before the loop begins by itself: a person starts it by a command today. He cannot start it from the window, and does not see there which fault it works on, each try and what the judge says. That verb belongs here, and it is then the reason to turn this kit on in a folder that holds the source of furb.

`xtask/check/changes.py` plays both verbs on the real daemon, and `xtask/check/repair.py --control` the judge of the loop.

## How v2 improves itself

`test_on_past()` plays the log of a real session again on another text, in a sandbox that is thrown away, with no model and no command. `replace_code()`
then gives that text to the open session and cuts no program. The kernel changes in an open sandbox too: `crates/furb-agent/interpreter/renew.py` comes as an event that a
kernel of any age takes, and a call under way ends on the code that began it. So a session of an older build works under a new one. A fault becomes a cut of the log that fails before its repair. A new build
of the daemon opens a copy of the sessions first, and the last good build stays beside it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Which text runs | `texts.json` beside the agents names the text of furb, of its kernel and of each kit. The file and each agent follow from it, so a kill leaves only work that the next start does again | 90. Each agent takes the file as it finds it (45): two agents then run two texts. A row in each log (50): the logs are apart, so none speaks for all |
| When a text is taken | After it ran in a new agent and in a copy of each open one, where a person speaks and a model answers. Texts that come together are tried together, since those of a build fit each other | 88. When it compiles (40): an agent that hears nothing any more compiles too |
| Which is written first | The file, as a person does it, and `texts.json` after the text was tried. A text that an agent brings and that is refused leaves its file again | 86. The other order, with a mark that the file is behind (70): each start must then read which of the two is right |
| The text of an agent and that of a hand | One way for both: `replace_code()` writes the file and waits for what becomes of it, also hours later: a text that fails then goes out of the file, which `back()` does only for one that a call wrote | 88. A trial before the file is written (66): a second way through the same states. By read(), write() and reload() in Python, for 45 lines of Rust less (0): nobody is there to take a late failure out of the file |
| A text that fails later | The text before is tried on the same event, and comes back in each agent and on the disk only when it does better | 84. Back at any fault (50): the fault of a program would undo a good text |
| A newer build | It opens copies of the logs in a process of its own and takes there each step that waits. Then the daemon becomes that build by `exec`, between two steps, and its texts go in at once | 90. A second daemon takes the lock (62): two processes hold the door and the jobs for a moment |
| A window that finds no daemon meanwhile | It waits up to 3 s while `build.json` says that a newer build comes, and reads that with the lock held, since the lock is free for a moment during the `exec` | 90. The lock goes over with the `exec` (70): a build from before that change waits for a lock that it holds itself, so there is no way back to it. A second daemon starts (45): no work is lost, but it has the environment of the window, and the first one ends with a fault after 10 s |
| A build that cannot | The one before goes on. Its copy stands in the folder of the session, and it comes back when the new one ends five times before the session is open | 88. The person puts the old one back (20) |
| What a model reads of it | The lines that changed, as a turn. The text before the turns stands in the log as it was sent, until the agent forgets, so the cache holds. New instructions come with that forget | 90. To make that text again from the changes (62): the instructions are no change, so they were lost. The new text at once (30): each change would pay for the whole past again |
| A name that a new text no longer has | It stays in an open agent, where a program that waits may still call it, and a new agent has it no more | 80. It goes at once (55): that cuts a program |
| A new field of a thing that stays, such as an ask | It needs a value on its class, since `__init__` does not run again. Without one the copy of each open agent refuses the text | 82. The kernel sets what misses (50): it cannot know the value |

The two verbs stand in the kit `improve`. What of this the daemon does already, `crates/furb-session/src/call.rs` says, which lists each kind of
call that it answers, and the row `survive-build` of `AGENTS.md` for a new build.

`xtask/check/repair.py FOLDER` closes the loop with nobody there. A traceback that ends inside the text of furb is a fault, also one that a program caught, and so is a panic of the daemon. A session of its own writes
a case in `xtask/check/cases/` and the repair, the judge takes it, and `/reload` brings it to the open session.

- The judge works in a second copy that begins as the commit from before the repair, and takes only the case and the texts from the agent (90).
  Each copy is a repository of its own that reads the objects of the first (92). Worktrees (0) share one list, and two runs at once broke each other there. A second try (20) hides that.
  A look at whether the agent left `xtask/check/` alone (60) still runs what the agent wrote. The case must break there by a law of its own first.
- It takes for a fault only a turn that begins as furb tells one, by `_fault()` of the engine or `catches()` of the kernel, and only while the file that it names has not changed since (90). Any traceback in the past (20) named 45 faults in one session of this repository, and some 38 were outputs of commands that held the traceback of a scene.
- A repair goes into main by `cargo xtask land repair/NAME` (90). `git merge` in the main folder (25) crosses the open edits there and goes around the hook. That command also ends with a fault when main has the repair and only the trial of the build failed, so ask git whether main holds the commit.
- The log of an agent holds up to 400 MB, and most of it in `said`: a look goes from the last row that it saw on, and lets SQLite seek the words before anything is parsed.
- The loop stands beside the session (82). As a kit in it (70) it would run in what it repairs.
- It repairs the Rust too (88): the judge builds in its copy on a clone of `target`, and the session goes on under a daemon of the new build, as after any
  kill. To leave Rust to people (45) was right while a build took a minute.
- `sys.monitoring` shows the kernel each fault that a program caught inside furb or a kit, and the agent reads it once (86). A look at the programs for
  `except` (30) sees no fault, and a wrap of each function of furb (40) costs each call.
- A check that fails on the commit from before the repair too blames no repair (87), since main moves with no check.
- A repair that is refused three times goes to people alone. An agent that read of it left its own work and began to repair furb.
