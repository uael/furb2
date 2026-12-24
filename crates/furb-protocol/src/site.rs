//! site: how a process that serves one person reaches a session. It blocks, since it has nothing else to do while it waits.
use crate::{Daemon, Fault, Result, Site, socket::MOST};
use furb_machine::{end_holder, held, now, sign};
use serde_json::{Value, json};
use std::{collections::HashSet, env, ffi::OsString, fs, hash::{BuildHasher as _, Hasher as _, RandomState}, io::{self, BufRead as _, BufReader, ErrorKind, Write as _}, os::unix::{net::UnixStream, process::CommandExt as _}, path::{self, Path, PathBuf}, process, sync::OnceLock, thread, time::{Duration, SystemTime, UNIX_EPOCH}};

/// Each try for the socket comes so long after the last one.
const WAIT: Duration = Duration::from_millis(50);
/// So many tries at most wait for the socket, which is ten minutes.
const TRIES: u32 = 12_000;
/// So often at most this process starts a daemon, so one that ends at once is told and not started for ever.
const STARTS: u32 = 3;
/// So many tries wait for a daemon that was told to end, which is ten seconds.
const GOES: u32 = 200;
/// After so long with no word of the daemon a person reads what helps.
const SILENT: Duration = Duration::from_secs(5);

pub(crate) fn daemon(site: &Site, starts: bool) -> Daemon<'_> {
  Daemon { site, child: None, starts: if starts { STARTS } else { 0 } }
}

pub(crate) fn build(program: &Path) -> Option<String> {
  let file = fs::metadata(program).ok()?;
  Some(format!("{:x}-{:x}", file.modified().ok()?.duration_since(UNIX_EPOCH).ok()?.as_nanos(), file.len()))
}

/// `first` stands before a python3 of the person that is too old for the kits, and `bin` behind all that are his.
pub(crate) fn path(login: Option<&str>, program: &Path) -> Option<String> {
  let mut all: Vec<_> = [login.map(OsString::from), env::var_os("PATH")].into_iter().flatten().flat_map(|one| env::split_paths(&one).collect::<Vec<_>>()).collect();
  all.first()?;
  let python = fs::canonicalize(program).unwrap_or_else(|_| program.to_owned()).with_file_name("python");
  all.splice(0..0, Some(python.join("first")).filter(|one| one.is_dir()));
  all.extend([program.parent()?.to_owned()].into_iter().chain(Some(python.join("bin")).filter(|one| one.is_dir())));
  let mut seen = HashSet::new();
  all.retain(|one| seen.insert(one.clone()));
  env::join_paths(all).ok()?.into_string().ok()
}

pub(crate) fn program() -> Result<PathBuf> {
  static CALLED: OnceLock<PathBuf> = OnceLock::new();
  if let Some(called) = CALLED.get() {
    return Ok(called.clone());
  }
  let runs = env::current_exe().map_err(Fault::at("furb"))?;
  let real = fs::canonicalize(&runs).map_err(Fault::at(&runs))?;
  let name = env::args_os().next().map_or_default(PathBuf::from);
  // A shell gives a bare name for what it found in the PATH. Whoever starts a program can give it any name, so what stands there must be this one.
  let folders = env::var_os("PATH").unwrap_or_default();
  let called = path::absolute(&name).into_iter().chain(env::split_paths(&folders).map(|folder| folder.join(&name))).find(|path| fs::canonicalize(path).is_ok_and(|file| file == real));
  Ok(CALLED.get_or_init(|| called.unwrap_or(runs)).clone())
}

/// What the daemon notes of the furb that serves the session.
fn note(site: &Site) -> Value {
  fs::read(site.session.join("build.json")).ok().and_then(|text| serde_json::from_slice(&text).ok()).unwrap_or_default()
}

pub(crate) fn newer(site: &Site, mine: Option<&String>) -> bool {
  let now = program().ok().and_then(|path| build(&path));
  now.is_some() && now.as_ref() != mine && now.as_deref() == note(site).get("good").and_then(Value::as_str)
}

/// One holds it from before it compiles its interpreter until it ends.
pub(crate) fn lock(site: &Site) -> Result<Option<fs::File>> {
  let path = site.session.join("lock");
  held(&path).map_err(Fault::at(&path))
}

pub(crate) fn serves(lock: &fs::File) -> Result<()> { sign(lock).map_err(Fault::at("the lock of the session")) }

