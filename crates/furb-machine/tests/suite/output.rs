//! What a command writes, read while it writes.

use furb_machine::job::more;
use std::{env, fs, process};

/// After one byte that is no text, a character that was cut in two was given as a wrong sign and never whole.
#[test]
fn a_character_that_is_half_written_waits() {
  let path = env::temp_dir().join(format!("furb-machine-{}-more", process::id()));
  for (before, given) in [(&b"a"[..], "a"), (b"\xffa", "\u{fffd}a"), (b"\xff", "\u{fffd}")] {
    let all = [before, "é".as_bytes()].concat();
    fs::write(&path, &all[..all.len() - 1]).unwrap();
    let (text, upto) = more(&path, 0).unwrap();
    assert_eq!((&*text, upto), (given, before.len() as u64));
    assert_eq!(more(&path, upto), None);
    fs::write(&path, &all).unwrap();
    assert_eq!(more(&path, upto), Some(("é".to_owned(), all.len() as u64)));
  }
  fs::remove_file(path).unwrap();
}
