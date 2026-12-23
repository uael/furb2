//! lines: a stream of lines of JSON, both ways, that never makes the window wait: that of the session, and that of each program of a kit.
use crate::Result;
use rustix::event::{PollFd, PollFlags};
use std::{io::{self, ErrorKind, Read as _, Write as _}, net::Shutdown, os::unix::net::UnixStream};

/// The most that it reads before the window draws, so a side that says much holds no key back.
const MOST: u64 = 1 << 20;

pub(crate) struct Lines {
  stream: UnixStream,
  rest: Vec<u8>,
  /// What the other side did not take yet, and whether nothing follows it.
  out: Vec<u8>,
  ends: bool,
}

impl Lines {
  pub(crate) fn of(stream: UnixStream) -> io::Result<Self> {
    stream.set_nonblocking(true)?;
    Ok(Self { stream, rest: Vec::new(), out: Vec::new(), ends: false })
  }

  pub(crate) fn waits(&self) -> PollFd<'_> {
    PollFd::new(&self.stream, if self.out.is_empty() { PollFlags::IN } else { PollFlags::IN | PollFlags::OUT })
  }

  /// Say a line, as soon as the other side takes it.
  pub(crate) fn give(&mut self, line: &str) {
    self.out.extend_from_slice(line.as_bytes());
    self.out.push(b'\n');
    self.send();
  }

  /// Tell the other side that nobody needs it any more, once it took all that waits.
  pub(crate) fn end(&mut self) {
    self.ends = true;
    self.send();
  }

  /// A side that is gone takes nothing, and `receive` says so.
  fn send(&mut self) {
    while let Ok(size @ 1..) = self.stream.write(&self.out) {
      self.out.drain(..size);
    }
    if self.ends && self.out.is_empty() {
      drop(self.stream.shutdown(Shutdown::Write));
    }
  }

  /// Send what waits, and give each whole line that came to `each`. It says whether the other side is gone.
  pub(crate) fn receive(&mut self, mut each: impl FnMut(&[u8]) -> Result<()>) -> Result<bool> {
    self.send();
    // It ends before so many bytes only when the other side is gone, or with the fault that says that nothing more is there now.
    let lost = match (&self.stream).take(MOST).read_to_end(&mut self.rest) {
      Ok(size) => (size as u64) < MOST,
      Err(why) => why.kind() != ErrorKind::WouldBlock,
    };
    let end = self.rest.iter().rposition(|byte| *byte == b'\n').map_or(0, |at| at + 1);
    for line in self.rest.get(..end).unwrap_or_default().split(|byte| *byte == b'\n').filter(|line| !line.is_empty()) {
      each(line)?;
    }
    self.rest.drain(..end);
    Ok(lost)
  }
}
