//! What people said, a second time: in a text beside the log, which only grows and which anybody can read with no furb.

use crate::{Fault, Log, Result, Step};
use std::{fs::OpenOptions, io::Write as _};

/// Keeps what a person said, one line for each. It comes before the log keeps it, so a kill between the two leaves a line too many here, and
/// never one too few. The key of the event begins with who said it.
pub(crate) fn keep(log: &Log, step: &Step) -> Result<()> {
  let Some(key) = step.event.key.as_ref().filter(|key| key.starts_with('@')) else { return Ok(()) };
  let at: String = log.db()?.prepare_cached("select datetime(?, 'unixepoch', 'localtime')")?.query_row([step.at], |r| r.get(0))?;
  let line = format!("{{\"at\":\"{at}\",\"key\":{},\"said\":{}}}\n", serde_json::to_string(key)?, step.event.said);
  let path = log.path.with_file_name("words.jsonl");
  OpenOptions::new().append(true).create(true).open(&path).and_then(|mut file| file.write_all(line.as_bytes())).map_err(Fault::at(&path))
}
