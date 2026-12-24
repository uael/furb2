//! site: how a process that serves one person reaches a session. It blocks, since it has nothing else to do while it waits.
use crate::{Daemon, Fault, MAIN, Result, Site, socket::MOST};
use furb_machine::{end_holder, held, sign};
use serde::Deserialize as _;
use serde_json::{Value, json};
use std::{collections::BTreeMap, env, fs, hash::{BuildHasher as _, Hasher as _, RandomState}, io::{self, BufRead as _, BufReader, Write as _}, os::unix::{net::UnixStream, process::CommandExt as _}, path::{self, Path, PathBuf}, process, sync::{OnceLock, mpsc::{RecvTimeoutError, Sender, channel}}, thread, time::{Duration, UNIX_EPOCH}};

/// Each try for the socket comes so long after the last one.
const WAIT: Duration = Duration::from_millis(50);
/// So many tries at most wait for the socket, which is ten minutes.
const TRIES: u32 = 12_000;
/// So often at most this process starts a daemon, so one that ends at once is told and not started for ever.
const STARTS: u32 = 3;
/// So many tries wait for a daemon that becomes a newer build, which is three seconds. One that was killed right then never comes.
const COMES: u32 = 60;
/// So many tries wait for a daemon that was told to end, which is ten seconds.
const GOES: u32 = 200;
/// After so long with no word of the daemon a person reads what helps.
const SILENT: Duration = Duration::from_secs(5);

pub(crate) fn daemon(starts: bool) -> Daemon {
  Daemon { child: None, starts: if starts { STARTS } else { 0 } }
}

pub(crate) fn build(program: &Path) -> Option<String> {
  let file = fs::metadata(program).ok()?;
  Some(format!("{:x}-{:x}", file.modified().ok()?.duration_since(UNIX_EPOCH).ok()?.as_nanos(), file.len()))
}

pub(crate) fn program() -> Result<PathBuf> {
  static CALLED: OnceLock<PathBuf> = OnceLock::new();
  if let Some(called) = CALLED.get() {
    return Ok(called.clone());
  }
  let runs = env::current_exe().map_err(Fault::at("furb"))?;
  let real = fs::canonicalize(&runs).map_err(Fault::at(&runs))?;
  let name = env::args_os().next().map(PathBuf::from).unwrap_or_default();
  // A shell gives a bare name for what it found in the PATH. Whoever starts a program can give it any name, so what stands there must be this one.
  let folders = env::var_os("PATH").unwrap_or_default();
  let called = path::absolute(&name).into_iter().chain(env::split_paths(&folders).map(|folder| folder.join(&name))).find(|path| fs::canonicalize(path).is_ok_and(|file| file == real));
  Ok(CALLED.get_or_init(|| called.unwrap_or(runs)).clone())
}

/// The daemon notes in `build.json` which build opened the session last.
pub(crate) fn newer(site: &Site, mine: Option<&String>) -> bool {
  let now = program().ok().and_then(|path| build(&path));
  now.is_some() && now.as_ref() != mine && now.as_deref() == note(site).get("good").and_then(Value::as_str)
}

fn note(site: &Site) -> Value {
  fs::read(site.session.join("build.json")).ok().and_then(|text| serde_json::from_slice(&text).ok()).unwrap_or_default()
}

