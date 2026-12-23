//! The children that this process had before another program took its place. It keeps them over an `exec`, and nobody in it holds a handle of theirs.

use rustix::{io::{Errno, retry_on_intr}, process::{Pid, WaitOptions, wait, waitpid}};
use std::{io, process::{self, Command}, thread};

#[expect(clippy::disallowed_methods, reason = "nothing runs here yet that a wait could stop, and each thread ends with its child")]
pub(crate) fn reap() -> io::Result<()> {
  if !ended()? {
    return Ok(());
  }
  // Without this program they stay until the next one that takes this place.
  let Ok(living) = Command::new("pgrep").arg("-P").arg(process::id().to_string()).output() else { return Ok(()) };
  // One that ended before the list was made does not stand in it.
  ended()?;
  for child in String::from_utf8_lossy(&living.stdout).lines().filter_map(|line| Pid::from_raw(line.trim().parse().ok()?)) {
    thread::spawn(move || retry_on_intr(|| waitpid(Some(child), WaitOptions::empty())));
  }
  Ok(())
}

/// Takes the end of each child that is over, and says whether another one lives.
fn ended() -> io::Result<bool> {
  loop {
    // Not `waitpid(None, ..)`: that one asks for the process group of this program alone, and each supervisor has its own.
    match wait(WaitOptions::NOHANG) {
      Ok(Some(_)) | Err(Errno::INTR) => {}
      Ok(None) => return Ok(true),
      Err(Errno::CHILD) => return Ok(false),
      Err(why) => return Err(why.into()),
    }
  }
}
