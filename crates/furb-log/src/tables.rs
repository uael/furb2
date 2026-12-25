//! The file: its tables, which files are a log at all, how one begins, and how one is copied.

use crate::{Birth, Fault, Log, Result, events::digested, memory, spares};
use furb_machine::files;
use rusqlite::{Connection, ErrorCode, OpenFlags, OptionalExtension as _, config::DbConfig, params};
use std::{cell::OnceCell, collections::BTreeMap, fs, io::{self, Read as _, Write as _}, mem, path::{Path, PathBuf}, sync::Weak};

/// The version of the tables, as `user_version` of the file. A log of another version is refused and stays as it is, so a new one leaves each log
/// that stands behind. A new table needs none, since each start makes the tables that are missing, and neither does another view [`ENTRY`].
const VERSION: i64 = 6;

/// What says that a file is a log of furb, as `application_id` of the file: the letters `furb`.
const FURB: i32 = i32::from_be_bytes(*b"furb");

/// How each file of SQLite begins.
const SQLITE: &[u8] = b"SQLite format 3\0";

/// The file with the last commits goes into the log once it is longer than this, in bytes. Each log has one of this length for good.
const LARGE: usize = 1 << 18;

/// A commit waits for no disk, since [`sync`] brings it there. What goes into the log itself waits for the disk, and
/// only [`fold`] and the end of a connection bring something there. Once all of it is there, the next commit cuts the other file to `LARGE`.
/// Each log is open as long as its agent lives, and the system keeps its pages anyway: with the 2 MB that SQLite takes for each, 170 logs held 370 MB.
const COMMITS: &str = "
pragma journal_mode = wal;
pragma synchronous = normal;
pragma fullfsync = on;
pragma wal_autocheckpoint = 0;
pragma journal_size_limit = 262144;
pragma cache_size = -256;
";

pub(crate) const TABLES: &str = include_str!("tables.sql");

/// A row has its own words, those that stand once in `long`, or its own before those. An older furb reads and writes through the view that it
/// finds, so a newer one changes how a row is kept with no new version.
///
/// The key of a row that a copy inherited is that of its source, so the view shows none there. The table `log` still holds it.
pub(crate) const ENTRY: &str = include_str!("entry.sql").trim_ascii_end();

pub(crate) fn open(path: &Path) -> Result<Log> {
  if !path.exists() {
    spares::back(path)?;
  }
  if let Some(what) = foreign(path)? {
    return Err(Fault(format!("{} {what}. furb changed nothing. Put the log of this agent back there, or move the folder of its session away to begin a new one", path.display())));
  }
  let log = Log { db: OnceCell::new(), path: path.to_owned(), spared: spares::last(path), proof: Weak::new(), synced: None, cut: BTreeMap::new() };
  log.db()?;
  Ok(log)
}

/// Opens a file that is a log or is still empty, and makes the tables that are missing. A log of another version stays as it is.
fn ready(path: &Path) -> Result<Connection> {
  let mut db = Connection::open(path)?;
  let (version, stands): (i64, bool) = db.query_row("select user_version, exists(select 1 from sqlite_master) from pragma_user_version", [], |r| Ok((r.get(0)?, r.get(1)?)))?;
  if stands && version != VERSION {
    return Err(Fault(format!("{}: this log has the version {version}, and this furb knows {VERSION} alone. It stays as it is: start the furb that made it, or move the folder of its session away to begin a new one", path.display())));
  }
  db.execute_batch(COMMITS)?;
  let to = db.transaction()?;
  let view: Option<String> = to.query_row("select sql from sqlite_master where name = 'entry'", [], |r| r.get(0)).optional()?;
  if view.as_deref().is_none_or(|view| !view.eq_ignore_ascii_case(ENTRY)) {
    to.execute_batch(&format!("drop view if exists entry; {ENTRY};"))?;
  }
  to.execute_batch(TABLES)?;
  // To write them costs a sync of the disk, also when nothing changes, and a session opens each of its logs at each start.
  if !stands {
    to.pragma_update(None, "application_id", FURB)?;
    to.pragma_update(None, "user_version", VERSION)?;
  }
  to.commit()?;
  Ok(db)
}

