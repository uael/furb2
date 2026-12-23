//! log: the one truth of a session, in one SQLite file. An event and the acts that it caused stand in it together, or neither does.
//! The pages of a heap, the open acts and what each prompt waits for stand beside it: all of them can be made again from the log.
use crate::fault::{Fault, Result};
use rusqlite::{Connection, OptionalExtension, Params, Row, Transaction, params};
use serde::Serialize;
use serde_json::value::RawValue;
use sha2::{Digest, Sha256};
use std::{fmt, path::Path};

pub(crate) const PAGE: usize = 4096;
/// A text longer than this stands once, by its digest.
const LONG: usize = 4096;
/// The state of an act that was told to stop.
pub(crate) const STOP: &str = "stop";
const TABLES: &str = "
pragma journal_mode = wal;
pragma synchronous = full;
create table if not exists mind(name text primary key, base text not null, saved integer not null default 0, size integer not null default 0, parent text, born integer not null default 0, clock real, chance integer not null default 0) strict, without rowid;
create table if not exists log(
  n integer primary key, mind text not null, row integer not null, cause integer not null, at real not null, kind text not null,
  key text, said text, long text, cut text, unique(mind, row), unique(mind, key)) strict;
create index if not exists kinds on log(mind, kind, row);
create table if not exists long(digest text primary key, said text not null) strict, without rowid;
create table if not exists act(mind text not null, name text not null, row integer not null, state text, primary key(mind, name)) strict, without rowid;
create table if not exists page(mind text not null, k integer not null, data blob not null, primary key(mind, k)) strict, without rowid;
create table if not exists waits(mind text primary key, said text not null) strict, without rowid;
create table if not exists seen(mind text not null, path text not null, digest text not null, primary key(mind, path)) strict, without rowid;
create table if not exists spent(
  mind text not null, model text not null, replies integer not null, read integer not null, written integer not null, new integer not null, out integer not null,
  primary key(mind, model)) strict, without rowid;
create view if not exists fact as
  select n, mind, row, cause, at, kind, cut, coalesce(log.said, long.said) as said from log left join long on long.digest = log.long;
";

pub(crate) struct Log {
  db: Connection,
}

/// An event on its way into a mind. The key says what it brings, so the same thing never enters twice.
#[derive(Clone, Debug, Default)]
pub(crate) struct Event {
  pub(crate) mind: String,
  pub(crate) key: Option<String>,
  pub(crate) said: String,
  /// The acts that this event ends, each by its mind and its name.
  pub(crate) settles: Vec<(String, String)>,
  /// The connection that said it and waits to hear that it is kept, with the key that it used.
  pub(crate) client: Option<(u64, String)>,
}

/// An event at the row and the time that it takes in the log of its mind.
#[derive(Clone, Debug)]
pub(crate) struct Step {
  pub(crate) event: Event,
  pub(crate) row: i64,
  pub(crate) at: f64,
}

/// An act that stands in the log and that the world must still end.
#[derive(Clone, Debug)]
pub(crate) struct Open {
  pub(crate) mind: String,
  pub(crate) name: String,
  pub(crate) said: String,
  pub(crate) state: Option<String>,
}

/// One row of the log, as each client reads it, but what it says. An act names the event that caused it, and an event has 0 there.
#[derive(Debug, Serialize)]
struct Fact<'a> {
  n: i64,
  mind: &'a str,
  row: i64,
  cause: i64,
  at: f64,
  cut: Option<&'a str>,
}

/// An event of the past with the acts that it caused.
#[derive(Debug)]
pub(crate) struct Past {
  pub(crate) row: i64,
  pub(crate) at: f64,
  pub(crate) said: String,
  pub(crate) acts: Vec<String>,
}

pub(crate) struct Mind {
  pub(crate) name: String,
  pub(crate) base: String,
  pub(crate) saved: Saved,
  /// What its chance comes from beside the row and the time, so no two sessions draw the same. 0 is that of an older build: the row alone.
  pub(crate) chance: i64,
}

/// How far the saved pages of a mind go: the last row in them, the size of the memory, and when its next timer is due.
#[derive(Debug)]
pub(crate) struct Saved {
  pub(crate) row: i64,
  pub(crate) size: i64,
  pub(crate) clock: Option<f64>,
}

