//! What a face asks for that only the disk knows. Each look has a thread, and the loop goes on meanwhile.

use crate::{core::Act, site::{Info, Site}, view};
use furb_log::{Fault, Log, Result};
use furb_protocol::{Did, Line, Page, Part, Row, Told, What};
use serde_json::{Value, json};

fn log(site: &Site, info: &Info) -> Result<Log> { Log::reads(&site.folder(&info.id).join("log")) }

/// The past with which a face opens a session, and the commands of its kits.
pub(crate) fn opened(site: &Site, info: &Info, after: Option<i64>, most: usize, row: i64, commands: i64) -> (Page, Option<Value>) {
  let read = || -> Result<_> {
    let log = log(site, info)?;
    let from = after.map_or(i64::MAX, |after| after + 1);
    let (rows, first) = view::page(&log, row + 1, if after.is_some() { 0 } else { most }, if after.is_some() { from } else { i64::MAX })?;
    let rows: Vec<Row> = rows.into_iter().filter(|row| after.is_none_or(|after| row.row > after)).collect();
    Ok((Page { session: info.id.clone(), rows, first: first && after.is_none() }, log.entry(commands)?.and_then(|one| one.said.get(1).cloned())))
  };
  // A session that is being born has no log yet.
  read().unwrap_or_else(|_| (Page { session: info.id.clone(), rows: Vec::new(), first: true }, None))
}

pub(crate) fn look(site: &Site, line: &Line, info: Option<Info>, row: i64) -> Told {
  let key = line.key.clone();
  let Some(info) = info else { return Told::Refused { key, why: "say which session, by `in`".to_owned() } };
  match asked(site, &info, line, row) {
    Ok(value) => Told::Given { key, value },
    Err(why) => Told::Refused { key, why: why.0 },
  }
}

fn asked(site: &Site, info: &Info, line: &Line, top: i64) -> Result<Value> {
  let find = |log: &Log, call: i64| log.entry(call).ok().flatten();
  match &line.what {
    What::Past { before, most, until } => {
      let (rows, first) = view::page(&log(site, info)?, *before, *most, until.unwrap_or(i64::MAX))?;
      Ok(json!(Page { session: info.id.clone(), rows, first }))
    }
    // A line that came again: what its first try brought stands in the log.
    What::Whole { row } if !line.by.is_empty() => again(&log(site, info)?, *row),
    What::Whole { row } => {
      let log = log(site, info)?;
      let row = log.entry(*row)?.and_then(|one| view::row(&one, true, |call| find(&log, call))).ok_or_else(|| Fault(format!("no row {row}")))?;
      Ok(json!(row))
    }
    What::Find { text, before, most } => {
      let log = log(site, info)?;
      let mut rows: Vec<Row> = log.find(text, before.unwrap_or(i64::MAX), *most)?.iter().filter_map(|one| view::row(one, false, |call| find(&log, call))).collect();
      rows.reverse();
      Ok(json!(Page { session: info.id.clone(), rows, first: false }))
    }
    What::Context { part } => {
      let parts = log(site, info)?.sent(top)?.into_iter().enumerate();
      Ok(json!(parts.filter(|(n, _)| part.is_none_or(|part| part == *n)).map(|(_, (name, text))| Part { name, size: text.len() as u64, text: if part.is_some() { text } else { String::new() } }).collect::<Vec<_>>()))
    }
    _ => Err(Fault("that is not built yet".to_owned())),
  }
}

/// The answer to an ask, or what a program of somebody printed, from the log.
fn again(log: &Log, row: i64) -> Result<Value> {
  let event = log.entry(row)?.ok_or_else(|| Fault(format!("no row {row}")))?;
  let late = || Fault("its answer has not come yet: say it again later".to_owned());
  let after = log.after(row)?;
  if event.kind() == "say" {
    let answer = after.iter().find(|one| one.by.is_some() && one.kind() == "answer" && one.text(1) == event.text(1)).ok_or_else(late)?;
    return if answer.text(3).is_empty() { Ok(answer.said.get(2).cloned().unwrap_or_default()) } else { Err(Fault(answer.text(3).to_owned())) };
  }
  let name = format!("run{}", row + 1);
  Ok(after.iter().filter_map(|one| view::row(one, true, |_| None)).filter_map(|one| if let Did::Told { name: of, text, .. } = one.did && of == name { Some(text + "\n") } else { None }).collect::<String>().into())
}

/// Whether an act is one that waits for the disk alone.
pub(crate) const fn reads(act: &Act) -> bool { matches!(act, Act::Look { .. } | Act::Open { .. }) }
