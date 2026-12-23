//! How an event and its acts come into the log.

use crate::{Open, Result, Step};
use furb_machine::files::digest;
use rusqlite::{Connection, OptionalExtension as _, Transaction, params};
use serde_json::value::RawValue;

/// A text longer than this stands once, by its digest.
const LONG: usize = 4096;

struct Line<'a> {
  mind: &'a str,
  row: i64,
  cause: i64,
  at: f64,
  key: Option<&'a str>,
  said: &'a str,
  cut: Option<&'a str>,
}

pub(crate) fn took(db: &mut Connection, step: &Step, acts: &[Box<RawValue>], waits: &str) -> Result<Vec<Open>> {
  let (event, row, at) = (&step.event, step.row, step.at);
  let to = db.transaction()?;
  let mind = event.mind.as_str();
  put(&to, &Line { mind, row, cause: 0, at, key: event.key.as_deref(), said: &event.said, cut: None })?;
  spend(&to, mind, &event.said)?;
  settled(&to, &event.settles)?;
  let mut open = Vec::new();
  for (act, place) in acts.iter().zip(row + 1..) {
    let said = act.get();
    put(&to, &Line { mind, row: place, cause: row, at, key: None, said, cut: None })?;
    if asks(kind(said)) {
      let name = format!("{}{place}", kind(said));
      to.prepare_cached("insert into act(mind, name, row) values(?, ?, ?)")?.execute(params![mind, name, place])?;
      open.push(Open { mind: mind.to_owned(), name, said: said.to_owned(), state: None });
    }
  }
  to.prepare_cached("insert into waits values(?1, ?2) on conflict(mind) do update set said = ?2")?.execute(params![mind, waits])?;
  to.commit()?;
  Ok(open)
}

pub(crate) fn cut(db: &mut Connection, step: &Step, why: &str) -> Result<()> {
  let (event, row, at) = (&step.event, step.row, step.at);
  let to = db.transaction()?;
  put(&to, &Line { mind: &event.mind, row, cause: 0, at, key: None, said: &event.said, cut: Some(why) })?;
  to.commit()?;
  Ok(())
}

pub(crate) fn knows(db: &Connection, mind: &str, key: &str) -> Result<bool> {
  Ok(db.prepare_cached("select 1 from log where mind = ? and key = ?")?.exists(params![mind, key])?)
}

pub(crate) fn place(db: &Connection, mind: &str, key: &str) -> Result<Option<(i64, i64, String)>> {
  let mut ask = db.prepare_cached("select fact.n, fact.row, fact.said from log join fact on fact.n = log.n where log.mind = ? and log.key = ?")?;
  Ok(ask.query_row(params![mind, key], |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?))).optional()?)
}

pub(crate) fn said(db: &Connection, mind: &str, row: i64) -> Result<String> {
  Ok(db.query_row("select said from fact where mind = ? and row = ?", params![mind, row], |r| r.get(0))?)
}

pub(crate) fn last(db: &Connection, mind: &str) -> Result<(i64, f64)> {
  Ok(db.query_row(
    "select max(born, coalesce((select max(row) from log where mind = name), 0)), coalesce((select max(at) from log where mind = name), (select max(at) from log where mind = parent and row <= born), 0.0) from mind where name = ?",
    [mind],
    |r| Ok((r.get(0)?, r.get(1)?)),
  )?)
}

fn put(to: &Transaction, line: &Line) -> Result<()> {
  let long = (line.said.len() > LONG).then(|| digest(line.said.as_bytes()));
  if let Some(digest) = &long {
    to.prepare_cached("insert or ignore into long values(?, ?)")?.execute(params![digest, line.said])?;
  }
  let said = long.is_none().then_some(line.said);
  to.prepare_cached("insert into log(mind, row, cause, at, kind, key, said, long, cut) values(?, ?, ?, ?, ?, ?, ?, ?, ?)")?
    .execute(params![line.mind, line.row, line.cause, line.at, kind(line.said), line.key, said, long, line.cut])?;
  Ok(())
}

/// Add what a reply spent to what its mind spent on that model, in the transaction that keeps the reply, so each one counts once.
fn spend(to: &Transaction, mind: &str, said: &str) -> Result<()> {
  if kind(said) == "done" {
    to.prepare_cached("
      insert into spent(mind, model, replies, read, written, new, out, usd, priced, plan) select ask.mind, json_extract(ask.said, '$[2]') || coalesce(' as ' || json_extract(?2, '$[2][2].who'), ''), 1, coalesce(json_extract(?2, '$[2][2].read'), 0), coalesce(json_extract(?2, '$[2][2].written'), 0),
        coalesce(json_extract(?2, '$[2][2].new'), 0), coalesce(json_extract(?2, '$[2][2].out'), 0),
        coalesce(json_extract(?2, '$[2][2].usd'), 0), json_extract(?2, '$[2][2].usd') is not null, json_extract(?2, '$[2][2].usd') is not null and coalesce(json_extract(?2, '$[2][2].plan'), 0)
      from fact as ask where ask.mind = ?1 and ask.kind = 'reply' and 'reply' || ask.row = json_extract(?2, '$[1]') and ask.row = cast(substr(json_extract(?2, '$[1]'), 6) as integer) and json_type(?2, '$[2][2]') = 'object'
      on conflict(mind, model) do update set replies = replies + 1, read = read + excluded.read, written = written + excluded.written, new = new + excluded.new, out = out + excluded.out,
        usd = usd + excluded.usd, priced = priced + excluded.priced, plan = plan + excluded.plan")?
      .execute(params![mind, said])?;
  }
  Ok(())
}

pub(crate) fn settled(to: &Transaction, settles: &[(String, String)]) -> Result<()> {
  for (mind, name) in settles {
    to.prepare_cached("delete from act where mind = ? and name = ?")?.execute(params![mind, name])?;
  }
  Ok(())
}

/// Whether an act asks something of the world. What a mind forgot, and what can be called in it, is done once it stands in the log.
fn asks(kind: &str) -> bool {
  !matches!(kind, "forget" | "commands")
}

pub(crate) fn kind(said: &str) -> &str {
  said.split('"').nth(1).unwrap_or_default()
}
