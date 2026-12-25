//! program: a process beside the window that speaks in lines of JSON, both ways, and never makes it wait. One links the window to its session, and
//! the widgets of a kit start others where the person sits: a microphone, a camera or a browser is there. The end of what it reads tells
//! a program that nobody needs it any more, or that the window is gone, and it ends by itself, so it can bring to a good end what it does.
use crate::{Fault, Result};
use rustix::{event::{PollFd, PollFlags, Timespec, poll}, io::{Errno, retry_on_intr}, net::sockopt::set_socket_send_buffer_size, process::{Pid, WaitOptions, waitpid}};
use serde_json::value::RawValue;
use std::{io::{self, ErrorKind, Read as _, Write as _}, mem, net::Shutdown, os::{fd::OwnedFd, unix::net::UnixStream}, process::{Child, Command}, thread};

/// The most that it reads before the window draws, so a side that says much holds no key back.
const MOST: u64 = 1 << 20;

pub(super) struct Program {
  child: Child,
  stream: UnixStream,
  rest: Vec<u8>,
  /// What it did not take yet, and whether nothing follows that.
  out: Vec<u8>,
  ends: bool,
  /// Its last line that was no JSON, as the last one of a traceback, which says why it failed.
  why: String,
}

/// Wait until one of them has something to say, or for so long.
pub(super) fn wait(all: &mut [PollFd<'_>], most: Option<&Timespec>) -> Result<()> {
  match poll(all, most) {
    Ok(_) | Err(Errno::INTR) => Ok(()),
    Err(why) => Err(Fault::at("the terminal")(why)),
  }
}

impl Drop for Program {
  /// It hears now that nobody needs it, and may take its time to end. Its end is taken here, or it stays as a dead child as long as the window.
  #[expect(clippy::disallowed_methods, reason = "the thread ends with its child, and nothing here needs to know")]
  fn drop(&mut self) {
    if matches!(self.child.try_wait(), Ok(None)) {
      let child = Pid::from_child(&self.child);
      thread::spawn(move || retry_on_intr(|| waitpid(Some(child), WaitOptions::empty())));
    }
  }
}

impl Program {
  pub(super) fn start(mut command: Command) -> io::Result<Self> {
    let (stream, its) = UnixStream::pair()?;
    stream.set_nonblocking(true)?;
    // macOS gives 8 KB, and for each part more both sides wait for a processor: a page of 2.5 MB took 0.47 s at a load of 90, and 0.20 s so. When it is refused, only that is so.
    let _wide = set_socket_send_buffer_size(&its, 1 << 20);
    let (input, faults) = (OwnedFd::from(its.try_clone()?), OwnedFd::from(its.try_clone()?));
    let child = command.stdin(input).stdout(OwnedFd::from(its)).stderr(faults).spawn()?;
    Ok(Self { child, stream, rest: Vec::new(), out: Vec::new(), ends: false, why: String::new() })
  }

  pub(super) fn waits(&self) -> PollFd<'_> {
    PollFd::new(&self.stream, if self.out.is_empty() { PollFlags::IN } else { PollFlags::IN | PollFlags::OUT })
  }

  /// Say a line, as soon as it takes it.
  pub(super) fn give(&mut self, line: &str) {
    self.out.extend_from_slice(line.as_bytes());
    self.out.push(b'\n');
    self.send();
  }

  /// Tell it that nobody needs it any more, once it took all that waits.
  pub(super) fn end(&mut self) {
    self.ends = true;
    self.send();
  }

  /// One that is gone takes nothing, and `receive` says so.
  fn send(&mut self) {
    while let Ok(size @ 1..) = self.stream.write(&self.out) {
      self.out.drain(..size);
    }
    if self.ends && self.out.is_empty() {
      drop(self.stream.shutdown(Shutdown::Write));
    }
  }

  /// Send what waits, and give each whole line that came to `each`, or nothing for one that is no JSON. It says whether the program is gone:
  /// one that closed what it writes has ended.
  pub(super) fn receive(&mut self, mut each: impl FnMut(Option<&RawValue>) -> Result<()>) -> Result<bool> {
    self.send();
    let had = self.rest.len();
    // It ends before so many bytes only when the other side is gone, or with the fault that says that nothing more is there now.
    let lost = match (&self.stream).take(MOST).read_to_end(&mut self.rest) {
      Ok(size) => (size as u64) < MOST,
      Err(why) => why.kind() != ErrorKind::WouldBlock,
    };
    let end = self.rest.iter().skip(had).rposition(|byte| *byte == b'\n').map_or(0, |at| had + at + 1);
    for line in self.rest.get(..end).unwrap_or_default().split(|byte| *byte == b'\n').filter(|line| !line.is_empty()) {
      let said = serde_json::from_slice::<&RawValue>(line).ok();
      if said.is_none() {
        self.why = String::from_utf8_lossy(line).trim().to_owned();
      }
      each(said)?;
    }
    self.rest.drain(..end);
    Ok(lost)
  }

  /// End it, and say why it ended, or nothing when it ended well.
  pub(super) fn ended(&mut self) -> String {
    match self.child.kill().and_then(|()| self.child.wait()) {
      Ok(status) if status.success() => String::new(),
      Ok(status) if self.why.is_empty() => status.to_string(),
      Ok(_) => mem::take(&mut self.why),
      Err(why) => why.to_string(),
    }
  }
}
