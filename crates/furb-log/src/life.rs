//! What brings an agent back.

use crate::{Fault, Life, PAGE, Pages, Past, Result};
use rusqlite::{Connection, OptionalExtension as _, params};
use serde_json::value::RawValue;

pub(crate) fn life(db: &Connection) -> Result<Life> {
  let ask = "select base, said, saved, size, clock, waits, chance, made, first, ended from life join long on digest = base";
  Ok(db.query_row(ask, [], |r| Ok(Life {
    base: r.get(0)?, texts: r.get(1)?, saved: r.get(2)?, size: r.get(3)?, clock: r.get(4)?, waits: r.get(5)?, chance: r.get(6)?, made: r.get(7)?, first: r.get(8)?, ended: r.get(9)?,
  }))?)
}

pub(crate) fn end(db: &mut Connection) -> Result<()> {
  let to = db.transaction()?;
  to.execute_batch("delete from page; delete from seen; update life set ended = 1, saved = 0, size = 0, clock = null, waits = '{}';")?;
  to.commit()?;
  Ok(())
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

pub(crate) fn changes(db: &Connection, before: Option<i64>) -> Result<Vec<String>> {
  let mut changes = Vec::new();
  for part in line(db, before)?.into_iter().rev() {
    let mut ask = db.prepare_cached("select said from entry where row between ? and ? and kind in ('furb', 'kit') and cause = 0 and undone is null order by row")?;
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
      let (_, _, _, same, mut new): (String, Option<String>, String, usize, Vec<Box<RawValue>>) = serde_json::from_str(&r.get::<_, String>(0)?)?;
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

pub(crate) fn pages(db: &Connection) -> Result<Pages> {
  let many: i64 = db.query_row("select count(*) from page", [], |r| r.get(0))?;
  let many = usize::try_from(many).unwrap_or(0);
  let mut pages = Pages { at: Vec::with_capacity(many), data: Vec::with_capacity(many * PAGE) };
  let mut ask = db.prepare_cached("select k, data from page")?;
  let mut rows = ask.query([])?;
  while let Some(r) = rows.next()? {
    pages.at.push(usize::try_from(r.get::<_, i64>(0)?).unwrap_or(usize::MAX / PAGE));
    pages.data.extend_from_slice(r.get_ref(1)?.as_blob().map_err(rusqlite::Error::from)?);
  }
  Ok(pages)
}

pub(crate) fn save<'a>(db: &mut Connection, row: i64, size: usize, pages: impl Iterator<Item = (usize, &'a [u8])>) -> Result<()> {
  let to = db.transaction()?;
  {
    let mut put = to.prepare_cached("insert into page values(?1, ?2) on conflict(k) do update set data = ?2")?;
    for (k, data) in pages {
      put.execute(params![i64::try_from(k).unwrap_or(i64::MAX), data])?;
    }
  }
  to.execute("update life set saved = ?, size = ?", params![row, i64::try_from(size).unwrap_or(i64::MAX)])?;
  to.commit()?;
  Ok(())
}

pub(crate) fn seen(db: &Connection, path: &str) -> Result<Option<String>> {
  Ok(db.prepare_cached("select digest from seen where path = ?")?.query_row([path], |r| r.get(0)).optional()?)
}
