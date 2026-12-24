//! What brings an agent back.

use crate::{Fault, Left, Life, Past, Result, Said, events::digested};
use rusqlite::{Connection, OptionalExtension as _};
use serde_json::value::RawValue;

pub(crate) fn life(db: &Connection) -> Result<Life> {
  let ask = "select base, said, clock, waits, chance, made, first, ended from life join long on digest = base";
  Ok(db.query_row(ask, [], |r| Ok(Life {
    base: r.get(0)?, texts: r.get(1)?, clock: r.get(2)?, waits: r.get(3)?, chance: r.get(4)?, made: r.get(5)?, first: r.get(6)?, ended: r.get(7)?,
  }))?)
}

pub(crate) fn renew(db: &Connection, base: &str, texts: &str) -> Result<bool> {
  digested(db, base, texts)?;
  Ok(db.execute("update life set base = ?1 where base <> ?1 and not exists (select 1 from log)", [base])? > 0)
}

pub(crate) fn end(db: &mut Connection) -> Result<()> {
  let to = db.transaction()?;
  to.execute_batch("delete from seen; delete from rest; update life set ended = 1, clock = null, waits = '{}';")?;
  to.commit()?;
  Ok(())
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

/// The first word that somebody else said to the agent on its line, and how many there are. A person who speaks to people says none to it.
pub(crate) fn heard(db: &Connection, before: Option<i64>) -> Result<Option<Said>> {
  let mut ask = db.prepare_cached("
    select row, coalesce(cast(said ->> iif(kind = 'ask', '$[3]', '$[4]') as text), '') from entry where row between ? and ? and cause = 0 and undone is null
      and row > (select row from log where key = (select made from life)) and kind in ('ask', 'message')
      and iif(kind = 'ask', said ->> '$[5]', said ->> '$[1]') not in ('furb', (select first ->> '$[1]' from life)) and (kind = 'ask' or said ->> '$[2]' not glob '@*') order by row")?;
  let mut first: Option<Said> = None;
  for part in line(db, before)?.into_iter().rev() {
    let mut rows = ask.query(part)?;
    while let Some(r) = rows.next()? {
      if let Some(first) = &mut first { first.many += 1 } else { first = Some(Said { row: r.get(0)?, text: r.get(1)?, many: 1 }) }
    }
  }
  Ok(first)
}

pub(crate) fn left(db: &Connection) -> Result<Vec<Left>> {
  let mut ask = db.prepare_cached("select at from entry where row = ? and key is not null")?;
  let mut all = Vec::new();
  for (row, _) in line(db, None)?.into_iter().filter(|(row, _)| *row > 0) {
    if let Some(at) = ask.query_row([row], |r| r.get(0)).optional()? && let Some(said) = heard(db, Some(row))? {
      all.push(Left { row, at, said });
    }
  }
  Ok(all)
}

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

pub(crate) fn changes(db: &Connection, before: Option<i64>) -> Result<Vec<String>> {
  let mut changes = Vec::new();
  for part in line(db, before)?.into_iter().rev() {
    let mut ask = db.prepare_cached(CHANGES)?;
    changes.extend(ask.query_map(part, |r| r.get(0))?.collect::<rusqlite::Result<Vec<String>>>()?);
  }
  Ok(changes)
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
  use super::{CHANGES, changes};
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
    assert_eq!(changes(&db, None).unwrap(), ["1", "3", "4", "5"]);
    assert_eq!(changes(&db, Some(4)).unwrap(), ["1", "3"]);
    assert_eq!(db.prepare_cached(CHANGES).unwrap().get_status(StatementStatus::Sort), 0);
  }
}
