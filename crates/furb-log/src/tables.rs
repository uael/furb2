//! The tables of the file, which files are a log at all, and which older ones this furb can go on with.

use crate::{Fault, Log, Result};
use rusqlite::{Connection, OpenFlags};
use std::{fs, io::{self, Read as _}, path::Path, time::Duration};

/// The version of the tables, as `user_version` of the file. A new table needs no new version, since each start makes the tables that
/// are missing. Any other change takes the next one, with a step in [`open`] that brings an older log there, or says why none can.
const VERSION: i64 = 4;

/// What says that a file is a log of furb, as `application_id` of the file: the letters `furb`.
const FURB: i32 = i32::from_be_bytes(*b"furb");

/// How each file of SQLite begins.
const SQLITE: &[u8] = b"SQLite format 3\0";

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
  key text, said text, long text, undone text, line text, unique(agent, row), unique(agent, key)) strict;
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
  select n, agent, row, cause, at, kind, undone, line, coalesce(log.said, long.said) as said from log left join long on long.digest = log.long;
create temp view if not exists shown as
  select n, format('{"n":%d,"agent":%s,"row":%d,"cause":%d,"at":%!.17g,"undone":%s,"line":%s,"said":%s%s}', n, json_quote(agent), row, cause, at, json_quote(undone), json_quote(line), coalesce(said, 'null'),
    (select iif(key glob '@*', ',"who":' || json_quote(substr(key, 1, instr(key, ' ') - 1)), '') from log where log.n = entry.n)) as entry from entry;
"#;

pub(crate) fn open(path: &Path) -> Result<Log> {
  if !path.exists() {
    begun(path)?;
  }
  known(path)?;
  let mut db = Connection::open(path)?;
  checked(&db, path)?;
  db.execute_batch(COMMITS)?;
  tables(&mut db)?;
  Ok(Log { db })
}

/// Makes a new log beside its place, and then puts it there whole. So an empty file in that place is never a log that was only begun.
fn begun(path: &Path) -> Result<()> {
  let mut beside = path.as_os_str().to_owned();
  beside.push("-wal");
  if Path::new(&beside).exists() {
    return Err(refused(path, "is gone, and what was last written to it still stands beside it"));
  }
  let new = path.with_added_extension("new");
  if new.metadata().is_ok_and(|found| found.len() > 0) {
    known(&new)?;
  }
  let mut db = Connection::open(&new)?;
  tables(&mut db)?;
  db.close().map_err(|(_, why)| why)?;
  fs::rename(&new, path).map_err(|why| Fault(format!("{}: {why}", path.display())))
}

/// Refuses a file that is no log of furb, and changes nothing in it.
fn known(path: &Path) -> Result<()> {
  let at = |why: io::Error| Fault(format!("{}: {why}", path.display()));
  let mut head = Vec::new();
  fs::File::open(path).and_then(|file| file.take(72).read_to_end(&mut head)).map_err(at)?;
  let id = match head.last_chunk() {
    Some(id) if head.len() == 72 && head.starts_with(SQLITE) => i32::from_be_bytes(*id),
    _ => return Err(refused(path, &format!("is no log of furb: it begins with {:?}", String::from_utf8_lossy(head.get(..head.len().min(24)).unwrap_or_default())))),
  };
  if id == FURB {
    return Ok(());
  }
  // The first logs had no such number. To look for their tables, SQLite opens the file for reading alone.
  let db = Connection::open_with_flags(path, OpenFlags::SQLITE_OPEN_READ_ONLY)?;
  let version: i64 = db.query_row("pragma user_version", [], |r| r.get(0))?;
  let ours = id == 0 && version > 0 && db.prepare("select 1 from sqlite_master where type = 'table' and name = 'log'")?.exists([])?;
  if ours { Ok(()) } else { Err(refused(path, "is a database of another program")) }
}

fn refused(path: &Path, what: &str) -> Fault {
  let folder = path.parent().unwrap_or(path);
  Fault(format!("{} {what}. furb changed nothing. Put the log of this session back there, or move {} away to begin a new session", path.display(), folder.display()))
}

/// Refuses a log of a newer furb, and one that this furb cannot play again. It stays as it is.
fn checked(db: &Connection, path: &Path) -> Result<()> {
  let version: i64 = db.query_row("pragma user_version", [], |r| r.get(0))?;
  if version > VERSION {
    return Err(Fault(format!(
      "{}: a newer furb changed this log to its version {version}, and this furb knows {VERSION} at most. Start the newer one",
      path.display()
    )));
  }
  // Before version 2 each table, event and function had another name. The programs in such a log call the old ones, so it cannot play again.
  if version < 2 && db.prepare("select 1 from sqlite_master where type = 'table' and name = 'log'")?.exists([])? {
    return Err(Fault(format!(
      "{}: this session began before furb got its new words, so this furb cannot go on with it. Begin a new one, or start the furb that made it",
      path.display()
    )));
  }
  Ok(())
}

/// Makes the tables that are missing, in one transaction.
fn tables(db: &mut Connection) -> Result<()> {
  let to = db.transaction()?;
  let lacks = |table: &str, column: &str| to.query_row("select count(*) > 0 and max(name = ?2) = 0 from pragma_table_info(?1)", [table, column], |r| r.get::<_, bool>(0));
  // Before version 3 nothing said the line of a call. A view knows only the columns of its day.
  if lacks("log", "line")? {
    to.execute_batch("drop view if exists entry; alter table log add column line text")?;
  }
  // Before version 4 nothing said what the replies cost, so those of that time count as replies that told no price.
  if lacks("spent", "usd")? {
    to.execute_batch("alter table spent add column usd real not null default 0; alter table spent add column priced integer not null default 0; alter table spent add column plan integer not null default 0;")?;
  }
  to.execute_batch(TABLES)?;
  to.pragma_update(None, "application_id", FURB)?;
  to.pragma_update(None, "user_version", VERSION)?;
  Ok(to.commit()?)
}

/// The file of a session that another daemon may write now, for reading alone.
pub(crate) fn beside(path: &Path) -> Result<Connection> {
  let db = Connection::open_with_flags(path, OpenFlags::SQLITE_OPEN_READ_ONLY)?;
  db.busy_timeout(Duration::from_secs(5))?;
  Ok(db)
}
