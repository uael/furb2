//! The spares of a log: whole copies of it, from which a session goes on when nobody can read its log any more.
//!
//! A spare is copied between two transactions, which takes no time on a disk where a copy shares the blocks of its source. It counts only
//! once another thread has read it whole. So a damaged log never takes the place of a good spare, and its damage is found while one stands.

use crate::{Fault, Log, Result, Spare, entries, tables};
use furb_machine::files::aside;
use rusqlite::{Connection, ErrorCode};
use std::{ffi::OsString, fs, io, path::{Path, PathBuf}};

/// The seconds from one spare to the next, while rows come.
const EVERY: f64 = 600.0;
/// So many stand at a time.
const MOST: usize = 2;
/// How far the numbers of a log that came back go on after those of its spare. A session makes fewer rows from one spare to the next, so no
/// name of a call that was lost is given again.
const GAP: i64 = 1_000_000;

fn folder(log: &Path) -> PathBuf {
  log.with_file_name("spares")
}

/// The spare that is not proven yet. While it stands, nobody knows whether the log is whole.
fn new(log: &Path) -> PathBuf {
  folder(log).join("new")
}

/// A file of SQLite beside its database, such as the one with the last writes.
pub(crate) fn beside(path: &Path, end: &str) -> PathBuf {
  let mut name = OsString::from(path);
  name.push(end);
  name.into()
}

/// The proven spares, each with its time, the newest first.
fn all(log: &Path) -> Vec<(i64, PathBuf)> {
  let names = fs::read_dir(folder(log)).into_iter().flatten().flatten();
  let mut all: Vec<_> = names.filter_map(|one| Some((one.file_name().to_str()?.parse().ok()?, one.path()))).collect();
  all.sort_unstable_by(|one, other| other.cmp(one));
  all
}

/// When the last spare was taken, in seconds since 1970, or 0 when none stands.
#[expect(clippy::cast_precision_loss, reason = "a time in whole seconds is exact in it")]
pub(crate) fn last(log: &Path) -> f64 {
  all(log).first().map_or(0.0, |(at, _)| *at as f64)
}

/// Copies a file, or takes away what stands at `to` when there is none. SQLite would read an old file there as a part of the new one.
fn copied(from: &Path, to: &Path) -> io::Result<()> {
  match fs::remove_file(to) {
    Err(why) if why.kind() != io::ErrorKind::NotFound => return Err(why),
    _ => {}
  }
  if from.exists() { fs::copy(from, to).map(|_| ()) } else { Ok(()) }
}

/// The part of the disk that a spare lacks is told by the session, so a copy that fails is none, and the next one comes in its turn.
#[expect(clippy::cast_possible_truncation, reason = "a time in whole seconds names a spare")]
pub(crate) fn take(log: &mut Log, now: f64) -> Result<Option<Spare>> {
  if (now - log.spared).abs() < EVERY {
    return Ok(None);
  }
  let head = entries::head(&log.db)?;
  if head == log.head {
    return Ok(None);
  }
  (log.spared, log.head) = (now, head);
  let to = new(&log.path);
  let done = fs::create_dir_all(folder(&log.path)).and_then(|()| copied(&log.path, &to)).and_then(|()| copied(&beside(&log.path, "-wal"), &beside(&to, "-wal")));
  // The names grow, also when the clock was set back, so the newest one is always the last.
  let at = all(&log.path).first().map_or(0, |(at, _)| at + 1).max(now as i64);
  Ok(done.is_ok().then(|| Spare { log: log.path.clone(), at }))
}

/// What is wrong in a database, or nothing when each part of it can be read.
fn damage(db: &Connection) -> rusqlite::Result<Option<String>> {
  match db.query_row("pragma quick_check(1)", [], |r| r.get::<_, String>(0)) {
    Ok(said) => Ok((said != "ok").then_some(said)),
    Err(why) if matches!(why.sqlite_error_code(), Some(ErrorCode::DatabaseCorrupt | ErrorCode::NotADatabase)) => Ok(Some(why.to_string())),
    Err(why) => Err(why),
  }
}

fn synced(path: &Path) -> io::Result<()> {
  fs::File::open(path)?.sync_all()
}

