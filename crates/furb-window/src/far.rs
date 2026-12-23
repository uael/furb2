//! far: a session on another machine. ssh brings the login, the keys and the encryption. A window speaks through it as through the socket of a
//! session at home, and there `furb socket` joins that socket to the login.
use crate::{Far, Fault, Here, Result};
use serde_json::{Value, json};
use std::{fs, io::{Read as _, Write as _}, os::{fd::OwnedFd, unix::net::UnixStream}, path::Path, process::{Child, Command, Stdio}};

/// How often a window says that it still stands, in seconds.
pub(crate) const PING: f64 = 10.0;
/// What a login that is no interpreter runs. It has no PATH of a person, so the link that each daemon keeps stands in.
const REMOTE: &str = r#"exec sh -c 'f=$(command -v furb) || f=${FURB_HOME:-$HOME/.furb}/furb; [ -x "$f" ] || { echo "no furb ran on that machine yet: install it there and start it once" >&2; exit 127; }; exec "$f" socket'"#;

/// The program that holds the link.
pub(crate) struct Ssh {
  child: Child,
  /// Whether the other side has opened its socket.
  pub(crate) opened: bool,
}

pub(crate) fn of(word: &str) -> Option<Far> {
  let (host, folder) = word.split_once(':')?;
  let fits = !host.is_empty() && !host.starts_with('-') && !host.contains(['/', ' ']);
  fits.then(|| Far { host: host.to_owned(), folder: if folder.is_empty() { "~".to_owned() } else { folder.to_owned() } })
}

pub(crate) fn name(far: &Far) -> String {
  format!("{}:{}", far.host, far.folder)
}

impl Far {
  /// Begin a link. `asks` lets ssh ask the person for a passphrase or about a new host, which only works before the window stands.
  #[expect(clippy::disallowed_methods, reason = "the window waits on the stream and never on this process")]
  pub(crate) fn reach(&self, here: &Here, asks: bool) -> Result<(UnixStream, Ssh)> {
    let path = here.site.session.join("ssh.log");
    let log = fs::OpenOptions::new().write(true).create(true).truncate(true).open(&path).map_err(Fault::at(&path))?;
    let (mut near, far) = UnixStream::pair().map_err(Fault::at(&path))?;
    let out = far.try_clone().map_err(Fault::at(&path))?;
    let mut ssh = Command::new("ssh");
    ssh.args(["-T", "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=3", "-o", "ClearAllForwardings=yes"]);
    if !asks {
      ssh.args(["-o", "BatchMode=yes"]);
    }
    ssh.args(["--", &self.host, REMOTE]).stdin(Stdio::from(OwnedFd::from(far))).stdout(Stdio::from(OwnedFd::from(out))).stderr(log);
    let child = ssh.spawn().map_err(Fault::at(Path::new("ssh")))?;
    near.write_all(format!("{}\n", json!({"open": self.folder})).as_bytes()).map_err(Fault::at(&path))?;
    Ok((near, Ssh { child, opened: false }))
  }

  /// Begin the first link, and wait until the other side opens. All that ssh asks is asked here.
  pub(crate) fn enter(&self, here: &Here) -> Result<(UnixStream, Ssh)> {
    let (mut stream, mut ssh) = self.reach(here, true)?;
    let (mut first, mut byte) = (Vec::new(), [0]);
    // What comes after this line is for the window, so nothing of it may be read here.
    while stream.read_exact(&mut byte).is_ok() && byte != *b"\n" {
      first.extend(byte);
    }
    if first.is_empty() {
      return Err(Fault::Refused(ssh.ended(self, here)));
    }
    opened(&String::from_utf8_lossy(&first)).map_err(Fault::Refused)?;
    ssh.opened = true;
    Ok((stream, ssh))
  }
}

/// What the other side says first: that its socket is open, or why it stays shut.
pub(crate) fn opened(line: &str) -> Result<(), String> {
  let said: Value = serde_json::from_str(line).map_err(|why| format!("the other machine says what no furb says, {why}: {line:.200}"))?;
  if said.get("opened").is_some() { Ok(()) } else { Err(said.get("why").and_then(Value::as_str).map_or_else(|| line.to_owned(), str::to_owned)) }
}

impl Ssh {
  /// End it, and say why the link is gone.
  pub(crate) fn ended(&mut self, far: &Far, here: &Here) -> String {
    let ended = self.child.kill().and_then(|()| self.child.wait());
    let said = fs::read_to_string(here.site.session.join("ssh.log")).unwrap_or_default();
    let last = said.lines().rev().map(str::trim).find(|line| !line.is_empty());
    last.map_or_else(|| format!("the link to {} ended{}", far.host, ended.err().map_or_else(String::new, |why| format!(": {why}"))), |line| format!("{}: {line}", far.host))
  }
}