#[expect(clippy::disallowed_methods, reason = "this process serves one person and has nothing else to do while it waits")]
pub(crate) fn end_daemon(site: &Site) -> Result<bool> {
  let path = site.session.join("lock");
  let mut ended = None;
  for _ in 0..GOES {
    if lock(site)?.is_some() {
      return Ok(ended.is_some());
    }
    // Who waits for the session starts the next daemon at once, so its name in the file says as well that the one before is gone.
    let signed = fs::read(&path).map_err(Fault::at(&path))?;
    if ended.as_ref().is_some_and(|gone| *gone != signed) {
      return Ok(true);
    }
    if ended.is_none() && end_holder(&path).map_err(Fault::at(&path))? {
      ended = Some(signed);
    }
    thread::sleep(WAIT);
  }
  let name = path.display();
  Err(Fault(if ended.is_some() { format!("the daemon was told to end and is still there, as one that waits for a disk. It holds {name}") }
  else { format!("a process holds {name} and does not say who it is, as the daemon of an older furb. `lsof {name}` gives its number") }))
}

/// When a program was built, or nothing when none stands there.
fn made(program: &Path) -> Option<SystemTime> { fs::metadata(program).ok()?.modified().ok() }

/// Start the daemon of a session. It leads a group of its own, so it outlives this process. The daemon of a run ends when its stdin does,
/// which is when this process ends, however it ends.
#[expect(clippy::disallowed_methods, reason = "nothing here waits for the daemon")]
fn start(site: &Site) -> Result<process::Child> {
  let path = site.session.join("daemon.log");
  let log = fs::OpenOptions::new().append(true).create(true).open(&path).map_err(Fault::at(&path))?;
  // A session that stands goes on with its own furb or a newer one, and never with an older one or the texts of whoever opens it.
  let (had, own) = (note(site), program()?);
  let word = |name| had.get(name).and_then(Value::as_str).map(PathBuf::from);
  let program = word("link").filter(|link| made(link) > made(&own)).unwrap_or(own);
  let mut command = process::Command::new(&program);
  if let Some(root) = word("root") && env::var_os("FURB_ROOT").is_some_and(|given| fs::canonicalize(given).ok() != Some(root)) {
    command.env_remove("FURB_ROOT");
  }
  command.arg("serve").arg(&site.folder).args(&site.beside).env(crate::STANDS, &site.session).process_group(0).stdout(process::Stdio::null()).stderr(log);
  command.env_remove(crate::BY); // it outlives the command that starts it, and speaks for nobody
  command.stdin(if site.stays { process::Stdio::null() } else { process::Stdio::piped() });
  command.spawn().map_err(Fault::at(&program))
}

/// Let go of the daemon of a run: its stdin ends, so it stops its jobs and ends. One that does not is killed.
#[expect(clippy::disallowed_methods, reason = "this process has nothing else to do while its daemon ends")]
pub(crate) fn end(daemon: Daemon<'_>) -> io::Result<()> {
  let Some(mut child) = daemon.child else { return Ok(()) };
  drop(child.stdin.take());
  for _ in 0..200 {
    if child.try_wait()?.is_some() {
      return Ok(());
    }
    thread::sleep(WAIT);
  }
  child.kill()?;
  child.wait().map(drop)
}

/// A connection to the daemon of a session. One is started when none holds the session.
#[expect(clippy::disallowed_methods, reason = "this process serves one person and has nothing else to do while it waits")]
pub(crate) fn join(daemon: &mut Daemon<'_>) -> Result<UnixStream> {
  let (site, may) = (daemon.site, daemon.starts > 0);
  for tries in 0..TRIES {
    if let Ok(stream) = UnixStream::connect(site.socket()) {
      return Ok(stream);
    }
    let runs = daemon.child.as_mut().map_or(Ok(false), |child| child.try_wait().map(|end| end.is_none())).map_err(Fault::at(&site.session))?;
    if !runs && lock(site)?.is_some() {
      if !may {
        return Err(Fault(format!("nothing of {} runs", site.session.file_name().unwrap_or_default().display())));
      }
      if daemon.starts == 0 {
        break;
      }
      daemon.child = Some(start(site)?);
      daemon.starts -= 1;
    }
    if tries == 40 {
      let why = "the first start on a machine makes the Python of its agents ready, once";
      writeln!(io::stderr(), "furb: the daemon still starts: {why}").map_err(Fault::at("stderr"))?;
    }
    thread::sleep(WAIT);
  }
  let path = site.session.join("daemon.log");
  let log = fs::read_to_string(&path).map_err(Fault::at(&path))?;
  let end = log.lines().rev().find(|line| !line.trim().is_empty()).unwrap_or("nothing");
  Err(Fault(format!("the daemon does not answer. The last line of {} says: {end}\nNothing of the session is lost. When a new furb broke it, `furb --in {} rollback` opens it with the furb before that", path.display(), site.session.file_name().unwrap_or_default().display())))
}