/// The saved pages of a heap: where each stands, and all of them one after the other.
pub(crate) struct Pages {
  pub(crate) at: Vec<usize>,
  pub(crate) data: Vec<u8>,
}

pub(crate) fn digest(text: &[u8]) -> String {
  let hash = Sha256::digest(text);
  fmt::from_fn(|f| hash.iter().try_for_each(|byte| write!(f, "{byte:02x}"))).to_string()
}

/// The first word of an event or an act.
pub(crate) fn kind(said: &str) -> &str {
  said.split('"').nth(1).unwrap_or_default()
}

/// Whether an act asks something of the world. What a mind forgot, and what can be called in it, is done once it stands in the log.
fn asks(kind: &str) -> bool {
  !matches!(kind, "forget" | "commands")
}

struct Line<'a> {
  mind: &'a str,
  row: i64,
  cause: i64,
  at: f64,
  key: Option<&'a str>,
  said: &'a str,
  cut: Option<&'a str>,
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
      insert into spent select ask.mind, json_extract(ask.said, '$[2]'), 1, coalesce(json_extract(?2, '$[2][2].read'), 0), coalesce(json_extract(?2, '$[2][2].written'), 0),
        coalesce(json_extract(?2, '$[2][2].new'), 0), coalesce(json_extract(?2, '$[2][2].out'), 0)
      from fact as ask where ask.mind = ?1 and ask.kind = 'reply' and 'reply' || ask.row = json_extract(?2, '$[1]') and ask.row = cast(substr(json_extract(?2, '$[1]'), 6) as integer) and json_type(?2, '$[2][2]') = 'object'
      on conflict(mind, model) do update set replies = replies + 1, read = read + excluded.read, written = written + excluded.written, new = new + excluded.new, out = out + excluded.out")?
      .execute(params![mind, said])?;
  }
  Ok(())
}

fn settle(to: &Transaction, settles: &[(String, String)]) -> Result<()> {
  for (mind, name) in settles {
    to.prepare_cached("delete from act where mind = ? and name = ?")?.execute(params![mind, name])?;
  }
  Ok(())
}

/// The columns that `fact` reads, for those rows.
macro_rules! rows {
  ($which:literal) => { concat!("select n, mind, row, cause, at, cut, said from fact ", $which) };
}

/// Write a row as JSON, straight from the page of the store, and give its number. What it says is JSON already, so it goes as it stands.
fn fact(row: &Row, to: &mut Vec<u8>) -> Result<i64> {
  let text = |at| Ok::<_, rusqlite::Error>(row.get_ref(at)?.as_str_or_null()?);
  let n = row.get(0)?;
  let fact = Fact { n, mind: text(1)?.unwrap_or_default(), row: row.get(2)?, cause: row.get(3)?, at: row.get(4)?, cut: text(5)? };
  serde_json::to_writer(&mut *to, &fact)?;
  to.pop();
  to.extend_from_slice(b",\"said\":");
  to.extend_from_slice(text(6)?.unwrap_or("null").as_bytes());
  to.push(b'}');
  Ok(n)
}

impl Log {
  pub(crate) fn open(path: &Path) -> Result<Self> {
    let db = Connection::open(path)?;
    db.execute_batch(TABLES)?;
    // A log of an older build says of no saved page when its next timer is due. 0 lets such a heap hear the time at once.
    if !db.prepare("select 1 from pragma_table_info('mind') where name = 'clock'")?.exists([])? {
      db.execute_batch("alter table mind add column clock real default 0")?;
    }
    if !db.prepare("select 1 from pragma_table_info('mind') where name = 'chance'")?.exists([])? {
      db.execute_batch("alter table mind add column chance integer not null default 0")?;
    }
    Ok(Self { db })
  }

  pub(crate) fn minds(&self) -> Result<Vec<Mind>> {
    let mut ask = self.db.prepare_cached("select name, base, saved, size, clock, chance from mind order by name")?;
    let got = ask.query_map([], |r| Ok(Mind { name: r.get(0)?, base: r.get(1)?, saved: Saved { row: r.get(2)?, size: r.get(3)?, clock: r.get(4)? }, chance: r.get(5)? }))?;
    Ok(got.collect::<rusqlite::Result<_>>()?)
  }

