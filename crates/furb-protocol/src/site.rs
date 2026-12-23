//! site: how a process that serves one person reaches a session. It blocks, since it has nothing else to do while it waits.
use crate::{Daemon, Fault, MAIN, Result, Site};
use serde_json::{Map, Value, json};
use std::{env, fs, hash::{BuildHasher as _, Hasher as _, RandomState}, io::{self, BufRead as _, BufReader, Write as _}, os::unix::{net::UnixStream, process::CommandExt as _}, path::{Path, PathBuf}, process, thread, time::{Duration, UNIX_EPOCH}};

/// Each try for the socket comes so long after the last one.
const WAIT: Duration = Duration::from_millis(50);
/// So many tries at most wait for the socket, which is ten minutes.
const TRIES: u32 = 12_000;
/// So often at most this process starts a daemon, so one that ends at once is told and not started for ever.
const STARTS: u32 = 20;

pub(crate) fn socket(site: &Site) -> PathBuf {
  site.session.join("socket")
}

pub(crate) fn build(program: &Path) -> Option<String> {
  let file = fs::metadata(program).ok()?;
  Some(format!("{:x}-{:x}", file.modified().ok()?.duration_since(UNIX_EPOCH).ok()?.as_nanos(), file.len()))
}

/// The daemon notes in `build.json` which build opened the session last.
pub(crate) fn newer(site: &Site, mine: Option<&String>) -> bool {
  let now = env::current_exe().ok().and_then(|path| build(&path));
  let note: Value = fs::read(site.session.join("build.json")).ok().and_then(|text| serde_json::from_slice(&text).ok()).unwrap_or_default();
  now.is_some() && now.as_ref() != mine && now.as_deref() == note.get("good").and_then(Value::as_str)
}

/// One holds it from before it compiles its interpreter until it ends.
pub(crate) fn lock(site: &Site) -> Result<Option<fs::File>> {
  let path = site.session.join("lock");
  let lock = fs::OpenOptions::new().read(true).write(true).create(true).truncate(false).open(&path).map_err(Fault::at(&path))?;
  match lock.try_lock() {
    Ok(()) => Ok(Some(lock)),
    Err(fs::TryLockError::WouldBlock) => Ok(None),
    Err(fs::TryLockError::Error(why)) => Err(Fault::at(&path)(why)),
  }
}

/// Start the daemon of a session. It leads a group of its own, so it outlives this process. The daemon of a run ends when its stdin does,
/// which is when this process ends, however it ends.
#[expect(clippy::disallowed_methods, reason = "nothing here waits for the daemon")]
pub(crate) fn start(site: &Site) -> Result<process::Child> {
  let path = site.session.join("daemon.log");
  let log = fs::OpenOptions::new().append(true).create(true).open(&path).map_err(Fault::at(&path))?;
  let program = env::current_exe().map_err(Fault::at(&path))?;
  let mut command = process::Command::new(&program);
  command.arg("serve").arg(&site.folder).args(&site.once).args(&site.model).process_group(0).stdout(process::Stdio::null()).stderr(log);
  command.stdin(if site.once.is_some() { process::Stdio::piped() } else { process::Stdio::null() });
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
fn join(site: &Site, daemon: &mut Daemon) -> Result<UnixStream> {
  for tries in 0..TRIES {
    if let Ok(stream) = UnixStream::connect(socket(site)) {
      return Ok(stream);
    }
    let runs = match &mut daemon.child {
      Some(child) => child.try_wait().map_err(Fault::at(&site.session))?.is_none(),
      None => false,
    };
    if !runs && lock(site)?.is_some() {
      if daemon.starts == STARTS {
        break;
      }
      daemon.child = Some(start(site)?);
      daemon.starts += 1;
    }
    if tries == 100 {
      writeln!(io::stderr(), "furb: the daemon still starts").map_err(Fault::at(Path::new("stderr")))?;
    }
    thread::sleep(WAIT);
  }
  let path = site.session.join("daemon.log");
  let log = fs::read_to_string(&path).map_err(Fault::at(&path))?;
  let end = log.get(log.floor_char_boundary(log.len().saturating_sub(2000))..).unwrap_or_default();
  Err(Fault(format!("the daemon does not answer. Its log {} ends:\n{end}", path.display())))
}

/// Say one event, and give each entry from its own row on to `each` until that one is content. With no event it gives all entries. A lost
/// connection is made again, from the last row that came of each agent, and the key of the event lets the socket know it again.
pub(crate) fn talk(site: &Site, daemon: &mut Daemon, event: Option<&Value>, mut each: impl FnMut(&Value) -> io::Result<bool>) -> Result<()> {
  let who = env::var("USER").unwrap_or_else(|_| "somebody".to_owned());
  let mut from = Map::new();
  loop {
    let mut stream = join(site, daemon)?;
    // An event asks for entries from the end, so an agent that cannot go on is told also before the log keeps the event.
    let said = event.map_or_else(|| format!("{}\n", json!({"who": who, "entries": from})), |event| format!("{}\n{event}\n", json!({"who": who, "entries": {}, "last": 0})));
    let Ok(lines) = stream.try_clone() else { continue };
    if stream.write_all(said.as_bytes()).is_err() {
      continue;
    }
    for line in BufReader::new(lines).lines() {
      let Ok(line) = line else { break };
      let line: Value = serde_json::from_str(&line)?;
      let halted = line.get("halted").and_then(Value::as_array).and_then(|all| all.iter().find(|one| one.get(0).is_some_and(|name| name == MAIN)));
      if let Some(why) = line.get("why").or_else(|| halted?.get(1)).and_then(Value::as_str) {
        return Err(Fault(why.to_owned()));
      }
      if let (Some(agent), Some(row)) = (line.get("agent").and_then(Value::as_str), line.get("row").and_then(Value::as_i64)) && writeln!(stream, "{}", json!({"entries": {agent: row - 1}, "last": 0})).is_err() {
        break;
      }
      if let (Some(agent), Some(row)) = (line.pointer("/entry/agent").and_then(Value::as_str), line.pointer("/entry/row")) {
        from.insert(agent.to_owned(), row.clone());
      }
      for one in line.pointer("/config/wrong").and_then(Value::as_array).into_iter().flatten() {
        let word = |name: &str| one.get(name).map_or_else(String::new, |word| word.as_str().map_or_else(|| word.to_string(), str::to_owned));
        writeln!(io::stderr(), "furb: {}:{}: {} {}", word("file"), word("line"), word("key"), word("why")).map_err(Fault::at(Path::new("the terminal")))?;
      }
      if each(&line).map_err(Fault::at(Path::new("the terminal")))? {
        return Ok(());
      }
    }
  }
}

/// A key that no other message has.
pub(crate) fn key() -> String {
  format!("{:016x}", RandomState::new().build_hasher().finish())
}