/// What a person reads of an agent that cannot go on. Only the last line of a trace says what is wrong, so it comes first.
fn stands_still(site: &Site, agent: &str, why: &str) -> Fault {
  let (why, name) = (why.trim_end(), site.session.file_name().unwrap_or_default().display());
  let (above, last) = why.rsplit_once('\n').unwrap_or(("", why));
  let trace = if above.is_empty() { String::new() } else { format!("\n\nWhere it broke:\n{why}") };
  Fault(format!("{agent} of the session {name} cannot go on: {last}\nNothing of it is lost. When a new furb broke it, `furb --in {name} rollback` opens it with the furb before that{trace}"))
}

/// Tell once that a daemon takes or says nothing, and wait for it with no bound from here on.
fn late(site: &Site, session: &UnixStream, patience: &mut Option<Duration>) -> io::Result<()> {
  if patience.take().is_some() {
    let name = site.session.file_name().unwrap_or_default().display();
    writeln!(io::stderr(), "furb: the session {name} answers nothing. It can be busy. When it hangs, `furb --in {name} restart` lets it go on, and nothing is lost")?;
  }
  session.set_write_timeout(None).and_then(|()| session.set_read_timeout(None))
}

/// Say one event and give each line that comes back to `each`, until that one is content. After a cut the event is said again, and its key lets the
/// session know it.
pub(crate) fn talk(daemon: &mut Daemon<'_>, event: Option<&Value>, last: Option<u32>, mut each: impl FnMut(&Value) -> Result<bool>) -> Result<()> {
  // A daemon that hangs takes no long message either, so both ways are timed until its first line.
  let (mut patience, mut from, starts) = (Some(SILENT), json!({"entries": {}, "last": last}), daemon.starts);
  loop {
    let said = event.map_or_else(|| format!("{from}\n"), |event| format!("{from}\n{event}\n"));
    // The daemon ends a link that sends more in one line, so another try would end like this one, for ever.
    if said.len() > MOST {
      return Err(Fault(format!("this has {} MB, and a message has {} at most: put it into a file and name that", said.len() >> 20, MOST >> 20)));
    }
    let mut session = join(daemon)?;
    let joined = now();
    // What cannot be sent now is told by the read behind it, as a link that is cut.
    let mut sent = session.set_write_timeout(patience).and_then(|()| session.set_read_timeout(patience));
    let mut rest = said.as_bytes();
    while sent.is_ok() && !rest.is_empty() {
      match session.write(rest) {
        Ok(took) => rest = rest.get(took..).unwrap_or_default(),
        // A daemon that took a part of a long text gets the rest once it goes on.
        Err(why) if why.kind() == ErrorKind::WouldBlock => sent = late(daemon.site, &session, &mut patience),
        Err(why) if why.kind() == ErrorKind::Interrupted => {}
        Err(why) => sent = Err(why),
      }
    }
    let (mut lines, mut line) = (BufReader::new(session), Vec::new());
    loop {
      if lines.read_until(b'\n', &mut line).is_err_and(|why| why.kind() == ErrorKind::WouldBlock) {
        late(daemon.site, lines.get_ref(), &mut patience)?;
        continue;
      }
      // A link that is cut can leave a part of a line, which the next one gives whole.
      if !line.ends_with(b"\n") {
        break;
      }
      if patience.take().is_some() && lines.get_ref().set_read_timeout(None).is_err() {
        break;
      }
      let said: Value = serde_json::from_slice(&line)?;
      line.clear();
      if let Some(why) = said.get("why").and_then(Value::as_str) {
        let still = why.split_once(" cannot go on: ").filter(|(agent, _)| !agent.contains(char::is_whitespace));
        return Err(still.map_or_else(|| Fault(why.to_owned()), |(agent, why)| stands_still(daemon.site, agent, why)));
      }
      // After a cut each agent goes on behind its last row. With no `last` from here on, one that is not named is new and comes whole.
      if let Some(rows) = said.get("rows") {
        from = json!({"entries": rows});
      } else if let (Some(Value::String(agent)), Some(row)) = (said.pointer("/entry/agent"), said.pointer("/entry/row")) {
        from.get_mut("entries").and_then(Value::as_object_mut).map(|rows| rows.insert(agent.clone(), row.clone()));
      }
      if each(&said)? {
        return Ok(());
      }
    }
    // One that served for a while did not fail at its start, so a wait of hours outlives each newer furb.
    if now() - joined > SILENT.as_secs_f64() {
      daemon.starts = starts;
    }
  }
}

/// A key that no other message has.
pub(crate) fn key() -> String {
  format!("{:016x}", RandomState::new().build_hasher().finish())
}
