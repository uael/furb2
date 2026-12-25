//! What a command writes, read while it writes.

use furb_machine::job::Tail;
use std::{env, fs, process};

/// After one byte that is no text, a character that was cut in two was given as a wrong sign and never whole.
#[test]
fn a_character_that_is_half_written_waits() {
  let path = env::temp_dir().join(format!("furb-machine-{}-more", process::id()));
  for (before, given) in [(&b"a"[..], "a"), (b"\xffa", "\u{fffd}a"), (b"\xff", "\u{fffd}")] {
    let all = [before, "é".as_bytes()].concat();
    fs::write(&path, &all[..all.len() - 1]).unwrap();
    let mut tail = Tail::open(&path).unwrap();
    tail.look();
    let (text, upto) = tail.more(0).unwrap();
    assert_eq!((&*text, upto), (given, before.len() as u64));
    assert_eq!(tail.more(upto), None);
    fs::write(&path, &all).unwrap();
    tail.look();
    assert_eq!(tail.more(upto), Some(("é".to_owned(), all.len() as u64)));
  }
  fs::remove_file(path).unwrap();
}
