//! The log as people look at it.

use crate::{Entry, Result, calls};
use rusqlite::{Connection, OptionalExtension as _, Params, Row};
use serde_json::{Value, value::RawValue};

pub(crate) fn entries(db: &Connection, after: i64, most: i64) -> Result<Vec<Entry>> {
  list(db, "where row > ? order by row limit ?", [after, most])
}

pub(crate) fn older(db: &Connection, before: i64, most: i64) -> Result<Vec<Entry>> {
  list(db, "where row in (select row from log where row < ? order by row desc limit ?) order by row", [before, most])
}

pub(crate) fn open_entries(db: &Connection) -> Result<Vec<Entry>> {
  list(db, "where row in (select row from call) order by row", [])
}

/// An ask that the agent asks itself has the name of its call, which stands right before it or a few steps earlier.
pub(crate) fn heard(db: &Connection, name: &str) -> Result<Option<(String, String)>> {
  let mut ask = db.prepare_cached("select json_extract(said, '$[3]'), coalesce(json_extract(said, '$[5]'), '') from entry where kind = 'ask' and cause = 0 and row >= ?1 and json_extract(said, '$[1]') = ?2 limit 1")?;
  Ok(ask.query_row(rusqlite::params![calls::row(name).unwrap_or(0), name], |r| Ok((r.get(0)?, r.get(1)?))).optional()?)
}

pub(crate) fn since(db: &Connection) -> Result<Vec<(i64, String)>> {
  let mut ask = db.prepare_cached("select row, said from entry where undone is null and kind in ('ask', 'message', 'command', 'answered', 'done', 'bash', 'write', 'answer') and row > coalesce((select max(row) from log where kind = 'reply' and cause > 0), 0) order by row")?;
  Ok(ask.query_map([], |r| Ok((r.get(0)?, r.get(1)?)))?.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn commands(db: &Connection) -> Result<Option<String>> {
  Ok(db.query_row("select json_extract(said, '$[2]') from entry where kind = 'commands' and cause > 0 order by row desc limit 1", [], |r| r.get(0)).optional()?)
}

pub(crate) fn settings(db: &Connection) -> Result<Vec<String>> {
  let mut ask = db.prepare_cached("select said from entry where kind = 'set' and cause = 0 and undone is null order by row")?;
  Ok(ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn works(db: &Connection) -> Result<Value> {
  let word = |kind: &str| format!("(select json_extract(said, '$[2]') from entry where kind = '{kind}' order by row desc limit 1)");
  let last = "(select json_extract(said, '$[2]') from entry where kind = 'done' and json_extract(said, '$[1]') like 'reply%' and json_type(said, '$[2]') = 'array' order by row desc limit 1)";
  let mut ask = db.prepare_cached(&format!("select json_object('model', coalesce({}, {}), 'used', coalesce(json_extract(last, '$[1]'), 0), 'window', json_extract(last, '$[2].window')) from (select {last} as last)", word("reply"), word("created")))?;
  Ok(serde_json::from_str(&ask.query_row([], |r| r.get::<_, String>(0))?)?)
}

pub(crate) fn about(db: &Connection) -> Result<Value> {
  let mut ask = db.prepare_cached("
    select json_object('source', nullif(source, ''), 'by', json_extract(first, '$[3].by'), 'ended', json(iif(ended, 'true', 'false')), 'at', (select max(at) from log), 'open', (select count(*) from call),
      'size', (select page_count * page_size from pragma_page_count, pragma_page_size)) from life")?;
  Ok(serde_json::from_str(&ask.query_row([], |r| r.get::<_, String>(0))?)?)
}

pub(crate) fn cost(db: &Connection) -> Result<String> {
  let mut ask = db.prepare_cached("
    select model || ', ' || replies || ' replies: ' || printf('%,d', read) || ' tokens read from the cache, ' || printf('%,d', written) || ' written to it, ' || printf('%,d', new)
      || ' read beside it, ' || printf('%,d', out) || ' put out. ' || cast(round(100.0 * read / max(read + written + new, 1)) as integer) || '% of the input came from the cache.' from spent order by model")?;
  let lines = ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<Vec<String>>>()?;
  Ok(if lines.is_empty() { "no model answered yet".to_owned() } else { lines.join("\n") })
}

fn list(db: &Connection, which: &str, words: impl Params) -> Result<Vec<Entry>> {
  let mut ask = db.prepare_cached(&format!("select row, cause, at, undone, said from entry {which}"))?;
  let got = ask.query_map(words, entry)?;
  got.map(|one| {
    let (mut entry, said) = one?;
    entry.said = RawValue::from_string(said)?;
    Ok(entry)
  }).collect()
}

fn entry(row: &Row) -> rusqlite::Result<(Entry, String)> {
  Ok((Entry { row: row.get(0)?, cause: row.get(1)?, at: row.get(2)?, undone: row.get(3)?, said: RawValue::NULL.to_owned() }, row.get(4)?))
}
