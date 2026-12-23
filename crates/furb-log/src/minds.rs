//! What the log holds of each mind.

use crate::{Fault, Kin, Mind, Past, Result, Saved};
use rusqlite::{Connection, OptionalExtension as _, params};
use serde_json::value::RawValue;

pub(crate) fn minds(db: &Connection) -> Result<Vec<Mind>> {
  let mut ask = db.prepare_cached("select name, base, saved, size, clock, chance from mind where base != '' order by name")?;
  let got = ask.query_map([], |r| Ok(Mind { name: r.get(0)?, base: r.get(1)?, saved: Saved { row: r.get(2)?, size: r.get(3)?, clock: r.get(4)? }, chance: r.get(5)? }))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn mind(db: &Connection, name: &str) -> Result<Mind> {
  Ok(db.query_row("select name, base, saved, size, clock, chance from mind where name = ?", [name], |r| Ok(Mind { name: r.get(0)?, base: r.get(1)?, saved: Saved { row: r.get(2)?, size: r.get(3)?, clock: r.get(4)? }, chance: r.get(5)? }))?)
}

pub(crate) fn birth(db: &Connection, name: &str, base: &str) -> Result<()> {
  db.execute("insert or ignore into mind(name, base, clock, chance) values(?, ?, null, random())", params![name, base])?;
  Ok(())
}

pub(crate) fn copy(db: &mut Connection, name: &str, source: &str, before: Option<i64>) -> Result<()> {
  let to = db.transaction()?;
  if let Some(row) = before {
    // The saved pages of the source are of a later moment, and so is what it knows of each file.
    to.execute("insert or ignore into mind(name, base, chance, parent, born) select ?1, base, chance, name, ?3 from mind where name = ?2", params![name, source, row - 1])?;
    to.commit()?;
    return Ok(());
  }
  to.execute("insert or ignore into mind(name, base, saved, size, clock, chance, parent, born) select ?1, base, saved, size, clock, chance, name, max(born, coalesce((select max(row) from log where mind = ?2), 0)) from mind where name = ?2", params![name, source])?;
  to.execute("insert or ignore into seen(mind, path, digest) select ?1, path, digest from seen where mind = ?2", params![name, source])?;
  to.execute("insert or ignore into page(mind, k, data) select ?1, k, data from page where mind = ?2", params![name, source])?;
  to.commit()?;
  Ok(())
}

pub(crate) fn unborn(db: &mut Connection, name: &str) -> Result<()> {
  let to = db.transaction()?;
  for table in ["page", "seen", "waits"] {
    to.execute(&format!("delete from {table} where mind = ?"), [name])?;
  }
  to.execute("delete from mind where name = ?", [name])?;
  to.commit()?;
  Ok(())
}

pub(crate) fn named(db: &Connection, name: &str) -> Result<bool> {
  Ok(db.prepare_cached("select 1 from mind where name = ?")?.exists([name])?)
}

/// A mind with no base runs no more.
pub(crate) fn retire(db: &mut Connection, name: &str) -> Result<()> {
  let to = db.transaction()?;
  for table in ["page", "seen", "waits"] {
    to.execute(&format!("delete from {table} where mind = ?"), [name])?;
  }
  to.execute("update mind set base = '', saved = 0, size = 0 where name = ?", [name])?;
  to.commit()?;
  Ok(())
}

pub(crate) fn kin(db: &Connection, name: &str) -> Result<Kin> {
  let ask = "select parent, (select json_extract(fact.said, '$[3].by') from log join fact on fact.n = log.n where log.mind = name and log.key = 'born') from mind where name = ?";
  Ok(db.prepare_cached(ask)?.query_row([name], |r| Ok(Kin { source: r.get(0)?, by: r.get(1)? }))?)
}

pub(crate) fn past(db: &Connection, mind: &str, after: i64, before: Option<i64>) -> Result<Vec<Past>> {
  let mut past: Vec<Past> = Vec::new();
  for (name, from, upto) in line(db, mind, before)?.into_iter().rev() {
    let mut ask = db.prepare_cached("select row, cause, at, said from fact where mind = ? and row > ? and row >= ? and row <= ? and cut is null order by row")?;
    let mut rows = ask.query(params![name, after, from, upto])?;
    while let Some(r) = rows.next()? {
      let (row, cause, at, said): (i64, i64, f64, String) = (r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?);
      if cause == 0 {
        past.push(Past { row, at, said, acts: Vec::new() });
      } else if let Some(event) = past.last_mut().filter(|event| event.row == cause) {
        event.acts.push(said);
      } else {
        return Err(Fault(format!("row {row} of {name} names the event {cause}, which does not stand before it")));
      }
    }
  }
  Ok(past)
}

pub(crate) fn changes(db: &Connection, mind: &str, before: Option<i64>) -> Result<Vec<String>> {
  let mut changes = Vec::new();
  for (name, from, upto) in line(db, mind, before)?.into_iter().rev() {
    let mut ask = db.prepare_cached("select said from fact where mind = ? and row between ? and ? and kind in ('furb', 'kit') and cause = 0 and cut is null order by row")?;
    let got = ask.query_map(params![name, from, upto], |r| r.get(0))?;
    changes.extend(got.collect::<rusqlite::Result<Vec<String>>>()?);
  }
  Ok(changes)
}

pub(crate) fn asked(db: &Connection, mind: &str, before: Option<i64>) -> Result<Vec<Box<RawValue>>> {
  let (mut turns, mut need): (Vec<Box<RawValue>>, usize) = (Vec::new(), usize::MAX);
  for (name, from, upto) in line(db, mind, before)? {
    let mut ask = db.prepare_cached("select said from fact where mind = ? and row between ? and ? and kind = 'reply' and cause > 0 order by row desc")?;
    let mut rows = ask.query(params![name, from, upto])?;
    while need > 0 && let Some(r) = rows.next()? {
      let (_, _, _, same, mut new): (String, Option<String>, String, usize, Vec<Box<RawValue>>) = serde_json::from_str(&r.get::<_, String>(0)?)?;
      new.truncate(need.saturating_sub(same));
      new.append(&mut turns);
      (turns, need) = (new, need.min(same));
    }
  }
  Ok(turns)
}

pub(crate) fn pages(db: &Connection, mind: &str) -> Result<Vec<(usize, Vec<u8>)>> {
  let mut ask = db.prepare_cached("select k, data from page where mind = ?")?;
  let got = ask.query_map([mind], |r| Ok((usize::try_from(r.get::<_, i64>(0)?).unwrap_or(usize::MAX), r.get(1)?)))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn save<'a>(db: &mut Connection, mind: &str, saved: &Saved, pages: impl Iterator<Item = (usize, &'a [u8])>) -> Result<()> {
  let to = db.transaction()?;
  {
    let mut put = to.prepare_cached("insert into page values(?1, ?2, ?3) on conflict(mind, k) do update set data = ?3")?;
    for (k, data) in pages {
      put.execute(params![mind, i64::try_from(k).unwrap_or(i64::MAX), data])?;
    }
  }
  to.execute("update mind set saved = ?, size = ?, clock = ? where name = ?", params![saved.row, saved.size, saved.clock, mind])?;
  to.commit()?;
  Ok(())
}

