//! The tables of the file, which files are a log at all, and which older ones this furb can go on with.

use crate::{Fault, Log, Result, spares::{self, beside}};
use rusqlite::{Connection, OpenFlags};
use std::{fs, io::{self, Read as _}, path::Path};

/// The version of the tables, as `user_version` of the file. A new table needs no new version, since each start makes the tables that
/// are missing. Any other change takes the next one, with a step in [`open`] that brings an older log there, or says why none can.
const VERSION: i64 = 2;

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
  key text, said text, long text, undone text, unique(agent, row), unique(agent, key)) strict;
create index if not exists kinds on log(agent, kind, row);
create table if not exists long(digest text primary key, said text not null) strict, without rowid;
create table if not exists call(agent text not null, name text not null, row integer not null, state text, primary key(agent, name)) strict, without rowid;
create table if not exists page(agent text not null, k integer not null, data blob not null, primary key(agent, k)) strict, without rowid;
create table if not exists waits(agent text primary key, said text not null) strict, without rowid;
create table if not exists seen(agent text not null, path text not null, digest text not null, primary key(agent, path)) strict, without rowid;
create table if not exists spent(
  agent text not null, model text not null, replies integer not null, read integer not null, written integer not null, new integer not null, out integer not null,
  primary key(agent, model)) strict, without rowid;
create view if not exists entry as
  select n, agent, row, cause, at, kind, undone, coalesce(log.said, long.said) as said from log left join long on long.digest = log.long;
create temp view if not exists shown as
  select n, format('{"n":%d,"agent":%s,"row":%d,"cause":%d,"at":%!.17g,"undone":%s,"said":%s}', n, json_quote(agent), row, cause, at, json_quote(undone), coalesce(said, 'null')) as entry from entry;
"#;

pub(crate) fn open(path: &Path) -> Result<Log> {
  if let Some(what) = lost(path)? {
    spares::back(path, &what)?;
  } else if !path.exists() {
    begun(path)?;
  }
  let mut db = Connection::open(path)?;
  checked(&db, path)?;
  db.execute_batch(COMMITS)?;
  tables(&mut db)?;
  Ok(Log { db, path: path.to_path_buf(), spared: spares::last(path), head: 0 })
}

/// Why nobody can go on with what stands in the place of the log, or nothing when it is a log, or when no session began here.
///
/// A session makes its log first, so what belongs to a log and stands with none is of one that was lost. A new one would give its names again.
fn lost(path: &Path) -> Result<Option<String>> {
  if path.exists() {
    return foreign(path)?.map_or_else(|| spares::doubted(path), |what| Ok(Some(what)));
  }
  let holds = |name: &str| fs::read_dir(path.with_file_name(name)).is_ok_and(|mut all| all.next().is_some());
  let stands = beside(path, "-wal").exists() || holds("jobs") || holds("spares");
  Ok(stands.then(|| "is gone, and what belongs to it still stands beside it".to_owned()))
}

/// Makes a new log beside its place, and then puts it there whole. So an empty file in that place is never a log that was only begun.
fn begun(path: &Path) -> Result<()> {
  let new = path.with_added_extension("new");
  if new.metadata().is_ok_and(|found| found.len() > 0) && let Some(what) = foreign(&new)? {
    return Err(refused(&new, &what));
  }
  let mut db = Connection::open(&new)?;
  tables(&mut db)?;
  db.close().map_err(|(_, why)| why)?;
  fs::rename(&new, path).map_err(|why| Fault(format!("{}: {why}", path.display())))
}

/// What a file is that is no log of furb, or nothing for a log. It changes nothing in it.
fn foreign(path: &Path) -> Result<Option<String>> {
  let at = |why: io::Error| Fault(format!("{}: {why}", path.display()));
  let mut head = Vec::new();
  fs::File::open(path).and_then(|file| file.take(72).read_to_end(&mut head)).map_err(at)?;
  let id = match head.last_chunk() {
    Some(id) if head.len() == 72 && head.starts_with(SQLITE) => i32::from_be_bytes(*id),
    _ => return Ok(Some(format!("is no log of furb: it begins with {:?}", String::from_utf8_lossy(head.get(..head.len().min(24)).unwrap_or_default())))),
  };
  if id == FURB {
    return Ok(None);
  }
  // The first logs had no such number. To look for their tables, SQLite opens the file for reading alone.
  let db = Connection::open_with_flags(path, OpenFlags::SQLITE_OPEN_READ_ONLY)?;
  let version: i64 = db.query_row("pragma user_version", [], |r| r.get(0))?;
  let ours = id == 0 && version > 0 && db.prepare("select 1 from sqlite_master where type = 'table' and name = 'log'")?.exists([])?;
  Ok((!ours).then(|| "is a database of another program".to_owned()))
}

/// The words for a file with which no session can go on, when no spare of the log stands either.
pub(crate) fn refused(path: &Path, what: &str) -> Fault {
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
  to.execute_batch(TABLES)?;
  to.pragma_update(None, "application_id", FURB)?;
  to.pragma_update(None, "user_version", VERSION)?;
  Ok(to.commit()?)
}
