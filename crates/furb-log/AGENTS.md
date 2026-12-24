# furb-log: SQLite as the log

Why one agent is one file, what a step keeps and how a call is named stands in the skill `design-log`.

## Commits

- A commit waits for no disk: `synchronous = normal`. The advice stops there, and the last commits are lost at a loss of power. So `Log::sync` brings each commit onto the disk on a thread of its own, and until it ended the session starts no call of that commit and tells nobody of it (88). `full` (20) held the loop for half of its time with 50 agents at work. One file that holds the commits of all logs, for one sync at a time (45), leaves a log that is no longer whole by itself, and after a new boot its older pages could go over newer ones.
- After a kill a start can read a commit that no disk has yet. `Log::unsynced` names each log once at first, so the sync comes before anything acts on it.
- A checkpoint is a sync too, so `Log::fold` makes it on another thread, and `wal_autocheckpoint = 0` keeps it out of a commit.
- On macOS `fsync` can leave a commit in the cache of the drive. `File::sync_all` uses `F_FULLFSYNC`, and SQLite only with `pragma fullfsync = on`, which is off by default. Both are used here (84). A full sync at checkpoints alone (72) can lose the last commits, and none (35) can tear the file.
- What an open does, each start does for each agent: `max(at)` beside `max(row)` read the whole log, and a `pragma user_version` with the value that stands still costs a full sync.
- The files of a job are not synced, so claim no safety from a loss of power for a command.

## Tables

- One file holds one agent, so no table has a column for an agent. The log of another agent is `<session>/<agent>/log`.
- `create table if not exists` passes over a table that stands, so a new column never reaches an older log. `VERSION` in crates/furb-log/src/tables.rs is the `user_version` of the file. A new table needs no new one. Any other change takes the next one, with a step in `open` there that brings an older log up in the same transaction, or that says why none can. A furb refuses a log of a higher version.
- So a higher version closes the way back: when the build that made it then fails, the one before it refuses the log and the session opens no more. It comes in two landings (90). The first reads both versions and still writes the old one. The second writes the new one, once `build.json` of each open session names a build that reads it. A copy of the log from before, beside a command that returns to it (65), loses each word since then, and `spares` hold such a copy already for as long as no row comes. To write both forms for ever (30) keeps two truths.
- How a row is kept can change with no new version: the view `entry` stands in the file, so an older furb reads and writes through the one that a newer furb left there. `ready` makes it anew when its text differs.
- A long answer stands in `long` without the name of its call, which its row keeps (92): with the name in it each equal answer was another text. One store of texts for all agents (40) takes from a log that it is whole by itself.
- `shown` leaves out what a look at files or settings found, and says `left` (90), since that was most of what a window got at its start. Another table for them (50) stores a second truth.
- What a reply cost is what a provider says, so it can be anything. A number from 0 to a trillion counts and all else is not told: an error there comes again at each start, and its session opens no more.
- What cannot be read is no empty value: only what is not there counts as none, for the spares, the losses and the jobs. The one lenient place is the time of the last spare as a log opens, since the next copy says what is wrong.
- A test of a change starts from a log that the older build made, and goes through the code that opens a real one.
- A row and a time name the step of a saved memory and say nothing of what it holds: one changed byte in `pages` gives a wrong answer with no fault.

## From outside the daemon

- The daemon forks an agent by a clone of its file, right after `wal_checkpoint(truncate)` took all of the WAL. It alone writes there, so nothing comes between the two. Nobody else can count on that.
- A copy has the past of its source and none of its keys, or it takes a word to the copy for one that the source heard, and answers for it. Only `done <call>` stays, since a call is found by it. A new kind of key is decided in `copy` of crates/furb-log/src/tables.rs, and a word that begins a key is no name for an agent (`begin` in crates/furb-session/src/host.rs). `xtask/check/breaks.py inherited` holds both.
- Copy a log with `vacuum into` or the backup API. The last commits can stand in `log-wal` alone, so a copy of the file `log` lacks them, and a copy beside a writer can be torn.
- Inside the daemon, open the path of a log that is open only through SQLite: a `File` that closes takes the locks of SQLite with it. `Log` holds one handle for its copies (85, against 45 for `fs::copy`).
- `spares/<time>` beside the log is a whole copy with nothing beside it, so `mode=ro` reads it.
- A check opens the log with `mode=ro`. A read-write connection that closes last moves the WAL into the file, and so changes what a kill left behind.
- The SQLite of macOS refuses `mode=ro` when `log-wal` and `log-shm` are both gone. No commit stands outside the file then: with no writer, open it with `immutable=1`.

## When the log itself is lost

A log that was written over, cut, deleted or damaged was the end of its agent.

| Question | Taken | Weight, and the strongest other |
|---|---|---|
| From what an agent goes on | From `spares`, two whole copies beside its log, the last at most ten minutes old while rows come. A copy is a clone between two steps, so it takes no time where the disk shares blocks, and elsewhere it holds the loop for one copy of the log | 92. A second log that is written along (45): it doubles each full sync, and what damages one can damage both. `vacuum into` (60): it writes the whole past each time |
| When a copy counts as a spare | Once another thread has read it whole. So damage is found while an older good one stands. With none, people read it once, by the key `log.alone`, and the agent goes on as long as its log can be read | 92. Untested (20): both spares are copies of the damage |
| Who finds the damage | One function reads the log whole when something went wrong, at a start or as the loop ends, and gives a damaged one another name. Nothing else happens then: from there a damaged log is a log that is gone, and an open knows that one case | 90. To repair at each place that reads (40): each has an order of its own that a kill can cut |
| How the agent hears of it | By an event with the name of the lost log as its key, so it comes once. It names what was set aside, what people said since and which jobs ran since | 90. A row written into the spare (35): it plays again as no step |
| How no name is given twice | The row of that event is a million on for each `log.lost<time>` that stands, and each return of a spare leaves one of its own: a damaged log is `log.damaged` until then | 92. To search the jobs for the highest one (50): other agents hold names too |
| A command that the spare holds as open, with no folder of its job | It ends with the reason that nobody knows whether it ran | 85. To run it (10): it can be done twice |
| No log and no spare that can be read | The main agent begins anew, its first row past each one that was lost. It reads where its last request to the model, the words of people and its jobs stand, and tells people what is missing. Another agent is refused | 84. Refuse (60): the person has no session, though its past stands there as text |
| What a person said since the copy | In `words.jsonl`, one line for each word before the log keeps it | 88. In the spares alone (30): ten minutes of his words are gone |
| An agent that is deleted | Its folder goes to `.gone` in one step, and is deleted there | 90. Deleted in its place (15): a kill half way leaves spares with no log, and it comes back |

Refused: a text file of lines (58), since it has no transaction and no key, and a digest in each row over the one before (38). Only that one finds an old row in which one letter changed: take it once somebody meets that.
