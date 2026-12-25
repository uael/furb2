//! How an event and its calls come into the log.

use crate::{Call, Log, Open, Rest, Result, Step, calls::settle, life, words};
use furb_machine::files::digest;
use rusqlite::{Connection, OptionalExtension as _, Transaction, params};
use serde_json::Value;
use std::collections::HashSet;

/// A text longer than this stands once, by its digest.
const LONG: usize = 4096;

struct Line<'a> {
  row: i64,
  cause: i64,
  at: f64,
  key: Option<&'a str>,
  said: &'a str,
  undone: Option<&'a str>,
  asked_at: Option<&'a str>,
}

pub(crate) fn record<'a>(log: &mut Log, step: &Step, calls: impl Iterator<Item = Call<'a>>, rest: Rest) -> Result<Vec<Open>> {
  words::keep(log, step)?;
  let (event, row, at) = (&step.event, step.row, step.at);
  let to = log.db()?.unchecked_transaction()?;
  put(&to, &Line { row, cause: 0, at, key: event.key.as_deref(), said: &event.said, undone: None, asked_at: None })?;
  spend(&to, &event.said)?;
  if kind(&event.said) == "created" {
    // One that ended begins again by this event, so no kill leaves it alive without having heard so.
    to.execute("update life set ended = 0", [])?;
  }
  if kind(&event.said) == "back" {
    // What the agent knows of each file is of a moment that it left.
    to.execute("delete from seen", [])?;
    if life::heard(&to, None)?.is_none() {
      // It begins anew, so it reads the texts of now. No part of its past stands in a cache with those of before.
      to.execute("delete from system", [])?;
    }
  }
  for name in &event.settles {
    settle(&to, name)?;
  }
  for (path, digest) in &event.saw {
    to.prepare_cached("insert into seen values(?1, ?2) on conflict(path) do update set digest = ?2")?.execute([path, digest])?;
  }
  let mut open = Vec::new();
  for (Call { said, line }, place) in calls.zip(row + 1..) {
    put(&to, &Line { row: place, cause: row, at, key: None, said, undone: None, asked_at: line })?;
    // What a hook refuses is stopped in the step that asked for it, so it is over here already, and no start after a kill finds it.
    if kind(said) == "stop" && let Ok((_, _, name)) = serde_json::from_str::<(Value, Value, String)>(said) && open.iter().any(|one: &Open| one.name == name) {
      settle(&to, &name)?;
      open.retain(|one| one.name != name);
    }
    if asks(kind(said)) {
      let name = format!("{}{place}", kind(said));
      to.prepare_cached("insert into call(name, row) values(?, ?)")?.execute(params![name, place])?;
      open.push(Open { name, said: said.to_owned(), state: None });
    } else if kind(said) == "forget" {
      to.execute("delete from system", [])?;
    }
  }
  to.prepare_cached("update life set waits = ?, clock = ?")?.execute(params![rest.waits, rest.clock])?;
  to.commit()?;
  Ok(open)
}

pub(crate) fn record_undone(log: &mut Log, step: &Step, why: &str) -> Result<()> {
  words::keep(log, step)?;
  let to = log.db()?.unchecked_transaction()?;
  put(&to, &Line { row: step.row, cause: 0, at: step.at, key: None, said: &step.event.said, undone: Some(why), asked_at: None })?;
  Ok(to.commit()?)
}

pub(crate) fn place<T>(db: &Connection, key: &str, look: impl FnOnce(i64, &str) -> T) -> Result<Option<T>> {
  // The table finds the row by its index, and the view says whether that key is one of this agent.
  Ok(db.prepare_cached("select row, said from entry where row = (select row from log where key = ?) and key is not null")?.query_row([key], |r| Ok(look(r.get(0)?, r.get_ref(1)?.as_str()?))).optional()?)
}

/// Through the view each start read all rows of each agent that ended.
const PEOPLE: &str = "select key from log where key glob '@*' and row > coalesce((select upto from inherited), 0)";

pub(crate) fn people(db: &Connection) -> Result<HashSet<String>> {
  Ok(db.prepare(PEOPLE)?.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<_>>()?)
}

pub(crate) fn said(db: &Connection, row: i64) -> Result<Option<String>> {
  Ok(db.prepare_cached("select said from entry where row = ?")?.query_row([row], |r| r.get(0)).optional()?)
}

pub(crate) fn last(db: &Connection) -> Result<(i64, f64)> {
  Ok(db.query_row("select row, at from log order by row desc limit 1", [], |r| Ok((r.get(0)?, r.get(1)?))).optional()?.unwrap_or_default())
}