/// Reads a spare whole and gives it its name, or says what is wrong in it. More than [`MOST`] do not stay.
fn proven(spare: &Spare) -> Result<Option<String>> {
  let (new, folder) = (new(&spare.log), folder(&spare.log));
  let at = |why: io::Error| Fault(format!("{}: {why}", folder.display()));
  let db = Connection::open(&new)?;
  if let Some(why) = damage(&db)? {
    return Ok(Some(why));
  }
  // In this mode it is one file, with nothing beside it.
  db.execute_batch("pragma journal_mode = delete")?;
  db.close().map_err(|(_, why)| why)?;
  synced(&new).and_then(|()| fs::rename(&new, folder.join(spare.at.to_string()))).and_then(|()| synced(&folder)).map_err(at)?;
  for (_, old) in all(&spare.log).into_iter().skip(MOST) {
    fs::remove_file(old).map_err(at)?;
  }
  Ok(None)
}

pub(crate) fn prove(spare: &Spare) -> Result<()> {
  match proven(spare) {
    Ok(Some(why)) => Err(Fault(format!("{} is damaged: {why}. The next start goes on from its last spare", spare.log.display()))),
    // What else can go wrong is of the spare alone, and the next one comes in its turn.
    _ => Ok(()),
  }
}

/// Says that the log may be damaged, so the next [`doubted`] reads it whole. It gives false when no spare stands, or when it was said.
pub(crate) fn doubt(log: &Path) -> bool {
  !all(log).is_empty() && fs::OpenOptions::new().write(true).create_new(true).open(new(log)).is_ok()
}

/// What is wrong in the log, when something said that it may be damaged. It is not read whole at each start, since that takes seconds.
pub(crate) fn doubted(log: &Path) -> Result<Option<String>> {
  let new = new(log);
  if !new.exists() {
    return Ok(None);
  }
  if let Some(why) = damage(&Connection::open(log)?)? {
    return Ok(Some(format!("is damaged: {why}")));
  }
  fs::remove_file(&new).map_err(|why| Fault(format!("{}: {why}", new.display())))?;
  Ok(None)
}

/// Puts the newest spare that is whole in the place of the log, and sets aside what stood there. The new log says so itself, in the
/// transaction that brings it back.
pub(crate) fn back(log: &Path, what: &str) -> Result<()> {
  let folder = folder(log);
  let at = |why: io::Error| Fault(format!("{}: {why}", log.display()));
  let new = folder.join("back");
  for (time, spare) in all(log) {
    copied(&beside(&spare, "-journal"), &beside(&new, "-journal")).and_then(|()| copied(&spare, &new)).map_err(at)?;
    let mut db = Connection::open(&new)?;
    if damage(&db)?.is_some() {
      continue;
    }
    told(&mut db, log, (what, time))?;
    db.close().map_err(|(_, why)| why)?;
    // The last writes go after the log that they belong to: beside another log, SQLite would write them into it.
    for old in ["", "-wal", "-shm"].map(|end| beside(log, end)).iter().filter(|old| old.exists()) {
      aside(old).map_err(at)?;
    }
    fs::rename(&new, log).and_then(|()| synced(log.parent().unwrap_or(log))).map_err(at)?;
    return Ok(());
  }
  Err(tables::refused(log, what))
}

/// Keeps in a log that comes back what it lost, and lets each number in it go on far after those that were lost.
fn told(db: &mut Connection, log: &Path, (what, time): (&str, i64)) -> Result<()> {
  let to = db.transaction()?;
  let time: String = to.query_row("select datetime(?, 'unixepoch', 'localtime')", [time], |r| r.get(0))?;
  let text = format!(
    "The log of this session, {path}, {what}. So furb went on from its spare of {time}, and this session holds nothing that came after it. What stood in the place of the log has the name {path}.aside<n> now. What people said since {time} stands at the end of {words}, and what ran since then in {jobs}. Read these and the folder of work. Do what people asked for after {time} and what is not done, and tell them what was lost.",
    path = log.display(), words = log.with_file_name("words.jsonl").display(), jobs = log.with_file_name("jobs").display(),
  );
  to.execute("insert or replace into long values('back', ?)", [text])?;
  to.execute(
    "insert into log(n, agent, row, cause, at, kind, said, undone)
     select (select coalesce(max(n), 0) from log) + ?1 + row_number() over (order by name), name, max(created, coalesce((select max(row) from log where agent = name), 0)) + ?1, 0,
       coalesce((select max(at) from log where agent = name), (select max(at) from log where agent = parent and row <= created), 0.0), 'message', json_array('message', '@furb', '', '', ?2), ?2
     from agent where base != ''",
    (GAP, format!("this session went on from the spare of {time} of its log")),
  )?;
  Ok(to.commit()?)
}
