//! The log as people look at it. `shown` gives a row as the JSON that a client reads, so no other code builds one.

use crate::{Out, Result, calls, life::line, memory, tables::beside};
use rusqlite::{Connection, OptionalExtension as _, Params, params};
use serde_json::Value;
use std::path::Path;

/// A row as the JSON that a client reads. It stands in each question in place of a view of the connection, for which SQLite would keep some 100 kB for each log.
macro_rules! shown {
  () => {
    r#"(select row, format('"row":%d,"cause":%d,"at":%!.17g,"undone":%s,"line":%s,%s}', row, cause, at, json_quote(undone), json_quote(line),
    iif((kind = 'files' or key glob 'done files*' or key glob 'done config*') and octet_length(said) > 1024,
      format('"left":%d,"said":%s', octet_length(said), iif(kind = 'done', json_array(kind, substr(key, 6), null, null),
        json_array(kind, said ->> '$[1]', json_array(said ->> '$[2][0]'), json('{}'), said ->> '$[4]', said ->> '$[5]'))),
      '"said":' || coalesce(said, 'null'))) as entry from entry) as shown"#
  };
}

/// What the replies of a row of `spent` cost, as SQL.
const PRICE: &str = "iif(priced, printf(iif(usd < 0.01, ' $%.4f', ' $%.2f'), usd) || ' at list price' || iif(plan = 0, '', iif(plan = priced, ', on a subscription', ', of which ' || plan || ' replies on a subscription')) || iif(priced < replies, ', and ' || (replies - priced) || ' replies told no price', ''), ' No price is known') || '.'";

/// Once an answer holds so many bytes it takes no more rows. The rest comes with the next one.
const PART: usize = 4 << 20;

