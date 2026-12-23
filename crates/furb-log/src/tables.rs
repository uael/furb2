//! The tables of the file, and which older ones this furb can go on with.

use crate::{Fault, Log, Result};
use rusqlite::Connection;
use std::path::Path;

/// The version of the tables, as `user_version` of the file. A new table needs no new version, since each start makes the tables that
/// are missing. Any other change takes the next one, with a step in [`open`] that brings an older log there, or says why none can.
const VERSION: i64 = 3;

/// What tells a log from the file of another program, as `application_id`: the letters `furb`.
const FURB: i64 = 0x6675_7262;

/// Each commit waits until the disk itself has it, since a call starts right after it.
const COMMITS: &str = "
pragma journal_mode = wal;
pragma synchronous = full;
pragma fullfsync = on;
";

const TABLES: &str = r#"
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
create temp view if not exists shown as
  select n, format('{"n":%d,"agent":%s,"row":%d,"cause":%d,"at":%!.17g,"undone":%s,"said":%s}', n, json_quote(agent), row, cause, at, json_quote(undone), coalesce(said, 'null')) as entry from entry;
"#;

pub(crate) fn open(path: &Path) -> Result<Log> {
  let mut db = Connection::open(path)?;
  let number = |name: &str| db.query_row(&format!("pragma {name}"), [], |r| r.get::<_, i64>(0));
  let (owner, version) = (number("application_id")?, number("user_version")?);
  let (any, log): (bool, bool) = db.query_row("select count(*) > 0, coalesce(max(name = 'log'), false) from sqlite_master where type = 'table'", [], |r| Ok((r.get(0)?, r.get(1)?)))?;
  // The first logs had no number of their own, so a table tells them.
  if owner != FURB && (owner != 0 || any && !log && version == 0) {
    return Err(Fault(format!("{}: another program made this file, so it stays as it is. Move it away and furb begins a new session", path.display())));
  }
  if version > VERSION {
    return Err(Fault(format!(
      "{}: a newer furb changed this log to its version {version}, and this furb knows {VERSION} at most. Start the newer one",
      path.display()
    )));
  }
  // Before version 2 each table, event and function had another name. The programs in such a log call the old ones, so it cannot play again.
  if version < 2 && log {
    return Err(Fault(format!(
      "{}: this session began before furb got its new words, so this furb cannot go on with it. Begin a new one, or start the furb that made it",
      path.display()
    )));
  }
  db.execute_batch(COMMITS)?;
  let to = db.transaction()?;
  // Before version 3 nothing said what the replies cost, so those of that time count as replies that told no price.
  if to.query_row("select count(*) > 0 and max(name = 'usd') = 0 from pragma_table_info('spent')", [], |r| r.get(0))? {
    to.execute_batch("alter table spent add column usd real not null default 0; alter table spent add column priced integer not null default 0; alter table spent add column plan integer not null default 0;")?;
  }
  to.execute_batch(TABLES)?;
  to.pragma_update(None, "application_id", FURB)?;
  to.pragma_update(None, "user_version", VERSION)?;
  to.commit()?;
  Ok(Log { db })
}
