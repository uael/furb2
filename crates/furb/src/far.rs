//! far: both ends of a link to a session. A window speaks through the stdin and the stdout of `furb socket`, which ssh starts on another
//! machine. ssh brings the login, the keys and the encryption, and so does a program that stands in its place.
use crate::{Here, sessions::named};
use furb_machine::{Fault, Result, files::there};
use furb_protocol::person;
use serde_json::{Value, json};
use std::{env, fs, io::{self, BufRead as _, BufReader, Write as _}, net::Shutdown, os::unix::{fs::symlink, net::UnixStream}, path::Path, process::{Command, id}, thread};

/// What a login that is no guest runs. It has no PATH of a person, so the link that each daemon keeps stands in.
const REMOTE: &str = r#"exec sh -c 'f=$(command -v furb) || f=${FURB_HOME:-$HOME/.furb}/furb; [ -x "$f" ] || { echo "no furb ran on that machine yet: install it there and start it once" >&2; exit 127; }; exec "$f" socket'"#;
/// How ssh carries a link: it finds within some seconds that the other machine is gone.
const SSH: [&str; 9] = ["-T", "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=3", "-o", "ClearAllForwardings=yes"];

/// The folder of a session on another machine.
pub(crate) struct Far<'a> {
  machine: &'a str,
  pub(crate) folder: &'a str,
  /// What names a session beside the first one of that folder.
  pub(crate) once: Option<&'a str>,
}

impl<'a> Far<'a> {
  /// What a person writes, `machine:folder` with the id of a session there or the end of that, or nothing when that names no machine.
  pub(crate) fn of(word: &'a str, at: Option<&'a str>) -> Option<Self> {
    let (machine, folder) = word.split_once(':')?;
    let fits = !machine.is_empty() && !machine.starts_with('-') && !machine.contains(['/', ' ']);
    fits.then_some(Self { machine, folder: if folder.is_empty() { "~" } else { folder }, once: at.and_then(|at| at.rsplit('-').next()) })
  }

  pub(crate) fn name(&self) -> String {
    format!("{}:{}", self.machine, self.folder)
  }

  /// The program that holds the link: ssh, or what stands under the name of the machine in the folder `ways` of `home`. That one reaches the machine by a way
  /// of its own, so it passes over the words for ssh. `asks` lets ssh ask the person for a passphrase or about a new machine.
  #[expect(clippy::disallowed_methods, reason = "the window starts the program and waits for it")]
  pub(crate) fn link(&self, home: &Path, asks: bool) -> Command {
    let mut link = Command::new(Some(home.join("ways").join(self.machine)).filter(|way| way.is_file()).unwrap_or_else(|| "ssh".into()));
    link.args(SSH).args(["-o", if asks { "BatchMode=no" } else { "BatchMode=yes" }, "--", self.machine, REMOTE]);
    link
  }
}

/// Join a login to the socket of a session: `furb socket`, or `furb socket <name>` for the key of a guest. The first line names the folder and
/// the home there, and what follows goes through as it stands. The session hears the name of a guest from here before it hears a byte of him.
pub(crate) fn socket(guest: Option<&str>) -> Result<()> {
  let mut from = BufReader::new(io::stdin());
  let got = open(guest, &mut from);
  let told = got.as_ref().map_or_else(|why| json!({"refused": "", "why": why.to_string()}), |(_, folder, id)| json!({"opened": folder, "session": id, "home": env::home_dir().map(|home| home.display().to_string())}));
  writeln!(io::stdout(), "{told}").and_then(|()| io::stdout().flush()).map_err(Fault::at("the link"))?;
  pump(from, got?.0).map_err(Fault::at("the link"))
}

fn open(guest: Option<&str>, from: &mut impl io::BufRead) -> Result<(BufReader<UnixStream>, String, String)> {
  let mut line = String::new();
  from.read_line(&mut line).map_err(Fault::at("the link"))?;
  let asked: Value = serde_json::from_str(&line)?;
  let word = |name: &str| asked.get(name).and_then(Value::as_str);
  let id = |here: &Here| here.site.session.file_name().unwrap_or_default().to_string_lossy().into_owned();
  // An agent of this machine names a session as `furb --in` does.
  if let (None, None, Some(name)) = (guest, word("open"), word("session")) {
    let here = named(name)?;
    let stream = here.daemon().join()?;
    return Ok((BufReader::new(stream), here.site.folder.display().to_string(), id(&here)));
  }
  let (folder, once) = (word("open").unwrap_or("~").to_owned(), word("session"));
  let path = env::home_dir().unwrap_or_default().join(folder.strip_prefix('~').map_or(&*folder, |rest| rest.trim_start_matches('/')));
  // Its first session has an id with no end, so that names it too.
  let once = once.filter(|once| !Here::find(&path, None).is_ok_and(|first| first.site.session.ends_with(once)));
  if let Some(name) = guest {
    // A guest learns nothing of a folder that he was not invited to, not even whether it is there, and no daemon starts for him.
    let people = Here::find(&path, once).ok().and_then(|here| fs::read(here.site.session.join("people.json")).ok()).unwrap_or_default();
    if serde_json::from_slice::<Value>(&people).unwrap_or_default().pointer(&format!("/people/{}", person(name).map_err(Fault)?)).is_none() {
      return Err(Fault(format!("nobody invited {name} to {folder}")));
    }
  }
  let here = Here::find(&path, once)?;
  if let Some(once) = word("stood").or(once) && !(here.site.session.exists() && here.site.session.to_string_lossy().ends_with(once)) {
    return Err(Fault(format!("the session {once} was removed, or has another id: it does not stand in {folder}")));
  }
  let here = here.made()?;
  let mut stream = here.daemon().join()?;
  let mut lines = BufReader::new(stream.try_clone().map_err(Fault::at("the link"))?);
  if let Some(name) = guest {
    writeln!(stream, "{}", json!({"login": name})).map_err(Fault::at("the link"))?;
    line.clear();
    lines.read_line(&mut line).map_err(Fault::at("the link"))?;
    if let Some(why) = serde_json::from_str::<Value>(&line)?.get("why") {
      return Err(Fault(why.as_str().unwrap_or_default().to_owned()));
    }
  }
  Ok((lines, folder, id(&here)))
}

/// Carry each side to the other until the session ends. It ends when the login does, and when a window says nothing for long.
#[expect(clippy::disallowed_methods, reason = "one thread for each way, and this process ends with the session")]
fn pump(mut from: BufReader<io::Stdin>, mut session: BufReader<UnixStream>) -> io::Result<()> {
  let mut to = session.get_ref().try_clone()?;
  thread::spawn(move || io::copy(&mut from, &mut to).and_then(|_| to.shutdown(Shutdown::Write)));
  io::copy(&mut session, &mut io::stdout()).map(drop)
}

/// Keep a link to a furb beside the sessions, so a login that has no PATH of a person finds the one that ran last.
pub(crate) fn keep(home: &Path) -> io::Result<()> {
  // A newer one can have taken its place on the disk by now.
  let Some(program) = there(fs::canonicalize(env::current_exe()?))? else { return Ok(()) };
  let new = home.join(format!(".furb.{}.new", id()));
  symlink(program, &new)?;
  fs::rename(&new, home.join("furb"))
}
