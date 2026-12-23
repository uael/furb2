//! How an event and its calls come into the log.

use crate::{Call, Open, Result, Step, agents::saw};
use furb_machine::files::digest;
use rusqlite::{Connection, OptionalExtension as _, Transaction, params};

/// A text longer than this stands once, by its digest.
const LONG: usize = 4096;

pub(crate) struct Line<'a> {
  pub(crate) agent: &'a str,
  pub(crate) row: i64,
  pub(crate) cause: i64,
  pub(crate) at: f64,
  pub(crate) key: Option<&'a str>,
  pub(crate) said: &'a str,
  pub(crate) undone: Option<&'a str>,
  pub(crate) asked_at: Option<&'a str>,
}

pub(crate) fn record<'a>(db: &mut Connection, step: &Step, calls: impl Iterator<Item = Call<'a>>, waits: &str) -> Result<Vec<Open>> {
  let (event, row, at) = (&step.event, step.row, step.at);
  let to = db.transaction()?;
  let agent = event.agent.as_str();
  put(&to, &Line { agent, row, cause: 0, at, key: event.key.as_deref(), said: &event.said, undone: None, asked_at: None })?;
  spend(&to, agent, &event.said)?;
  if kind(&event.said) == "back" {
    // The saved pages, and what the agent knows of each file, are of a moment that it left.
    to.execute("delete from page where agent = ?", [agent])?;
    to.execute("delete from seen where agent = ?", [agent])?;
    to.execute("update agent set saved = 0, size = 0, clock = null where name = ?", [agent])?;
  }
  settled(&to, &event.settles)?;
  for (path, digest) in &event.saw {
    saw(&to, agent, path, digest)?;
  }
  let mut open = Vec::new();
  for (Call { said, line }, place) in calls.zip(row + 1..) {
    put(&to, &Line { agent, row: place, cause: row, at, key: None, said, undone: None, asked_at: line })?;
    if asks(kind(said)) {
      let name = format!("{}{place}", kind(said));
      to.prepare_cached("insert into call(agent, name, row) values(?, ?, ?)")?.execute(params![agent, name, place])?;
      open.push(Open { agent: agent.to_owned(), name, said: said.to_owned(), state: None });
    }
  }
  to.prepare_cached("insert into waits values(?1, ?2) on conflict(agent) do update set said = ?2")?.execute(params![agent, waits])?;
  to.commit()?;
  Ok(open)
}

pub(crate) fn record_undone(db: &mut Connection, step: &Step, why: &str) -> Result<()> {
  let (event, row, at) = (&step.event, step.row, step.at);
  let to = db.transaction()?;
  put(&to, &Line { agent: &event.agent, row, cause: 0, at, key: None, said: &event.said, undone: Some(why), asked_at: None })?;
  to.commit()?;
  Ok(())
}

pub(crate) fn knows(db: &Connection, agent: &str, key: &str) -> Result<bool> {
  Ok(db.prepare_cached("select 1 from log where agent = ? and key = ?")?.exists(params![agent, key])?)
}

pub(crate) fn place<T>(db: &Connection, agent: &str, key: &str, look: impl FnOnce(i64, i64, &str) -> T) -> Result<Option<T>> {
  let mut ask = db.prepare_cached("select entry.n, entry.row, entry.said from log join entry on entry.n = log.n where log.agent = ? and log.key = ?")?;
  Ok(ask.query_row(params![agent, key], |r| Ok(look(r.get(0)?, r.get(1)?, r.get_ref(2)?.as_str()?))).optional()?)
}

pub(crate) fn said(db: &Connection, agent: &str, row: i64) -> Result<String> {
  Ok(db.query_row("select said from entry where agent = ? and row = ?", params![agent, row], |r| r.get(0))?)
}

pub(crate) fn last(db: &Connection, agent: &str) -> Result<(i64, f64)> {
  Ok(db.query_row(
    "select max(created, coalesce((select max(row) from log where agent = name), 0)), coalesce((select max(at) from log where agent = name), (select max(at) from log where agent = parent and row <= created), 0.0) from agent where name = ?",
    [agent],
    |r| Ok((r.get(0)?, r.get(1)?)),
  )?)
}

pub(crate) fn put(to: &Transaction, line: &Line) -> Result<()> {
  let long = (line.said.len() > LONG).then(|| digest(line.said.as_bytes()));
  if let Some(digest) = &long {
    to.prepare_cached("insert or ignore into long values(?, ?)")?.execute(params![digest, line.said])?;
  }
  let said = long.is_none().then_some(line.said);
  to.prepare_cached("insert into log(agent, row, cause, at, kind, key, said, long, undone, line) values(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)")?
    .execute(params![line.agent, line.row, line.cause, line.at, kind(line.said), line.key, said, long, line.undone, line.asked_at])?;
  Ok(())
}

/// Add what a reply spent to what its agent spent on that model, in the transaction that keeps the reply, so each one counts once.
pub(crate) fn spend(to: &Transaction, agent: &str, said: &str) -> Result<()> {
  if kind(said) == "done" {
    to.prepare_cached("
      insert into spent(agent, model, replies, read, written, new, out, usd, priced, plan) select ask.agent, json_extract(ask.said, '$[2]') || coalesce(' as ' || json_extract(?2, '$[2][2].who'), ''), 1, coalesce(json_extract(?2, '$[2][2].read'), 0), coalesce(json_extract(?2, '$[2][2].written'), 0),
        coalesce(json_extract(?2, '$[2][2].new'), 0), coalesce(json_extract(?2, '$[2][2].out'), 0),
        coalesce(json_extract(?2, '$[2][2].usd'), 0), json_extract(?2, '$[2][2].usd') is not null, json_extract(?2, '$[2][2].usd') is not null and coalesce(json_extract(?2, '$[2][2].plan'), 0)
      from entry as ask where ask.agent = ?1 and ask.kind = 'reply' and 'reply' || ask.row = json_extract(?2, '$[1]') and ask.row = cast(substr(json_extract(?2, '$[1]'), 6) as integer) and json_type(?2, '$[2][2]') = 'object'
      on conflict(agent, model) do update set replies = replies + 1, read = read + excluded.read, written = written + excluded.written, new = new + excluded.new, out = out + excluded.out,
        usd = usd + excluded.usd, priced = priced + excluded.priced, plan = plan + excluded.plan")?
      .execute(params![agent, said])?;
  }
  Ok(())
}

pub(crate) fn settled(to: &Transaction, settles: &[(String, String)]) -> Result<()> {
  for (agent, name) in settles {
    to.prepare_cached("delete from call where agent = ? and name = ?")?.execute(params![agent, name])?;
  }
  Ok(())
}

/// Whether a call asks something of the world. What an agent forgot, and what can be called in it, is done once it stands in the log.
fn asks(kind: &str) -> bool {
  !matches!(kind, "forget" | "commands")
}

pub(crate) fn kind(said: &str) -> &str {
  said.split('"').nth(1).unwrap_or_default()
}
