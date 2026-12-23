//! The log as people look at it. The view `shown` gives a row as the JSON that a client reads, so no other code builds one.

use crate::{Out, Result, calls, memory};
use rusqlite::{Connection, OptionalExtension as _, Params, params};
use serde_json::Value;
use std::path::Path;

/// Once an answer holds so many bytes it takes no more rows. The rest comes with the next one.
const PART: i64 = 4 << 20;

pub(crate) fn entries(db: &Connection, after: i64, most: i64, Out { also, to }: Out) -> Result<i64> {
  let mut ask = db.prepare_cached(r#"select row, '{"entry":{' || ?3 || entry || '}' || char(10) from shown where row > ?1 order by row limit ?2"#)?;
  let (mut rows, mut last) = (ask.query(params![after, most, also])?, after);
  while i64::try_from(to.len()).is_ok_and(|long| long < PART) && let Some(row) = rows.next()? {
    last = row.get(0)?;
    to.extend_from_slice(row.get_ref(1)?.as_bytes().map_err(rusqlite::Error::from)?);
  }
  Ok(last)
}

pub(crate) fn older(db: &Connection, (from, before): (i64, i64), most: i64, Out { also, to }: Out) -> Result<()> {
  let ask = "select string_agg('{' || ?4 || entry, ',' order by row) from (select row, entry, sum(octet_length(entry)) over (order by row desc) - octet_length(entry) as past from (select * from shown where row >= ?1 and row < ?2 order by row desc limit ?3)) where past < ?5";
  put(db, ask, params![from, before, most, also, PART], to)
}

pub(crate) fn open_entries(db: &Connection, Out { also, to }: Out) -> Result<()> {
  put(db, "select string_agg('{' || ?1 || entry, ',' order by row) from shown where row in (select row from call)", [also], to)
}

/// Write the one text that a question gives, when it gives one.
fn put(db: &Connection, ask: &str, words: impl Params, to: &mut Vec<u8>) -> Result<()> {
  db.prepare_cached(ask)?.query_row(words, |row| {
    to.extend_from_slice(row.get_ref(0)?.as_bytes_or_null()?.unwrap_or_default());
    Ok(())
  })?;
  Ok(())
}

/// An ask that the agent asks itself has the name of its call, which stands right before it or a few steps earlier.
pub(crate) fn heard(db: &Connection, name: &str) -> Result<Option<(String, String)>> {
  let mut ask = db.prepare_cached("select json_extract(said, '$[3]'), coalesce(json_extract(said, '$[5]'), '') from entry where kind = 'ask' and cause = 0 and row >= ?1 and json_extract(said, '$[1]') = ?2 limit 1")?;
  Ok(ask.query_row(params![calls::row(name).unwrap_or(0), name], |r| Ok((r.get(0)?, r.get(1)?))).optional()?)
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

pub(crate) fn works(db: &Connection) -> Result<String> {
  let mut ask = db.prepare_cached("
    select json_object(
      'model', coalesce(
        (select json_extract(said, '$[2]') from entry where kind = 'reply' order by row desc limit 1),
        (select json_extract(said, '$[2]') from entry where kind = 'created' order by row desc limit 1)),
      'used', coalesce(json_extract(last, '$[1]'), 0), 'window', json_extract(last, '$[2].window'))
    from (select (select json_extract(said, '$[2]') from entry where kind = 'done' and json_extract(said, '$[1]') like 'reply%'
      and json_type(said, '$[2]') = 'array' order by row desc limit 1) as last)")?;
  Ok(ask.query_row([], |r| r.get(0))?)
}

pub(crate) fn about(db: &Connection) -> Result<Value> {
  let beside = db.path().map_or(0, |log| memory::size(Path::new(log)));
  let mut ask = db.prepare_cached("
    select json_object('source', nullif(source, ''), 'by', json_extract(first, '$[3].by'), 'ended', json(iif(ended, 'true', 'false')), 'at', (select max(at) from log), 'open', (select count(*) from call),
      'size', ?1 + (select page_count * page_size from pragma_page_count, pragma_page_size)) from life")?;
  Ok(serde_json::from_str(&ask.query_row([i64::try_from(beside).unwrap_or(i64::MAX)], |r| r.get::<_, String>(0))?)?)
}

pub(crate) fn cost(db: &Connection) -> Result<String> {
  let mut ask = db.prepare_cached("
    select model || ', ' || replies || ' replies: ' || printf('%,d', read) || ' tokens read from the cache, ' || printf('%,d', written) || ' written to it, ' || printf('%,d', new)
      || ' read beside it, ' || printf('%,d', out) || ' put out. ' || cast(round(100.0 * read / max(read + written + new, 1)) as integer) || '% of the input came from the cache.' from spent order by model")?;
  let lines = ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<Vec<String>>>()?;
  Ok(if lines.is_empty() { "no model answered yet".to_owned() } else { lines.join("\n") })
}
