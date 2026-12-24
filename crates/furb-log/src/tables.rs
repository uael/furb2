//! The file: its tables, which files are a log at all, how one begins, and how one is copied.

use crate::{Birth, Fault, Log, Result, events::digested, memory, spares};
use furb_machine::files;
use rusqlite::{Connection, ErrorCode, OpenFlags, OptionalExtension as _, params};
use std::{fs, io::{self, Read as _, Write as _}, mem, os::unix::fs::FileExt as _, path::{Path, PathBuf}, sync::Weak};

/// The version of the tables, as `user_version` of the file. A new table needs no new version, since each start makes the tables that
/// are missing. Any other change takes the next one, with a step in [`open`] that brings an older log there, or says why none can.
const VERSION: i64 = 6;

/// The first version that is surely the log of one agent: an older one can be one of a whole session. It still held the memory of the agent,
/// which now stands in a file beside it.
const OWN: i64 = 5;
const BESIDE: &str = "drop table page; alter table life drop column saved; alter table life drop column size;";

/// What says that a file is a log of furb, as `application_id` of the file: the letters `furb`.
const FURB: i32 = i32::from_be_bytes(*b"furb");

/// How each file of SQLite begins.
const SQLITE: &[u8] = b"SQLite format 3\0";

/// The file with the last commits goes into the log once it is longer than this, in bytes.
const LARGE: usize = 1 << 20;

/// A commit waits for no disk, since [`sync`] brings it there. What goes into the log itself waits for the disk, and
/// only [`fold`] and the end of a connection bring something there. Once all of it is there, the next commit cuts the other file to `LARGE`.
/// Each log is open as long as the session, and the system keeps its pages anyway: with the 2 MB that SQLite takes for each, 170 logs held 370 MB.
const COMMITS: &str = "
pragma journal_mode = wal;
pragma synchronous = normal;
pragma fullfsync = on;
pragma wal_autocheckpoint = 0;
pragma journal_size_limit = 1048576;
pragma cache_size = -256;
";

pub(crate) const TABLES: &str = include_str!("tables.sql");

/// A row has its own words, those that stand once in `long`, or its own before those. An older furb reads and writes through the view that it
/// finds, so a newer one changes how a row is kept with no new version.
pub(crate) const ENTRY: &str = include_str!("entry.sql").trim_ascii_end();

pub(crate) fn open(path: &Path) -> Result<Log> {
  if !path.exists() && spares::stand(path)? {
    spares::back(path)?;
  }
  match foreign(path)? {
    Some(what) => Err(refused(path, &what)),
    None => ready(path),
  }
}

/// Opens a file that is a log or is still empty, and makes the tables that are missing. A log of a newer furb, or one that held a whole
/// session, stays as it is.
fn ready(path: &Path) -> Result<Log> {
  let mut db = Connection::open(path)?;
  let version: i64 = db.query_row("pragma user_version", [], |r| r.get(0))?;
  if version > VERSION {
    return Err(Fault(format!("{}: a newer furb changed this log to its version {version}, and this furb knows {VERSION} at most. Start the newer one", path.display())));
  }
  if version < OWN && db.prepare("select 1 from sqlite_master where type = 'table' and name = 'log'")?.exists([])? {
    return Err(Fault(format!("{}: this log is from before each agent had a file of its own, so this furb cannot go on with it. Begin a new session, or start the furb that made it", path.display())));
  }
  db.execute_batch(COMMITS)?;
  let to = db.transaction()?;
  if version == OWN {
    to.execute_batch(BESIDE)?;
  }
  let view: Option<String> = to.query_row("select sql from sqlite_master where name = 'entry'", [], |r| r.get(0)).optional()?;
  if view.as_deref().is_none_or(|view| !view.eq_ignore_ascii_case(ENTRY)) {
    to.execute_batch(&format!("drop view if exists entry; {ENTRY};"))?;
  }
  to.execute_batch(TABLES)?;
  // To write them costs a sync of the disk, also when nothing changes, and a session opens each of its logs at each start.
  if (version, to.query_row("pragma application_id", [], |r| r.get::<_, i32>(0))?) != (VERSION, FURB) {
    to.pragma_update(None, "application_id", FURB)?;
    to.pragma_update(None, "user_version", VERSION)?;
  }
  to.commit()?;
  let file = fs::File::open(path).map_err(Fault::at(path))?;
  Ok(Log { db, file: Some(file), path: path.to_owned(), spared: spares::last(path), proof: Weak::new(), synced: None, laid: false })
}

pub(crate) fn unsynced(log: &mut Log) -> Result<Option<PathBuf>> {
  let now = Some(log.db.total_changes());
  if mem::replace(&mut log.synced, now) == now {
    return Ok(None);
  }
  if !mem::replace(&mut log.laid, true) {
    let last = spares::beside(&log.path, "-wal");
    lay(&last).map_err(Fault::at(&last))?;
  }
  Ok(Some(log.path.clone()))
}

/// Makes the file with the last commits as long as it may get, with zeros that SQLite takes for no commit. On a busy machine a write that
/// makes a file longer waits for the disk, 0.4 ms in the middle and up to 30, and one into what stands there takes 0.01. Only the thread
/// that commits may call it, since both write at the end.
fn lay(last: &Path) -> io::Result<()> {
  let mut file = fs::OpenOptions::new().append(true).open(last)?;
  let left = LARGE.saturating_sub(usize::try_from(file.metadata()?.len()).unwrap_or(LARGE));
  file.write_all(&vec![0; left])
}

pub(crate) fn idles(db: &Connection) { db.flush_prepared_statement_cache(); }

