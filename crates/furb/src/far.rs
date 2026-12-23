//! far: a session on another machine. ssh brings the login, the keys and the encryption. Here a window speaks through it as through the
//! door of a session at home, and there `furb door` joins that door to the login.
use crate::{Here, fault::{Fault, Result}, people, talk};
use furb_log::Log;
use rustix::event::{PollFd, PollFlags, Timespec, poll};
use serde_json::{Value, json};
use std::{env, fs, io::{self, BufRead as _, BufReader, Read as _, Write as _}, os::{fd::OwnedFd, unix::net::UnixStream}, path::PathBuf, process::{Child, Command, Stdio}, thread, time::Duration};

/// How often a window says that it still stands, in seconds.
pub(crate) const PING: f64 = 10.0;
/// After so many seconds with no word of a window, its machine is gone.
const SILENT: u32 = 35;
/// How often the end of the session is looked for.
const TURN: Duration = Duration::from_millis(250);
/// What a login that is no guest runs. It has no PATH of a person, so the link that each daemon keeps stands in.
const REMOTE: &str = r#"exec sh -c 'f=$(command -v furb) || f=${FURB_HOME:-$HOME/.furb}/furb; [ -x "$f" ] || { echo "no furb ran on that machine yet: install it there and start it once" >&2; exit 127; }; exec "$f" door'"#;

/// The folder of a session on another machine, as a person writes it: host:folder.
#[derive(Clone, Debug)]
pub(crate) struct Far {
  pub(crate) host: String,
  pub(crate) folder: String,
}

/// The program that holds the link.
pub(crate) struct Ssh {
  child: Child,
  /// Whether the other side has opened its door.
  pub(crate) opened: bool,
}

impl Far {
  pub(crate) fn of(word: &str) -> Option<Self> {
    let (host, folder) = word.split_once(':')?;
    let fits = !host.is_empty() && !host.starts_with('-') && !host.contains(['/', ' ']);
    fits.then(|| Self { host: host.to_owned(), folder: if folder.is_empty() { "~".to_owned() } else { folder.to_owned() } })
  }

  pub(crate) fn name(&self) -> String {
    format!("{}:{}", self.host, self.folder)
  }

