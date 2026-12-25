//! The log as people look at it. `shown` gives a row as the JSON that a client reads, so no other code builds one.

use crate::{Out, Result, Side, calls, life::line, memory};
use rusqlite::{Connection, OptionalExtension as _, Params, params};
use serde_json::Value;
use std::{collections::btree_map::{BTreeMap, Entry}, path::Path};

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

/// Once an answer holds so many bytes it takes no more rows. The rest comes with the next one.
const PART: usize = 4 << 20;
/// So many rows of a log are sought at once for a page.
const FEW: i64 = 32;

pub(crate) fn entries(db: &Connection, (after, upto): (i64, i64), most: i64, Out { also, to }: Out) -> Result<i64> {
  let mut ask = db.prepare_cached(concat!(r#"select row, '{"entry":{' || ?3 || entry || '}' || char(10) from "#, shown!(), " where row > ?1 and row <= ?4 order by row limit ?2"))?;
  let (mut rows, mut last) = (ask.query(params![after, most, also, upto])?, after);
  while to.len() < PART && let Some(row) = rows.next()? {
    last = row.get(0)?;
    to.extend_from_slice(row.get_ref(1)?.as_bytes().map_err(rusqlite::Error::from)?);
  }
  Ok(last)
}

/// The rows that show something: not what a kit looked up for itself, with its end, nor what gives an agent its kits and tells its commands.
const SHOWS: &str = "select row, at from log where row >= ?1 and row < ?2 and kind not in ('kit', 'commands')
  and not (kind in ('files', 'config') and (select said ->> '$[1]' from entry where entry.row = log.row) is null)
  and not (kind = 'done' and (key glob 'done files*' or key glob 'done config*')
    and (select said ->> '$[1]' from entry where entry.row = cast(ltrim(substr(log.key, 6), 'cfgilenos') as integer)) is null) order by row desc limit ?3";

/// The rows by which an agent and people speak, each kind by the index of its own. Only those that are wanted are read, each at its own place of the disk.
const TALK: &str = "select row, at from log where row in (select row from log where row >= ?1 and row < ?2
  and kind in ('say', 'ask', 'answer', 'message', 'command', 'answered') order by row desc limit ?3) order by row desc";

fn shows(db: &Connection, (from, before): (i64, i64), talk: bool, most: i64) -> Result<Vec<(i64, f64)>> {
  let mut ask = db.prepare_cached(if talk { TALK } else { SHOWS })?;
  Ok(ask.query_map(params![from, before, most], |r| Ok((r.get(0)?, r.get(1)?)))?.collect::<rusqlite::Result<_>>()?)
}

fn entry(db: &Connection, row: i64, Out { also, to }: Out) -> Result<()> {
  put(db, concat!("select '{' || ?1 || entry from ", shown!(), " where row = ?2"), params![also, row], to)
}

/// Newest first, so what is too much is what is oldest. No row is later than its agent, so a log is opened once that one is next.
pub(crate) fn page(sides: Vec<Side>, (most, bytes): (usize, usize)) -> Result<(Vec<u8>, BTreeMap<String, i64>)> {
  let mut sides: Vec<_> = sides.into_iter().map(|side| (side, None, None)).collect();
  let next = |side: &Side, rows: Option<&Vec<(i64, f64)>>| rows.map_or(Some(side.at), |rows| rows.last().map(|row| row.1));
  let (mut past, mut size) = (Vec::new(), 0);
  while past.len() < most && let Some((_, (side, log, rows))) = sides.iter_mut().filter_map(|side| Some((next(&side.0, side.2.as_ref())?, side))).max_by(|one, other| one.0.total_cmp(&other.0)) {
    let (Some(some), Some(db)) = (rows.as_mut(), log.as_ref()) else {
      // An agent can go meanwhile, with its folder.
      if log.is_none() { *log = match memory::reads(&side.log) { Err(_) if !side.log.exists() => None, got => Some(got?) }; }
      let found = log.as_ref().map_or_else(|| Ok(Vec::new()), |db| shows(db, side.span, side.talk, FEW))?;
      *rows = Some(found.into_iter().rev().collect());
      continue;
    };
    let Some(&(row, _)) = some.last() else { break };
    let mut text = Vec::new();
    entry(db, row, Out { also: &side.also, to: &mut text })?;
    size += text.len();
    if size > bytes && !past.is_empty() { break }
    some.pop();
    if some.is_empty() { *rows = None }
    side.span.1 = row;
    past.push(text);
  }
  past.reverse();
  let left = sides.iter().filter_map(|(side, _, rows)| next(side, rows.as_ref()).map(|_| (side.id.clone(), side.span.1))).collect();
  Ok((past.join(&b","[..]), left))
}

pub(crate) fn open_entries(db: &Connection, Out { also, to }: Out) -> Result<()> {
  put(db, concat!("select string_agg('{' || ?1 || entry, ',' order by row) from ", shown!(), " where row in (", include_str!("open.sql"), ")"), [also], to)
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

/// The row of the last request of its model, or 0, and the rows since then on the line that the agent goes on from. They come first and in order, as in
/// `CHANGES`: the texts are the answers of commands, and SQLite wrote them to the disk to sort them.
pub(crate) fn since(db: &Connection, kind: Option<&str>) -> Result<(i64, Vec<(i64, String)>)> {
  let mut last = db.prepare_cached("select max(row) from log where row between ? and ? and kind = 'reply' and cause > 0")?;
  let mut ask = db.prepare_cached("select row, said from entry where row in (select row from log where row between ?1 and ?2 and undone is null
    and kind in ('ask', 'message', 'command', 'answered', 'done', 'bash', 'write', 'answer', 'forget') and (?3 is null or kind = ?3)) order by row desc")?;
  let (mut asked, mut told) = (None, Vec::new());
  for (from, upto) in line(db, None)? {
    if asked.is_some() { break }
    asked = last.query_row([from, upto], |r| r.get(0))?;
    told.extend(ask.query_map(params![asked.map_or(from, |row: i64| row + 1), upto, kind], |r| Ok((r.get(0)?, r.get(1)?)))?.collect::<rusqlite::Result<Vec<_>>>()?);
  }
  told.reverse();
  Ok((asked.unwrap_or(0), told))
}

/// Each time that the agent let go of its past, on the line that it goes on from. `sizes` keeps how large its past was at each, since that stands
/// behind all that it kept, and a window asks again and again.
pub(crate) fn cuts(db: &Connection, sizes: &mut BTreeMap<i64, i64>) -> Result<Vec<(i64, f64, i64)>> {
  let mut ask = db.prepare_cached("select row, at from log where row between ? and ? and undone is null and kind = 'forget' and cause > 0 order by row desc")?;
  let mut size = db.prepare_cached("select coalesce(json_extract(said, '$[4]'), 0) from entry where row = ?")?;
  let mut cuts = Vec::new();
  for part in line(db, None)? {
    for one in ask.query_map(part, |r| Ok((r.get(0)?, r.get(1)?)))? {
      let (row, at) = one?;
      let size = match sizes.entry(row) {
        Entry::Occupied(one) => *one.get(),
        Entry::Vacant(one) => *one.insert(size.query_row([row], |r| r.get(0))?),
      };
      cuts.push((row, at, size));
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

pub(crate) fn called(db: &Connection, row: i64) -> Result<Option<(String, Option<i64>)>> {
  let mut ask = db.prepare_cached("select json_extract(said, '$[1]'), (select max(row) from log where kind = 'back' and cause = 0 and undone is null and row > entry.row) from entry
    where kind = 'named' and cause = 0 and undone is null and row < ? and row > (select row from log where key = (select made from life)) order by row desc limit 1")?;
  Ok(ask.query_row([row], |r| Ok((r.get(0)?, r.get(1)?))).optional()?)
}

pub(crate) fn names(db: &Connection) -> Result<Vec<String>> {
  let mut ask = db.prepare_cached("select json_extract(said, '$[1]') from entry where kind = 'named' and cause = 0 and row > (select row from log where key = (select made from life)) order by row")?;
  Ok(ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<_>>()?)
}

/// What the last reply read counts only while the agent still goes on from it, and after it went back no reply of its new line stands here yet. It is
/// found by the name of its call: to read each end since then for it took a third of the processor of a session at work.
const WORKS: &str = "
    select json_object('model', (select model from (
        select 9e18 as row, json_extract(first, '$[2]') as model from life where not exists (select 1 from log where key = made)
        union all select * from (select row, json_extract(said, '$[2]') as model from entry where kind = 'created' and json_extract(said, '$[2]') != '' order by row desc limit 1)
        union all select * from (select row, json_extract(said, '$[2]') as model from entry where kind = 'reply' and cause > 0 and json_type(said, '$[2]') = 'text' order by row desc limit 1)
        union all select * from (select row, json_extract(said, '$[2]') as model from entry
          where kind = 'set' and cause = 0 and undone is null and json_extract(said, '$[1]') = 'model' and row > coalesce(
            (select row from entry where kind = 'reply' and cause > 0 and json_type(said, '$[2]') = 'text' order by row desc limit 1), 0) order by row desc limit 1)
        union all select * from (select done.row, json_extract(done.said, '$[2]') as model from log as call join log as done on done.key = 'done model' || call.row
          where call.kind = 'model' and call.cause > 0 and json_type(done.said, '$[2]') = 'text' order by call.row desc limit 1)
      ) where model != '' order by row desc limit 1),
      'used', coalesce(json_extract(last, '$[1]'), 0), 'window', json_extract(last, '$[2].window'), 'who', json_extract(last, '$[2].who'),
      'usd', (select iif(sum(priced), sum(usd), null) from spent), 'plan', json(iif((select sum(plan) from spent), 'true', 'false')), 'rests', (select since from rest),
      'errand', (select first ->> '$[3].bare' and first ->> '$[3].kit' != '' from life), 'folder', ?1)
    from (select (select json_extract(done.said, '$[2]') from log as call join log as ended on ended.key = 'done reply' || call.row join entry as done on done.row = ended.row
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
      'spent', json((select json_group_object(model, json_object('replies', replies, 'read', read, 'written', written, 'new', new, 'out', out,
        'usd', usd, 'priced', priced, 'plan', plan)) from spent)), 'size', ?1 + (select page_count * page_size from pragma_page_count, pragma_page_size)) from life")?;
  Ok(serde_json::from_str(&ask.query_row([i64::try_from(pages).unwrap_or(i64::MAX)], |r| r.get::<_, String>(0))?)?)
}

pub(crate) fn first(db: &Connection, after: i64) -> Result<Option<(String, Option<String>)>> {
  let who = "json_extract(said, iif(kind = 'message', '$[1]', '$[5]'))";
  let word = "row > ?1 and cause = 0 and +kind in ('message', 'ask')";
  // The key of a person's word begins with his name. An agent to whom no person spoke had each of its questions read whole at each start.
  let (person, any) = (format!("(select min(row) from log where key >= '@' and key < 'A' and {word})"), format!("(select row from log where {word} order by row limit 1)"));
  let ask = format!("select cast(json_extract(said, iif(kind = 'message', '$[4]', '$[3]')) as text), {who} from entry where row = coalesce({person}, {any})");
  Ok(db.prepare_cached(&ask)?.query_row([after], |r| Ok((r.get(0)?, r.get(1)?))).optional()?)
}

#[cfg(test)]
mod tests {
  use crate::tables::{ENTRY, TABLES};
  use super::{WORKS, first, since};
  use rusqlite::{Connection, StatementStatus};

  /// What an agent works with is asked at each of its replies, so it must cost the same after ten answers and settings as after ten thousand.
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
        db.execute("insert into log(row, cause, at, kind, said) values(-?1, 0, 0, 'set', '[\"set\",\"other\",1]')", [i64::try_from(row).unwrap()]).unwrap();
      }
      let mut ask = db.prepare(WORKS).unwrap();
      let said: String = ask.query_row([""], |r| r.get(0)).unwrap();
      assert!(said.contains(r#""model":"second","used":7,"window":9"#), "{said}");
      ask.get_status(StatementStatus::VmStep)
    };
    assert_eq!(steps(10), steps(10_000));
  }

  /// A word with a key is not read to find the first one of a person, so a broken one ends nothing.
  #[test]
  fn the_first_word_of_a_person_is_found_by_its_key() {
    let db = Connection::open_in_memory().unwrap();
    db.execute_batch(TABLES).unwrap();
    db.execute_batch(ENTRY).unwrap();
    db.execute_batch(r#"
      insert into log(row, cause, at, kind, key, said) values(1, 0, 0, 'ask', 'ask4', '["ask","ask1","str","do it",[],"main"]'), (2, 0, 0, 'message', 'say9', 'broken');"#).unwrap();
    assert_eq!(first(&db, 0).unwrap(), Some(("do it".to_owned(), Some("main".to_owned()))));
    db.execute(r#"insert into log(row, cause, at, kind, key, said) values(3, 0, 0, 'message', '@ann 7', '["message","@ann","","","one"]')"#, []).unwrap();
    db.execute(r#"insert into log(row, cause, at, kind, key, said) values(4, 0, 0, 'message', '@bob 1', '["message","@bob","","","two"]')"#, []).unwrap();
    assert_eq!(first(&db, 0).unwrap(), Some(("one".to_owned(), Some("@ann".to_owned()))));
    assert_eq!(first(&db, 3).unwrap(), Some(("two".to_owned(), Some("@bob".to_owned()))));
  }

  #[test]
  fn what_came_since_the_last_request_comes_in_order_and_by_its_kind() {
    let db = Connection::open_in_memory().unwrap();
    db.execute_batch(TABLES).unwrap();
    db.execute_batch(ENTRY).unwrap();
    for (row, cause, kind) in [(1, 0, "message"), (2, 1, "reply"), (3, 0, "done"), (4, 3, "forget"), (5, 0, "message"), (6, 0, "kit")] {
      db.execute("insert into log(row, cause, at, kind, said) values(?1, ?2, 0, ?3, ?1)", (row, cause, kind)).unwrap();
    }
    let rows = |kind| since(&db, kind).unwrap().1.into_iter().map(|(row, _)| row).collect::<Vec<_>>();
    assert_eq!(rows(None), [3, 4, 5]);
    assert_eq!(rows(Some("forget")), [4]);
    assert_eq!(since(&db, None).unwrap().0, 2);
  }
}
