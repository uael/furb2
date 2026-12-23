//! What people said, a second time: in a text file beside the log, which only grows and which a person can read with no furb.

use crate::{Fault, Log, Result, Step};
use std::{fs::OpenOptions, io::Write as _};

/// Keeps what a person said. It comes before the log keeps it, so a kill between the two leaves a line too many here, and never one too few.
pub(crate) fn keep(log: &Log, step: &Step) -> Result<()> {
  let path = log.path.with_file_name("words.jsonl");
  let at: String = log.db.prepare_cached("select datetime(?, 'unixepoch', 'localtime')")?.query_row([step.at], |r| r.get(0))?;
  let line = format!("{{\"at\":\"{at}\",\"to\":{},\"said\":{}}}\n", serde_json::to_string(&step.event.agent)?, step.event.said);
  OpenOptions::new().append(true).create(true).open(&path).and_then(|mut file| file.write_all(line.as_bytes())).map_err(|why| Fault(format!("{}: {why}", path.display())))
}
