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

/// Linux gives its clock in nanoseconds, so a moment that a session had kept came back as another number, and people were told a second time why it left a furb.
#[test]
fn a_moment_comes_back_from_a_file_as_it_was() {
  for n in 0..10_000 {
    let at = f64::from(n).mul_add(0.012_345_678, 1_798_150_000.0);
    let back: f64 = serde_json::from_str(&serde_json::to_string(&at).unwrap()).unwrap();
    assert_eq!(at.to_bits(), back.to_bits(), "{at} came back as {back}");
  }
}
