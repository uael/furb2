//! begins: what a start asks of a log, and the file beside the log that holds it while nothing changes there.
use crate::{Begins, Log, Result, calls, entries, events, life, spares::beside, tables};
use furb_machine::{Fault, files};
use std::{fs, os::unix::fs::MetadataExt as _, path::Path};

/// The file. When one of the questions gives something else than before, it takes the next number, since an agent that ended would tell the old answer for ever.
const FILE: &str = "begins1.json";

/// What tells two states of a file apart.
type Mark = Option<(i64, i64, u64, u64)>;

/// The log and its last commits.
fn marks(log: &Path) -> [Mark; 2] {
  [log.to_owned(), beside(log, "-wal")].map(|path| fs::metadata(path).ok().map(|one| (one.ctime(), one.ctime_nsec(), one.size(), one.ino())))
}

fn kept(log: &Path) -> Option<Begins> {
  let (was, begins) = serde_json::from_slice::<([Mark; 2], Begins)>(&fs::read(log.with_file_name(FILE)).ok()?).ok()?;
  (was == marks(log)).then_some(begins)
}

pub(crate) fn begins(path: &Path) -> Result<(Log, Begins)> {
  if let Some(begins) = kept(path) {
    return Ok((tables::closed(path), begins));
  }
  let log = tables::open(path)?;
  let begins = asks(&log)?;
  Ok((log, begins))
}

fn asks(log: &Log) -> Result<Begins> {
  let db = log.db()?;
  let life = life::life(db)?;
  Ok(Begins {
    last: events::last(db)?, called: entries::called(db, i64::MAX)?, names: entries::names(db)?, works: entries::works(db)?, settings: entries::settings(db)?,
    rests: life::rests(db)?, returned: life::returned(db)?, open_calls: calls::open_calls(db)?, about: entries::about(db)?,
    first: life.born.map_or(Ok(None), |born| entries::first(db, born))?, people: if life.ended { events::people(db)? } else { <_>::default() }, life,
  })
}

pub(crate) fn leaves(log: &Log) -> Result<()> {
  if kept(&log.path).is_some() {
    return Ok(());
  }
  let was = marks(&log.path);
  let text = serde_json::to_vec(&(was, asks(log)?))?;
  // Another process may commit meanwhile, and the answers can be older than that.
  if was != marks(&log.path) {
    return Ok(());
  }
  let path = log.path.with_file_name(FILE);
  files::lays(&path, &text).map_err(Fault::at(&path))
}