/// The log and its file, in the order in which they close. A log that was closed opens again. The file comes first, since SQLite would make
/// one that is gone.
pub(crate) fn both<'a>(db: &'a OnceCell<(Connection, fs::File)>, path: &Path) -> Result<&'a (Connection, fs::File)> {
  if let Some(both) = db.get() {
    return Ok(both);
  }
  let file = fs::File::open(path).map_err(Fault::at(path))?;
  let own = ready(path)?;
  Ok(db.get_or_init(|| (own, file)))
}

impl Log {
  pub(crate) fn db(&self) -> Result<&Connection> { Ok(&both(&self.db, &self.path)?.0) }
}

/// The last commits stay in the file beside the log, as after a kill: to bring them into it waits for the disk, and a loop closes this. The
/// next connection counts its changes from nothing, and what the disk still lacks it lacks then too.
pub(crate) fn close(log: &mut Log) -> Result<()> {
  let Some(both) = log.db.take() else { return Ok(()) };
  log.synced = log.synced.filter(|was| *was == both.0.total_changes()).map(|_| 0);
  both.0.set_db_config(DbConfig::SQLITE_DBCONFIG_NO_CKPT_ON_CLOSE, true)?;
  Ok(())
}

pub(crate) fn unsynced(log: &mut Log) -> Option<PathBuf> {
  let now = Some(log.db.get().map_or(0, |(db, _)| db.total_changes()));
  (mem::replace(&mut log.synced, now) != now).then(|| log.path.clone())
}

/// Makes the file with the last commits as long as it may get, with zeros that SQLite takes for no commit. On a busy machine a write that
/// makes a file longer waits for the disk, 0.4 ms in the middle and up to 30, and one into what stands there takes 0.01. It only
/// appends, so what is committed meanwhile stands before the zeros or in their place.
fn lay(last: &Path) -> io::Result<()> {
  let mut file = fs::OpenOptions::new().append(true).open(last)?;
  let left = LARGE.saturating_sub(usize::try_from(file.metadata()?.len()).unwrap_or(LARGE));
  file.write_all(&vec![0; left])
}

pub(crate) fn idles(log: &Log) { if let Some((db, _)) = log.db.get() { db.flush_prepared_statement_cache(); } }

pub(crate) fn sync(log: &Path) -> Result<()> {
  // The words of people come there with it, since they stand in for its last rows when it is lost.
  let last = spares::beside(log, "-wal");
  files::sync(&[log.with_file_name("words.jsonl"), last.clone()]).map_err(|why| Fault(format!("the disk does not take the last writes of {}: {why}", log.display())))?;
  // Not at the commit, since the loop of a session commits: 315 agents that went on at once held it up for a fifth of the first nine seconds.
  // The folder can be gone by now, with its agent.
  files::there(lay(&last)).map(drop).map_err(Fault::at(&last))
}

pub(crate) fn fold(log: &Path) -> Result<()> {
  if fs::metadata(spares::beside(log, "-wal")).is_ok_and(|one| one.len() > LARGE as u64) {
    let db = Connection::open_with_flags(log, OpenFlags::SQLITE_OPEN_READ_WRITE)?;
    db.execute_batch(COMMITS)?;
    db.query_row("pragma wal_checkpoint(passive)", [], |_| Ok(()))?;
    // The first write after it begins that file anew, and waits until the disk has its head. In the next commit that took a third of the time of
    // a loop with 300 agents, so it is this one, which changes nothing.
    db.pragma_update(None, "user_version", VERSION)?;
  }
  Ok(())
}

