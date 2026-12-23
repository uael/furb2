//! The calls that something outside must do.

use crate::{Open, Result, STOP, events::spend};
use rusqlite::{Connection, OptionalExtension as _};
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
  Ok(db.prepare_cached("select 1 from call where name = ? and state = ?")?.exists([name, STOP])?)
}

pub(crate) fn settle(db: &Connection, name: &str) -> Result<()> {
  db.prepare_cached("delete from call where name = ?")?.execute([name])?;
  Ok(())
}

pub(crate) fn stop(db: &mut Connection, name: &str, said: &str) -> Result<()> {
  let to = db.transaction()?;
  spend(&to, said)?;
  settle(&to, name)?;
  Ok(to.commit()?)
}

/// The row that the name of an ask or of a command holds.
pub(crate) fn row(name: &str) -> Option<i64> {
  name.strip_prefix("ask").or_else(|| name.strip_prefix("command"))?.parse().ok()
}

/// The words of a row. An older furb kept some that nobody can read, such as a number without bound, so who waits for one hears that.
fn words(said: &str) -> result::Result<Vec<Value>, String> {
  serde_json::from_str(said).map_err(|why| format!("what came cannot be read: {why}"))
}

pub(crate) fn question(db: &Connection, name: &str) -> Result<Option<String>> {
  Ok(db.prepare_cached("select said from entry where row = ? and kind = 'ask' and cause > 0")?.query_row([row(name)], |r| r.get(0)).optional()?)
}

pub(crate) fn answer(db: &Connection, name: &str) -> Result<Option<result::Result<Value, String>>> {
  let mut ask = db.prepare_cached("select said from entry where kind = 'answer' and cause > 0 and row > ?1 and json_extract(said, '$[2]') = ?2 order by row desc limit 1")?;
  let said: Option<String> = ask.query_row(rusqlite::params![row(name), name], |r| r.get(0)).optional()?;
  Ok(said.map(|said| {
    let mut words = words(&said)?;
    words.get(4).and_then(Value::as_str).map(str::to_owned).map_or_else(|| Ok(words.get_mut(3).map_or_default(Value::take)), Err)
  }))
}

pub(crate) fn told(db: &Connection, name: &str) -> Result<Option<result::Result<Value, String>>> {
  // The end of what a command left to run is a say about it too, and only its answer says whether it failed.
  let mut ask = db.prepare_cached("select said from entry where kind = 'say' and cause > 0 and row > ?1 and json_extract(said, '$[3]') = ?2 and json_type(said, '$[5]') is not null order by row limit 1")?;
  let said: Option<String> = ask.query_row(rusqlite::params![row(name), name], |r| r.get(0)).optional()?;
  Ok(said.map(|said| {
    let mut words = words(&said)?;
    let failed = words.get(5) == Some(&Value::Bool(true));
    let text = words.get_mut(4).map_or_default(Value::take);
    if failed { Err(text.as_str().unwrap_or_default().to_owned()) } else { Ok(text) }
  }))
}

pub(crate) fn left(db: &Connection, name: &str) -> Result<bool> {
  Ok(db.prepare_cached("select 1 from entry where kind = 'back' and cause = 0 and undone is null and row > ?1 and json_extract(said, '$[1]') <= ?1")?.exists([row(name)])?)
}

pub(crate) fn author(db: &Connection, row: i64) -> Result<Option<String>> {
  Ok(db.prepare_cached("select json_extract(said, '$[1]') from entry where row = ? and kind = 'command'")?.query_row([row], |r| r.get(0)).optional()?)
}
