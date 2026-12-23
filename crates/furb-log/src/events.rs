//! How an event and its calls come into the log.

use crate::{Call, Open, Rest, Result, Step, calls::settle};
use furb_machine::files::digest;
use rusqlite::{Connection, OptionalExtension as _, Transaction, params};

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

pub(crate) fn record<'a>(db: &mut Connection, step: &Step, calls: impl Iterator<Item = Call<'a>>, rest: Rest) -> Result<Vec<Open>> {
  let (event, row, at) = (&step.event, step.row, step.at);
  let to = db.transaction()?;
  put(&to, &Line { row, cause: 0, at, key: event.key.as_deref(), said: &event.said, undone: None, asked_at: None })?;
  spend(&to, &event.said)?;
  if kind(&event.said) == "back" {
    // The saved pages, and what the agent knows of each file, are of a moment that it left.
    to.execute_batch("delete from page; delete from seen; update life set saved = 0, size = 0;")?;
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

pub(crate) fn record_undone(db: &mut Connection, step: &Step, why: &str) -> Result<()> {
  let to = db.transaction()?;
  put(&to, &Line { row: step.row, cause: 0, at: step.at, key: None, said: &step.event.said, undone: Some(why), asked_at: None })?;
  to.commit()?;
  Ok(())
}

pub(crate) fn place<T>(db: &Connection, key: &str, look: impl FnOnce(i64, &str) -> T) -> Result<Option<T>> {
  Ok(db.prepare_cached("select row, said from entry where key = ?")?.query_row([key], |r| Ok(look(r.get(0)?, r.get_ref(1)?.as_str()?))).optional()?)
}

pub(crate) fn said(db: &Connection, row: i64) -> Result<Option<String>> {
  Ok(db.prepare_cached("select said from entry where row = ?")?.query_row([row], |r| r.get(0)).optional()?)
}

pub(crate) fn last(db: &Connection) -> Result<(i64, f64)> {
  Ok(db.query_row("select coalesce(max(row), 0), coalesce(max(at), 0.0) from log", [], |r| Ok((r.get(0)?, r.get(1)?)))?)
}

/// Keep a text that others name by its digest.
pub(crate) fn digested(db: &Connection, digest: &str, said: &str) -> Result<()> {
  db.prepare_cached("insert or ignore into long values(?, ?)")?.execute([digest, said])?;
  Ok(())
}

fn put(to: &Transaction, line: &Line) -> Result<()> {
  let long = (line.said.len() > LONG).then(|| digest(line.said.as_bytes()));
  if let Some(digest) = &long {
    digested(to, digest, line.said)?;
  }
  let said = long.is_none().then_some(line.said);
  to.prepare_cached("insert into log(row, cause, at, kind, key, said, long, undone, line) values(?, ?, ?, ?, ?, ?, ?, ?, ?)")?
    .execute(params![line.row, line.cause, line.at, kind(line.said), line.key, said, long, line.undone, line.asked_at])?;
  Ok(())
}

/// Add what a reply spent to what was spent on that model with that account, in the transaction that keeps the reply, so each one counts once.
pub(crate) fn spend(to: &Transaction, said: &str) -> Result<()> {
  if kind(said) == "done" {
    to.prepare_cached("
      insert into spent select json_extract(ask.said, '$[2]') || coalesce(' as ' || json_extract(?1, '$[2][2].who'), ''), 1, coalesce(json_extract(?1, '$[2][2].read'), 0), coalesce(json_extract(?1, '$[2][2].written'), 0),
        coalesce(json_extract(?1, '$[2][2].new'), 0), coalesce(json_extract(?1, '$[2][2].out'), 0),
        coalesce(json_extract(?1, '$[2][2].usd'), 0), json_extract(?1, '$[2][2].usd') is not null, json_extract(?1, '$[2][2].usd') is not null and coalesce(json_extract(?1, '$[2][2].plan'), 0)
      from entry as ask where ask.kind = 'reply' and 'reply' || ask.row = json_extract(?1, '$[1]') and ask.row = cast(substr(json_extract(?1, '$[1]'), 6) as integer) and json_type(?1, '$[2][2]') = 'object'
      on conflict(model) do update set replies = replies + 1, read = read + excluded.read, written = written + excluded.written, new = new + excluded.new, out = out + excluded.out,
        usd = usd + excluded.usd, priced = priced + excluded.priced, plan = plan + excluded.plan")?
      .execute([said])?;
  }
  Ok(())
}

/// Whether a call asks something of the world. What an agent forgot, and what can be called in it, is done once it stands in the log.
pub(crate) fn asks(kind: &str) -> bool {
  !matches!(kind, "forget" | "commands")
}

pub(crate) fn kind(said: &str) -> &str {
  said.split('"').nth(1).unwrap_or_default()
}
