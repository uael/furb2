//! The people of a session, in rows of no agent.

use crate::{Result, events::{Line, put}, tables::beside};
use rusqlite::{Connection, OptionalExtension as _};
use std::path::Path;

pub(crate) fn who(key: &str) -> Option<&str> {
  key.split(' ').next().filter(|who| who.starts_with('@'))
}

pub(crate) fn note(db: &mut Connection, at: f64, key: Option<&str>, said: &str) -> Result<(i64, i64)> {
  let to = db.transaction()?;
  let (row, at) = to.query_row("select coalesce(max(row), 0) + 1, max(?, coalesce(max(at), 0)) from log where agent = ''", [at], |r| Ok((r.get(0)?, r.get(1)?)))?;
  put(&to, &Line { agent: "", row, cause: 0, at, key, said, undone: None, asked_at: None })?;
  let n = to.last_insert_rowid();
  to.commit()?;
  Ok((n, row))
}

pub(crate) fn people(db: &Connection) -> Result<(Vec<String>, f64)> {
  let mut ask = db.prepare("select said from entry where agent = '' order by row")?;
  let got = ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<_>>()?;
  Ok((got, db.query_row("select coalesce((select at from log order by n desc limit 1), 0.0)", [], |r| r.get(0))?))
}

pub(crate) fn unfinished(db: &Connection, who: &str) -> Result<Vec<(String, String, String)>> {
  let ended = "select 1 from entry as done where done.agent = log.agent and done.row > log.row and done.kind = iif(log.kind = 'command', 'say', 'answer') and json_extract(done.said, iif(log.kind = 'command', '$[1]', '$[2]')) = log.kind || log.row";
  let mut ask = db.prepare(&format!("select log.agent, log.kind || log.row, entry.said from log join entry on entry.n = log.n where log.kind in ('command', 'ask') and log.cause = 0 and log.undone is null and log.key glob ? || ' *' and not exists ({ended})"))?;
  let got = ask.query_map([who], |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn right(path: &Path, who: &str) -> Result<Option<String>> {
  let got: Option<String> = beside(path)?.query_row("select json_extract(said, '$[2]') from entry where agent = '' and kind = 'right' and json_extract(said, '$[1]') = ? order by row desc limit 1", [who], |r| r.get(0)).optional()?;
  Ok(got.filter(|may| may != "nothing"))
}
