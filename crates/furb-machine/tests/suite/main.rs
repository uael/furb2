//! The contract of `furb_machine`, played from outside: what a kill, another writer or a stop makes of a file.
#![cfg(test)]
#![expect(clippy::disallowed_methods, reason = "a test writes as anybody does, also in place")]

mod files;
mod holder;
mod job;
mod output;

use std::{env, fs, path::PathBuf, process};

/// An empty folder for one test.
fn place(name: &str) -> PathBuf {
  let place = env::temp_dir().join(format!("furb-machine-{}-{name}", process::id()));
  if place.exists() {
    fs::remove_dir_all(&place).unwrap();
  }
  fs::create_dir_all(&place).unwrap();
  place
}
