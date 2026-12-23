---
name: sqlite
description: Use before you change the tables or the pragmas of the log of a session, or copy or open that log from outside the daemon.
---

# SQLite as the log

## Commits

- Keep `synchronous = full`. The common advice for WAL is `normal`, which can lose the last commits at a loss of power. An act starts right after its commit, so it would run twice.
- On macOS `full` calls `fsync`, which can leave a commit in the cache of the drive. Only `pragma fullfsync = on` makes SQLite use `F_FULLFSYNC`, and it is off by default. Measure what it adds to a commit, and claim no safety from a loss of power on macOS without it.

## Tables

- `create table if not exists` passes over a table that stands, so a new column never reaches an older log. Write the version of the tables in `pragma user_version`, and make each change in one transaction with its new version.
- A test of a change starts from a log that the older build made, and goes through the code that opens a real one.

## From outside the daemon

- Copy a log with `vacuum into` or the backup API. The last commits can stand in `log-wal` alone, so a copy of the file `log` lacks them, and a copy beside a writer can be torn.
- A check opens the log with `mode=ro`. A read-write connection that closes last moves the WAL into the file, and so changes what a kill left behind.
- The SQLite of macOS refuses `mode=ro` when `log-wal` and `log-shm` are both gone. No commit stands outside the file then: with no writer, open it with `immutable=1`.

## Sources

Facts taken in our own words, with no text copied. A copy of their text must keep their notice.

- [0xdarkmatter/claude-mods](https://github.com/0xdarkmatter/claude-mods/blob/d15079fc3345d228f916de98cd7b9e1be68ce5f9/skills/sqlite-ops/SKILL.md), MIT: commits, copies, the last close, tests of a change.
- [rightnow-ai/openfang](https://github.com/rightnow-ai/openfang/blob/0d4b8715164ab23aed749f29e12d3c7a2db82de9/crates/openfang-skills/bundled/sqlite-expert/SKILL.md), Apache-2.0: `user_version`.
- SQLite: [pragmas](https://sqlite.org/pragma.html#pragma_fullfsync), [WAL](https://sqlite.org/wal.html), [vacuum into](https://sqlite.org/lang_vacuum.html).