  pub(crate) fn birth(&self, name: &str, base: &str) -> Result<()> {
    self.db.execute("insert or ignore into mind(name, base, clock, chance) values(?, ?, null, random())", params![name, base])?;
    Ok(())
  }

  /// The act that asks for a mind which is not born yet. Its state is the name that the mind gets.
  pub(crate) fn maker(&self, name: &str) -> Result<Option<(String, String)>> {
    Ok(self.db.prepare_cached("select mind, name from act where state = ? and name glob 'mind[0-9]*'")?.query_row([name], |r| Ok((r.get(0)?, r.get(1)?))).optional()?)
  }

  /// Take back a mind whose birth failed.
  pub(crate) fn unborn(&mut self, name: &str) -> Result<()> {
    let to = self.db.transaction()?;
    for table in ["page", "seen", "waits"] {
      to.execute(&format!("delete from {table} where mind = ?"), [name])?;
    }
    to.execute("delete from mind where name = ?", [name])?;
    to.commit()?;
    Ok(())
  }

  pub(crate) fn knows(&self, mind: &str, key: &str) -> Result<bool> {
    Ok(self.db.prepare_cached("select 1 from log where mind = ? and key = ?")?.exists(params![mind, key])?)
  }

  pub(crate) fn mind(&self, name: &str) -> Result<Mind> {
    Ok(self.db.query_row("select name, base, saved, size, clock, chance from mind where name = ?", [name], |r| Ok(Mind { name: r.get(0)?, base: r.get(1)?, saved: Saved { row: r.get(2)?, size: r.get(3)?, clock: r.get(4)? }, chance: r.get(5)? }))?)
  }

  /// A mind that begins as another one stands in the log, also while that one steps: its saved pages, then its events up to now, which the
  /// copy plays again as each open does. Its rows go on from there, so no two acts in its heap share a name.
  pub(crate) fn copy(&mut self, name: &str, source: &str) -> Result<()> {
    let to = self.db.transaction()?;
    to.execute("insert or ignore into mind(name, base, saved, size, clock, chance, parent, born) select ?1, base, saved, size, clock, chance, name, max(born, coalesce((select max(row) from log where mind = ?2), 0)) from mind where name = ?2", params![name, source])?;
    to.execute("insert or ignore into seen(mind, path, digest) select ?1, path, digest from seen where mind = ?2", params![name, source])?;
    to.execute("insert or ignore into page(mind, k, data) select ?1, k, data from page where mind = ?2", params![name, source])?;
    to.commit()?;
    Ok(())
  }

  /// The last row and the last time of a mind. A copy begins at those of its source.
  pub(crate) fn last(&self, mind: &str) -> Result<(i64, f64)> {
    Ok(self.db.query_row(
      "select max(born, coalesce((select max(row) from log where mind = name), 0)), coalesce((select max(at) from log where mind = name), (select max(at) from log where mind = parent and row <= born), 0.0) from mind where name = ?",
      [mind],
      |r| Ok((r.get(0)?, r.get(1)?)),
    )?)
  }

  /// A mind and each one that it was copied from, with the last row that it has of each.
  fn line(&self, mind: &str) -> Result<Vec<(String, i64)>> {
    let mut ask = self.db.prepare_cached("with recursive line(name, upto) as (select ?1, 9223372036854775807 union all select parent, born from line join mind using(name) where parent is not null) select name, upto from line")?;
    let got = ask.query_map([mind], |r| Ok((r.get(0)?, r.get(1)?)))?;
    Ok(got.collect::<rusqlite::Result<_>>()?)
  }

  /// Each change of a text of furb that a mind heard, the oldest first.
  pub(crate) fn changes(&self, mind: &str) -> Result<Vec<String>> {
    let mut changes = Vec::new();
    for (name, upto) in self.line(mind)?.into_iter().rev() {
      let mut ask = self.db.prepare_cached("select said from fact where mind = ? and row <= ? and kind in ('furb', 'kit') and cause = 0 and cut is null order by row")?;
      let got = ask.query_map(params![name, upto], |r| r.get(0))?;
      changes.extend(got.collect::<rusqlite::Result<Vec<String>>>()?);
    }
    Ok(changes)
  }

