//! What brings an agent back.

use crate::{Fault, Life, Past, Result, events::digested};
use furb_machine::files::digest;
use rusqlite::{Connection, OptionalExtension as _};
use serde_json::value::RawValue;

pub(crate) fn life(db: &Connection) -> Result<Life> {
  let ask = "select base, long.said, clock, waits, chance, made, first, ended, cast(1000 * coalesce(at, unixepoch('subsec')) as integer), row from life join long on digest = base left join log on key = made";
  Ok(db.query_row(ask, [], |r| Ok(Life {
    base: r.get(0)?, texts: r.get(1)?, clock: r.get(2)?, waits: r.get(3)?, chance: r.get(4)?, made: r.get(5)?, first: r.get(6)?, ended: r.get(7)?, since: r.get(8)?, born: r.get(9)?,
  }))?)
}

pub(crate) fn renew(db: &Connection, texts: &str) -> Result<bool> {
  let base = &digest(texts.as_bytes());
  digested(db, base, texts)?;
  Ok(db.execute("update life set base = ?1 where base <> ?1 and not exists (select 1 from log)", [base])? > 0)
}

pub(crate) fn end(db: &Connection) -> Result<()> {
  let to = db.unchecked_transaction()?;
  to.execute_batch("delete from seen; delete from rest; update life set ended = 1, clock = null, waits = '{}';")?;
  Ok(to.commit()?)
}

pub(crate) fn rest(db: &Connection, since: Option<f64>) -> Result<()> {
  match since {
    Some(since) => db.execute("insert or replace into rest values(1, ?)", [since])?,
    None => db.execute("delete from rest", [])?,
  };
  Ok(())
}

pub(crate) fn rests(db: &Connection) -> Result<Option<f64>> {
  Ok(db.query_row("select since from rest", [], |r| r.get(0)).optional()?)
}

/// The rows that the agent goes on from, the newest part first, each by its first and its last row. Each time that it went back begins a part.
pub(crate) fn line(db: &Connection, before: Option<i64>) -> Result<Vec<(i64, i64)>> {
  let mut back = db.prepare_cached("select row, json_extract(said, '$[1]') from entry where kind = 'back' and cause = 0 and undone is null and row <= ? order by row desc limit 1")?;
  let (mut parts, mut upto) = (Vec::new(), before.map_or(i64::MAX, |row| row - 1));
  while let Some((row, to)) = back.query_row([upto], |r| Ok((r.get::<_, i64>(0)?, r.get::<_, i64>(1)?))).optional()? {
    parts.push((row, upto));
    upto = to - 1;
  }
  parts.push((0, upto));
  Ok(parts)
}

/// Whether the agent goes on from this row.
pub(crate) fn holds(db: &Connection, before: Option<i64>, row: i64) -> Result<bool> {
  Ok(line(db, before)?.iter().any(|(from, upto)| (*from..=*upto).contains(&row)))
}

