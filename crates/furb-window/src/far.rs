//! far: the link to a session. The program that `Here` gives carries it: `furb socket`, which ssh starts for a session on another machine.
use crate::{Fault, Here, Result};
use serde_json::Value;
use std::{fs, io::{Read as _, Write as _}, os::{fd::OwnedFd, unix::net::UnixStream}, path::Path, process::{Child, Stdio}};

/// How often a window says that it still stands, in seconds.
pub(crate) const PING: f64 = 10.0;

/// The program that holds the link.
pub(crate) struct Link {
  child: Child,
  /// Whether the session has opened.
  pub(crate) opened: bool,
}

/// Begin a link. `asks` lets its program ask the person, such as for a passphrase, which only works before the window stands.
pub(crate) fn reach(here: &Here<'_>, asks: bool) -> Result<(UnixStream, Link)> {
  let path = here.site.session.join("link.log");
  let log = fs::OpenOptions::new().write(true).create(true).truncate(true).open(&path).map_err(Fault::at(&path))?;
  let (mut near, far) = UnixStream::pair().map_err(Fault::at(&path))?;
  let out = far.try_clone().map_err(Fault::at(&path))?;
  let mut program = (here.link)(asks);
  let name = program.get_program().to_owned();
  let child = program.stdin(Stdio::from(OwnedFd::from(far))).stdout(Stdio::from(OwnedFd::from(out))).stderr(log).spawn().map_err(Fault::at(Path::new(&name)))?;
  writeln!(near, "{}", here.open).map_err(Fault::at(&path))?;
  Ok((near, Link { child, opened: false }))
}

/// Begin the first link, and wait until the session opens. All that its program asks is asked here.
pub(crate) fn enter(here: &Here<'_>) -> Result<(UnixStream, Link)> {
  let (mut stream, mut link) = reach(here, true)?;
  let (mut first, mut byte) = (Vec::new(), [0]);
  // What comes after this line is for the window, so nothing of it may be read here.
  while stream.read_exact(&mut byte).is_ok() && byte != *b"\n" {
    first.extend(byte);
  }
  if first.is_empty() {
    return Err(Fault::Refused(link.ended(here)));
  }
  opened(&String::from_utf8_lossy(&first)).map_err(Fault::Refused)?;
  link.opened = true;
  Ok((stream, link))
}

/// What the other side says first: that its session is open, or why it stays shut.
pub(crate) fn opened(line: &str) -> Result<(), String> {
  let said: Value = serde_json::from_str(line).map_err(|why| format!("the other side says what no furb says, {why}: {line:.200}"))?;
  if said.get("opened").is_some() { Ok(()) } else { Err(said.get("why").and_then(Value::as_str).map_or_else(|| line.to_owned(), str::to_owned)) }
}

impl Link {
  /// End it, and say why the link is gone.
  pub(crate) fn ended(&mut self, here: &Here<'_>) -> String {
    let ended = self.child.kill().and_then(|()| self.child.wait());
    let said = fs::read_to_string(here.site.session.join("link.log")).unwrap_or_default();
    let last = said.lines().rev().map(str::trim).find(|line| !line.is_empty());
    let whose = here.far.map_or_else(String::new, |far| format!("{far}: "));
    last.map_or_else(|| format!("{whose}the link to the session ended{}", ended.err().map_or_else(String::new, |why| format!(": {why}"))), |line| format!("{whose}{line}"))
  }
}