  /// The turns that the model of a mind was last asked with.
  pub(crate) fn asked(&self, mind: &str) -> Result<Vec<Box<RawValue>>> {
    let (mut turns, mut need): (Vec<Box<RawValue>>, usize) = (Vec::new(), usize::MAX);
    for (name, upto) in self.line(mind)? {
      let mut ask = self.db.prepare_cached("select said from fact where mind = ? and row <= ? and kind = 'reply' and cause > 0 order by row desc")?;
      let mut rows = ask.query(params![name, upto])?;
      while need > 0 && let Some(r) = rows.next()? {
        let (_, _, _, same, mut new): (String, Option<String>, String, usize, Vec<Box<RawValue>>) = serde_json::from_str(&r.get::<_, String>(0)?)?;
        new.truncate(need.saturating_sub(same));
        new.append(&mut turns);
        (turns, need) = (new, need.min(same));
      }
    }
    Ok(turns)
  }

  /// Keep an event with the acts that it caused, and give the acts that the world must end now.
  pub(crate) fn took(&mut self, step: &Step, acts: &[&RawValue], waits: &str) -> Result<Vec<Open>> {
    let (event, row, at) = (&step.event, step.row, step.at);
    let to = self.db.transaction()?;
    let mind = event.mind.as_str();
    put(&to, &Line { mind, row, cause: 0, at, key: event.key.as_deref(), said: &event.said, cut: None })?;
    spend(&to, mind, &event.said)?;
    settle(&to, &event.settles)?;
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

  /// Keep an event whose step was cut. It changed nothing, and a replay passes over it.
  pub(crate) fn cut(&mut self, step: &Step, why: &str) -> Result<()> {
    let (event, row, at) = (&step.event, step.row, step.at);
    let to = self.db.transaction()?;
    put(&to, &Line { mind: &event.mind, row, cause: 0, at, key: None, said: &event.said, cut: Some(why) })?;
    to.commit()?;
    Ok(())
  }

  /// What a row says.
  pub(crate) fn said(&self, mind: &str, row: i64) -> Result<String> {
    Ok(self.db.query_row("select said from fact where mind = ? and row = ?", params![mind, row], |r| r.get(0))?)
  }

  /// End acts that no mind must hear of.
  pub(crate) fn settle(&mut self, settles: &[(String, String)]) -> Result<()> {
    let to = self.db.transaction()?;
    settle(&to, settles)?;
    to.commit()?;
    Ok(())
  }

  /// Each act that is still open, the oldest first.
  pub(crate) fn open_acts(&self) -> Result<Vec<Open>> {
    let mut ask = self.db.prepare("select act.mind, act.name, fact.said, act.state from act join fact on fact.mind = act.mind and fact.row = act.row order by fact.n")?;
    let got = ask.query_map([], |r| Ok(Open { mind: r.get(0)?, name: r.get(1)?, said: r.get(2)?, state: r.get(3)? }))?;
    Ok(got.collect::<rusqlite::Result<_>>()?)
  }

  /// What the world must know of an act after a restart, kept before the world does it.
  pub(crate) fn state(&self, mind: &str, name: &str, state: &str) -> Result<()> {
    self.db.prepare_cached("update act set state = ? where mind = ? and name = ?")?.execute(params![state, mind, name])?;
    Ok(())
  }

  /// Whether an act was told to stop. It stays open until its job has ended, and no mind hears of that end.
  pub(crate) fn stopped(&self, mind: &str, name: &str) -> Result<bool> {
    Ok(self.db.prepare_cached("select 1 from act where mind = ? and name = ? and state = ?")?.exists(params![mind, name, STOP])?)
  }

  pub(crate) fn saw(&self, mind: &str, path: &str, digest: &str) -> Result<()> {
    self.db.prepare_cached("insert into seen values(?1, ?2, ?3) on conflict(mind, path) do update set digest = ?3")?.execute(params![mind, path, digest])?;
    Ok(())
  }

  pub(crate) fn seen(&self, mind: &str, path: &str) -> Result<Option<String>> {
    Ok(self.db.prepare_cached("select digest from seen where mind = ? and path = ?")?.query_row(params![mind, path], |r| r.get(0)).optional()?)
  }

  /// The events of a mind after a row, each with its acts, without those that were cut. Those before a copy stand under its source.
  pub(crate) fn past(&self, mind: &str, after: i64) -> Result<Vec<Past>> {
    let mut past: Vec<Past> = Vec::new();
    for (name, upto) in self.line(mind)?.into_iter().rev() {
      let mut ask = self.db.prepare_cached("select row, cause, at, said from fact where mind = ? and row > ? and row <= ? and cut is null order by row")?;
      let mut rows = ask.query(params![name, after, upto])?;
      while let Some(r) = rows.next()? {
        let (row, cause, at, said): (i64, i64, f64, String) = (r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?);
        if cause == 0 {
          past.push(Past { row, at, said, acts: Vec::new() });
        } else if let Some(event) = past.last_mut().filter(|event| event.row == cause) {
          event.acts.push(said);
        } else {
          return Err(Fault::Refused(format!("row {row} of {name} names the event {cause}, which does not stand before it")));
        }
      }
    }
    Ok(past)
  }

  /// Write each row after one, up to so many, as a line of its own, and give the number of the last.
  pub(crate) fn facts(&self, after: i64, most: i64, to: &mut Vec<u8>) -> Result<i64> {
    let mut ask = self.db.prepare_cached(rows!("where n > ? order by n limit ?"))?;
    let (mut rows, mut last) = (ask.query(params![after, most])?, after);
    while let Some(row) = rows.next()? {
      to.extend_from_slice(b"{\"fact\":");
      last = fact(row, to)?;
      to.extend_from_slice(b"}\n");
    }
    Ok(last)
  }

  /// Write the last rows before one, in order, as one line.
  pub(crate) fn older(&self, before: i64, most: i64, to: &mut Vec<u8>) -> Result<()> {
    self.list("older", rows!("where n in (select n from log where n < ? order by n desc limit ?) order by n"), (params![before, most], to))
  }

  /// Write the row of each act that is still open, as one line.
  pub(crate) fn open_facts(&self, to: &mut Vec<u8>) -> Result<()> {
    self.list("open", rows!("where n in (select log.n from act join log on log.mind = act.mind and log.row = act.row) order by n"), ([], to))
  }

  fn list(&self, name: &str, ask: &str, (words, to): (impl Params, &mut Vec<u8>)) -> Result<()> {
    let mut ask = self.db.prepare_cached(ask)?;
    let (mut rows, mut between) = (ask.query(words)?, "");
    to.extend([r#"{""#, name, r#"":["#].into_iter().flat_map(str::bytes));
    while let Some(row) = rows.next()? {
      to.extend_from_slice(between.as_bytes());
      fact(row, to)?;
      between = ",";
    }
    to.extend_from_slice(b"]}\n");
    Ok(())
  }

  /// As JSON: the model that a mind was last asked with, else that of its birth, what its last reply read, and the window that this one had.
  pub(crate) fn works(&self, mind: &str) -> Result<String> {
    let mut ask = self.db.prepare_cached("
      select json_object(
        'model', coalesce(
          (select json_extract(said, '$[2]') from fact where mind = ?1 and kind = 'reply' order by row desc limit 1),
          (select json_extract(said, '$[2]') from fact where mind = ?1 and kind = 'born' order by row desc limit 1)),
        'used', coalesce(json_extract(last, '$[1]'), 0), 'window', json_extract(last, '$[2].window'))
      from (select (select json_extract(said, '$[2]') from fact where mind = ?1 and kind = 'done' and json_extract(said, '$[1]') like 'reply%'
        and json_type(said, '$[2]') = 'array' order by row desc limit 1) as last)")?;
    Ok(ask.query_row([mind], |r| r.get(0))?)
  }

  /// What each mind spent on each model, in the words of a person.
  pub(crate) fn cost(&self) -> Result<String> {
    let mut ask = self.db.prepare_cached("
      select mind || ' on ' || model || ', ' || replies || ' replies: ' || printf('%,d', read) || ' tokens read from the cache, ' || printf('%,d', written) || ' written to it, ' || printf('%,d', new)
        || ' read beside it, ' || printf('%,d', out) || ' put out. ' || cast(round(100.0 * read / max(read + written + new, 1)) as integer) || '% of the input came from the cache.' from spent order by mind, model")?;
    let lines = ask.query_map([], |r| r.get(0))?.collect::<rusqlite::Result<Vec<String>>>()?;
    Ok(if lines.is_empty() { "no model answered yet".to_owned() } else { lines.join("\n") })
  }

  /// The number of the last row of all.
  pub(crate) fn head(&self) -> Result<i64> {
    Ok(self.db.prepare_cached("select coalesce(max(n), 0) from log")?.query_row([], |r| r.get(0))?)
  }

  /// What the number, the row and the text of an event say to who looks for it by its key.
  pub(crate) fn place<T>(&self, mind: &str, key: &str, look: impl FnOnce(i64, i64, &str) -> T) -> Result<Option<T>> {
    let mut ask = self.db.prepare_cached("select fact.n, fact.row, fact.said from log join fact on fact.n = log.n where log.mind = ? and log.key = ?")?;
    Ok(ask.query_row(params![mind, key], |r| Ok(look(r.get(0)?, r.get(1)?, r.get_ref(2)?.as_str()?))).optional()?)
  }

  /// The text of an act that asks for a value, open or ended.
  pub(crate) fn question(&self, mind: &str, name: &str) -> Result<Option<String>> {
    let Some(row) = name.strip_prefix("prompt").and_then(|row| row.parse::<i64>().ok()) else { return Ok(None) };
    Ok(self.db.prepare_cached("select said from fact where mind = ? and row = ? and kind = 'prompt' and cause > 0")?.query_row(params![mind, row], |r| r.get(0)).optional()?)
  }

  pub(crate) fn waits(&self) -> Result<Vec<(String, String)>> {
    self.pairs("select mind, said from waits order by mind")
  }

  /// What each mind can be told as a command, as it last said it.
  pub(crate) fn commands(&self) -> Result<Vec<(String, String)>> {
    self.pairs("select mind, json_extract(said, '$[2]') from fact where n in (select max(n) from log where kind = 'commands' and cause > 0 group by mind) order by mind")
  }

  /// Each change of a setting that a session heard, the oldest first.
  pub(crate) fn settings(&self) -> Result<Vec<(String, String)>> {
    self.pairs("select mind, said from fact where kind = 'set' and cause = 0 and cut is null order by n")
  }

  fn pairs(&self, ask: &str) -> Result<Vec<(String, String)>> {
    let mut ask = self.db.prepare_cached(ask)?;
    let got = ask.query_map([], |r| Ok((r.get(0)?, r.get(1)?)))?;
    Ok(got.collect::<rusqlite::Result<_>>()?)
  }

  /// Who gave a command.
  pub(crate) fn author(&self, mind: &str, row: i64) -> Result<Option<String>> {
    Ok(self.db.prepare_cached("select json_extract(said, '$[1]') from fact where mind = ? and row = ? and kind = 'command'")?.query_row(params![mind, row], |r| r.get(0)).optional()?)
  }

  /// The saved pages of a mind.
  pub(crate) fn pages(&self, mind: &str) -> Result<Pages> {
    let many: i64 = self.db.query_row("select count(*) from page where mind = ?", [mind], |r| r.get(0))?;
    let many = usize::try_from(many).unwrap_or(0);
    let mut pages = Pages { at: Vec::with_capacity(many), data: Vec::with_capacity(many * PAGE) };
    let mut ask = self.db.prepare_cached("select k, data from page where mind = ?")?;
    let mut rows = ask.query([mind])?;
    while let Some(r) = rows.next()? {
      pages.at.push(usize::try_from(r.get::<_, i64>(0)?).unwrap_or(usize::MAX / PAGE));
      pages.data.extend_from_slice(r.get_ref(1)?.as_blob().map_err(rusqlite::Error::from)?);
    }
    Ok(pages)
  }

  /// Keep the pages that changed, as the memory stood after this row.
  pub(crate) fn save<'a>(&mut self, mind: &str, saved: &Saved, pages: impl Iterator<Item = (usize, &'a [u8])>) -> Result<()> {
    let to = self.db.transaction()?;
    {
      let mut put = to.prepare_cached("insert into page values(?1, ?2, ?3) on conflict(mind, k) do update set data = ?3")?;
      for (k, data) in pages {
        put.execute(params![mind, i64::try_from(k).unwrap_or(i64::MAX), data])?;
      }
    }
    to.execute("update mind set saved = ?, size = ?, clock = ? where name = ?", params![saved.row, saved.size, saved.clock, mind])?;
    to.commit()?;
    Ok(())
  }
}
