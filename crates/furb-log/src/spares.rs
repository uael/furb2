//! The spares of a log: whole copies of it, from which its agent goes on when nobody can read the log any more.
//!
//! 1. [`take`] copies the log between two steps. On a disk where a copy shares the blocks of its source, that takes no time.
//! 2. [`prove`] reads the copy whole on another thread, and only then gives it its name, which is its time. So a damaged log never takes the
//!    place of a good spare, and its damage is found while one stands.
//! 3. [`mend`] gives a damaged log the name `log.damaged`, in one step and with nothing more. From then on the log is gone.
//! 4. [`back`] gives what was lost the name `log.lost<time>`, and puts the newest whole spare where the log was.
//! 5. With no spare that can be read, [`leave`] gives it that name alone, and a new log takes its place.
//! 6. [`lost`] gives the event in which the agent hears of it, once for each log that was lost.
//!
//! The names of the files say how far this came, so the next start finishes what a kill cut off between any two of them.

use crate::{Event, Fault, Log, Result, Spare, events, tables::{damage, file, refused}};
use furb_machine::{files, now};
use rusqlite::Connection;
use serde_json::json;
use std::{fs::{self, File}, io, path::{Path, PathBuf}, time::UNIX_EPOCH};

/// The seconds from one spare to the next, while rows come.
const EVERY: f64 = 600.0;
/// So many stand at a time.
const MOST: usize = 2;
/// An agent makes fewer rows than this from one spare to the next.
const GAP: i64 = 1_000_000;

fn folder(log: &Path) -> PathBuf { log.with_file_name("spares") }

/// The place of a log that was lost at this time.
fn aside(log: &Path, time: i64) -> PathBuf { log.with_file_name(format!("log.lost{time}")) }

/// The place of a damaged log until a spare is back.
fn damaged(log: &Path) -> PathBuf { log.with_file_name("log.damaged") }

/// A file of SQLite beside its database, such as the one with the last writes.
pub(crate) fn beside(path: &Path, end: &str) -> PathBuf {
  let mut name = path.as_os_str().to_owned();
  name.push(end);
  name.into()
}

/// The times in the names of a folder that are `before` and a time, the newest first.
fn times(folder: &Path, before: &str) -> Vec<i64> {
  let names = fs::read_dir(folder).into_iter().flatten().flatten();
  let mut all: Vec<i64> = names.filter_map(|one| one.file_name().to_str()?.strip_prefix(before)?.parse().ok()).collect();
  all.sort_unstable_by(|one, other| other.cmp(one));
  all
}

/// The times of the proven spares, the newest first.
fn spares(log: &Path) -> Vec<i64> { times(&folder(log), "") }

/// The times at which a log was lost here, the newest first.
fn losses(log: &Path) -> Vec<i64> { times(log.parent().unwrap_or(log), "log.lost") }

/// How far the row of [`lost`] is after the last one. Two losses can go on from the same spare, so each one that stands counts.
pub(crate) fn gap(log: &Path) -> i64 { losses(log).iter().map(|_| GAP).sum() }

/// The time that names what comes now. It is after each one that stands, also when the clock was set back.
#[expect(clippy::cast_possible_truncation, reason = "a time in whole seconds names a spare")]
fn next(log: &Path, now: f64) -> i64 {
  spares(log).into_iter().chain(losses(log)).max().map_or(0, |last| last + 1).max(now as i64)
}

pub(crate) fn stand(log: &Path) -> bool { !spares(log).is_empty() }

pub(crate) fn log_or_spare(log: &Path) -> bool { log.exists() || stand(log) }

/// When the last spare was taken, in seconds since 1970, or 0 when none stands.
#[expect(clippy::cast_precision_loss, reason = "a time in whole seconds is exact in it")]
pub(crate) fn last(log: &Path) -> f64 { spares(log).first().map_or(0.0, |time| *time as f64) }

pub(crate) fn take(log: &mut Log, now: f64) -> Result<Option<Spare>> {
  if (now - log.spared).abs() < EVERY {
    return Ok(None);
  }
  log.spared = now;
  copied(log).map_err(Fault::at(&folder(&log.path)))?;
  Ok(Some(Spare { log: log.path.clone(), time: next(&log.path, now) }))
}

/// Copies the log with its last writes, which SQLite keeps beside it, into a folder that holds nothing else.
fn copied(log: &Log) -> io::Result<()> {
  let new = folder(&log.path).join("new");
  if new.exists() {
    fs::remove_dir_all(&new)?;
  }
  fs::create_dir_all(&new)?;
  files::copy(file(log)?, &new.join("log"))?;
  files::copy(&File::open(beside(&log.path, "-wal"))?, &new.join("log-wal"))
}

pub(crate) fn prove(spare: &Spare) -> Result<Option<String>> {
  let (folder, stands) = (folder(&spare.log), stand(&spare.log));
  let new = folder.join("new/log");
  if let Some(why) = damage(&new)? {
    return Ok(stands.then(|| format!("{} {why}. The next start goes on from its last spare", spare.log.display())));
  }
  let db = Connection::open(&new)?;
  // In this mode it is one file, with nothing beside it.
  db.execute_batch("pragma journal_mode = delete")?;
  db.close().map_err(|(_, why)| why)?;
  placed(&new, &folder.join(spare.time.to_string()))?;
  for old in spares(&spare.log).into_iter().skip(MOST) {
    let old = folder.join(old.to_string());
    fs::remove_file(&old).map_err(Fault::at(&old))?;
  }
  Ok(None)
}

