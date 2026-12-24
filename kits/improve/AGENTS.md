# The kit improve: an agent changes what runs under it

`test_on_past()` plays the log of a real session again on another text, in a sandbox that is thrown away, with no model and no command. `replace_code()` then gives that text to the open session and cuts no program. `xtask/check/changes.py` plays both on the real daemon, and `xtask/check/repair.py --control` the judge of the loop that repairs furb. `crates/furb-session/src/call.rs` says what the daemon does of it.

`/repair_furb` shows that loop in the window and starts or stops it, the reason to turn this kit on in a folder that holds the source of furb. `cargo xtask check window:repairs` plays it on the writer of the real steps.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Whether each agent has it from its start | No. `await kit("improve")` brings it, or a person turns it on | 88. On for all (35): some 250 tokens in each request for what hardly any work calls, and one call puts a text under every agent of the session |
| How furb repairs itself | `xtask/check/repair.py`, a program beside the session, with a judge that the agent of the repair cannot reach | 90. `replace_code()` by the agent that met the fault (30): it would judge its own repair. A kit in the session (70): it runs in what it repairs |
| Where the window reads the steps | `.repair/steps` in the folder of the session, which `tell()` of `repair.py` writes, and which the loop holds by a lock while it runs | 90. What the call of the loop wrote (55): it goes with its end, the newest 20,000 letters alone reach a window, and a loop that somebody began in a terminal shows nowhere. An open call of the agent (40): a second copy of what the loop knows |
| Whose the loop is | A call of the agent that belongs to no ask, for 30 days, whose command names `repair.py` by a variable, since the kit `team` would give it one of four places for all that time | 85. A call of the command of the person (30): his row says for days that it runs |
| Which text runs | `texts.json` beside the agents names the text of furb, of its kernel and of each kit. The file and each agent follow from it, so a kill leaves only work that the next start does again | 90. Each agent takes the file as it finds it (45): two agents then run two texts. A row in each log (50): none speaks for all |
| When a text is taken | After it ran in a new agent and in a copy of each open one, where a person speaks and a model answers. Texts that come together are tried together | 88. When it compiles (40): an agent that hears nothing any more compiles too |
| Which is written first | The file, by a hand or by `replace_code()`, and `texts.json` after the trial. A text of an agent that is refused leaves its file again, also hours later | 88. A trial before the file (66): a second way through the same states |
| A text that fails later | The text before is tried on the same event, and comes back everywhere only when it does better | 84. Back at any fault (50): the fault of a program would undo a good text |
| A newer build | It opens copies of the logs in a process of its own and takes there each step that waits. Then the daemon becomes that build by `exec`, between two steps | 90. A second daemon takes the lock (62): two processes hold the door and the jobs for a moment |
| A window that finds no daemon meanwhile | It waits up to 3 s while `build.json` says that a newer build comes, and reads that with the lock held | 90. The lock goes over with the `exec` (70): no way back to a build from before that change. A second daemon starts (45): it has the environment of the window |
| A build that cannot | The one before goes on. Its copy stands in the folder of the session, and comes back when the new one ends five times before the session is open | 88. The person puts the old one back (20) |
| What a model reads of it | The lines that changed, as a turn. What stands before the turns stays as it was sent until the agent forgets, so the cache holds | 90. The new text at once (30): each change would pay for the whole past again |
| A name that a new text no longer has | It stays in an open agent, where a program that waits may still call it | 80. It goes at once (55): that cuts a program |
| A new field of a thing that stays, such as an ask | It needs a value on its class, since `__init__` does not run again | 82. The kernel sets what misses (50): it cannot know the value |

What the loop of `xtask/check/repair.py` rests on, beside its head:

- The judge works in a copy that begins as the commit from before the repair (90). Each copy is a repository of its own (92): two runs with worktrees (0) broke each other. A look at whether the agent left `xtask/check/` alone (60) still runs what the agent wrote.
- A fault is only a turn that begins as `_fault()` of the engine or the kernel tells one, and whose file has not changed since (90). Any traceback in the past (20) named 45 faults in one session here, and some 38 were outputs of commands.
- A repair goes into main by `cargo xtask land repair/NAME` (90). That also ends with a fault when main has the repair and only the trial of the build failed, so ask git whether main holds the commit.
- The log of an agent holds up to 400 MB, so a look goes on from the last row that it saw, and SQLite seeks the words before anything is parsed.
- `sys.monitoring` shows the kernel each fault that a program caught inside furb or a kit, and the agent reads it once (86). A look at the programs for `except` (30) sees no fault.
- A check that fails on the commit from before too blames no repair (87).
- A repair that is refused three times goes to people alone. An agent that read of it left its own work and began to repair furb.