/// What is wrong with a log, or nothing when each part of it can be read. That reads the whole file.
pub(crate) fn damage(path: &Path) -> Result<Option<String>> {
  // SQLite alone looks into it: this process can have the log open, and to close a file of its own there would free its locks.
  let db = Connection::open(path)?;
  let ours = db.query_row("pragma application_id", [], |r| r.get(0)).map(|id: i32| id == FURB);
  match ours.and_then(|ours| if ours { db.query_row("pragma quick_check(1)", [], |r| r.get::<_, String>(0)) } else { Ok("it is no log of furb".to_owned()) }) {
    Ok(said) => Ok((said != "ok").then(|| format!("is damaged: {said}"))),
    Err(why) if matches!(why.sqlite_error_code(), Some(ErrorCode::DatabaseCorrupt | ErrorCode::NotADatabase)) => Ok(Some(format!("is damaged: {why}"))),
    Err(why) => Err(why.into()),
  }
}

/// Why a file is no log of furb, by how it begins, or nothing when it is one. It changes nothing in it.
pub(crate) fn foreign(path: &Path) -> Result<Option<String>> {
  let mut head = Vec::new();
  fs::File::open(path).and_then(|file| file.take(72).read_to_end(&mut head)).map_err(Fault::at(path))?;
  let id = match head.last_chunk() {
    Some(id) if head.len() == 72 && head.starts_with(SQLITE) => i32::from_be_bytes(*id),
    _ => return Ok(Some(format!("is no log of furb: it begins with {:?}", String::from_utf8_lossy(head.get(..head.len().min(24)).unwrap_or_default())))),
  };
  Ok((id != FURB).then(|| "is a database of another program".to_owned()))
}

pub(crate) fn begin(path: &Path, birth: Birth, base: &str, texts: &str) -> Result<()> {
  whole(path, |new| {
    let db = ready(new)?;
    digested(&db, base, texts)?;
    db.execute("insert into life(one, base, chance, made, first) values(1, ?, random(), ?, ?)", params![base, birth.made, birth.first])?;
    Ok(db)
  })
}

pub(crate) fn copy(log: &Log, path: &Path, birth: Birth, row: Option<i64>) -> Result<()> {
  // The file alone is the whole log once a checkpoint took all of it, and a clone of it costs nothing. Somebody who reads can hold that up.
  let (db, file) = both(&log.db, &log.path)?;
  let busy: i64 = db.query_row("pragma wal_checkpoint(truncate)", [], |r| r.get(0))?;
  whole(path, |new| {
    match busy {
      0 => files::copy(file, new).map_err(Fault::at(new))?,
      _ => db.execute("vacuum into ?", [new.to_string_lossy()]).map(drop)?,
    }
    let mut own = ready(new)?;
    let to = own.transaction()?;
    if let Some(row) = row && to.execute("delete from log where row > ?1 and iif(cause = 0, row, cause) > ?1", [row])? > 0 {
      // What the source knows of each file is of a later moment.
      to.execute("delete from seen", [])?;
      to.execute("delete from stood where row > ?", [row])?;
    }
    // Who said something to the source says it anew to the copy with the same key. One row says up to where no key counts, since to take each
    // away held the loop for 4.3 s in a log of 300 MB. The end of a call keeps its key, which names a row.
    to.execute_batch("delete from call; delete from spent; delete from rest; insert or replace into inherited select 1, coalesce(max(row), 0) from log;")?;
    to.execute("update life set waits = '{}', clock = null, source = ?, made = ?, first = ?", params![birth.source, birth.made, birth.first])?;
    to.commit()?;
    Ok(own)
  })
}

/// Makes a file under another name, and gives it its own once it is whole and closed.
fn whole(path: &Path, make: impl FnOnce(&Path) -> Result<Connection>) -> Result<()> {
  let new = path.with_extension("new");
  ["", "-wal", "-shm"].into_iter().try_for_each(|end| memory::gone(&spares::beside(&new, end)))?;
  make(&new)?.close().map_err(|(_, why)| why)?;
  fs::rename(&new, path).map_err(Fault::at(path))
}
