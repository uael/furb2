//! The saved memory of an agent, in the file `pages` beside its log.
//!
//! It is a file of its own, since it is written on another thread than the log: the thread that serves an agent never waits for it. It holds
//! the memory as it is, byte for byte, so a sandbox maps it.
//!
//! The file is never changed in place: a save changes a clone and puts that in its place. So who maps the file, and an agent that shares it,
//! sees no change.

use crate::{Fault, Memory, PAGE, Past, Result, life::{holds, past}};
use furb_machine::files::{FRONT, Kept, Kind, front, kept, there};
use rusqlite::{Connection, OpenFlags, params};
use std::{fs::{self, OpenOptions}, io::{self, ErrorKind}, os::unix::fs::FileExt as _, path::Path};

const PAGES: Kind = Kind { name: "pages", version: 1 };

pub(crate) fn save(memory: &Memory, log: &Path) -> Result<()> {
  let (path, new) = (log.with_file_name("pages"), log.with_file_name("pages.new"));
  gone(&new)?;
  if memory.places.len() * PAGE < memory.size {
    // When the file is gone, the other pages went with it. Who saves hears so, and gives all of them the next time.
    fs::copy(&path, &new).map_err(Fault::at(&path))?;
  }
  put(memory, &new).and_then(|()| fs::rename(&new, &path)).map_err(Fault::at(&new))
}

fn put(memory: &Memory, new: &Path) -> io::Result<()> {
  let file = OpenOptions::new().write(true).create(true).truncate(false).open(new)?;
  file.set_len((FRONT + memory.size) as u64)?;
  let note = format!("{} {} {} {:x}.{:x}", memory.row, memory.at.to_bits(), memory.by, memory.sum[0], memory.sum[1]);
  file.write_all_at(&front(PAGES, &note, memory.size), 0)?;
  let mut rest: &[u8] = &memory.bytes;
  for run in memory.places.chunk_by(|one, next| one + 1 == *next) {
    let (Some(first), Some(bytes)) = (run.first(), rest.split_off(..run.len() * PAGE)) else { return Err(ErrorKind::UnexpectedEof.into()) };
    file.write_all_at(bytes, (FRONT + first * PAGE) as u64)?;
  }
  // It waits for no disk: after a loss of power its sum tells what is not whole, and its agent plays the past. A sync of each save held up
  // those of the logs, on which every command and answer waits.
  Ok(())
}

/// A link to a log for one long read. Each long text lies at another place of the file: 950 MB of them took 137 s by reads of 4 KB, and 14 s through a map.
pub(crate) fn reads(log: &Path) -> Result<Connection> {
  let db = Connection::open_with_flags(log, OpenFlags::SQLITE_OPEN_READ_ONLY)?;
  db.pragma_update(None, "mmap_size", i64::MAX)?;
  Ok(db)
}

pub(crate) fn load(log: &Path, by: &str, before: Option<i64>) -> Result<(Option<Kept>, Vec<Past>)> {
  let db = reads(log)?;
  let path = log.with_file_name("pages");
  let mut found = kept(&path, PAGES).map_err(Fault::at(&path))?.and_then(|file| Some((step(file.note(), by)?, file)));
  if let Some(((row, at), _)) = found {
    // An older log can have been put back, a copy can end before the step that its source saved, and the agent can have left that moment.
    let stands = db.prepare("select 1 from log where row = ? and at = ?")?.exists(params![row, at])?;
    if !stands || !holds(&db, before, row)? {
      found = None;
    }
  }
  let after = found.as_ref().map_or(0, |((row, _), _)| *row);
  Ok((found.map(|(_, file)| file), past(&db, after, before)?))
}

/// The row and the time of the step after which it was saved, when this interpreter can go on from it.
fn step(note: &str, by: &str) -> Option<(i64, f64)> {
  let mut words = note.split(' ');
  let (row, at) = (words.next()?.parse().ok()?, words.next()?.parse().ok()?);
  (words.next() == Some(by)).then_some((row, f64::from_bits(at)))
}

pub(crate) fn copy(log: &Path, to: &Path) -> Result<()> {
  remove(to)?;
  let from = log.with_file_name("pages");
  match fs::hard_link(&from, to.with_file_name("pages")) {
    // A disk that has no links gives nothing.
    Err(why) if !matches!(why.kind(), ErrorKind::NotFound | ErrorKind::Unsupported) => Err(Fault::at(&from)(why)),
    _ => Ok(()),
  }
}

pub(crate) fn remove(log: &Path) -> Result<()> {
  // The session keeps it beside the memory, of which it says nothing any more.
  gone(&log.with_file_name("prints"))?;
  gone(&log.with_file_name("pages"))?;
  gone(&log.with_file_name("pages.new"))
}

pub(crate) fn gone(path: &Path) -> Result<()> { there(fs::remove_file(path)).map(drop).map_err(Fault::at(path)) }

/// How much the file takes beside this log.
pub(crate) fn size(log: &Path) -> u64 {
  fs::metadata(log.with_file_name("pages")).map_or(0, |of| of.len())
}
