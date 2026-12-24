//! How a process that hangs with a lock is ended, and that no stranger is.
use crate::place;
use furb_machine::{end_holder, held, sign};
use std::{env, fs, os::unix::process::ExitStatusExt as _, path::Path, process::Command, thread, time::Duration};

const LOCK: &str = "FURB_MACHINE_LOCK";

/// The process that the other test ends. It takes the lock, signs and hangs. Without that name in its environment it is no test.
#[test]
fn hangs() {
  let Some(path) = env::var_os(LOCK) else { return };
  let lock = held(Path::new(&path)).unwrap().unwrap();
  sign(&lock).unwrap();
  fs::write(Path::new(&path).with_extension("signed"), "").unwrap();
  thread::sleep(Duration::from_secs(30));
}

/// The file keeps the number of a daemon that died, and the system gives it to a stranger: only the birth beside it tells the two apart.
#[test]
fn only_the_one_that_signed_is_ended() {
  let path = place("holder").join("lock");
  assert!(!end_holder(&path).unwrap(), "nobody holds it");
  let mut child = Command::new(env::current_exe().unwrap()).args(["--exact", "holder::hangs"]).env(LOCK, &path).spawn().unwrap();
  while !path.with_extension("signed").exists() {
    assert!(child.try_wait().unwrap().is_none(), "it ended before it signed");
    thread::sleep(Duration::from_millis(5));
  }
  let signed = fs::read(&path).unwrap();
  for born in [0_u64, 1] {
    fs::write(&path, [&signed[..4], &born.to_le_bytes()].concat()).unwrap();
    assert!(!end_holder(&path).unwrap(), "the birth is {born}");
  }
  fs::write(&path, &signed[..4]).unwrap();
  assert!(!end_holder(&path).unwrap(), "no birth stands there");
  assert!(child.try_wait().unwrap().is_none(), "a process that did not sign was ended");
  fs::write(&path, &signed).unwrap();
  assert!(end_holder(&path).unwrap());
  assert_eq!(child.wait().unwrap().signal(), Some(9));
  assert!(held(&path).unwrap().is_some(), "the lock is not free");
}
