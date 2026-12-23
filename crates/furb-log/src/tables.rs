//! The file: its tables, how one begins, and how one is copied.

use crate::{Birth, Fault, Log, Result, events::digested};
use rusqlite::{Connection, params};
use std::{fs, io::ErrorKind, path::{Path, PathBuf}};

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
create table if not exists life(
  one integer primary key check(one = 1), base text not null, saved integer not null default 0, size integer not null default 0, clock real, waits text not null default '{}',
  chance integer not null, source text not null default '', made text not null, first text not null, ended integer not null default 0) strict;
create table if not exists log(
  row integer primary key, cause integer not null, at real not null, kind text not null, key text unique, said text, long text, undone text) strict;
create index if not exists kinds on log(kind, row);
create table if not exists long(digest text primary key, said text not null) strict, without rowid;
create table if not exists call(name text primary key, row integer not null, state text) strict, without rowid;
create table if not exists page(k integer primary key, data blob not null) strict;
create table if not exists seen(path text primary key, digest text not null) strict, without rowid;
create table if not exists spent(
  model text primary key, replies integer not null, read integer not null, written integer not null, new integer not null, out integer not null) strict, without rowid;
create view if not exists entry as
  select row, cause, at, kind, key, undone, coalesce(log.said, long.said) as said from log left join long on long.digest = log.long;
create temp view if not exists shown as
  select row, format('"row":%d,"cause":%d,"at":%!.17g,"undone":%s,"said":%s}', row, cause, at, json_quote(undone), coalesce(said, 'null')) as entry from entry;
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
    return Err(Fault(format!("{}: a newer furb changed this log to its version {version}, and this furb knows {VERSION} at most. Start the newer one", path.display())));
  }
  if version < VERSION && log {
    return Err(Fault(format!("{}: this log is from before each agent had a file of its own, so this furb cannot go on with it. Begin a new session, or start the furb that made it", path.display())));
  }
  db.execute_batch(COMMITS)?;
  let to = db.transaction()?;
  to.execute_batch(TABLES)?;
  to.pragma_update(None, "application_id", FURB)?;
  to.pragma_update(None, "user_version", VERSION)?;
  to.commit()?;
  Ok(Log { db })
}

pub(crate) fn begin(path: &Path, birth: Birth, base: &str, texts: &str) -> Result<()> {
  whole(path, |new| {
    let Log { db } = open(new)?;
    digested(&db, base, texts)?;
    db.execute("insert into life(one, base, chance, made, first) values(1, ?, random(), ?, ?)", params![base, birth.made, birth.first])?;
    Ok(db)
  })
}

pub(crate) fn copy(db: &Connection, path: &Path, birth: Birth, row: Option<i64>) -> Result<()> {
  // The file alone is the whole log once a checkpoint took all of it, and a clone of it costs nothing. Somebody who reads can hold that up.
  let busy: i64 = db.query_row("pragma wal_checkpoint(truncate)", [], |r| r.get(0))?;
  let source = db.path().filter(|_| busy == 0).map(PathBuf::from);
  whole(path, |new| {
    match &source {
      Some(source) => fs::copy(source, new).map(drop).map_err(|why| Fault(format!("{}: {why}", new.display())))?,
      None => db.execute("vacuum into ?", [new.to_string_lossy()]).map(drop)?,
    }
    let Log { db: mut own } = open(new)?;
    let to = own.transaction()?;
    if let Some(row) = row {
      to.execute("delete from log where iif(cause = 0, row, cause) > ?", [row])?;
    }
    to.execute_batch("delete from call; delete from spent;")?;
    // Pages that hold a later step are of no use, and then every event plays again.
    if to.execute("update life set saved = 0, size = 0 where saved > (select coalesce(max(row), 0) from log)", [])? > 0 {
      to.execute("delete from page", [])?;
    }
    to.execute("update life set waits = '{}', clock = null, source = ?, made = ?, first = ?", params![birth.source, birth.made, birth.first])?;
    to.commit()?;
    Ok(own)
  })
}

/// Makes a file under another name, and gives it its own once it is whole and closed.
fn whole(path: &Path, make: impl FnOnce(&Path) -> Result<Connection>) -> Result<()> {
  let new = path.with_extension("new");
  let gone = |end: &str| fs::remove_file(format!("{}{end}", new.display())).or_else(|why| if why.kind() == ErrorKind::NotFound { Ok(()) } else { Err(why) });
  let fault = |why| Fault(format!("{}: {why}", new.display()));
  ["", "-wal", "-shm"].into_iter().try_for_each(gone).map_err(fault)?;
  make(&new)?.close().map_err(|(_, why)| why)?;
  fs::rename(&new, path).map_err(fault)
}
