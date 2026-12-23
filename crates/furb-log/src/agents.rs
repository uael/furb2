//! What the log holds of each agent.

use crate::{Fault, Kin, Agent, PAGE, Pages, Past, Result, Saved};
use rusqlite::{Connection, OptionalExtension as _, params};
use serde_json::value::RawValue;

pub(crate) fn agents(db: &Connection) -> Result<Vec<Agent>> {
  let mut ask = db.prepare_cached("select name, base, saved, size, clock, chance from agent where base != '' order by name")?;
  let got = ask.query_map([], |r| Ok(Agent { name: r.get(0)?, base: r.get(1)?, saved: Saved { row: r.get(2)?, size: r.get(3)?, clock: r.get(4)? }, chance: r.get(5)? }))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn agent(db: &Connection, name: &str) -> Result<Agent> {
  Ok(db.query_row("select name, base, saved, size, clock, chance from agent where name = ?", [name], |r| Ok(Agent { name: r.get(0)?, base: r.get(1)?, saved: Saved { row: r.get(2)?, size: r.get(3)?, clock: r.get(4)? }, chance: r.get(5)? }))?)
}

pub(crate) fn create(db: &mut Connection, name: &str, base: &str, texts: &str) -> Result<()> {
  let to = db.transaction()?;
  to.execute("insert or ignore into long values(?, ?)", params![base, texts])?;
  to.execute("insert or ignore into agent(name, base, clock, chance) values(?, ?, null, random())", params![name, base])?;
  to.commit()?;
  Ok(())
}

pub(crate) fn texts(db: &Connection, base: &str) -> Result<Option<String>> {
  Ok(db.query_row("select said from long where digest = ?", [base], |r| r.get(0)).optional()?)
}

pub(crate) fn copy(db: &mut Connection, name: &str, source: &str, before: Option<i64>) -> Result<()> {
  let to = db.transaction()?;
  if let Some(row) = before {
    // The saved pages of the source are of a later moment, and so is what it knows of each file.
    to.execute("insert or ignore into agent(name, base, chance, parent, created) select ?1, base, chance, name, ?3 from agent where name = ?2", params![name, source, row - 1])?;
    to.commit()?;
    return Ok(());
  }
  to.execute("insert or ignore into agent(name, base, saved, size, clock, chance, parent, created) select ?1, base, saved, size, clock, chance, name, max(created, coalesce((select max(row) from log where agent = ?2), 0)) from agent where name = ?2", params![name, source])?;
  to.execute("insert or ignore into seen(agent, path, digest) select ?1, path, digest from seen where agent = ?2", params![name, source])?;
  to.execute("insert or ignore into page(agent, k, data) select ?1, k, data from page where agent = ?2", params![name, source])?;
  to.commit()?;
  Ok(())
}

/// Take away what an agent keeps beside its log.
fn clear(to: &Connection, name: &str) -> Result<()> {
  for ask in ["delete from page where agent = ?", "delete from seen where agent = ?", "delete from waits where agent = ?"] {
    to.execute(ask, [name])?;
  }
  Ok(())
}

pub(crate) fn take_back(db: &mut Connection, name: &str) -> Result<()> {
  let to = db.transaction()?;
  clear(&to, name)?;
  to.execute("delete from agent where name = ?", [name])?;
  to.commit()?;
  Ok(())
}

pub(crate) fn named(db: &Connection, name: &str) -> Result<bool> {
  Ok(db.prepare_cached("select 1 from agent where name = ?")?.exists([name])?)
}

/// An agent with no base runs no more.
pub(crate) fn retire(db: &mut Connection, name: &str) -> Result<()> {
  let to = db.transaction()?;
  clear(&to, name)?;
  to.execute("update agent set base = '', saved = 0, size = 0 where name = ?", [name])?;
  to.commit()?;
  Ok(())
}

pub(crate) fn kin(db: &Connection, name: &str) -> Result<Kin> {
  let ask = "select parent, (select json_extract(entry.said, '$[3].by') from log join entry on entry.n = log.n where log.agent = name and log.key = 'created') from agent where name = ?";
  Ok(db.prepare_cached(ask)?.query_row([name], |r| Ok(Kin { source: r.get(0)?, by: r.get(1)? }))?)
}

pub(crate) fn past(db: &Connection, agent: &str, after: i64, before: Option<i64>) -> Result<Vec<Past>> {
  let mut past: Vec<Past> = Vec::new();
  for (name, from, upto) in line(db, agent, before)?.into_iter().rev() {
    let mut ask = db.prepare_cached("select row, cause, at, said from entry where agent = ? and row > ? and row >= ? and row <= ? and undone is null order by row")?;
    let mut rows = ask.query(params![name, after, from, upto])?;
    while let Some(r) = rows.next()? {
      let (row, cause, at, said): (i64, i64, f64, String) = (r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?);
      if cause == 0 {
        past.push(Past { row, at, said, calls: Vec::new() });
      } else if let Some(event) = past.last_mut().filter(|event| event.row == cause) {
        event.calls.push(said);
      } else {
        return Err(Fault(format!("row {row} of {name} names the event {cause}, which does not stand before it")));
      }
    }
  }
  Ok(past)
}

pub(crate) fn changes(db: &Connection, agent: &str, before: Option<i64>) -> Result<Vec<String>> {
  let mut changes = Vec::new();
  for (name, from, upto) in line(db, agent, before)?.into_iter().rev() {
    let mut ask = db.prepare_cached("select said from entry where agent = ? and row between ? and ? and kind in ('furb', 'kit') and cause = 0 and undone is null order by row")?;
    let got = ask.query_map(params![name, from, upto], |r| r.get(0))?;
    changes.extend(got.collect::<rusqlite::Result<Vec<String>>>()?);
  }
  Ok(changes)
}

pub(crate) fn sent(db: &Connection, agent: &str, before: Option<i64>) -> Result<Vec<Box<RawValue>>> {
  let (mut history, mut need): (Vec<Box<RawValue>>, usize) = (Vec::new(), usize::MAX);
  for (name, from, upto) in line(db, agent, before)? {
    let mut ask = db.prepare_cached("select said from entry where agent = ? and row between ? and ? and kind = 'reply' and cause > 0 order by row desc")?;
    let mut rows = ask.query(params![name, from, upto])?;
    while need > 0 && let Some(r) = rows.next()? {
      let (_, _, _, same, mut new): (String, Option<String>, String, usize, Vec<Box<RawValue>>) = serde_json::from_str(&r.get::<_, String>(0)?)?;
      new.truncate(need.saturating_sub(same));
      new.append(&mut history);
      (history, need) = (new, need.min(same));
    }
  }
  Ok(history)
}

pub(crate) fn pages(db: &Connection, agent: &str) -> Result<Pages> {
  let many: i64 = db.query_row("select count(*) from page where agent = ?", [agent], |r| r.get(0))?;
  let many = usize::try_from(many).unwrap_or(0);
  let mut pages = Pages { at: Vec::with_capacity(many), data: Vec::with_capacity(many * PAGE) };
  let mut ask = db.prepare_cached("select k, data from page where agent = ?")?;
  let mut rows = ask.query([agent])?;
  while let Some(r) = rows.next()? {
    pages.at.push(usize::try_from(r.get::<_, i64>(0)?).unwrap_or(usize::MAX / PAGE));
    pages.data.extend_from_slice(r.get_ref(1)?.as_blob().map_err(rusqlite::Error::from)?);
  }
  Ok(pages)
}

pub(crate) fn save<'a>(db: &mut Connection, agent: &str, saved: &Saved, pages: impl Iterator<Item = (usize, &'a [u8])>) -> Result<()> {
  let to = db.transaction()?;
  {
    let mut put = to.prepare_cached("insert into page values(?1, ?2, ?3) on conflict(agent, k) do update set data = ?3")?;
    for (k, data) in pages {
      put.execute(params![agent, i64::try_from(k).unwrap_or(i64::MAX), data])?;
    }
  }
  to.execute("update agent set saved = ?, size = ?, clock = ? where name = ?", params![saved.row, saved.size, saved.clock, agent])?;
  to.commit()?;
  Ok(())
}

