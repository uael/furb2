//! The acts that something outside must do.

use crate::{Open, Result, STOP, events::settled};
use rusqlite::{Connection, OptionalExtension as _, params};

pub(crate) fn open_acts(db: &Connection) -> Result<Vec<Open>> {
  let mut ask = db.prepare("select act.mind, act.name, fact.said, act.state from act join fact on fact.mind = act.mind and fact.row = act.row order by fact.n")?;
  let got = ask.query_map([], |r| Ok(Open { mind: r.get(0)?, name: r.get(1)?, said: r.get(2)?, state: r.get(3)? }))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn state(db: &Connection, mind: &str, name: &str, state: &str) -> Result<()> {
  db.prepare_cached("update act set state = ? where mind = ? and name = ?")?.execute(params![state, mind, name])?;
  Ok(())
}

pub(crate) fn stopped(db: &Connection, mind: &str, name: &str) -> Result<bool> {
  Ok(db.prepare_cached("select 1 from act where mind = ? and name = ? and state = ?")?.exists(params![mind, name, STOP])?)
}

pub(crate) fn settle(db: &mut Connection, settles: &[(String, String)]) -> Result<()> {
  let to = db.transaction()?;
  settled(&to, settles)?;
  to.commit()?;
  Ok(())
}

pub(crate) fn question(db: &Connection, mind: &str, name: &str) -> Result<Option<String>> {
  let Some(row) = name.strip_prefix("prompt").and_then(|row| row.parse::<i64>().ok()) else { return Ok(None) };
  Ok(db.prepare_cached("select said from fact where mind = ? and row = ? and kind = 'prompt' and cause > 0")?.query_row(params![mind, row], |r| r.get(0)).optional()?)
}

pub(crate) fn maker(db: &Connection, name: &str) -> Result<Option<(String, String)>> {
  Ok(db.prepare_cached("select mind, name from act where state = ? and name glob 'mind[0-9]*'")?.query_row([name], |r| Ok((r.get(0)?, r.get(1)?))).optional()?)
}

pub(crate) fn author(db: &Connection, mind: &str, row: i64) -> Result<Option<String>> {
  Ok(db.prepare_cached("select json_extract(said, '$[1]') from fact where mind = ? and row = ? and kind = 'command'")?.query_row(params![mind, row], |r| r.get(0)).optional()?)
}
