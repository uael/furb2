//! The log as people look at it.

use crate::Result;
use rusqlite::{Connection, OptionalExtension as _, Params, Row, params};
use serde::Serialize;

/// A row, but what it says.
#[derive(Serialize)]
struct Fact<'a> {
  n: i64,
  mind: &'a str,
  row: i64,
  cause: i64,
  at: f64,
  cut: Option<&'a str>,
}

/// The columns that `fact` reads, for those rows.
macro_rules! rows {
  ($which:literal) => { concat!("select n, mind, row, cause, at, cut, said from fact ", $which) };
}

pub(crate) fn facts(db: &Connection, after: i64, most: i64, to: &mut Vec<u8>) -> Result<i64> {
  let mut ask = db.prepare_cached(rows!("where n > ? order by n limit ?"))?;
  let (mut rows, mut last) = (ask.query(params![after, most])?, after);
  while let Some(row) = rows.next()? {
    to.extend_from_slice(b"{\"fact\":");
    last = fact(row, to)?;
    to.extend_from_slice(b"}\n");
  }
  Ok(last)
}

pub(crate) fn older(db: &Connection, before: i64, most: i64, to: &mut Vec<u8>) -> Result<()> {
  list(db, "older", rows!("where n in (select n from log where n < ? order by n desc limit ?) order by n"), (params![before, most], to))
}

pub(crate) fn open_facts(db: &Connection, to: &mut Vec<u8>) -> Result<()> {
  list(db, "open", rows!("where n in (select log.n from act join log on log.mind = act.mind and log.row = act.row) order by n"), ([], to))
}

pub(crate) fn heard(db: &Connection, mind: &str, key: &str, name: &str) -> Result<Option<String>> {
  let row = name.strip_prefix("prompt").and_then(|row| row.parse::<i64>().ok());
  let mut ask = db.prepare_cached("select json_extract(fact.said, '$[3]') from log join fact on fact.n = log.n where log.mind = ?1 and log.kind = 'prompt' and log.cause = 0 and (log.key = ?2 or log.row = ?3) limit 1")?;
  Ok(ask.query_row(params![mind, key, row], |r| r.get(0)).optional()?.flatten())
}

pub(crate) fn since(db: &Connection, mind: &str) -> Result<Vec<(i64, String)>> {
  let mut ask = db.prepare_cached("select row, said from fact where mind = ?1 and cut is null and kind in ('prompt', 'say', 'command', 'answer', 'done', 'bash', 'write', 'close') and row > coalesce((select max(row) from log where mind = ?1 and kind = 'reply' and cause > 0), 0) order by row")?;
  let got = ask.query_map([mind], |r| Ok((r.get(0)?, r.get(1)?)))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn head(db: &Connection) -> Result<i64> {
  Ok(db.prepare_cached("select coalesce(max(n), 0) from log")?.query_row([], |r| r.get(0))?)
}

pub(crate) fn waits(db: &Connection) -> Result<Vec<(String, String)>> {
  pairs(db, "select mind, said from waits order by mind")
}

pub(crate) fn commands(db: &Connection) -> Result<Vec<(String, String)>> {
  pairs(db, "select mind, json_extract(said, '$[2]') from fact where n in (select max(n) from log where kind = 'commands' and cause > 0 group by mind) order by mind")
}

pub(crate) fn settings(db: &Connection) -> Result<Vec<(String, String)>> {
  pairs(db, "select mind, said from fact where kind = 'set' and cause = 0 and cut is null order by n")
}

pub(crate) fn works(db: &Connection, mind: &str) -> Result<String> {
  let mut ask = db.prepare_cached("
    select json_object(
      'model', coalesce(
        (select json_extract(said, '$[2]') from fact where mind = ?1 and kind = 'reply' order by row desc limit 1),
        (select json_extract(said, '$[2]') from fact where mind = ?1 and kind = 'born' order by row desc limit 1)),
      'used', coalesce(json_extract(last, '$[1]'), 0), 'window', json_extract(last, '$[2].window'))
    from (select (select json_extract(said, '$[2]') from fact where mind = ?1 and kind = 'done' and json_extract(said, '$[1]') like 'reply%'
      and json_type(said, '$[2]') = 'array' order by row desc limit 1) as last)")?;
  Ok(ask.query_row([mind], |r| r.get(0))?)
}

pub(crate) fn cost(db: &Connection) -> Result<String> {
  let mut ask = db.prepare_cached("
    select mind || ' on ' || model || ', ' || replies || ' replies: ' || printf('%,d', read) || ' tokens read from the cache, ' || printf('%,d', written) || ' written to it, ' || printf('%,d', new)
      || ' read beside it, ' || printf('%,d', out) || ' put out. ' || cast(round(100.0 * read / max(read + written + new, 1)) as integer) || '% of the input came from the cache.' from spent order by mind, model")?;
  let lines = ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<Vec<String>>>()?;
  Ok(if lines.is_empty() { "no model answered yet".to_owned() } else { lines.join("\n") })
}

/// Write the rows of a question as one line, under this name.
fn list(db: &Connection, name: &str, ask: &str, (words, to): (impl Params, &mut Vec<u8>)) -> Result<()> {
  let mut ask = db.prepare_cached(ask)?;
  let (mut rows, mut between) = (ask.query(words)?, "");
  to.extend([r#"{""#, name, r#"":["#].into_iter().flat_map(str::bytes));
  while let Some(row) = rows.next()? {
    to.extend_from_slice(between.as_bytes());
    fact(row, to)?;
    between = ",";
  }
  to.extend_from_slice(b"]}\n");
  Ok(())
}

fn pairs(db: &Connection, ask: &str) -> Result<Vec<(String, String)>> {
  let mut ask = db.prepare_cached(ask)?;
  let got = ask.query_map([], |r| Ok((r.get(0)?, r.get(1)?)))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}

/// Write a row as JSON, straight from the page of the store, and give its number. What it says is JSON already, so it goes as it stands.
fn fact(row: &Row, to: &mut Vec<u8>) -> Result<i64> {
  let text = |at| Ok::<_, rusqlite::Error>(row.get_ref(at)?.as_str_or_null()?);
  let n = row.get(0)?;
  let fact = Fact { n, mind: text(1)?.unwrap_or_default(), row: row.get(2)?, cause: row.get(3)?, at: row.get(4)?, cut: text(5)? };
  serde_json::to_writer(&mut *to, &fact)?;
  to.pop();
  to.extend_from_slice(b",\"said\":");
  to.extend_from_slice(text(6)?.unwrap_or("null").as_bytes());
  to.push(b'}');
  Ok(n)
}
