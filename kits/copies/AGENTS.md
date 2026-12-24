# The kit copies: sessions on a second disk or machine

`agent.py` says when, `copies.py` copies one agent, `try.py` plays it with a program in place of ssh, and `xtask/check/cases/secondcopy.py` brings a whole session back from its copy.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| What copies the log | The backup of SQLite, whole each time, into one file that takes the place of the last one | 86. The files `log` and `log-wal` as they lie (20): a copy beside a writer can be torn. The spares that furb keeps beside each log (60): the last one can be ten minutes old, and no new one comes at rest. Only the new rows (55): less is written, and the tables of the log stand in this kit too |
| Who copies | Each agent its own folder, and with it the small files of the session | 84. The first agent all of them (50): it can rest while others work |
| When | At the first event after a copy, once the minutes have passed, so also once after the last work | 88. Each few minutes for ever (30): a session at rest never ends its process |
| A copy that fails | It is tried again, also at rest, and people read it once for all agents. `copies.json` of the session notes it | 78. Only with the next event (55): a disk that comes back in the evening gets nothing of the day. The price is that a session whose disk is away keeps its process |
| A disk that is not there | Refused, and never made as a folder: under `/Volumes` that would fill the first disk | 95 |
| What a copy leaves out | The saved memory, the output of commands, the scratch folders and the copies of files for a way back. What a command wrote stands in the log as far as its agent read it. Of a kit that was made in the session also `.venv` and `node_modules` | 80. All (25): one session here holds 132 GB |
| How a log stands in the copy | As the spare `spares/0` of a log that is gone, so furb goes on from it as after a loss: no command begins again that was under way, and agent and people read up to which minute it knows | 92. As the log itself (0): each open command ran a second time, a push or a deploy too. A mark of its own that Rust reads (60): a second way for what the spare does |
| Agents that ended | The next copy of any other agent takes the log of one that was copied and ended since, and empties the place of one that was deleted | 85. A hook in the agent that ends (0): its end is no event there. To take away what is missing here (30): a folder lost by damage would go from the copy too |

- A folder of another machine goes into a command of its shell, so `copies.py` takes few signs there.
- What stands in the session as a folder and changes whole, as `.furb/kits`, is laid beside its place first and moved by `tidies()`, with one command on either side.
- `rsync` leaves a file out whose size and second are those of the copy, and a log grows by whole pages, so `-I` stands there. The SQLite of macOS leaves a `-shm` and a `-wal` beside a log that was written, and both would go along as files of the session.
