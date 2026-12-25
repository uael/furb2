# furb-log: SQLite as the log

Why one agent is one file, what a step keeps and how a call is named stands in the skill `design-log`.

## Commits

- A commit waits for no disk, `synchronous = normal`. `Log::sync` brings it there on a thread of its own, and until then the session starts no call of it and tells nobody (88). `full` (20) held the loop for half of its time with 50 agents. One file for the commits of all (45) leaves no log whole by itself.
- After a kill a start can read a commit that no disk has: `Log::unsynced` names each log once at first, so the sync comes before anything acts on it.
- A checkpoint is a sync too: `Log::fold` makes it on another thread, and `wal_autocheckpoint = 0` keeps it out of a commit.
- On macOS only `F_FULLFSYNC` reaches the disk: `File::sync_all` uses it, and SQLite with `pragma fullfsync = on`.
- `begins1.json` beside a log holds what a start asks of it, with the time, length and number of both files (92; the last row as its mark 30, since only an open tells it). A question that gives something else takes the next number. Nobody syncs it: a torn one is none.
- What an open does, each start does for each agent: `max(at)` beside `max(row)` read the whole log, and a `pragma user_version` with the value that stands costs a full sync.
- The files of a job are not synced, so a command has no safety from a loss of power.

## Tables

- `create table if not exists` passes over a table that stands, so a new column never reaches an older log. A new table needs nothing. Any other change takes the next `VERSION` of tables.rs, and a furb refuses each log of another one: it leaves each open session behind and closes the way back. Nobody writes a step that brings a log up (0, a person said so). Try the view `entry` or a table more first (90), and ask him before such a landing.
- How a row is kept can change with no new version: the view `entry` stands in the file, older furbs go through it, and `ready` makes it anew when its text differs.
- A long answer stands in `long` without the name of its call (92), or each equal one is another text.
- `shown` leaves out what a look at files or settings found, and says `left` (90).
- `stood` holds the texts of furb and its kits that stood at one row, so a wake reads only the changes after it. They are kept anew once more than 32 follow, and count only for a line that goes through that row (`changes` in src/life.rs), so a `back` needs no word there.
- What the agent is now, as its model, folder and cuts, is asked of its rows (85; a table of it 40, since each `back` and fork fills it anew).
- A table that is worked out from rows keeps the last row that it counts and `made` of `life`, and is filled anew when either differs: an older furb adds rows without it, and its copy takes the table along and then deletes rows, so later ones pass that row again (85).
- What a reply cost is what a provider says: from 0 to a trillion counts, all else is not told, since an error there comes again at each start.
- `USE TEMP B-TREE` in `explain query plan` says that long texts are sorted on the disk: find the rows first and then the texts by `row in (..)`, as `CHANGES` in src/life.rs. `order by row` beside such a term walks the whole log: write `+row`.
- Who reads by `entry` names `kind`, `row` and `key` before `said`, which joins `long`: with `key glob 'done reply*'` 8 s became 1. The keys alone answer `key >= 'done reply' and key < 'done replz'` from their index. No index holds `at`, and it costs a seek for each row: find the first row of a time by halves, as `before` in `xtask/check/cached.py`.
- What is asked again and again asks after the last row that was looked at, as `first`, and keeps the one number that it needs of a long text, as `cuts` (else 400 MB a second with 500 agents).
- To read the whole past is a seek for each long text: 950 MB took 137 s by reads of 4 KB, and 14 through `mmap_size`, as `load` in src/memory.rs.
- What cannot be read is no empty value: only what is not there counts as none. The one lenient place is the time of the last spare.
- A save of `pages` changes a clone of the file. ext4 has none and copies the whole memory: 40 of 180 MB held each other up for 14 s at GitHub, of 80 MB for 1 s. Before you call a check with large memories red, look at `Dirty` in `/proc/meminfo`.
- A test of a change starts from a log that the older build made. One changed byte in `pages` gives a wrong answer with no fault.

## From outside the daemon

- The daemon forks by a clone of the file right after `wal_checkpoint(truncate)`, since it alone writes there. Nobody else can count on that.
- A copy has none of the keys of its source, or it takes a word to itself for one that the source heard. `inherited` says up to where no key counts (90; to take each away 15), and only `done <call>` stays. Ask the table `log` for a key by its index, and the view `entry` whether it counts. A new kind of key is decided in that view, and no agent has a name that begins as a key (`begin` in host.rs). `breaks.py inherited` holds both.
- Copy a log with `vacuum into` or the backup API, since the last commits can stand in `log-wal` alone.
- An open log takes 3 files and some 170 KB, which neither `pragma shrink_memory` nor a close gives back to macOS. The last link that closes moves the WAL in with a full sync, unless `SQLITE_DBCONFIG_NO_CKPT_ON_CLOSE` is set: then the next open reads it as after a kill. So `Log::close` lets go of a log whose agent has ended, and the next word to it opens it again (88; for good 40, since people read on).
- Inside the daemon open the path of an open log only through SQLite: a `File` that closes takes its locks away. `Log` holds one handle for its copies (85; `fs::copy` 45).
- Who writes into the log of a living daemon from outside holds its lock under 5 s, or a commit of the daemon fails. Take a step back after 0.8 s by `set_progress_handler`, and make one checkpoint, at the end: the commit after it waits for a full sync.
- A check opens it with `mode=ro`: a read-write link that closes last moves the WAL into the file. With `log-wal` and `log-shm` both gone the SQLite of macOS refuses that: use `immutable=1`. `spares/<time>` reads by `mode=ro`.
- What a person did: `kind in ('command', 'message', 'say', 'stop')` with `substr(said, 1, 150)`.

## When the log itself is lost

- An agent goes on from `spares`, two whole clones, the last at most ten minutes old while rows come, or older above 60 MB, at 100 KB of log a second (92; a second log written along 45, `vacuum into` 60). One counts once another thread read it whole (92; untested 20). With none, people read so once, by the key `log.alone`.
- One function reads the log whole when something went wrong, at a start or as the loop ends, and gives a damaged one another name. From there it is a log that is gone (90; to repair where each reads 40). With no whole spare only a start that cannot open it does so, by `set_aside`, since its agent may still go on with it.
- The agent hears it by an event with the name of the lost log as its key, so once: what was set aside, what people said since, which jobs ran (90; a row in the spare 35: it plays again as no step).
- That event stands a million rows on for each `log.lost<time>`, so no name comes twice (92; to search the jobs 50). A damaged log is `log.damaged` until then.
- A command that the spare holds as open, with no folder, ends as one of which nobody knows whether it ran (85; to run it 10).
- With no log and no spare the main agent begins anew past each lost row, and reads where its last request, the words of people and its jobs stand (84; refuse 60). Another agent is gone, and people read once what is left of it.
- What a person says stands in `words.jsonl` before the log keeps it (88; 30).
- A deleted agent goes to `.gone` in one step, and is deleted there (90; in its place 15: it comes back after a kill).
- Refused: a file of lines (58), with no transaction and no key.