/// Gives a whole file its place, so that no loss of power takes it back.
fn placed(new: &Path, to: &Path) -> Result<()> {
  let synced = |path: &Path| File::open(path)?.sync_all();
  synced(new).and_then(|()| fs::rename(new, to)).and_then(|()| synced(to.parent().unwrap_or(to))).map_err(Fault::at(to))
}

/// The time of the newest spare that can be read whole.
fn whole(log: &Path) -> Result<Option<i64>> {
  for time in spares(log) {
    if damage(&folder(log).join(time.to_string()))?.is_none() {
      return Ok(Some(time));
    }
  }
  Ok(None)
}

pub(crate) fn mend(log: &Path) -> Result<bool> {
  if !log.exists() || damage(log)?.is_none() || whole(log)?.is_none() {
    return Ok(false);
  }
  fs::rename(log, damaged(log)).map_err(Fault::at(log))?;
  Ok(true)
}

pub(crate) fn back(log: &Path) -> Result<()> {
  let Some(time) = whole(log)? else { return Err(refused(log, "is gone, and none of its spares can be read")) };
  leave(log)?;
  let new = folder(log).join("back");
  fs::copy(folder(log).join(time.to_string()), &new).map_err(Fault::at(&new))?;
  placed(&new, log)
}

/// Gives what is left of a lost log the name of its loss. Each one has a name of its own, so [`gap`] grows each time, also when two of them go
/// on from the same spare.
pub(crate) fn leave(log: &Path) -> Result<()> {
  let (lost, damaged) = (aside(log, next(log, now())), damaged(log));
  if damaged.exists() {
    fs::rename(&damaged, &lost).map_err(Fault::at(&damaged))?;
  } else {
    // Somebody took it away. An empty file says so, or the agent would never hear of it.
    File::create_new(&lost).map_err(Fault::at(&lost))?;
  }
  // The last writes go with the log that they belong to. Beside another one, SQLite would write them into it.
  for end in ["-wal", "-shm"] {
    let own = beside(log, end);
    if own.exists() {
      fs::rename(&own, beside(&lost, end)).map_err(Fault::at(&own))?;
    }
  }
  Ok(())
}

/// The last request to its model that stands beside a log, and when it was made.
fn request(jobs: &Path) -> Option<(f64, PathBuf)> {
  let all = fs::read_dir(jobs).into_iter().flatten().flatten().filter(|one| one.file_name().as_encoded_bytes().starts_with(b"reply"));
  let made = |path: PathBuf| Some((fs::metadata(&path).ok()?.modified().ok()?.duration_since(UNIX_EPOCH).ok()?.as_secs_f64(), path));
  all.filter_map(|one| made(one.path().join("ask.json"))).max_by(|one, other| one.0.total_cmp(&other.0))
}

pub(crate) fn lost(log: &Log) -> Result<Option<Event>> {
  let Some(time) = losses(&log.path).first().copied() else { return Ok(None) };
  let key = format!("log.lost{time}");
  if events::place(&log.db, &key, |_, _| ())?.is_some() {
    return Ok(None);
  }
  let (row, at) = events::last(&log.db)?;
  let local = |at: f64| -> Result<String> { Ok(log.db.query_row("select datetime(?, 'unixepoch', 'localtime')", [at], |r| r.get(0))?) };
  let (jobs, lost, words) = (log.path.with_file_name("jobs"), aside(&log.path, time), log.path.with_file_name("words.jsonl"));
  if row == 0 {
    let known = match request(&jobs) {
      Some((at, path)) => format!("What your model read last, at {}, stands in {}: read it first, since nothing else tells as much of your past.", local(at)?, path.display()),
      None => "No request to your model stands any more.".to_owned(),
    };
    let text = format!(
      "Your log and each copy of it are gone, so you begin anew: you know nothing of what was here, and your names, programs and open asks are gone too. What stood in its place is {} now. {known} What people said to you stands in {}, by its time. What ran stands in {}. Other agents of this session may have lost their logs as well, and what is left of each stands in its folder beside yours. Before you do anything else, tell people that your past is gone, up to which minute you found it again, and what is missing. Then look in the folder of work, and do what they asked for and what is not done.",
      lost.display(), words.display(), jobs.display(),
    );
    return Ok(Some(Event { key: Some(key), said: json!(["message", "@furb", "", "", text]).to_string(), ..Event::default() }));
  }
  let at = local(at)?;
  let mut ran: Vec<(i64, String)> = fs::read_dir(&jobs).into_iter().flatten().flatten().filter_map(|one| {
    let name = one.file_name().into_string().ok()?;
    Some((name.trim_start_matches(|sign: char| sign.is_ascii_alphabetic()).parse().ok().filter(|own| *own > row)?, name))
  }).collect();
  ran.sort_unstable();
  let ran = if ran.is_empty() { "no command".to_owned() } else { ran.into_iter().map(|(_, name)| name).collect::<Vec<_>>().join(", ") };
  let text = format!(
    "Your log was damaged or taken away, so you go on from its copy of {at}, and you know nothing of what came after it. What stood in its place is {lost} now. What people said to you stands in {words}, by its time. What ran after {at} stands in {jobs}: {ran}. Look there and in the folder of work before you do anything a second time. Then do what people asked for after {at} and what is not done, and tell them what was lost.",
    lost = lost.display(), words = words.display(), jobs = jobs.display(),
  );
  Ok(Some(Event { key: Some(key), said: json!(["message", "@furb", "", "", text]).to_string(), ..Event::default() }))
}