pub(crate) fn saw(db: &Connection, mind: &str, path: &str, digest: &str) -> Result<()> {
  db.prepare_cached("insert into seen values(?1, ?2, ?3) on conflict(mind, path) do update set digest = ?3")?.execute(params![mind, path, digest])?;
  Ok(())
}

pub(crate) fn seen(db: &Connection, mind: &str, path: &str) -> Result<Option<String>> {
  Ok(db.prepare_cached("select digest from seen where mind = ? and path = ?")?.query_row(params![mind, path], |r| r.get(0)).optional()?)
}

/// The rows that a mind goes on from, the newest first: the name in which they stand, the first and the last. A mind that went back has a
/// part of its own rows for each time, and a copy has parts of its source.
pub(crate) fn line(db: &Connection, mind: &str, before: Option<i64>) -> Result<Vec<(String, i64, i64)>> {
  let mut back = db.prepare_cached("select row, json_extract(said, '$[1]') from fact where mind = ? and kind = 'back' and cause = 0 and cut is null and row <= ? order by row desc limit 1")?;
  let mut source = db.prepare_cached("select parent, born from mind where name = ? and parent is not null")?;
  let (mut parts, mut name, mut upto) = (Vec::new(), mind.to_owned(), before.map_or(i64::MAX, |row| row - 1));
  loop {
    if let Some((row, to)) = back.query_row(params![name, upto], |r| Ok((r.get::<_, i64>(0)?, r.get::<_, i64>(1)?))).optional()? {
      parts.push((name.clone(), row, upto));
      upto = to - 1;
      continue;
    }
    parts.push((name.clone(), 0, upto));
    let Some((parent, born)) = source.query_row([&name], |r| Ok((r.get(0)?, r.get::<_, i64>(1)?))).optional()? else { return Ok(parts) };
    (name, upto) = (parent, upto.min(born));
  }
}

pub(crate) fn moment(db: &Connection, mind: &str, row: i64) -> Result<Option<i64>> {
  let mut ask = db.prepare_cached("select coalesce(nullif(log.cause, 0), log.row) as event from log join log as born on born.mind = log.mind and born.key = 'born' where log.mind = ? and log.row = ? and event > born.row")?;
  Ok(ask.query_row(params![mind, row], |r| r.get(0)).optional()?)
}
