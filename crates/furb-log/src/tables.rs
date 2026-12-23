//! The tables of the file, and how one of an older furb gets what it lacks.

use crate::{Fault, Log, Result};
use rusqlite::Connection;
use std::path::Path;

/// The version of the tables, as `user_version` of the file. A new table needs no new version, since each start makes the tables that
/// are missing. Any other change takes the next one, with a step in [`open`] that brings an older log there.
const VERSION: i64 = 2;

/// Each commit waits until the disk itself has it, since a call starts right after it.
const COMMITS: &str = "
pragma journal_mode = wal;
pragma synchronous = full;
pragma fullfsync = on;
";

const TABLES: &str = "
create table if not exists agent(name text primary key, base text not null, saved integer not null default 0, size integer not null default 0, parent text, created integer not null default 0, clock real, chance integer not null default 0) strict, without rowid;
create table if not exists log(
  n integer primary key, agent text not null, row integer not null, cause integer not null, at real not null, kind text not null,
  key text, said text, long text, undone text, unique(agent, row), unique(agent, key)) strict;
create index if not exists kinds on log(agent, kind, row);
create table if not exists long(digest text primary key, said text not null) strict, without rowid;
create table if not exists call(agent text not null, name text not null, row integer not null, state text, primary key(agent, name)) strict, without rowid;
create table if not exists page(agent text not null, k integer not null, data blob not null, primary key(agent, k)) strict, without rowid;
create table if not exists waits(agent text primary key, said text not null) strict, without rowid;
create table if not exists seen(agent text not null, path text not null, digest text not null, primary key(agent, path)) strict, without rowid;
create table if not exists spent(
  agent text not null, model text not null, replies integer not null, read integer not null, written integer not null, new integer not null, out integer not null,
  usd real not null default 0, priced integer not null default 0, plan integer not null default 0, primary key(agent, model)) strict, without rowid;
create view if not exists entry as
  select n, agent, row, cause, at, kind, undone, coalesce(log.said, long.said) as said from log left join long on long.digest = log.long;
";

pub(crate) fn open(path: &Path) -> Result<Log> {
  let mut db = Connection::open(path)?;
  db.execute_batch(COMMITS)?;
  let to = db.transaction()?;
  let version: i64 = to.query_row("pragma user_version", [], |r| r.get(0))?;
  if version > VERSION {
    return Err(Fault(format!(
      "{}: a newer furb changed this log to its version {version}, and this furb knows {VERSION} at most. Start the newer one",
      path.display()
    )));
  }
  to.execute_batch(TABLES)?;
  if version < 1 {
    // The builds before the first version made logs without these two. A clock of 0 lets a saved sandbox hear the time at once, and a
    // chance of 0 is that of its row alone.
    for (column, kind) in [("clock", "real default 0"), ("chance", "integer not null default 0")] {
      if !to.prepare("select 1 from pragma_table_info('agent') where name = ?")?.exists([column])? {
        to.execute_batch(&format!("alter table agent add column {column} {kind}"))?;
      }
    }
  }
  if version < 2 {
    // What a reply cost in dollars, how many replies told it, and how many of those a subscription covers.
    for (column, kind) in [("usd", "real"), ("priced", "integer"), ("plan", "integer")] {
      if !to.prepare("select 1 from pragma_table_info('spent') where name = ?")?.exists([column])? {
        to.execute_batch(&format!("alter table spent add column {column} {kind} not null default 0"))?;
      }
    }
  }
  to.pragma_update(None, "user_version", VERSION)?;
  to.commit()?;
  Ok(Log { db })
}