/// Whether a daemon must be started. While one becomes a newer build its lock is free for a moment, and the note says so until that build has
/// the lock. So the note is read with the lock held.
fn free(site: &Site, comes: &mut u32) -> Result<bool> {
  let Some(_lock) = lock(site)? else { return Ok(false) };
  let waits = note(site).get("comes") == Some(&Value::Bool(true)) && *comes < COMES;
  *comes += u32::from(waits);
  Ok(!waits)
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

/// Tells a person that his daemon says nothing, unless what this gives was dropped before. A daemon that hangs also takes no long message, so the wait
/// for the first line is not all that can stand still.
#[expect(clippy::disallowed_methods, reason = "this process serves one person, and its other thread can stand still in a read or a write")]
fn patient(site: &Site) -> Sender<()> {
  let (heard, silent) = channel();
  let name = site.session.file_name().unwrap_or_default().display().to_string();
  thread::spawn(move || {
    if silent.recv_timeout(SILENT) == Err(RecvTimeoutError::Timeout) {
      let _told = writeln!(io::stderr(), "furb: the session {name} answers nothing. It can be busy. When it hangs, `furb --in {name} restart` lets it go on, and nothing is lost");
    }
  });
  heard
}

/// Start the daemon of a session. It leads a group of its own, so it outlives this process. The daemon of a run ends when its stdin does,
/// which is when this process ends, however it ends.
#[expect(clippy::disallowed_methods, reason = "nothing here waits for the daemon")]
fn start(site: &Site) -> Result<process::Child> {
  let path = site.session.join("daemon.log");
  let log = fs::OpenOptions::new().append(true).create(true).open(&path).map_err(Fault::at(&path))?;
  let program = program()?;
  let mut command = process::Command::new(&program);
  command.arg("serve").arg(&site.folder).args(&site.beside).process_group(0).stdout(process::Stdio::null()).stderr(log);
  command.env_remove(crate::BY); // it outlives the command that starts it, and speaks for nobody
  command.stdin(if site.stays { process::Stdio::null() } else { process::Stdio::piped() });
  command.spawn().map_err(Fault::at(&program))
}

/// Let go of the daemon of a run: its stdin ends, so it stops its jobs and ends. One that does not is killed.
#[expect(clippy::disallowed_methods, reason = "this process has nothing else to do while its daemon ends")]
pub(crate) fn end(daemon: Daemon) -> io::Result<()> {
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
pub(crate) fn join(site: &Site, daemon: &mut Daemon) -> Result<UnixStream> {
  let (may, mut comes) = (daemon.starts > 0, 0);
  for tries in 0..TRIES {
    if let Ok(stream) = UnixStream::connect(site.socket()) {
      return Ok(stream);
    }
    let runs = daemon.child.as_mut().map_or(Ok(false), |child| child.try_wait().map(|end| end.is_none())).map_err(Fault::at(&site.session))?;
    if !runs && free(site, &mut comes)? {
      if !may {
        return Err(Fault(format!("nothing of {} runs", site.session.file_name().unwrap_or_default().display())));
      }
      if daemon.starts == 0 {
        break;
      }
      daemon.child = Some(start(site)?);
      daemon.starts -= 1;
    }
    if tries == 100 {
      writeln!(io::stderr(), "furb: the daemon still starts").map_err(Fault::at("stderr"))?;
    }
    thread::sleep(WAIT);
  }
  let path = site.session.join("daemon.log");
  let log = fs::read_to_string(&path).map_err(Fault::at(&path))?;
  let end = log.lines().rev().find(|line| !line.trim().is_empty()).unwrap_or("nothing");
  Err(Fault(format!("the daemon does not answer. The last line of {} says: {end}", path.display())))
}

/// What a person reads of an agent that cannot go on. Only the last line of a trace says what is wrong, so it comes first.
fn stands_still(site: &Site, agent: &str, why: &str) -> Fault {
  let (why, name) = (why.trim_end(), site.session.file_name().unwrap_or_default().display());
  let (above, last) = why.rsplit_once('\n').unwrap_or(("", why));
  let trace = if above.is_empty() { String::new() } else { format!("\n\nWhere it broke:\n{why}") };
  let whose = if agent == MAIN { String::new() } else { format!("{agent} of ") };
  Fault(format!("{whose}the session {name} cannot go on: {last}\nNothing of it is lost. When a new furb broke it, `furb --in {name} rollback` opens it with the furb before that{trace}"))
}

/// Say one event, and give each line from its own row on to `each` until that one is content. A lost connection is made again, from the last
/// row that came of each agent, and the key of the event lets the session know it again.
pub(crate) fn talk(site: &Site, daemon: &mut Daemon, event: Option<&Value>, mut each: impl FnMut(&Value) -> io::Result<bool>) -> Result<()> {
  let mut from = BTreeMap::<String, i64>::new();
  // The agent without whom this never ends. An event is for the one that its receipt names, and the others can stand still meanwhile.
  let mut reader = event.is_none().then(|| MAIN.to_owned());
  let mut halted = Vec::<(String, String)>::new();
  loop {
    let mut stream = join(site, daemon)?;
    let mut waits = Some(patient(site));
    // An event asks for entries from the end, so an agent that cannot go on is told also before the log keeps the event.
    let said = event.map_or_else(|| json!({"entries": from}).to_string(), |event| format!("{}\n{event}", json!({"entries": from, "last": 0})));
    // The daemon ends a link that sends more in one line, so another try would end like this one, for ever.
    if said.len() > MOST {
      return Err(Fault(format!("this has {} MB, and a message has {} at most: put it into a file and name that", said.len() >> 20, MOST >> 20)));
    }
    let Ok(lines) = stream.try_clone() else { continue };
    if writeln!(stream, "{said}").is_err() {
      continue;
    }
    let mut lines = BufReader::new(lines);
    loop {
      // A link that is cut can leave a part of a line, which the next connection gives whole.
      let mut line = String::new();
      if !lines.read_line(&mut line).is_ok_and(|_| line.ends_with('\n')) {
        break;
      }
      drop(waits.take());
      let line: Value = serde_json::from_str(&line)?;
      if let Some(why) = line.get("why").and_then(Value::as_str) {
        let still = why.split_once(" cannot go on: ").filter(|(agent, _)| !agent.contains(char::is_whitespace));
        return Err(still.map_or_else(|| Fault(why.to_owned()), |(agent, why)| stands_still(site, agent, why)));
      }
      if let Some(now) = line.get("halted") {
        halted = Vec::deserialize(now)?;
      }
      if line.get("kept").is_some() && let Some(agent) = line.get("agent").and_then(Value::as_str) {
        reader = Some(agent.to_owned());
      }
      if let Some((agent, why)) = halted.iter().find(|(agent, _)| Some(agent) == reader.as_ref()) {
        return Err(stands_still(site, agent, why));
      }
      let place = |line: &Value| Some((line.get("agent")?.as_str()?.to_owned(), line.get("row")?.as_i64()?));
      if let Some((agent, row)) = place(&line) && writeln!(stream, "{}", json!({"entries": {agent: row - 1}, "last": 0})).is_err() {
        break;
      }
      if let Some((agent, row)) = line.get("entry").and_then(place) {
        let last = from.entry(agent).or_default();
        if *last >= row {
          continue;
        }
        *last = row;
      }
      for one in line.pointer("/config/wrong").and_then(Value::as_array).into_iter().flatten() {
        let word = |name: &str| one.get(name).map_or_else(String::new, |word| word.as_str().map_or_else(|| word.to_string(), str::to_owned));
        writeln!(io::stderr(), "furb: {}:{}: {} {}", word("file"), word("line"), word("key"), word("why")).map_err(Fault::at("the terminal"))?;
      }
      if each(&line).map_err(Fault::at("the terminal"))? {
        return Ok(());
      }
    }
  }
}

/// A key that no other message has.
pub(crate) fn key() -> String {
  format!("{:016x}", RandomState::new().build_hasher().finish())
}
