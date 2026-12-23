//! The tables of the file, and how one of an older furb gets what it lacks.

use crate::{Log, Result};
use rusqlite::Connection;
use std::path::Path;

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
  usd real not null default 0, priced integer not null default 0, plan integer not null default 0, primary key(mind, model)) strict, without rowid;
create view if not exists fact as
  select n, mind, row, cause, at, kind, cut, coalesce(log.said, long.said) as said from log left join long on long.digest = log.long;
";

pub(crate) fn open(path: &Path) -> Result<Log> {
  let db = Connection::open(path)?;
  db.execute_batch(TABLES)?;
  // A log of an older build says of no saved page when its next timer is due. 0 lets such a heap hear the time at once.
  if !db.prepare("select 1 from pragma_table_info('mind') where name = 'clock'")?.exists([])? {
    db.execute_batch("alter table mind add column clock real default 0")?;
  }
  if !db.prepare("select 1 from pragma_table_info('mind') where name = 'chance'")?.exists([])? {
    db.execute_batch("alter table mind add column chance integer not null default 0")?;
  }
  // What a reply cost in dollars, how many replies told it, and how many of those a subscription covers.
  if !db.prepare("select 1 from pragma_table_info('spent') where name = 'usd'")?.exists([])? {
    db.execute_batch("alter table spent add column usd real not null default 0; alter table spent add column priced integer not null default 0; alter table spent add column plan integer not null default 0")?;
  }
  Ok(Log { db })
}
