//! link: how a window stands in touch with its session, at home and on another machine alike: a command joins its stdin and stdout to the socket
//! there and starts the daemon when none runs. One that ends is started again.
use super::{Events, program::{Program, wait}};
use crate::{Fault, Here, Result};
use rustix::event::PollFd;
use serde_json::Value;
use std::mem;

/// How often a window says that it still stands, in seconds.
const PING: f64 = 10.0;
/// How long it waits before it starts the link again, by how many ended since one stood for long.
const AGAIN: [f64; 6] = [0.0, 0.25, 1.0, 2.0, 4.0, 8.0];
const LAST: f64 = 15.0;

#[derive(Default)]
pub(super) struct Link {
  /// When the session said its first line.
  pub(super) heard: Option<f64>,
  /// How many rows came one by one since somebody set it to none.
  pub(super) rows: usize,
  program: Option<Program>,
  /// When it says next that the window still stands, once the other side opened its socket.
  ping: Option<f64>,
  /// The first command may ask the person, since no window stands yet.
  asked: bool,
  missed: usize,
  next: f64,
  why: String,
}

impl Link {
  pub(super) fn new(asks: bool) -> Self {
    Self { asked: !asks, ..Self::default() }
  }

  /// Start the command when none runs and its time came, and say that the window still stands.
  pub(super) fn holds(&mut self, here: &Here<'_>, events: &mut Events, now: f64) -> Result<()> {
    if self.ping.is_some_and(|due| due <= now) {
      (self.ping, self.missed) = (Some(now + PING), 0);
      self.give("{}");
    }
    if self.program.is_some() || now < self.next {
      return Ok(());
    }
    match Program::start((here.link)(!mem::replace(&mut self.asked, true))) {
      Ok(program) => self.program.insert(program).give(here.open),
      Err(why) => self.lost(why.to_string(), events, now)?,
    }
    Ok(())
  }

  /// Wait until the other side opens. All that ssh asks is asked here.
  pub(super) fn enter(&mut self, events: &mut Events) -> Result<()> {
    while self.ping.is_none() {
      let Some(program) = &self.program else { return Err(Fault(mem::take(&mut self.why))) };
      wait(&mut [program.waits()], None)?;
      self.receive(events, 0.0)?;
    }
    Ok(())
  }

  fn lost(&mut self, why: String, events: &mut Events, now: f64) -> Result<()> {
    self.next = now + AGAIN.get(self.missed).unwrap_or(&LAST);
    (self.program, self.ping, self.missed, self.why) = (None, None, self.missed + 1, why);
    events.add(&("lost", if self.why.is_empty() { "connecting again" } else { &self.why }))
  }

  /// When it must be started again.
  pub(super) fn due(&self) -> Option<f64> {
    self.program.is_none().then_some(self.next)
  }

  pub(super) fn waits(&self) -> Option<PollFd<'_>> {
    self.program.as_ref().map(Program::waits)
  }

  /// Say a line to the session. What a person sent with no link goes when it stands again, since his widgets keep it.
  pub(super) fn give(&mut self, line: &str) {
    if let Some(program) = self.program.as_mut().filter(|_| self.ping.is_some()) {
      program.give(line);
    }
  }

  /// End it, as before another build takes over. The next `holds` starts it anew.
  pub(super) fn end(&mut self) {
    if let Some(mut program) = self.program.take() {
      program.ended();
    }
    self.ping = None;
  }

  /// What the session said.
  pub(super) fn receive(&mut self, events: &mut Events, now: f64) -> Result<()> {
    let Some(program) = &mut self.program else { return Ok(()) };
    let (mut shut, mut torn, mut opened) = (None, false, self.ping.is_some());
    let gone = program.receive(|line| {
      match line {
        Some(line) if opened => {
          self.heard.get_or_insert(now);
          self.rows += usize::from(line.starts_with("{\"entry\""));
          // A session that kept what the person said does its work, so its next end is the first one again.
          if line.starts_with("{\"kept\"") {
            self.missed = 0;
          }
          events.made(&["[\"line\",", line, "]"]);
        }
        Some(line) => {
          let said: Value = serde_json::from_str(line).unwrap_or_default();
          opened = said.get("opened").is_some();
          if opened {
            // The widgets write `~` for the home of the machine of the session, so they know it before its first line.
            events.add(&("home", said.get("home")))?;
            events.add(&["linked"])?;
          } else { shut = said.get("why").and_then(Value::as_str).map(str::to_owned);
          }
        }
        // A word of ssh in the middle of a line tears an entry, and only another link brings that again.
        None => torn |= opened,
      }
      Ok(())
    })?;
    if opened && self.ping.is_none() {
      self.ping = Some(now + PING);
    }
    if gone || torn || shut.is_some() {
      let why = program.ended();
      self.lost(shut.unwrap_or(why), events, now)?;
    }
    Ok(())
  }
}
