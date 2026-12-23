//! program: what a part of a kit starts beside the window, where the person sits and not where the session runs: a microphone, a camera or
//! a browser is there. Both sides speak in lines of JSON. The end of what it reads tells a program that nobody needs it any more, or that
//! the window is gone, and it ends by itself, so it can bring to a good end what it does.
use crate::fault::{Fault, Result};
use rustix::io::ioctl_fionbio;
use serde_json::{Value, json};
use std::{fs, io::{self, ErrorKind, Read as _, Write as _}, os::unix::process::CommandExt as _, path::{Component, Path, PathBuf}, process::{Child, ChildStdin, ChildStdout, Command, ExitStatus, Stdio}};

/// How often a program that said its last line is asked for its end, in seconds.
pub(crate) const ENDS: f64 = 0.02;
/// More than this waits in no line.
const MOST: usize = 1 << 24;

pub(crate) struct Program {
  child: Child,
  input: Option<ChildStdin>,
  output: Option<ChildStdout>,
  /// What it did not read yet, and what it wrote of a line.
  out: Vec<u8>,
  rest: Vec<u8>,
  /// What it writes to stderr, whose last line says why it failed.
  log: PathBuf,
  state: State,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum State {
  Rests,
  /// It said {"busy": true}, as while a person speaks, so nothing may cut it now.
  Busy,
  Ended,
}

impl Program {
  /// Start a file of the folder of a kit. It runs in a folder where it can keep what it needs, in a group of its own, so the end of the
  /// terminal does not cut it.
  #[expect(clippy::disallowed_methods, reason = "the window looks whether it ended and never waits")]
  pub(crate) fn start<'a>(folder: &Path, file: &str, words: impl Iterator<Item = &'a str>, place: &Path) -> Result<Self> {
    if !Path::new(file).components().all(|part| matches!(part, Component::Normal(_))) {
      return Err(Fault::Refused(format!("a kit starts a program of its own folder, and not {file}")));
    }
    fs::create_dir_all(place).map_err(Fault::at(place))?;
    let (program, log) = (folder.join(file), place.join("log"));
    let errors = fs::OpenOptions::new().write(true).create(true).truncate(true).open(&log).map_err(Fault::at(&log))?;
    let mut child = Command::new(&program).args(words).current_dir(place).process_group(0).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(errors).spawn().map_err(Fault::at(&program))?;
    let (input, output) = (child.stdin.take(), child.stdout.take());
    let quick = input.as_ref().map_or(Ok(()), |input| ioctl_fionbio(input, true)).and_then(|()| output.as_ref().map_or(Ok(()), |output| ioctl_fionbio(output, true)));
    quick.map_err(|why| Fault::at(&program)(why.into()))?;
    Ok(Self { child, input, output, out: Vec::new(), rest: Vec::new(), log, state: State::Rests })
  }

  pub(crate) fn output(&self) -> Option<&ChildStdout> {
    self.output.as_ref()
  }

  /// Where it reads, while something waits for it there.
  pub(crate) fn input(&self) -> Option<&ChildStdin> {
    self.input.as_ref().filter(|_| !self.out.is_empty())
  }

  pub(crate) fn ended(&self) -> bool {
    self.state == State::Ended
  }

  pub(crate) fn busy(&self) -> bool {
    self.state == State::Busy
  }

  pub(crate) fn give(&mut self, line: &Value) {
    self.out.extend_from_slice(format!("{line}\n").as_bytes());
    self.flush();
  }

  /// Close what it reads. What waited there goes first, as far as it takes it at once.
  pub(crate) fn end(&mut self) {
    self.flush();
    self.input = None;
  }

  fn flush(&mut self) {
    while let Some(input) = &mut self.input && !self.out.is_empty() {
      match input.write(&self.out) {
        Ok(size) => drop(self.out.drain(..size)),
        Err(why) if why.kind() == ErrorKind::WouldBlock => return,
        Err(_) => self.input = None,
      }
    }
  }

  /// What it said since the last look, as events for the parts, and its end once it has one.
  pub(crate) fn hear(&mut self, name: &str) -> Vec<String> {
    self.flush();
    let mut bytes = vec![0; 1 << 16];
    while let Some(output) = &mut self.output {
      match output.read(&mut bytes) {
        Ok(size) if size > 0 && self.rest.len() < MOST => self.rest.extend_from_slice(bytes.get(..size).unwrap_or_default()),
        Err(why) if why.kind() == ErrorKind::WouldBlock => break,
        Err(why) if why.kind() == ErrorKind::Interrupted => {}
        Ok(_) | Err(_) => self.output = None,
      }
    }
    let end = self.rest.iter().rposition(|byte| *byte == b'\n').map_or(0, |at| at + 1);
    let lines: Vec<u8> = self.rest.drain(..end).collect();
    let lines = String::from_utf8_lossy(&lines);
    let mut events = Vec::new();
    for line in lines.lines() {
      let line = serde_json::from_str(line).unwrap_or_else(|_| json!(line));
      if let Some(busy) = line.get("busy").and_then(Value::as_bool) {
        self.state = if busy { State::Busy } else { State::Rests };
      }
      events.push(json!(["said", name, line]).to_string());
    }
    if self.output.is_none() {
      let status = self.child.try_wait();
      if !matches!(status, Ok(None)) {
        self.state = State::Ended;
        let well = matches!(status, Ok(Some(status)) if status.success());
        events.push(json!(["ended", name, if well { String::new() } else { self.why(status) }]).to_string());
      }
    }
    events
  }

  fn why(&self, status: io::Result<Option<ExitStatus>>) -> String {
    let said = fs::read_to_string(&self.log).unwrap_or_default();
    said.lines().last().map_or_else(|| status.map_or_else(|why| why.to_string(), |status| status.map_or_else(String::new, |status| status.to_string())), str::to_owned)
  }
}
