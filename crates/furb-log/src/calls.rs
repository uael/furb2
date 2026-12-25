//! The calls that something outside must do.

use crate::{Open, Result, STOP, events::spend, life::holds};
use rusqlite::{Connection, OptionalExtension as _, params};
use serde_json::Value;
use std::result;

pub(crate) fn open_calls(db: &Connection) -> Result<Vec<Open>> {
  let mut ask = db.prepare("select name, said, state from call join entry using(row) order by row")?;
  Ok(ask.query_map([], |r| Ok(Open { name: r.get(0)?, said: r.get(1)?, state: r.get(2)? }))?.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn state(db: &Connection, name: &str, state: &str) -> Result<()> {
  db.prepare_cached("update call set state = ? where name = ?")?.execute([state, name])?;
  Ok(())
}

pub(crate) fn stopped(db: &Connection, name: &str) -> Result<bool> {
  Ok(db.prepare_cached("select 1 from call where name = ? and (state = ? or state glob '{\"stop\":*')")?.exists([name, STOP])?)
}

pub(crate) fn settle(db: &Connection, name: &str) -> Result<()> {
  db.prepare_cached("delete from call where name = ?")?.execute([name])?;
  Ok(())
}

pub(crate) fn stop(db: &Connection, name: &str, said: &str) -> Result<()> {
  let to = db.unchecked_transaction()?;
  spend(&to, said)?;
  settle(&to, name)?;
  Ok(to.commit()?)
}

/// The row that the name of an ask or of a command holds.
pub(crate) fn row(name: &str) -> Option<i64> {
  name.strip_prefix("ask").or_else(|| name.strip_prefix("command"))?.parse().ok()
}

pub(crate) fn question(db: &Connection, name: &str) -> Result<Option<String>> {
  Ok(db.prepare_cached("select said from entry where row = ? and kind = 'ask' and cause > 0")?.query_row([row(name)], |r| r.get(0)).optional()?)
}

pub(crate) fn answer(db: &Connection, name: &str) -> Result<Option<result::Result<Value, String>>> {
  came(db, name, "select json_array(said -> '$[3]', said -> '$[4]') from entry where kind = 'answer' and cause > 0 and row > ?1 and said ->> '$[2]' = ?2 order by row desc limit 1")
}

pub(crate) fn told(db: &Connection, name: &str) -> Result<Option<result::Result<Value, String>>> {
  // The end of what a command left to run is a say about it too, and only its answer says whether it failed.
  came(db, name, "select json_array(iif(said ->> '$[5]', null, said -> '$[4]'), iif(said ->> '$[5]', said -> '$[4]', null)) from entry
    where kind = 'say' and cause > 0 and row > ?1 and said ->> '$[3]' = ?2 and json_type(said, '$[5]') is not null order by row limit 1")
}

/// What came of an ask or a command: the first row that `ask` finds, as its value and why there is none. An older furb kept some that nobody can
/// read, such as a number without bound, so who waits for one hears that.
fn came(db: &Connection, name: &str, ask: &str) -> Result<Option<result::Result<Value, String>>> {
  let got: Option<String> = db.prepare_cached(ask)?.query_row(params![row(name), name], |r| r.get(0)).optional()?;
  Ok(got.map(|got| {
    let (value, why): (Value, Option<String>) = serde_json::from_str(&got).map_err(|why| format!("what came cannot be read: {why}"))?;
    why.map_or(Ok(value), Err)
  }))
}

pub(crate) fn left(db: &Connection, name: &str) -> Result<bool> {
  let Some(row) = row(name) else { return Ok(false) };
  // The command by which the agent went back is told how that ended, and it is one of what was left.
  let went = "select exists(select 1 from entry where kind = 'back' and row > ?1 and said ->> '$[1]' = ?2)";
  Ok(!holds(db, None, row)? && !db.prepare_cached(went)?.query_row(params![row, name], |r| r.get(0))?)
}

pub(crate) fn speaker(db: &Connection) -> Result<Option<String>> {
  let last = "select json_extract(said, '$[1]') as who from entry where kind = 'message' and who glob '@*' and json_extract(said, '$[2]') not glob '@*' order by row desc limit 1";
  Ok(db.prepare_cached(last)?.query_row([], |r| r.get(0)).optional()?)
}

pub(crate) fn author(db: &Connection, row: i64) -> Result<Option<String>> {
  Ok(db.prepare_cached("select json_extract(said, '$[1]') from entry where row = ? and kind = 'command'")?.query_row([row], |r| r.get(0)).optional()?)
}
