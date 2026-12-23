//! The log as people look at it.

use crate::{Entry, Result, people::who, tables::beside};
use rusqlite::{Connection, OptionalExtension as _, Params, Row, params};
use serde_json::value::RawValue;
use std::path::Path;

pub(crate) fn entries(db: &Connection, after: i64, most: i64) -> Result<Vec<Entry>> {
  list(db, "where n > ? order by n limit ?", params![after, most])
}

pub(crate) fn older(db: &Connection, before: i64, most: i64) -> Result<Vec<Entry>> {
  list(db, "where n in (select n from log where n < ? order by n desc limit ?) order by n", params![before, most])
}

pub(crate) fn open_entries(db: &Connection) -> Result<Vec<Entry>> {
  list(db, "where n in (select log.n from call join log on log.agent = call.agent and log.row = call.row) order by n", [])
}

pub(crate) fn heard(db: &Connection, agent: &str, key: &str, name: &str) -> Result<Option<String>> {
  let row = name.strip_prefix("ask").and_then(|row| row.parse::<i64>().ok());
  let mut ask = db.prepare_cached("select json_extract(entry.said, '$[3]') from log join entry on entry.n = log.n where log.agent = ?1 and log.kind = 'ask' and log.cause = 0 and (log.key = ?2 or log.row = ?3) limit 1")?;
  Ok(ask.query_row(params![agent, key, row], |r| r.get(0)).optional()?.flatten())
}

pub(crate) fn since(db: &Connection, agent: &str) -> Result<Vec<(i64, String)>> {
  let mut ask = db.prepare_cached("select row, said from entry where agent = ?1 and undone is null and kind in ('ask', 'message', 'command', 'answered', 'done', 'bash', 'write', 'answer') and row > coalesce((select max(row) from log where agent = ?1 and kind = 'reply' and cause > 0), 0) order by row")?;
  let got = ask.query_map([agent], |r| Ok((r.get(0)?, r.get(1)?)))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn head(db: &Connection) -> Result<i64> {
  Ok(db.prepare_cached("select coalesce(max(n), 0) from log")?.query_row([], |r| r.get(0))?)
}

pub(crate) fn waits(db: &Connection) -> Result<Vec<(String, String)>> {
  pairs(db, "select agent, said from waits order by agent")
}

pub(crate) fn commands(db: &Connection) -> Result<Vec<(String, String)>> {
  pairs(db, "select agent, json_extract(said, '$[2]') from entry where n in (select max(n) from log where kind = 'commands' and cause > 0 group by agent) order by agent")
}

pub(crate) fn settings(db: &Connection) -> Result<Vec<(String, String)>> {
  pairs(db, "select agent, said from entry where kind = 'set' and cause = 0 and undone is null order by n")
}

pub(crate) fn works(db: &Connection, agent: &str) -> Result<String> {
  let word = |kind: &str| format!("(select json_extract(said, '$[2]') from entry where agent = ?1 and kind = '{kind}' order by row desc limit 1)");
  let last = "(select json_extract(said, '$[2]') from entry where agent = ?1 and kind = 'done' and json_extract(said, '$[1]') like 'reply%' and json_type(said, '$[2]') = 'array' order by row desc limit 1)";
  let mut ask = db.prepare_cached(&format!("select json_object('model', coalesce({}, {}), 'used', coalesce(json_extract(last, '$[1]'), 0), 'window', json_extract(last, '$[2].window')) from (select {last} as last)", word("reply"), word("created")))?;
  Ok(ask.query_row([agent], |r| r.get(0))?)
}

pub(crate) fn cost(db: &Connection) -> Result<String> {
  let mut ask = db.prepare_cached("
    select agent || ' on ' || model || ', ' || replies || ' replies: ' || printf('%,d', read) || ' tokens read from the cache, ' || printf('%,d', written) || ' written to it, ' || printf('%,d', new)
      || ' read beside it, ' || printf('%,d', out) || ' put out. ' || cast(round(100.0 * read / max(read + written + new, 1)) as integer) || '% of the input came from the cache.' from spent order by agent, model")?;
  let lines = ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<Vec<String>>>()?;
  Ok(if lines.is_empty() { "no model answered yet".to_owned() } else { lines.join("\n") })
}

pub(crate) fn glance(path: &Path) -> Result<(f64, String)> {
  let first = "select json_extract(said, iif(kind = 'message', '$[4]', '$[3]')) from entry where agent = 'main' and kind in ('message', 'ask') and cause = 0 order by n limit 1";
  Ok(beside(path)?.query_row(&format!("select coalesce((select at from log order by n desc limit 1), 0.0), coalesce(({first}), '')"), [], |r| Ok((r.get(0)?, r.get(1)?)))?)
}

fn list(db: &Connection, which: &str, words: impl Params) -> Result<Vec<Entry>> {
  let mut ask = db.prepare_cached(&format!("select n, agent, row, cause, at, undone, said, (select key from log where log.n = entry.n) from entry {which}"))?;
  let got = ask.query_map(words, entry)?;
  got.map(|one| {
    let (mut entry, said) = one?;
    entry.said = RawValue::from_string(said)?;
    Ok(entry)
  }).collect()
}

fn pairs(db: &Connection, ask: &str) -> Result<Vec<(String, String)>> {
  let mut ask = db.prepare_cached(ask)?;
  let got = ask.query_map([], |r| Ok((r.get(0)?, r.get(1)?)))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}

fn entry(row: &Row) -> rusqlite::Result<(Entry, String)> {
  let said: String = row.get(6)?;
  let key: Option<String> = row.get(7)?;
  let entry = Entry { n: row.get(0)?, agent: row.get(1)?, row: row.get(2)?, cause: row.get(3)?, at: row.get(4)?, undone: row.get(5)?, said: RawValue::NULL.to_owned(), who: key.as_deref().and_then(who).map(str::to_owned) };
  Ok((entry, said))
}
