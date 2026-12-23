//! The calls that something outside must do.

use crate::{Open, Result, STOP, events::{settled, spend}};
use rusqlite::{Connection, OptionalExtension as _, params};
use std::slice;

pub(crate) fn open_calls(db: &Connection) -> Result<Vec<Open>> {
  let mut ask = db.prepare("select call.agent, call.name, entry.said, call.state from call join entry on entry.agent = call.agent and entry.row = call.row order by entry.n")?;
  let got = ask.query_map([], |r| Ok(Open { agent: r.get(0)?, name: r.get(1)?, said: r.get(2)?, state: r.get(3)? }))?;
  Ok(got.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn state(db: &Connection, agent: &str, name: &str, state: &str) -> Result<()> {
  db.prepare_cached("update call set state = ? where agent = ? and name = ?")?.execute(params![state, agent, name])?;
  Ok(())
}

pub(crate) fn stopped(db: &Connection, agent: &str, name: &str) -> Result<bool> {
  Ok(db.prepare_cached("select 1 from call where agent = ? and name = ? and state = ?")?.exists(params![agent, name, STOP])?)
}

pub(crate) fn settle(db: &mut Connection, settles: &[(String, String)]) -> Result<()> {
  let to = db.transaction()?;
  settled(&to, settles)?;
  to.commit()?;
  Ok(())
}

pub(crate) fn stop(db: &mut Connection, call: &(String, String), said: &str) -> Result<()> {
  let to = db.transaction()?;
  spend(&to, &call.0, said)?;
  settled(&to, slice::from_ref(call))?;
  to.commit()?;
  Ok(())
}

pub(crate) fn question(db: &Connection, agent: &str, name: &str) -> Result<Option<String>> {
  let Some(row) = name.strip_prefix("ask").and_then(|row| row.parse::<i64>().ok()) else { return Ok(None) };
  Ok(db.prepare_cached("select said from entry where agent = ? and row = ? and kind = 'ask' and cause > 0")?.query_row(params![agent, row], |r| r.get(0)).optional()?)
}

pub(crate) fn maker(db: &Connection, name: &str) -> Result<Option<(String, String)>> {
  Ok(db.prepare_cached("select agent, name from call where state = ? and name glob 'agent[0-9]*'")?.query_row([name], |r| Ok((r.get(0)?, r.get(1)?))).optional()?)
}

pub(crate) fn author(db: &Connection, agent: &str, row: i64) -> Result<Option<String>> {
  Ok(db.prepare_cached("select json_extract(said, '$[1]') from entry where agent = ? and row = ? and kind = 'command'")?.query_row(params![agent, row], |r| r.get(0)).optional()?)
}
