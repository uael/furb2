//! The people of a session, in rows of no mind.

use crate::{Result, events::{Line, put}, tables::beside};
use rusqlite::{Connection, OptionalExtension as _, params};
use std::path::Path;

pub(crate) fn who(key: &str) -> Option<&str> {
  key.split(' ').next().filter(|who| who.starts_with('@'))
}

pub(crate) fn note(db: &mut Connection, at: f64, key: Option<&str>, said: &str) -> Result<(i64, i64)> {
  let to = db.transaction()?;
  let (row, at) = to.query_row("select coalesce(max(row), 0) + 1, max(?, coalesce(max(at), 0)) from log where mind = ''", [at], |r| Ok((r.get(0)?, r.get(1)?)))?;
  put(&to, &Line { mind: "", row, cause: 0, at, key, said, cut: None })?;
  let n = to.last_insert_rowid();
  to.commit()?;
  Ok((n, row))
}

pub(crate) fn people(db: &Connection) -> Result<(Vec<String>, f64)> {
  let mut ask = db.prepare("select said from fact where mind = '' order by row")?;
  let got = ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<_>>()?;
  Ok((got, db.query_row("select coalesce((select at from log order by n desc limit 1), 0.0)", [], |r| r.get(0))?))
}

pub(crate) fn asked_by(db: &Connection, mind: &str, row: i64) -> Result<Option<(String, String)>> {
  let mut ask = db.prepare_cached("select log.key, fact.said from log join fact on fact.n = log.n where log.mind = ? and log.row = ? and log.kind = 'prompt' and log.cause = 0 and log.key is not null")?;
  let got: Option<(String, String)> = ask.query_row(params![mind, row], |r| Ok((r.get(0)?, r.get(1)?))).optional()?;
  Ok(got.and_then(|(key, said)| Some((who(&key)?.to_owned(), said))))
}

pub(crate) fn commanded(db: &Connection, who: &str) -> Result<Vec<(String, String)>> {
  let mut ask = db.prepare("select mind, 'command' || row from fact as one where kind = 'command' and cause = 0 and cut is null and json_extract(said, '$[1]') = ? and not exists (select 1 from fact where mind = one.mind and row > one.row and kind = 'tell' and json_extract(said, '$[1]') = 'command' || one.row)")?;
  let got = ask.query_map([who], |r| Ok((r.get(0)?, r.get(1)?)))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn right(path: &Path, who: &str) -> Result<Option<String>> {
  let got: Option<String> = beside(path)?.query_row("select json_extract(said, '$[2]') from fact where mind = '' and kind = 'right' and json_extract(said, '$[1]') = ? order by row desc limit 1", [who], |r| r.get(0)).optional()?;
  Ok(got.filter(|may| may != "nothing"))
}