pub(crate) fn sync(log: &Path) -> Result<()> {
  // The words of people come there with it, since they stand in for its last rows when it is lost.
  files::sync(&[log.with_file_name("words.jsonl"), spares::beside(log, "-wal")]).map_err(|why| Fault(format!("the disk does not take the last writes of {}: {why}", log.display())))
}

pub(crate) fn fold(log: &Path) -> Result<()> {
  if fs::metadata(spares::beside(log, "-wal")).is_ok_and(|one| one.len() > LARGE as u64) {
    Connection::open_with_flags(log, OpenFlags::SQLITE_OPEN_READ_WRITE)?.execute_batch("pragma fullfsync = on; pragma wal_checkpoint(passive);")?;
  }
  Ok(())
}

/// The file to copy the log from. A log that is only looked at has none: to close it here would free the locks of who writes it.
pub(crate) fn file(log: &Log) -> io::Result<&fs::File> {
  log.file.as_ref().ok_or_else(|| io::Error::other("this log is only looked at"))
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
fn foreign(path: &Path) -> Result<Option<String>> {
  let mut head = Vec::new();
  fs::File::open(path).and_then(|file| file.take(72).read_to_end(&mut head)).map_err(Fault::at(path))?;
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

pub(crate) fn refused(path: &Path, what: &str) -> Fault {
  Fault(format!("{} {what}. furb changed nothing. Put the log of this agent back there, or move the folder of its session away to begin a new one", path.display()))
}

/// The log of an agent that another process may write now, for reading alone.
pub(crate) fn beside(path: &Path) -> Result<Connection> {
  Ok(Connection::open_with_flags(path, OpenFlags::SQLITE_OPEN_READ_ONLY)?)
}

pub(crate) fn begin(path: &Path, birth: Birth, base: &str, texts: &str) -> Result<()> {
  whole(path, |new| {
    let Log { db, .. } = ready(new)?;
    digested(&db, base, texts)?;
    db.execute("insert into life(one, base, chance, made, first) values(1, ?, random(), ?, ?)", params![base, birth.made, birth.first])?;
    Ok(db)
  })
}

pub(crate) fn copy(log: &Log, path: &Path, birth: Birth, row: Option<i64>) -> Result<()> {
  // The file alone is the whole log once a checkpoint took all of it, and a clone of it costs nothing. Somebody who reads can hold that up.
  let busy: i64 = log.db.query_row("pragma wal_checkpoint(truncate)", [], |r| r.get(0))?;
  whole(path, |new| {
    match busy {
      0 => file(log).and_then(|file| files::copy(file, new)).map_err(Fault::at(new))?,
      _ => log.db.execute("vacuum into ?", [new.to_string_lossy()]).map(drop)?,
    }
    let Log { db: mut own, .. } = ready(new)?;
    let to = own.transaction()?;
    if let Some(row) = row && to.execute("delete from log where iif(cause = 0, row, cause) > ?", [row])? > 0 {
      // What the source knows of each file is of a later moment.
      to.execute("delete from seen", [])?;
    }
    // Who said something to the source says it anew to the copy with the same key. The end of a call keeps its key, which names a row.
    to.execute_batch("delete from call; delete from spent; delete from rest; update log set key = null where key not glob 'done *';")?;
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

pub(crate) fn look(path: &Path) -> Result<Log> {
  let db = beside(path)?;
  db.execute_batch("begin")?;
  Ok(Log { db, file: None, path: path.to_owned(), spared: 0.0, proof: Weak::new(), synced: None, laid: false })
}

pub(crate) fn duplicate(from: &Path, to: &Path) -> Result<()> {
  // It closes after the connection, whose locks go with it.
  let file = fs::File::open(from).map_err(Fault::at(from))?;
  let db = beside(from)?;
  twin(&db, &file, from, to)
}

/// Copies the file and the one with the last commits, while others write there. Both share the blocks of their source where the disk can.
///
/// As long as `db` reads, no commit that it does not see goes into the file, and each one that goes there stays in the other file too. So the
/// two make a whole log, also when the first is copied half way through a checkpoint.
pub(crate) fn twin(db: &Connection, file: &fs::File, from: &Path, to: &Path) -> Result<()> {
  let reads = db.unchecked_transaction()?;
  // Only a question begins to read.
  reads.query_row("select count(*) from sqlite_master", [], |_| Ok(()))?;
  files::copy(file, to).map_err(Fault::at(to))?;
  let (last, new) = (spares::beside(from, "-wal"), spares::beside(to, "-wal"));
  // Once all of it stands in the file, the next commit begins it anew, and a copy byte by byte can then hold a part of both. While `db` reads
  // that comes once at most.
  while !same(&last, &new).map_err(Fault::at(&new))? {}
  Ok(())
}

/// Copies the file with the last commits, and says whether it did not begin anew meanwhile. Where none stands, the log has no other commit.
fn same(last: &Path, new: &Path) -> io::Result<bool> {
  let from = match fs::File::open(last) {
    Err(why) if why.kind() == io::ErrorKind::NotFound => return Ok(true),
    from => from?,
  };
  if new.exists() {
    fs::remove_file(new)?;
  }
  files::copy(&from, new)?;
  // Its first bytes hold a number that is another one each time.
  let begins = |file: &fs::File| -> io::Result<Vec<u8>> {
    let mut head = vec![0; 32];
    let read = file.read_at(&mut head, 0)?;
    head.truncate(read);
    Ok(head)
  };
  Ok(begins(&from)? == begins(&fs::File::open(new)?)?)
}
