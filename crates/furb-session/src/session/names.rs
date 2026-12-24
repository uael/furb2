//! names: what an agent is called. Its folder, its place among the agents and the keys of its calls stay with the name of its birth, so a new name
//! is one row of its log, and nothing that runs hears of it.
use super::{Session, placed, said};
use crate::Result;
use furb_log::{Event, Log, Step};
use serde::de::IgnoredAny;
use serde_json::json;
use std::{iter, rc::Rc};

/// A name that an agent took. Its row is the last of all numbers until the log holds it, so nobody else takes it meanwhile.
pub(super) struct Name {
  row: i64,
  at: f64,
  called: Rc<str>,
}

/// The field that names an agent at the start of each row that a client reads.
pub(super) fn also(name: &str) -> String {
  format!("\"agent\":{},", json!(name))
}

/// The names that an agent took since its birth, as its log holds them.
pub(super) fn all(log: &Log) -> Result<Vec<Name>> {
  Ok(log.names()?.into_iter().filter_map(|(row, at, name)| Some(Name { row, at, called: name?.into() })).collect())
}

impl Session {
  /// The disk holds its log up to this row, so people may read the name that it has there. Says whether that is another one.
  pub(crate) fn reaches(&mut self, row: i64) -> bool {
    self.synced = row;
    let name = Rc::from(self.called_at(row));
    self.shows(name)
  }

  /// Another agent took its name after it had ended, or none did.
  pub(crate) fn yields(&mut self, taken: bool) {
    let name = if taken { format!("{}~1", self.id).into() } else { Rc::from(self.called_at(self.synced)) };
    self.shows(name);
  }

  fn shows(&mut self, name: Rc<str>) -> bool {
    let another = name != self.name;
    if another {
      (self.also, self.name) = (also(&name), name);
      self.news += 1;
    }
    another
  }

  /// The event of a new name comes, so from now on no other agent gets it.
  pub(crate) fn wants_name(&mut self, name: &str) {
    if !self.is(name) {
      self.names.push(Name { row: i64::MAX, at: self.at, called: name.into() });
    }
  }

  /// The log holds a new name.
  pub(super) fn has_name(&mut self, &Step { ref event, row, at }: &Step) -> Result<()> {
    let (_, name, _): (IgnoredAny, String, IgnoredAny) = serde_json::from_str(&event.said)?;
    self.names.retain(|one| one.row != i64::MAX || *one.called != *name);
    let place = self.names.partition_point(|one| one.row < row);
    self.names.insert(place, Name { row, at, called: name.into() });
    Ok(())
  }

  /// Whether it is called so, or was, or will be.
  pub(crate) fn is(&self, name: &str) -> bool {
    *self.name == *name || *self.id == *name || self.names.iter().any(|own| *own.called == *name)
  }

  /// When it last took a name, or nothing when it never had it. That of its birth is older than any that was taken.
  pub(crate) fn took_name(&self, name: &str) -> Option<f64> {
    self.names.iter().rfind(|own| *own.called == *name).map(|own| own.at).or_else(|| (*self.id == *name).then_some(0.0))
  }

  /// The names that it had before the one of now, the oldest first.
  pub(crate) fn older(&self) -> Vec<&str> {
    let mut older = Vec::new();
    for name in iter::once(&*self.id).chain(self.names.iter().filter(|own| own.row <= self.synced).map(|own| &*own.called)) {
      if *name != *self.name && !older.contains(&name) {
        older.push(name);
      }
    }
    older
  }

  /// The row by which it got the name of now, or 0 for one that it did not take itself.
  pub(crate) fn since(&self) -> i64 {
    self.names.iter().rfind(|own| own.called == self.name).map_or(0, |own| own.row)
  }

  /// The name that it had at a row.
  pub(crate) fn called_at(&self, row: i64) -> &str {
    self.names.iter().rfind(|own| own.row <= row).map_or(&self.id, |own| &own.called)
  }

  /// The name that it had as it made a call. Another agent holds what the call said under that name, so a start says it again under the same one.
  pub(crate) fn called(&self, call: &str) -> &str {
    self.called_at(placed(call))
  }

  /// An agent that went back to before it had its name keeps it, but its sandbox knows it no more and hears it again. The log says so at any
  /// moment, so a kill between the two loses nothing.
  pub(super) fn recalls(&mut self) -> Result<()> {
    if let Some((row, _, None)) = self.log.names()?.last() && !self.names.is_empty() {
      self.queue.push_front((Event { key: Some(format!("named {row}")), ..said(&("named", self.called_at(*row), "furb")) }, 0));
    }
    Ok(())
  }
}
