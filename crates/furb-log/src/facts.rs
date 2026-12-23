//! The log as people look at it.

use crate::{Fact, Result};
use rusqlite::{Connection, OptionalExtension as _, Params, Row, params};
use serde_json::value::RawValue;

/// What the replies of a row of `spent` cost, as SQL.
const PRICE: &str = "iif(priced, printf(iif(usd < 0.01, ' $%.4f', ' $%.2f'), usd) || ' at list price' || iif(plan = 0, '', iif(plan = priced, ', on a subscription', ', of which ' || plan || ' replies on a subscription')) || iif(priced < replies, ', and ' || (replies - priced) || ' replies told no price', ''), ' No price is known') || '.'";

pub(crate) fn facts(db: &Connection, after: i64, most: i64) -> Result<Vec<Fact>> {
  list(db, "where n > ? order by n limit ?", params![after, most])
}

pub(crate) fn older(db: &Connection, before: i64, most: i64) -> Result<Vec<Fact>> {
  list(db, "where n in (select n from log where n < ? order by n desc limit ?) order by n", params![before, most])
}

pub(crate) fn open_facts(db: &Connection) -> Result<Vec<Fact>> {
  list(db, "where n in (select log.n from act join log on log.mind = act.mind and log.row = act.row) order by n", [])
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
  let word = |which: &str| format!("select * from (select row, json_extract(said, '$[2]') as model from fact where mind = ?1 and {which} order by row desc limit 1)");
  let named = "select * from (select done.row, json_extract(done.said, '$[2]') as model from log as act join log as done on done.mind = ?1 and done.key = 'done model' || act.row
    where act.mind = ?1 and act.kind = 'model' and act.cause > 0 and json_type(done.said, '$[2]') = 'text' order by act.row desc limit 1)";
  let model = [word("kind = 'born'"), word("kind = 'reply' and cause > 0"), word("kind = 'set' and cause = 0 and cut is null and json_extract(said, '$[1]') = 'model'"), named.to_owned()].join(" union all ");
  let last = "(select json_extract(said, '$[2]') from fact where mind = ?1 and kind = 'done' and json_extract(said, '$[1]') like 'reply%' and json_type(said, '$[2]') = 'array' order by row desc limit 1)";
  let mut ask = db.prepare_cached(&format!("select json_object('model', (select model from ({model}) where model is not null order by row desc limit 1), 'used', coalesce(json_extract(last, '$[1]'), 0), 'window', json_extract(last, '$[2].window'), 'who', json_extract(last, '$[2].who'),
    'usd', (select iif(sum(priced), sum(usd), null) from spent where mind = ?1), 'plan', json(iif((select sum(plan) from spent where mind = ?1), 'true', 'false'))) from (select {last} as last)"))?;
  Ok(ask.query_row([mind], |r| r.get(0))?)
}

pub(crate) fn cost(db: &Connection) -> Result<String> {
  let mut ask = db.prepare_cached(&format!("
    select mind || ' on ' || model || ', ' || replies || ' replies: ' || printf('%,d', read) || ' tokens read from the cache, ' || printf('%,d', written) || ' written to it, ' || printf('%,d', new)
      || ' read beside it, ' || printf('%,d', out) || ' put out. ' || cast(round(100.0 * read / max(read + written + new, 1)) as integer) || '% of the input came from the cache.' || {PRICE} from spent order by mind, model"))?;
  let mut lines = ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<Vec<String>>>()?;
  if lines.len() > 1 {
    let sums = "(select sum(usd) as usd, sum(priced) as priced, sum(plan) as plan, sum(replies) as replies from spent)";
    lines.push(db.query_row(&format!("select 'In all:' || {PRICE} from {sums}"), [], |r| r.get(0))?);
  }
  Ok(if lines.is_empty() { "no model answered yet".to_owned() } else { lines.join("\n") })
}

fn list(db: &Connection, which: &str, words: impl Params) -> Result<Vec<Fact>> {
  let mut ask = db.prepare_cached(&format!("select n, mind, row, cause, at, cut, said from fact {which}"))?;
  let got = ask.query_map(words, fact)?;
  got.map(|one| {
    let (mut fact, said) = one?;
    fact.said = RawValue::from_string(said)?;
    Ok(fact)
  }).collect()
}

fn pairs(db: &Connection, ask: &str) -> Result<Vec<(String, String)>> {
  let mut ask = db.prepare_cached(ask)?;
  let got = ask.query_map([], |r| Ok((r.get(0)?, r.get(1)?)))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}

fn fact(row: &Row) -> rusqlite::Result<(Fact, String)> {
  let said: String = row.get(6)?;
  let fact = Fact { n: row.get(0)?, mind: row.get(1)?, row: row.get(2)?, cause: row.get(3)?, at: row.get(4)?, cut: row.get(5)?, said: RawValue::NULL.to_owned() };
  Ok((fact, said))
}