  /// Begin a link. `asks` lets ssh ask the person for a passphrase or about a new host, which only works before the window stands.
  #[expect(clippy::disallowed_methods, reason = "the window waits on the stream and never on this process")]
  pub(crate) fn reach(&self, here: &Here, asks: bool) -> Result<(UnixStream, Ssh)> {
    let path = here.session.join("ssh.log");
    let log = fs::OpenOptions::new().write(true).create(true).truncate(true).open(&path).map_err(Fault::at(&path))?;
    let (mut near, far) = UnixStream::pair().map_err(Fault::at(&path))?;
    let out = far.try_clone().map_err(Fault::at(&path))?;
    let mut ssh = Command::new("ssh");
    ssh.args(["-T", "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=3", "-o", "ClearAllForwardings=yes"]);
    if !asks {
      ssh.args(["-o", "BatchMode=yes"]);
    }
    ssh.args(["--", &self.host, REMOTE]).stdin(Stdio::from(OwnedFd::from(far))).stdout(Stdio::from(OwnedFd::from(out))).stderr(log);
    let child = ssh.spawn().map_err(Fault::at(&PathBuf::from("ssh")))?;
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

/// What the other side says first: that its door is open, or why it stays shut.
pub(crate) fn opened(line: &str) -> Result<(), String> {
  let said: Value = serde_json::from_str(line).map_err(|why| format!("the other machine says what no furb says, {why}: {line:.200}"))?;
  if said.get("opened").is_some() { Ok(()) } else { Err(said.get("why").and_then(Value::as_str).map_or_else(|| line.to_owned(), str::to_owned)) }
}

impl Ssh {
  /// End it, and say why the link is gone.
  pub(crate) fn ended(&mut self, far: &Far, here: &Here) -> String {
    let ended = self.child.kill().and_then(|()| self.child.wait());
    let said = fs::read_to_string(here.session.join("ssh.log")).unwrap_or_default();
    let last = said.lines().rev().map(str::trim).find(|line| !line.is_empty());
    last.map_or_else(|| format!("the link to {} ended{}", far.host, ended.err().map_or_else(String::new, |why| format!(": {why}"))), |line| format!("{}: {line}", far.host))
  }
}

/// Join a login to the door of a session: `furb door`, or `furb door <name>` for the key of a guest. The first line names the folder, and
/// what follows goes through as it stands. The session hears the name of a guest from here before it hears a byte of him.
pub(crate) fn door(guest: Option<&str>) -> Result<()> {
  let mut from = BufReader::new(io::stdin());
  let got = open(guest, &mut from);
  let told = match &got {
    Ok((_, folder)) => json!({"opened": folder}),
    Err(why) => json!({"refused": "", "why": why.to_string()}),
  };
  writeln!(io::stdout(), "{told}").and_then(|()| io::stdout().flush()).map_err(|why| Fault::File("the link".to_owned(), why))?;
  let (stream, _) = got?;
  pump(from, stream).map_err(|why| Fault::File("the link".to_owned(), why))
}

fn open(guest: Option<&str>, from: &mut impl io::BufRead) -> Result<(BufReader<UnixStream>, String)> {
  let mut first = String::new();
  from.read_line(&mut first).map_err(|why| Fault::File("the link".to_owned(), why))?;
  let asked: Value = serde_json::from_str(&first)?;
  let folder = asked.get("open").and_then(Value::as_str).unwrap_or("~").to_owned();
  let home = env::var_os("HOME").map_or_default(PathBuf::from);
  let path = if folder == "~" { home } else { folder.strip_prefix("~/").map_or_else(|| home.join(&folder), |rest| home.join(rest)) };
  let shut = |name: &str| Fault::Refused(format!("nobody invited {name} to {folder}"));
  if let Some(name) = guest {
    // A guest learns nothing of a folder that he was not invited to, not even whether it is there, and no daemon starts for him.
    let Ok(here) = Here::find(&path, None, None) else { return Err(shut(name)) };
    if !matches!(Log::right(&here.session.join("log"), &people::name(name).map_err(Fault::Refused)?), Ok(Some(_))) {
      return Err(shut(name));
    }
  }
  let here = Here::new(&path, None, None)?;
  let mut stream = talk::join(&here, &mut talk::Daemon::default())?;
  let fault = |why| Fault::File("the session".to_owned(), why);
  let mut lines = BufReader::new(stream.try_clone().map_err(fault)?);
  if let Some(name) = guest {
    writeln!(stream, "{}", json!({"login": name})).map_err(fault)?;
    let mut line = String::new();
    lines.read_line(&mut line).map_err(fault)?;
    let said: Value = serde_json::from_str(&line).unwrap_or(Value::Null);
    // A daemon that does not know the word would take the guest for the owner.
    if said.get("you").and_then(Value::as_str).map(|you| you.trim_start_matches('@')) != Some(name) {
      return Err(Fault::Refused(said.get("why").and_then(Value::as_str).map_or_else(|| "the session runs on an older furb, which takes no guest".to_owned(), str::to_owned)));
    }
  }
  Ok((lines, folder))
}

/// Carry each side to the other until one ends. A window says something every few seconds, so a machine that is gone is known by its silence.
#[expect(clippy::disallowed_methods, reason = "one thread for each way, and this process ends with the first of them")]
fn pump(mut from: BufReader<io::Stdin>, mut session: BufReader<UnixStream>) -> io::Result<()> {
  let mut to = session.get_ref().try_clone()?;
  let back = thread::spawn(move || -> io::Result<()> {
    let mut out = io::stdout();
    loop {
      let size = match session.fill_buf() {
        Ok(some) if !some.is_empty() => out.write_all(some).and_then(|()| out.flush()).map(|()| some.len()),
        Ok(_) => return Ok(()),
        Err(why) => Err(why),
      };
      session.consume(size?);
    }
  });
  let (turn, mut quiet) = (Timespec::try_from(TURN).map_err(io::Error::other)?, Duration::ZERO);
  while !back.is_finished() && quiet.as_secs() < u64::from(SILENT) {
    if from.buffer().is_empty() {
      let stdin = io::stdin();
      if poll(&mut [PollFd::new(&stdin, PollFlags::IN)], Some(&turn))? == 0 {
        quiet += TURN;
        continue;
      }
    }
    quiet = Duration::ZERO;
    let some = from.fill_buf()?;
    let size = some.len();
    if size == 0 {
      return Ok(());
    }
    to.write_all(some)?;
    from.consume(size);
  }
  Ok(())
}
