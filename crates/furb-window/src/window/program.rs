//! program: what a widget of a kit starts beside the window, where the person sits and not where the session runs: a microphone, a camera or
//! a browser is there. Both sides speak in lines of JSON. The end of what it reads tells a program that nobody needs it any more, or that
//! the window is gone, and it ends by itself, so it can bring to a good end what it does.
use super::{Events, lines::Lines};
use crate::{Result, tree::Tree};
use serde_json::Value;
use std::{fs, io, mem, os::{fd::OwnedFd, unix::{net::UnixStream, process::CommandExt as _}}, path::Path, process::{Child, Command}};

pub(crate) struct Program {
  child: Child,
  pub(crate) lines: Lines,
  /// It said {"busy": true}, as while a person speaks, so nothing may cut it now.
  pub(crate) busy: bool,
  /// Its last line that was no JSON, as the last one of a traceback, which says why it failed.
  why: String,
}

impl Program {
  /// It runs in a folder where it can keep what it needs, in a group of its own, so the end of the terminal does not cut it.
  #[expect(clippy::disallowed_methods, reason = "the window waits only for one that ended")]
  pub(crate) fn start(program: &Path, words: Tree<'_>, place: &Path) -> io::Result<Self> {
    fs::create_dir_all(place)?;
    let (ours, its) = UnixStream::pair()?;
    let (input, faults) = (OwnedFd::from(its.try_clone()?), OwnedFd::from(its.try_clone()?));
    let words = words.list().iter().map(|word| word.text());
    let child = Command::new(program).args(words).current_dir(place).process_group(0).stdin(input).stdout(OwnedFd::from(its)).stderr(faults).spawn()?;
    Ok(Self { child, lines: Lines::of(ours)?, busy: false, why: String::new() })
  }

  /// Give what it said since the last look to the widgets, and say whether it ended. One that closed what it writes has ended.
  pub(crate) fn receive(&mut self, name: &str, next: &mut Events) -> Result<bool> {
    let lost = self.lines.receive(|line| {
      let Ok(said) = serde_json::from_slice::<Value>(line) else {
        self.why = String::from_utf8_lossy(line).into_owned();
        return Ok(());
      };
      self.busy = said.get("busy").and_then(Value::as_bool).unwrap_or(self.busy);
      next.add(&("said", name, said))
    })?;
    if lost {
      let why = match self.child.kill().and_then(|()| self.child.wait()) {
        Ok(status) if status.success() => String::new(),
        Ok(status) if self.why.is_empty() => status.to_string(),
        Ok(_) => mem::take(&mut self.why),
        Err(why) => why.to_string(),
      };
      next.add(&("ended", name, why))?;
    }
    Ok(lost)
  }
}
