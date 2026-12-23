//! The calls that something outside must do.

use crate::{Open, Result, STOP};
use rusqlite::{Connection, OptionalExtension as _};
use serde_json::Value;

pub(crate) fn open_calls(db: &Connection) -> Result<Vec<Open>> {
  let mut ask = db.prepare("select name, said, state from call join entry using(row) order by row")?;
  Ok(ask.query_map([], |r| Ok(Open { name: r.get(0)?, said: r.get(1)?, state: r.get(2)? }))?.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn state(db: &Connection, name: &str, state: &str) -> Result<()> {
  db.prepare_cached("update call set state = ? where name = ?")?.execute([state, name])?;
  Ok(())
}

pub(crate) fn stopped(db: &Connection, name: &str) -> Result<bool> {
  Ok(db.prepare_cached("select 1 from call where name = ? and state = ?")?.exists([name, STOP])?)
}

pub(crate) fn settle(db: &Connection, name: &str) -> Result<()> {
  db.prepare_cached("delete from call where name = ?")?.execute([name])?;
  Ok(())
}

/// The row that the name of an ask holds.
pub(crate) fn row(name: &str) -> Option<i64> {
  name.strip_prefix("ask")?.parse().ok()
}

pub(crate) fn question(db: &Connection, name: &str) -> Result<Option<String>> {
  Ok(db.prepare_cached("select said from entry where row = ? and kind = 'ask' and cause > 0")?.query_row([row(name)], |r| r.get(0)).optional()?)
}

pub(crate) fn answer(db: &Connection, name: &str) -> Result<Option<Value>> {
  let mut ask = db.prepare_cached("select said from entry where kind = 'answer' and cause > 0 and row > ?1 and json_extract(said, '$[2]') = ?2 limit 1")?;
  let said: Option<String> = ask.query_row(rusqlite::params![row(name), name], |r| r.get(0)).optional()?;
  Ok(said.map(|said| serde_json::from_str::<(Value, Value, Value, Value)>(&said)).transpose()?.map(|(.., value)| value))
}

pub(crate) fn author(db: &Connection, row: i64) -> Result<Option<String>> {
  Ok(db.prepare_cached("select json_extract(said, '$[1]') from entry where row = ? and kind = 'command'")?.query_row([row], |r| r.get(0)).optional()?)
}