pub(crate) fn entries(db: &Connection, (after, upto): (i64, i64), most: i64, Out { also, to }: Out) -> Result<i64> {
  let mut ask = db.prepare_cached(concat!(r#"select row, '{"entry":{' || ?3 || entry || '}' || char(10) from "#, shown!(), " where row > ?1 and row <= ?4 order by row limit ?2"))?;
  let (mut rows, mut last) = (ask.query(params![after, most, also, upto])?, after);
  while to.len() < PART && let Some(row) = rows.next()? {
    last = row.get(0)?;
    to.extend_from_slice(row.get_ref(1)?.as_bytes().map_err(rusqlite::Error::from)?);
  }
  Ok(last)
}

/// The rows before one, the newest first. Each is built only once it is taken.
const OLDER: &str = concat!("select '{' || ?4 || entry from ", shown!(), " where row >= ?1 and row < ?2 order by row desc limit ?3");

pub(crate) fn older(db: &Connection, (from, before): (i64, i64), most: i64, Out { also, to }: Out) -> Result<()> {
  let mut ask = db.prepare_cached(OLDER)?;
  let (mut rows, mut taken, mut long) = (ask.query(params![from, before, most, also])?, Vec::new(), 0);
  while long < PART && let Some(row) = rows.next()? {
    taken.push(row.get_ref(0)?.as_bytes().map_err(rusqlite::Error::from)?.to_vec());
    long += taken.last().map_or(0, Vec::len);
  }
  taken.reverse();
  to.append(&mut taken.join(&b','));
  Ok(())
}

/// The rows that show something: not what a kit looked up for itself, with its end, nor what gives an agent its kits and tells its commands.
const SHOWS: &str = "select row, at from log where row >= ?1 and row < ?2 and kind not in ('kit', 'commands')
  and not (kind in ('files', 'config') and (select said ->> '$[1]' from entry where entry.row = log.row) is null)
  and not (kind = 'done' and (key glob 'done files*' or key glob 'done config*')
    and (select said ->> '$[1]' from entry where entry.row = cast(ltrim(substr(log.key, 6), 'cfgilenos') as integer)) is null) order by row desc";

/// The rows by which an agent and people speak, each kind by the index of its own.
const TALK: &str = "select row, at from log where row >= ?1 and row < ?2 and kind in ('say', 'ask', 'answer', 'message', 'command', 'answered') order by row desc";

pub(crate) fn shows(db: &Connection, (from, before): (i64, i64), talk: bool, most: usize) -> Result<Vec<(i64, f64)>> {
  let mut ask = db.prepare_cached(if talk { TALK } else { SHOWS })?;
  Ok(ask.query_map([from, before], |r| Ok((r.get(0)?, r.get(1)?)))?.take(most).collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn entry(db: &Connection, row: i64, Out { also, to }: Out) -> Result<()> {
  put(db, concat!("select '{' || ?1 || entry from ", shown!(), " where row = ?2"), params![also, row], to)
}

pub(crate) fn open_entries(db: &Connection, Out { also, to }: Out) -> Result<()> {
  put(db, concat!("select string_agg('{' || ?1 || entry, ',' order by row) from ", shown!(), " where row in (select row from call)"), [also], to)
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
  let mut ask = db.prepare_cached("select coalesce(cast(json_extract(said, '$[3]') as text), ''), coalesce(json_extract(said, '$[5]'), '') from entry where kind = 'ask' and cause = 0 and row >= ?1 and json_extract(said, '$[1]') = ?2 limit 1")?;
  Ok(ask.query_row(params![calls::row(name).unwrap_or(0), name], |r| Ok((r.get(0)?, r.get(1)?))).optional()?)
}

/// The rows since the last request of its model, on the line that the agent goes on from.
pub(crate) fn since(db: &Connection) -> Result<Vec<(i64, String)>> {
  let mut last = db.prepare_cached("select max(row) from log where row between ? and ? and kind = 'reply' and cause > 0")?;
  let mut ask = db.prepare_cached("select row, said from entry where row between ? and ? and undone is null and kind in ('ask', 'message', 'command', 'answered', 'done', 'bash', 'write', 'answer', 'forget') order by row desc")?;
  let mut told = Vec::new();
  for (from, upto) in line(db, None)? {
    let asked: Option<i64> = last.query_row([from, upto], |r| r.get(0))?;
    for one in ask.query_map([asked.map_or(from, |row| row + 1), upto], |r| Ok((r.get(0)?, r.get(1)?)))? {
      told.push(one?);
    }
    if asked.is_some() {
      break;
    }
  }
  told.reverse();
  Ok(told)
}

/// Each time that the agent let go of its past, on the line that it goes on from.
pub(crate) fn cuts(db: &Connection) -> Result<Vec<(i64, f64, i64)>> {
  let mut ask = db.prepare_cached("select row, at from log where row between ? and ? and undone is null and kind = 'forget' and cause > 0 order by row desc")?;
  // The request counts, and not its end: a reply lets go of its past while the model still writes it.
  let mut read = db.prepare_cached("select cast(json_extract(done.said, '$[2][1]') as integer) from log as call join entry as done on done.key = 'done reply' || call.row
    where call.row between ? and ? and call.kind = 'reply' and call.cause > 0 and json_type(done.said, '$[2][1]') = 'integer' order by call.row desc limit 1")?;
  let (parts, mut cuts) = (line(db, None)?, Vec::new());
  for (newer, part) in parts.iter().enumerate() {
    for one in ask.query_map(*part, |r| Ok((r.get(0)?, r.get(1)?)))? {
      let (row, at): (i64, f64) = one?;
      let mut used = None;
      for (from, upto) in parts.iter().skip(newer) {
        used = read.query_row([*from, row.min(*upto)], |r| r.get(0)).optional()?;
        if used.is_some() {
          break;
        }
      }
      cuts.push((row, at, used.unwrap_or(0)));
    }
  }
  cuts.reverse();
  Ok(cuts)
}

/// The last list of commands that the agent told. An older furb kept other words too, and they count for nothing.
pub(crate) fn commands(db: &Connection) -> Result<Option<Value>> {
  let said: Option<String> = db.query_row("select said -> '$[2]' from entry where kind = 'commands' and cause > 0 and json_type(said, '$[2]') = 'array' order by row desc limit 1", [], |r| r.get(0)).optional()?;
  Ok(said.and_then(|said| serde_json::from_str(&said).ok()))
}

pub(crate) fn settings(db: &Connection) -> Result<Vec<String>> {
  let mut ask = db.prepare_cached("select said from entry where kind = 'set' and cause = 0 and undone is null order by row")?;
  Ok(ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn names(db: &Connection) -> Result<Vec<(i64, f64, Option<String>)>> {
  let mut ask = db.prepare_cached("select row, at, iif(kind = 'named', json_extract(said, '$[1]'), null) from entry
    where kind in ('named', 'back') and cause = 0 and undone is null and row > (select row from log where key = (select made from life)) order by row")?;
  Ok(ask.query_map([], |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)))?.collect::<rusqlite::Result<_>>()?)
}

/// What the last reply read counts only while the agent still goes on from it, and after it went back no reply of its new line stands here yet. It is
/// found by the name of its call: to read each end since then for it took a third of the processor of a session at work.
const WORKS: &str = "
    select json_object('model', (select model from (
        select 9e18 as row, json_extract(first, '$[2]') as model from life where not exists (select 1 from log where key = made)
        union all select * from (select row, json_extract(said, '$[2]') as model from entry where kind = 'created' and json_extract(said, '$[2]') != '' order by row desc limit 1)
        union all select * from (select row, json_extract(said, '$[2]') as model from entry where kind = 'reply' and cause > 0 and json_type(said, '$[2]') = 'text' order by row desc limit 1)
        union all select * from (select row, json_extract(said, '$[2]') as model from entry
          where kind = 'set' and cause = 0 and undone is null and json_extract(said, '$[1]') = 'model' order by row desc limit 1)
        union all select * from (select done.row, json_extract(done.said, '$[2]') as model from log as call join log as done on done.key = 'done model' || call.row
          where call.kind = 'model' and call.cause > 0 and json_type(done.said, '$[2]') = 'text' order by call.row desc limit 1)
      ) where model != '' order by row desc limit 1),
      'used', coalesce(json_extract(last, '$[1]'), 0), 'window', json_extract(last, '$[2].window'), 'who', json_extract(last, '$[2].who'),
      'usd', (select iif(sum(priced), sum(usd), null) from spent), 'plan', json(iif((select sum(plan) from spent), 'true', 'false')), 'rests', (select since from rest),
      'folder', ?1)
    from (select (select json_extract(done.said, '$[2]') from log as call join entry as done on done.key = 'done reply' || call.row
      where call.kind = 'reply' and call.cause > 0 and json_type(done.said, '$[2]') = 'array' and done.row > coalesce(
        (select max(row) from log where kind = 'back' and cause = 0 and undone is null), 0) order by call.row desc limit 1) as last)";

pub(crate) fn works(db: &Connection) -> Result<String> {
  let mut ran = db.prepare_cached("select json_extract(said, '$[5]') from entry where kind = 'bash' and cause > 0 and row between ? and ? order by row desc limit 1")?;
  let folder: Option<Option<String>> = line(db, None)?.into_iter().find_map(|part| ran.query_row(part, |r| r.get(0)).optional().transpose()).transpose()?;
  Ok(db.prepare_cached(WORKS)?.query_row([folder.flatten()], |r| r.get(0))?)
}

pub(crate) fn about(db: &Connection) -> Result<Value> {
  let pages = db.path().map_or(0, |log| memory::size(Path::new(log)));
  let mut ask = db.prepare_cached("
    select json_object('source', nullif(source, ''), 'by', json_extract(first, '$[3].by'), 'ended', json(iif(ended, 'true', 'false')), 'at', (select at from log order by row desc limit 1), 'open', (select count(*) from call),
      'size', ?1 + (select page_count * page_size from pragma_page_count, pragma_page_size)) from life")?;
  Ok(serde_json::from_str(&ask.query_row([i64::try_from(pages).unwrap_or(i64::MAX)], |r| r.get::<_, String>(0))?)?)
}

pub(crate) fn glance(path: &Path) -> Result<(f64, String)> {
  let first = "select cast(json_extract(said, iif(kind = 'message', '$[4]', '$[3]')) as text) from entry where kind in ('message', 'ask') and cause = 0 order by row limit 1";
  Ok(beside(path)?.query_row(&format!("select coalesce((select at from log order by row desc limit 1), 0.0), coalesce(({first}), '')"), [], |r| Ok((r.get(0)?, r.get(1)?)))?)
}

pub(crate) fn cost(db: &Connection) -> Result<String> {
  let mut ask = db.prepare_cached(&format!("
    select model || ', ' || replies || ' replies: ' || printf('%,d', read) || ' tokens read from the cache, ' || printf('%,d', written) || ' written to it, ' || printf('%,d', new)
      || ' read beside it, ' || printf('%,d', out) || ' put out. ' || cast(round(100.0 * read / max(read + written + new, 1)) as integer) || '% of the input came from the cache.' || {PRICE} from spent order by model"))?;
  let mut lines = ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<Vec<String>>>()?;
  if lines.len() > 1 {
    let sums = "(select sum(usd) as usd, sum(priced) as priced, sum(plan) as plan, sum(replies) as replies from spent)";
    lines.push(db.query_row(&format!("select 'In all:' || {PRICE} from {sums}"), [], |r| r.get(0))?);
  }
  Ok(if lines.is_empty() { "no model answered yet".to_owned() } else { lines.join("\n") })
}

#[cfg(test)]
mod tests {
  use crate::tables::{ENTRY, TABLES};
  use super::{OLDER, Out, WORKS, older};
  use rusqlite::{Connection, StatementStatus};

  /// What an agent works with is asked at each of its replies, so it must cost the same after ten answers as after ten thousand.
  #[test]
  fn what_it_works_with_costs_the_same_however_long_its_past() {
    let steps = |ends: usize| {
      let db = Connection::open_in_memory().unwrap();
      db.execute_batch(TABLES).unwrap();
      db.execute_batch(ENTRY).unwrap();
      db.execute_batch(r#"
        insert into life(one, base, chance, made, first) values(1, '', 0, 'made', '["created","a","first",{}]');
        insert into log(row, cause, at, kind, key, said) values(1, 0, 0, 'created', 'made', '["created","a","first",{}]'),
          (2, 1, 0, 'reply', null, '["reply","room","second",0,[]]'), (3, 0, 0, 'done', 'done reply2', '["done","reply2",["x",7,{"window":9}],null]');"#).unwrap();
      for row in 4..4 + ends {
        db.execute("insert into log(row, cause, at, kind, key, said) values(?1, 0, 0, 'done', 'done files' || ?1, '[\"done\",\"files\",[],null]')", [i64::try_from(row).unwrap()]).unwrap();
      }
      let mut ask = db.prepare(WORKS).unwrap();
      let said: String = ask.query_row([""], |r| r.get(0)).unwrap();
      assert!(said.contains(r#""model":"second","used":7,"window":9"#), "{said}");
      ask.get_status(StatementStatus::VmStep)
    };
    assert_eq!(steps(10), steps(10_000));
  }

  /// A client that asked for thousands of long rows held up the loop of its session while each was built, though only the last 4 MiB went to him.
  #[test]
  fn what_a_client_does_not_get_is_not_built() {
    let steps = |rows: i64| {
      let db = Connection::open_in_memory().unwrap();
      db.execute_batch(TABLES).unwrap();
      db.execute_batch(ENTRY).unwrap();
      let long = "x".repeat(1 << 20);
      for row in 1..=rows {
        db.execute("insert into log(row, cause, at, kind, said) values(?1, 0, 0, 'message', json_array('message', ?2))", rusqlite::params![row, long]).unwrap();
      }
      let mut to = Vec::new();
      older(&db, (1, rows + 1), 4000, Out { also: "", to: &mut to }).unwrap();
      let said: Vec<serde_json::Value> = serde_json::from_slice(&[b"[", to.as_slice(), b"]"].concat()).unwrap();
      assert_eq!(said.iter().map(|one| one["row"].as_i64().unwrap()).collect::<Vec<_>>(), (rows - 3..=rows).collect::<Vec<_>>());
      db.prepare_cached(OLDER).unwrap().get_status(StatementStatus::VmStep)
    };
    assert_eq!(steps(8), steps(24));
  }
}
