//! lines: a stream of lines of JSON, both ways, that never makes the window wait: that of the session, and that of each program of a kit.
use rustix::event::{PollFd, PollFlags};
use serde_json::Value;
use std::{io::{self, ErrorKind, Read as _, Write as _}, net::Shutdown, os::unix::net::UnixStream};

/// The most that one look reads, so a side that says much holds no key back.
const MOST: u64 = 1 << 20;

pub(crate) struct Lines {
  stream: UnixStream,
  /// What the other side did not take yet, and whether nothing follows it.
  out: (Vec<u8>, bool),
  rest: Vec<u8>,
}

impl Lines {
  pub(crate) fn of(stream: UnixStream) -> io::Result<Self> {
    stream.set_nonblocking(true)?;
    Ok(Self { stream, out: (Vec::new(), false), rest: Vec::new() })
  }

  pub(crate) fn waits(&self) -> PollFd<'_> {
    PollFd::new(&self.stream, if self.out.0.is_empty() { PollFlags::IN } else { PollFlags::IN | PollFlags::OUT })
  }

  /// Say a line as soon as the other side takes it, or with none that nobody needs it any more.
  pub(crate) fn give(&mut self, line: Option<&Value>) {
    self.out.0.extend(line.into_iter().flat_map(|line| format!("{line}\n").into_bytes()));
    self.out.1 |= line.is_none();
    self.send();
  }

  /// A side that is gone takes nothing, and `hear` says so.
  fn send(&mut self) {
    while let Ok(size @ 1..) = self.stream.write(&self.out.0) {
      self.out.0.drain(..size);
    }
    if self.out.0.is_empty() && self.out.1 {
      drop(self.stream.shutdown(Shutdown::Write));
    }
  }

  /// Send what waits, and take the whole lines that came. It also says whether the other side is gone.
  pub(crate) fn receive(&mut self) -> (String, bool) {
    self.send();
    let mut most = (&self.stream).take(MOST);
    let lost = most.read_to_end(&mut self.rest).map_or_else(|why| why.kind() != ErrorKind::WouldBlock, |_| most.limit() > 0);
    let end = self.rest.iter().rposition(|byte| *byte == b'\n').map_or(0, |at| at + 1);
    let lines: Vec<u8> = self.rest.drain(..end).collect();
    (String::from_utf8_lossy(&lines).into_owned(), lost)
  }
}
