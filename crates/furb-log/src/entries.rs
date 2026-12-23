//! The log as people look at it. The view `shown` gives a row as the JSON that a client reads, so no other code builds one.

use crate::{Result, agents::line, tables::beside};
use rusqlite::{Connection, OptionalExtension as _, Params, params};
use std::path::Path;

/// What the replies of a row of `spent` cost, as SQL.
const PRICE: &str = "iif(priced, printf(iif(usd < 0.01, ' $%.4f', ' $%.2f'), usd) || ' at list price' || iif(plan = 0, '', iif(plan = priced, ', on a subscription', ', of which ' || plan || ' replies on a subscription')) || iif(priced < replies, ', and ' || (replies - priced) || ' replies told no price', ''), ' No price is known') || '.'";

/// Once an answer holds so many bytes it takes no more rows. The rest comes with the next one.
const PART: i64 = 4 << 20;

pub(crate) fn entries(db: &Connection, after: i64, most: i64, to: &mut Vec<u8>) -> Result<i64> {
  let mut ask = db.prepare_cached(r#"select n, '{"entry":' || entry || '}' || char(10) from shown where n > ? order by n limit ?"#)?;
  let (mut rows, mut last) = (ask.query(params![after, most])?, after);
  while i64::try_from(to.len()).is_ok_and(|long| long < PART) && let Some(row) = rows.next()? {
    last = row.get(0)?;
    to.extend_from_slice(row.get_ref(1)?.as_bytes().map_err(rusqlite::Error::from)?);
  }
  Ok(last)
}

pub(crate) fn older(db: &Connection, before: i64, most: i64, to: &mut Vec<u8>) -> Result<()> {
  let ask = r#"select '{"older":[' || coalesce(string_agg(entry, ',' order by n), '') || ']}' || char(10) from (select n, entry, sum(octet_length(entry)) over (order by n desc) - octet_length(entry) as past from (select * from shown where n < ? order by n desc limit ?)) where past < ?"#;
  put(db, ask, params![before, most, PART], to)
}

pub(crate) fn open_entries(db: &Connection, to: &mut Vec<u8>) -> Result<()> {
  let ask = r#"select '{"open":[' || coalesce(string_agg(entry, ',' order by n), '') || ']}' || char(10) from shown where n in (select log.n from call join log on log.agent = call.agent and log.row = call.row)"#;
  put(db, ask, [], to)
}

/// Write the one text that a question gives.
fn put(db: &Connection, ask: &str, words: impl Params, to: &mut Vec<u8>) -> Result<()> {
  db.prepare_cached(ask)?.query_row(words, |row| {
    to.extend_from_slice(row.get_ref(0)?.as_bytes()?);
    Ok(())
  })?;
  Ok(())
}

pub(crate) fn heard(db: &Connection, agent: &str, key: &str, name: &str) -> Result<Option<String>> {
  let row = name.strip_prefix("ask").and_then(|row| row.parse::<i64>().ok());
  let mut ask = db.prepare_cached("select json_extract(entry.said, '$[3]') from log join entry on entry.n = log.n where log.agent = ?1 and log.kind = 'ask' and log.cause = 0 and (log.key = ?2 or log.row = ?3) limit 1")?;
  Ok(ask.query_row(params![agent, key, row], |r| r.get(0)).optional()?.flatten())
}

/// The rows of an agent since the last request of its model, on the line that it goes on from.
pub(crate) fn since(db: &Connection, agent: &str) -> Result<Vec<(i64, String)>> {
  let mut last = db.prepare_cached("select max(row) from log where agent = ? and row between ? and ? and kind = 'reply' and cause > 0")?;
  let mut ask = db.prepare_cached("select row, said from entry where agent = ? and row > ? and row between ? and ? and undone is null and kind in ('ask', 'message', 'command', 'answered', 'done', 'bash', 'write', 'answer') order by row desc")?;
  let mut told = Vec::new();
  for (name, from, upto) in line(db, agent, None)?.into_iter().take_while(|(name, ..)| name == agent) {
    let asked: Option<i64> = last.query_row(params![name, from, upto], |r| r.get(0))?;
    for one in ask.query_map(params![name, asked.unwrap_or(0), from, upto], |r| Ok((r.get(0)?, r.get(1)?)))? {
      told.push(one?);
    }
    if asked.is_some() {
      break;
    }
  }
  told.reverse();
  Ok(told)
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
  // What the last reply read counts only while the agent still goes on from it, and after it went back no reply of its new line stands here yet.
  let mut ask = db.prepare_cached("
    select json_object('model', (select model from (
        select * from (select row, json_extract(said, '$[2]') as model from entry where agent = ?1 and kind = 'created' order by row desc limit 1)
        union all select * from (select row, json_extract(said, '$[2]') as model from entry where agent = ?1 and kind = 'reply' and cause > 0 order by row desc limit 1)
        union all select * from (select row, json_extract(said, '$[2]') as model from entry
          where agent = ?1 and kind = 'set' and cause = 0 and undone is null and json_extract(said, '$[1]') = 'model' order by row desc limit 1)
        union all select * from (select done.row, json_extract(done.said, '$[2]') as model from log as call join log as done on done.agent = ?1 and done.key = 'done model' || call.row
          where call.agent = ?1 and call.kind = 'model' and call.cause > 0 and json_type(done.said, '$[2]') = 'text' order by call.row desc limit 1)
      ) where model is not null order by row desc limit 1),
      'used', coalesce(json_extract(last, '$[1]'), 0), 'window', json_extract(last, '$[2].window'), 'who', json_extract(last, '$[2].who'),
      'usd', (select iif(sum(priced), sum(usd), null) from spent where agent = ?1), 'plan', json(iif((select sum(plan) from spent where agent = ?1), 'true', 'false')))
    from (select (select json_extract(said, '$[2]') from entry where agent = ?1 and kind = 'done' and json_extract(said, '$[1]') like 'reply%'
      and json_type(said, '$[2]') = 'array' and row > coalesce(
        (select max(row) from log where agent = ?1 and kind = 'back' and cause = 0 and undone is null), 0) order by row desc limit 1) as last)")?;
  Ok(ask.query_row([agent], |r| r.get(0))?)
}

pub(crate) fn cost(db: &Connection) -> Result<String> {
  let mut ask = db.prepare_cached(&format!("
    select agent || ' on ' || model || ', ' || replies || ' replies: ' || printf('%,d', read) || ' tokens read from the cache, ' || printf('%,d', written) || ' written to it, ' || printf('%,d', new)
      || ' read beside it, ' || printf('%,d', out) || ' put out. ' || cast(round(100.0 * read / max(read + written + new, 1)) as integer) || '% of the input came from the cache.' || {PRICE} from spent order by agent, model"))?;
  let mut lines = ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<Vec<String>>>()?;
  if lines.len() > 1 {
    let sums = "(select sum(usd) as usd, sum(priced) as priced, sum(plan) as plan, sum(replies) as replies from spent)";
    lines.push(db.query_row(&format!("select 'In all:' || {PRICE} from {sums}"), [], |r| r.get(0))?);
  }
  Ok(if lines.is_empty() { "no model answered yet".to_owned() } else { lines.join("\n") })
}

pub(crate) fn glance(path: &Path) -> Result<(f64, String)> {
  let first = "select json_extract(said, iif(kind = 'message', '$[4]', '$[3]')) from entry where agent = 'main' and kind in ('message', 'ask') and cause = 0 order by n limit 1";
  Ok(beside(path)?.query_row(&format!("select coalesce((select at from log order by n desc limit 1), 0.0), coalesce(({first}), '')"), [], |r| Ok((r.get(0)?, r.get(1)?)))?)
}

fn pairs(db: &Connection, ask: &str) -> Result<Vec<(String, String)>> {
  let mut ask = db.prepare_cached(ask)?;
  let got = ask.query_map([], |r| Ok((r.get(0)?, r.get(1)?)))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}