/// Keep a text that others name by its digest.
pub(crate) fn digested(db: &Connection, digest: &str, said: &str) -> Result<()> {
  db.prepare_cached("insert or ignore into long values(?, ?)")?.execute([digest, said])?;
  Ok(())
}

/// How much of a text belongs to its row alone. The end of a call begins with the name of that call, and the same answer comes again under
/// another name, so it stands once only without it.
fn named(said: &str) -> usize {
  if kind(said) == "done" { said.match_indices("\",").nth(1).map_or(0, |(at, end)| at + end.len()) } else { 0 }
}

fn put(to: &Transaction, line: &Line) -> Result<()> {
  let (own, shared) = if line.said.len() > LONG { line.said.split_at(named(line.said)) } else { (line.said, "") };
  let long = (!shared.is_empty()).then(|| digest(shared.as_bytes()));
  if let Some(digest) = &long {
    digested(to, digest, shared)?;
  }
  if let Some(key) = line.key {
    // A copy hears a key of its source as a new one, and a key stands once in the table.
    to.prepare_cached("update log set key = null where key = ? and row <= (select upto from inherited)")?.execute([key])?;
  }
  to.prepare_cached("insert into log(row, cause, at, kind, key, said, long, undone, line) values(?, ?, ?, ?, ?, ?, ?, ?, ?)")?
    .execute(params![line.row, line.cause, line.at, kind(line.said), line.key, own, long, line.undone, line.asked_at])?;
  Ok(())
}

/// Add what a reply spent to what was spent on that model with that account, in the transaction that keeps the reply, so each one counts once.
/// Its provider can say anything. What is no number from 0 to a trillion counts as not told, since an error here would come again at each start.
pub(crate) fn spend(to: &Transaction, said: &str) -> Result<()> {
  if kind(said) == "done" {
    to.prepare_cached("
      with done as (select json_extract(?1, '$[1]') as call, json_extract(?1, '$[2][2]') as cost where json_type(?1, '$[2][2]') = 'object')
      insert into spent select json_extract(ask.said, '$[2]') || coalesce(' as ' || (cost ->> 'who'), ''), 1,
        iif(cost ->> 'read' between 0 and 1e12, cast(cost ->> 'read' as integer), 0), iif(cost ->> 'written' between 0 and 1e12, cast(cost ->> 'written' as integer), 0),
        iif(cost ->> 'new' between 0 and 1e12, cast(cost ->> 'new' as integer), 0), iif(cost ->> 'out' between 0 and 1e12, cast(cost ->> 'out' as integer), 0),
        iif(cost ->> 'usd' between 0 and 1e12, cost ->> 'usd', 0), coalesce(cost ->> 'usd' between 0 and 1e12, 0),
        coalesce(cost ->> 'usd' between 0 and 1e12, 0) and coalesce(cost ->> 'plan', 0)
      from done join entry as ask on ask.row = cast(substr(call, 6) as integer) where ask.kind = 'reply' and 'reply' || ask.row = call
      on conflict(model) do update set replies = replies + 1, read = read + excluded.read, written = written + excluded.written,
        new = new + excluded.new, out = out + excluded.out, usd = usd + excluded.usd, priced = priced + excluded.priced, plan = plan + excluded.plan")?
      .execute([said])?;
  }
  Ok(())
}

/// Whether a call asks something of the world. What an agent forgot, what can be called in it, and what its names hold, is done once it stands in the log.
pub(crate) fn asks(kind: &str) -> bool {
  !matches!(kind, "forget" | "commands" | "bound")
}

pub(crate) fn kind(said: &str) -> &str {
  said.split('"').nth(1).unwrap_or_default()
}

#[cfg(test)]
mod tests {
  use super::PEOPLE;
  use crate::tables::TABLES;
  use rusqlite::{Connection, StatementStatus};

  /// A start asks it of each agent that ended, so it must not read the rows of a long past.
  #[test]
  fn who_spoke_is_found_by_the_index() {
    let db = Connection::open_in_memory().unwrap();
    db.execute_batch(TABLES).unwrap();
    db.execute_batch("insert into log(row, cause, at, kind, key) values(1, 0, 0, 'say', '@one 1'), (2, 0, 0, 'done', 'done bash1')").unwrap();
    let mut ask = db.prepare(PEOPLE).unwrap();
    assert_eq!(ask.query_row([], |r| r.get::<_, String>(0)).unwrap(), "@one 1");
    assert_eq!(ask.get_status(StatementStatus::FullscanStep), 0);
  }
}
