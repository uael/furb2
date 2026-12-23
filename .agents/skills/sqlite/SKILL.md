---
name: sqlite
description: Use before you change the tables or the pragmas of the log of an agent, or copy or open that log from outside the daemon.
---

# SQLite as the log

## Commits

- Keep `synchronous = full`. The common advice for WAL is `normal`, which can lose the last commits at a loss of power. A call starts right after its commit, so it would run twice.
- On macOS `full` calls `fsync`, which can leave a commit in the cache of the drive. Only `pragma fullfsync = on` makes SQLite use `F_FULLFSYNC`, and it is off by default. The log sets it (weight 84, against 72 for a full sync at checkpoints alone, which can lose the last commits, and 35 for none, which can tear the file). At a load of 40, a word of a person is then kept after 24 ms in place of 3, and a write of a program takes 74 ms in place of 44.
- The files of a job are not synced, so claim no safety from a loss of power for a command.

## Tables

- One file holds one agent, so no table has a column for an agent. The log of another agent is `<session>/<agent>/log`.
- `create table if not exists` passes over a table that stands, so a new column never reaches an older log. `VERSION` in crates/furb-log/src/tables.rs is the `user_version` of the file. A new table needs no new one. Any other change takes the next one, with a step in `open` there that brings an older log up in the same transaction, or that says why none can. A furb refuses a log of a higher version.
- A test of a change starts from a log that the older build made, and goes through the code that opens a real one.

## From outside the daemon

- The daemon forks an agent by a clone of its file, right after `wal_checkpoint(truncate)` took all of the WAL. It alone writes there, so nothing comes between the two. Nobody else can count on that.
- A copy has the past of its source and none of its keys, or it takes a word to the copy for one that the source heard, and answers for it. Only `done <call>` stays, since a call is found by it. A new kind of key is decided in `copy` of crates/furb-log/src/tables.rs, and a word that begins a key is no name for an agent (`begin` in crates/furb-session/src/host.rs). `check/breaks.py inherited` holds both.
- Copy a log with `vacuum into` or the backup API. The last commits can stand in `log-wal` alone, so a copy of the file `log` lacks them, and a copy beside a writer can be torn.
- Inside the daemon, open the path of a log that is open only through SQLite: a `File` that closes takes the locks of SQLite with it. `Log` holds one handle for its copies.
- `spares/<time>` beside the log is a whole copy with nothing beside it, so `mode=ro` reads it.
- A check opens the log with `mode=ro`. A read-write connection that closes last moves the WAL into the file, and so changes what a kill left behind.
- The SQLite of macOS refuses `mode=ro` when `log-wal` and `log-shm` are both gone. No commit stands outside the file then: with no writer, open it with `immutable=1`.

## Sources

Facts taken in our own words, with no text copied. A copy of their text must keep their notice.

- [0xdarkmatter/claude-mods](https://github.com/0xdarkmatter/claude-mods/blob/d15079fc3345d228f916de98cd7b9e1be68ce5f9/skills/sqlite-ops/SKILL.md), MIT: commits, copies, the last close, tests of a change.
- [rightnow-ai/openfang](https://github.com/rightnow-ai/openfang/blob/0d4b8715164ab23aed749f29e12d3c7a2db82de9/crates/openfang-skills/bundled/sqlite-expert/SKILL.md), Apache-2.0: `user_version`.
- SQLite: [pragmas](https://sqlite.org/pragma.html#pragma_fullfsync), [WAL](https://sqlite.org/wal.html), [vacuum into](https://sqlite.org/lang_vacuum.html).