/// The row of the first word that somebody else said to the agent on its line, and how many there are. A person who speaks to people says none to it.
pub(crate) fn heard(db: &Connection, before: Option<i64>) -> Result<Option<(i64, i64)>> {
  let mut ask = db.prepare_cached("
    select min(row), count(*) from entry where row between ? and ? and cause = 0 and undone is null
      and row > (select row from log where key = (select made from life)) and kind in ('ask', 'message')
      and iif(kind = 'ask', said ->> '$[5]', said ->> '$[1]') not in ('furb', (select first ->> '$[1]' from life)) and (kind = 'ask' or said ->> '$[2]' not glob '@*')")?;
  let (mut first, mut many) = (None, 0);
  for part in line(db, before)?.into_iter().rev() {
    let (row, more): (Option<i64>, i64) = ask.query_row(part, |r| Ok((r.get(0)?, r.get(1)?)))?;
    (first, many) = (first.or(row), many + more);
  }
  Ok(first.map(|row| (row, many)))
}

pub(crate) fn went_back(db: &Connection) -> Result<Option<i64>> { Ok(line(db, None)?.first().map(|(row, _)| *row).filter(|row| *row > 0)) }

pub(crate) fn returned(db: &Connection) -> Result<Option<(i64, String)>> {
  let ask = "select row, key from (select row, kind, key from entry where cause = 0 order by row desc limit 1) where kind = 'back' and key is not null";
  Ok(db.query_row(ask, [], |r| Ok((r.get(0)?, r.get(1)?))).optional()?)
}

pub(crate) fn moment(db: &Connection, row: i64) -> Result<Option<i64>> {
  let ask = "select coalesce(nullif(log.cause, 0), log.row) as event from log join log as first on first.key = (select made from life) where log.row = ? and event > first.row";
  Ok(db.prepare_cached(ask)?.query_row([row], |r| r.get(0)).optional()?)
}

pub(crate) fn past(db: &Connection, after: i64, before: Option<i64>) -> Result<Vec<Past>> {
  let mut past: Vec<Past> = Vec::new();
  for (from, upto) in line(db, before)?.into_iter().rev() {
    let mut ask = db.prepare_cached("select row, cause, at, said from entry where row between ? and ? and undone is null order by row")?;
    let mut rows = ask.query([from.max(after + 1), upto])?;
    while let Some(r) = rows.next()? {
      let (row, cause, at, said): (i64, i64, f64, String) = (r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?);
      if cause == 0 {
        past.push(Past { row, at, said, calls: Vec::new() });
      } else if let Some(event) = past.last_mut().filter(|event| event.row == cause) {
        event.calls.push(said);
      } else {
        return Err(Fault(format!("row {row} names the event {cause}, which does not stand before it")));
      }
    }
  }
  Ok(past)
}

/// The rows come first and in order, and then each text by its row. In one select SQLite sorted all the texts, which it writes to the disk past
/// some MB: each agent that woke held its session for a second.
const CHANGES: &str = "select said from entry where row in (select row from log where kind in ('furb', 'kit') and row between ? and ? and cause = 0 and undone is null) order by row";

pub(crate) fn changes(db: &Connection, before: Option<i64>) -> Result<(Option<String>, Vec<String>)> {
  let stood: Option<(i64, String)> = db.query_row("select row, texts from stood", [], |r| Ok((r.get(0)?, r.get(1)?))).optional()?;
  // The way to a row never changes, so what stood there counts for each line that goes through it, also after the agent went back.
  let (after, texts) = match stood {
    Some((row, texts)) if holds(db, before, row)? => (row, Some(texts)),
    _ => (0, None),
  };
  let mut changes = Vec::new();
  for (from, upto) in line(db, before)?.into_iter().rev() {
    let mut ask = db.prepare_cached(CHANGES)?;
    changes.extend(ask.query_map([from.max(after + 1), upto], |r| r.get(0))?.collect::<rusqlite::Result<Vec<String>>>()?);
  }
  Ok((texts, changes))
}

pub(crate) fn keep_texts(db: &Connection, texts: &str) -> Result<()> {
  db.execute("insert or replace into stood select 1, row, ? from log order by row desc limit 1", [texts])?;
  Ok(())
}

pub(crate) fn sent(db: &Connection, before: Option<i64>) -> Result<Vec<Box<RawValue>>> {
  let (mut history, mut need): (Vec<Box<RawValue>>, usize) = (Vec::new(), usize::MAX);
  for part in line(db, before)? {
    let mut ask = db.prepare_cached("select said from entry where row between ? and ? and kind = 'reply' and cause > 0 order by row desc")?;
    let mut rows = ask.query(part)?;
    while need > 0 && let Some(r) = rows.next()? {
      // An older furb kept one with other words too. It asked no model, so nothing of it was sent.
      let Ok((_, _, _, same, mut new)) = serde_json::from_str::<(String, Option<String>, String, usize, Vec<Box<RawValue>>)>(&r.get::<_, String>(0)?) else { continue };
      new.truncate(need.saturating_sub(same));
      new.append(&mut history);
      (history, need) = (new, need.min(same));
    }
  }
  Ok(history)
}

pub(crate) fn system(db: &Connection) -> Result<Option<String>> {
  Ok(db.query_row("select said from system", [], |r| r.get(0)).optional()?)
}

pub(crate) fn keep_system(db: &Connection, text: &str) -> Result<()> {
  db.execute("insert or replace into system values(1, ?)", [text])?;
  Ok(())
}

pub(crate) fn seen(db: &Connection, path: &str) -> Result<Option<String>> {
  Ok(db.prepare_cached("select digest from seen where path = ?")?.query_row([path], |r| r.get(0)).optional()?)
}

#[cfg(test)]
mod tests {
  use super::{CHANGES, changes, keep_texts};
  use crate::tables::{ENTRY, TABLES};
  use rusqlite::{Connection, StatementStatus};

  /// Each landing gives each agent a text or more, and all of them were sorted on the disk whenever one woke.
  #[test]
  fn the_texts_that_an_agent_heard_come_in_order_and_are_not_sorted() {
    let db = Connection::open_in_memory().unwrap();
    db.execute_batch(TABLES).unwrap();
    db.execute_batch(ENTRY).unwrap();
    let kinds = ["kit", "message", "furb", "kit", "furb"];
    for (row, kind) in (1_i64..).zip(kinds) {
      db.execute("insert into log(row, cause, at, kind, said) values(?1, 0, 0, ?2, ?1)", (row, kind)).unwrap();
    }
    let said = |before| changes(&db, before).unwrap();
    assert_eq!(said(None), (None, ["1", "3", "4", "5"].map(str::to_owned).to_vec()));
    assert_eq!(said(Some(4)), (None, ["1", "3"].map(str::to_owned).to_vec()));
    assert_eq!(db.prepare_cached(CHANGES).unwrap().get_status(StatementStatus::Sort), 0);
  }

  /// All that an agent heard since its birth was read at each wake, 12 MB after a day.
  #[test]
  fn what_stood_at_a_row_counts_only_for_a_line_through_that_row() {
    let db = Connection::open_in_memory().unwrap();
    db.execute_batch(TABLES).unwrap();
    db.execute_batch(ENTRY).unwrap();
    let put = |row: i64, kind: &str, said: &str| db.execute("insert into log(row, cause, at, kind, said) values(?1, 0, 0, ?2, ?3)", (row, kind, said)).unwrap();
    let said = |before| changes(&db, before).unwrap();
    keep_texts(&db, "none").unwrap();
    assert_eq!(said(None), (None, vec![]));
    put(1, "kit", "1");
    put(2, "kit", "2");
    put(3, "message", "3");
    keep_texts(&db, "at 3").unwrap();
    put(4, "kit", "4");
    let kept = Some("at 3".to_owned());
    assert_eq!(said(None), (kept.clone(), vec!["4".to_owned()]));
    assert_eq!(said(Some(4)), (kept.clone(), vec![]));
    assert_eq!(said(Some(3)), (None, vec!["1".to_owned(), "2".to_owned()]));
    put(5, "back", r#"["back", 4]"#);
    put(6, "kit", "6");
    assert_eq!(said(None), (kept, vec!["6".to_owned()]));
    put(7, "back", r#"["back", 2]"#);
    put(8, "kit", "8");
    assert_eq!(said(None), (None, vec!["1".to_owned(), "8".to_owned()]));
  }
}
