//! The children that this process had before another program took its place. It keeps them over an `exec`, and nobody in it holds a handle of theirs.

use rustix::{io::{Errno, retry_on_intr}, process::{WaitOptions, wait, waitpid}};
use super::processes::children;
use std::{io, thread};

#[expect(clippy::disallowed_methods, reason = "nothing runs here yet that a wait could stop, and each thread ends with its child")]
pub(crate) fn reap() -> io::Result<()> {
  for child in children() {
    thread::spawn(move || retry_on_intr(|| waitpid(Some(child), WaitOptions::empty())));
  }
  // One that ended before the list was made does not stand in it.
  loop {
    // Not `waitpid(None, ..)`: that one asks for the process group of this program alone, and each supervisor has its own.
    match wait(WaitOptions::NOHANG) {
      Ok(Some(_)) | Err(Errno::INTR) => {}
      Ok(None) | Err(Errno::CHILD) => return Ok(()),
      Err(why) => return Err(why.into()),
    }
  }
}
