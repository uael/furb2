//! What brings an agent back.

use crate::{Fault, Life, Past, Result};
use rusqlite::{Connection, OptionalExtension as _};
use serde_json::value::RawValue;

pub(crate) fn life(db: &Connection) -> Result<Life> {
  let ask = "select base, said, clock, waits, chance, made, first, ended from life join long on digest = base";
  Ok(db.query_row(ask, [], |r| Ok(Life {
    base: r.get(0)?, texts: r.get(1)?, clock: r.get(2)?, waits: r.get(3)?, chance: r.get(4)?, made: r.get(5)?, first: r.get(6)?, ended: r.get(7)?,
  }))?)
}

pub(crate) fn end(db: &mut Connection) -> Result<()> {
  let to = db.transaction()?;
  to.execute_batch("delete from seen; update life set ended = 1, clock = null, waits = '{}';")?;
  to.commit()?;
  Ok(())
}

pub(crate) fn past(db: &Connection, after: i64) -> Result<Vec<Past>> {
  let mut past: Vec<Past> = Vec::new();
  let mut ask = db.prepare_cached("select row, cause, at, said from entry where row > ? and undone is null order by row")?;
  let mut rows = ask.query([after])?;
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
  Ok(past)
}

pub(crate) fn changes(db: &Connection) -> Result<Vec<String>> {
  let mut ask = db.prepare_cached("select said from entry where kind in ('furb', 'kit') and cause = 0 and undone is null order by row")?;
  Ok(ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn sent(db: &Connection) -> Result<Vec<Box<RawValue>>> {
  let (mut history, mut need): (Vec<Box<RawValue>>, usize) = (Vec::new(), usize::MAX);
  let mut ask = db.prepare_cached("select said from entry where kind = 'reply' and cause > 0 order by row desc")?;
  let mut rows = ask.query([])?;
  while need > 0 && let Some(r) = rows.next()? {
    let (_, _, _, same, mut new): (String, Option<String>, String, usize, Vec<Box<RawValue>>) = serde_json::from_str(&r.get::<_, String>(0)?)?;
    new.truncate(need.saturating_sub(same));
    new.append(&mut history);
    (history, need) = (new, need.min(same));
  }
  Ok(history)
}

pub(crate) fn seen(db: &Connection, path: &str) -> Result<Option<String>> {
  Ok(db.prepare_cached("select digest from seen where path = ?")?.query_row([path], |r| r.get(0)).optional()?)
}