pub(crate) fn saw(db: &Connection, agent: &str, path: &str, digest: &str) -> Result<()> {
  db.prepare_cached("insert into seen values(?1, ?2, ?3) on conflict(agent, path) do update set digest = ?3")?.execute(params![agent, path, digest])?;
  Ok(())
}

pub(crate) fn seen(db: &Connection, agent: &str, path: &str) -> Result<Option<String>> {
  Ok(db.prepare_cached("select digest from seen where agent = ? and path = ?")?.query_row(params![agent, path], |r| r.get(0)).optional()?)
}

/// The rows that an agent goes on from, the newest first: the name in which they stand, the first and the last. An agent that went back has a
/// part of its own rows for each time, and a copy has parts of its source.
pub(crate) fn line(db: &Connection, agent: &str, before: Option<i64>) -> Result<Vec<(String, i64, i64)>> {
  let mut back = db.prepare_cached("select row, json_extract(said, '$[1]') from entry where agent = ? and kind = 'back' and cause = 0 and undone is null and row <= ? order by row desc limit 1")?;
  let mut source = db.prepare_cached("select parent, created from agent where name = ? and parent is not null")?;
  let (mut parts, mut name, mut upto) = (Vec::new(), agent.to_owned(), before.map_or(i64::MAX, |row| row - 1));
  loop {
    if let Some((row, to)) = back.query_row(params![name, upto], |r| Ok((r.get::<_, i64>(0)?, r.get::<_, i64>(1)?))).optional()? {
      parts.push((name.clone(), row, upto));
      upto = to - 1;
      continue;
    }
    parts.push((name.clone(), 0, upto));
    let Some((parent, created)) = source.query_row([&name], |r| Ok((r.get(0)?, r.get::<_, i64>(1)?))).optional()? else { return Ok(parts) };
    (name, upto) = (parent, upto.min(created));
  }
}

pub(crate) fn moment(db: &Connection, agent: &str, row: i64) -> Result<Option<i64>> {
  let mut ask = db.prepare_cached("select coalesce(nullif(log.cause, 0), log.row) as event from log join log as created on created.agent = log.agent and created.key = 'created' where log.agent = ? and log.row = ? and event > created.row")?;
  Ok(ask.query_row(params![agent, row], |r| r.get(0)).optional()?)
}
