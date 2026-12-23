//! talk: a session from a command line. It starts the daemon when none runs, and connects again when that one is killed.
use crate::{Here, fault::{Fault, Result}, session::MAIN};
use furb_machine::job::{self, Keeper};
use serde::Deserialize as _;
use serde_json::{Value, json};
use std::{env, fs, hash::{BuildHasher as _, Hasher as _, RandomState}, io::{self, BufRead as _, BufReader, Write as _}, os::unix::{net::UnixStream, process::CommandExt as _}, path::Path, process, thread, time::Duration};

/// Each try for the door comes so long after the last one.
const WAIT: Duration = Duration::from_millis(50);
/// So many tries at most wait for the door, which is ten minutes.
const TRIES: u32 = 12_000;
/// So often at most this process starts a daemon, so one that ends at once is told and not started for ever.
const STARTS: u32 = 20;

/// The daemon that this process started last, if it did, and how many it has started.
#[derive(Default)]
pub(crate) struct Daemon {
  child: Option<process::Child>,
  starts: u32,
  /// Whether it starts none, since who asks wants only what runs already.
  never: bool,
}

impl Daemon {
  /// The one for a word that nobody waits for. The daemon of a run ends with who started it, so such a word starts none there.
  fn of(here: &Here) -> Self {
    Self { never: here.once.is_some(), ..Self::default() }
  }

  /// Let go of the daemon of a run: its stdin ends, so it stops its jobs and ends. One that does not is killed.
  #[expect(clippy::disallowed_methods, reason = "this process has nothing else to do while its daemon ends")]
  fn end(self) -> io::Result<()> {
    let Some(mut child) = self.child else { return Ok(()) };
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
}

pub(crate) fn note(text: &str) -> Result<()> {
  writeln!(io::stderr(), "furb: {text}").map_err(|why| Fault::File("stderr".to_owned(), why))
}

/// Start the daemon of a session. It leads a group of its own, so it outlives this process. The daemon of a run ends when its stdin does,
/// which is when this process ends, however it ends.
#[expect(clippy::disallowed_methods, reason = "nothing here waits for the daemon")]
pub(crate) fn start(here: &Here) -> Result<process::Child> {
  let path = here.session.join("daemon.log");
  let log = fs::OpenOptions::new().append(true).create(true).open(&path).map_err(Fault::at(&path))?;
  let program = env::current_exe().map_err(Fault::at(&path))?;
  let mut command = process::Command::new(&program);
  command.arg("serve").arg(&here.folder).args(&here.once).args(&here.shipped.model).process_group(0).stdout(process::Stdio::null()).stderr(log);
  command.stdin(if here.once.is_some() { process::Stdio::piped() } else { process::Stdio::null() });
  command.spawn().map_err(Fault::at(&program))
}

/// Whether some daemon holds the session, which one does from before it compiles its guest until it ends.
fn served(here: &Here) -> Result<bool> {
  let path = here.session.join("lock");
  let lock = fs::OpenOptions::new().read(true).write(true).create(true).truncate(false).open(&path).map_err(Fault::at(&path))?;
  match lock.try_lock() {
    Ok(()) => Ok(false),
    Err(fs::TryLockError::WouldBlock) => Ok(true),
    Err(fs::TryLockError::Error(why)) => Err(Fault::at(&path)(why)),
  }
}

/// A connection to the daemon of a session. One is started when none holds the session.
#[expect(clippy::disallowed_methods, reason = "this process serves one person and has nothing else to do while it waits")]
pub(crate) fn join(here: &Here, daemon: &mut Daemon) -> Result<UnixStream> {
  for tries in 0..TRIES {
    if let Ok(stream) = UnixStream::connect(here.door()) {
      return Ok(stream);
    }
    let runs = match &mut daemon.child {
      Some(child) => child.try_wait().map_err(Fault::at(&here.session))?.is_none(),
      None => false,
    };
    if !runs && !served(here)? {
      if daemon.never {
        return Err(Fault::Refused(format!("nothing of {} runs", here.session.file_name().unwrap_or_default().display())));
      }
      if daemon.starts == STARTS {
        break;
      }
      daemon.child = Some(start(here)?);
      daemon.starts += 1;
    }
    if tries == 100 {
      note("the daemon still starts")?;
    }
    thread::sleep(WAIT);
  }
  let path = here.session.join("daemon.log");
  let log = fs::read_to_string(&path).map_err(Fault::at(&path))?;
  let end = log.get(log.floor_char_boundary(log.len().saturating_sub(2000))..).unwrap_or_default();
  Err(Fault::Refused(format!("the daemon does not answer. Its log {} ends:\n{end}", path.display())))
}

/// Say one event, and give each fact from its own row on to `each` until that one is content. With no event it gives all facts. A lost
/// connection is made again, and the key of the event lets the door know it again.
fn talk(here: &Here, daemon: &mut Daemon, event: Option<&Value>, mut each: impl FnMut(&Value) -> io::Result<bool>) -> Result<()> {
  let mut from = 0;
  loop {
    let mut stream = join(here, daemon)?;
    // An event asks for facts from the end, so a mind that cannot go on is told also before the log keeps the event.
    let said = event.map_or_else(|| format!("{}\n", json!({"facts": from})), |event| format!("{}\n{event}\n", json!({"facts": 0, "last": 0})));
    let Ok(lines) = stream.try_clone() else { continue };
    if stream.write_all(said.as_bytes()).is_err() {
      continue;
    }
    for line in BufReader::new(lines).lines() {
      let Ok(line) = line else { break };
      let line: Value = serde_json::from_str(&line)?;
      let halted = line.get("halted").and_then(Value::as_array).and_then(|all| all.iter().find(|one| one.get(0).is_some_and(|name| name == MAIN)));
      if let Some(why) = line.get("why").or_else(|| halted?.get(1)).and_then(Value::as_str) {
        return Err(Fault::Refused(why.to_owned()));
      }
      if let Some(n) = line.get("n").and_then(Value::as_i64) && writeln!(stream, "{}", json!({"facts": n - 1})).is_err() {
        break;
      }
      from = line.pointer("/fact/n").and_then(Value::as_i64).unwrap_or(from);
      for one in line.pointer("/config/wrong").and_then(Value::as_array).into_iter().flatten() {
        let word = |name: &str| one.get(name).map_or_else(String::new, |word| word.as_str().map_or_else(|| word.to_string(), str::to_owned));
        writeln!(io::stderr(), "furb: {}:{}: {} {}", word("file"), word("line"), word("key"), word("why")).map_err(|why| Fault::File("the terminal".to_owned(), why))?;
      }
      if each(&line).map_err(|why| Fault::File("the terminal".to_owned(), why))? {
        return Ok(());
      }
    }
  }
}

const STOPPED: &str = "it was stopped, so no answer comes";

/// Whether these words stop a request: those of a person name it first, and those of a mind after what did it.
fn stopped(said: &[Value], id: &str) -> bool {
  matches!(said, [Value::String(kind), .., Value::String(name)] if kind == "stop" && name == id)
}

/// A key that no other message has.
fn key() -> String {
  format!("{:016x}", RandomState::new().build_hasher().finish())
}

/// Ask the main mind, and print its answer.
pub(crate) fn ask(here: &Here, text: &str) -> Result<()> {
  let mut id = String::new();
  talk(here, &mut Daemon::default(), Some(&json!({"key": key(), "to": "", "prompt": text})), |line| {
    if let Some(row) = line.get("row").and_then(Value::as_i64) {
      id = format!("prompt{row}");
    }
    let said = line.pointer("/fact/said").and_then(Value::as_array).map(Vec::as_slice);
    let main = line.pointer("/fact/mind").is_some_and(|mind| mind == MAIN);
    if main && said.is_some_and(|said| stopped(said, &id)) {
      return Err(io::Error::other(STOPPED));
    }
    let Some([Value::String(kind), _, Value::String(name), value]) = said else { return Ok(false) };
    // Each mind counts its own rows, so another one can have a prompt of the same name.
    if kind != "close" || *name != id || !main {
      return Ok(false);
    }
    writeln!(io::stdout(), "{}", value.as_str().map_or_else(|| value.to_string(), str::to_owned))?;
    Ok(true)
  })
}

/// Say something in the room, or give a command and print its answer.
pub(crate) fn say(here: &Here, text: &str) -> Result<()> {
  if !text.starts_with('/') {
    return talk(here, &mut Daemon::of(here), Some(&json!({"key": key(), "to": "", "say": text})), |line| Ok(line.get("kept").is_some()));
  }
  let mut id = String::new();
  talk(here, &mut Daemon::of(here), Some(&json!({"key": key(), "to": "", "command": text})), |line| {
    if line.get("kept").is_some() && let Some(done) = line.get("text").and_then(Value::as_str) {
      return writeln!(io::stdout(), "{done}").map(|()| true);
    }
    if let Some(row) = line.get("row").and_then(Value::as_i64) {
      id = format!("command{row}");
    }
    let Some([Value::String(kind), Value::String(by), _, Value::String(about), Value::String(text)]) = line.pointer("/fact/said").and_then(Value::as_array).map(Vec::as_slice) else { return Ok(false) };
    if kind != "tell" || *by != id || *about != id {
      return Ok(false);
    }
    writeln!(io::stdout(), "{text}")?;
    Ok(true)
  })
}

/// Print each fact as it comes.
pub(crate) fn watch(here: &Here) -> Result<()> {
  talk(here, &mut Daemon::of(here), None, |line| writeln!(io::stdout(), "{line}").map(|()| false))
}

/// Stop all that goes on in a session: each request, and each act that belongs to none. What was done stays, and so does the session.
pub(crate) fn stop(here: &Here) -> Result<()> {
  let mut daemon = Daemon { never: true, ..Daemon::default() };
  let (mut prompts, mut acts) = (Vec::new(), Vec::new());
  // The settings come after what is open and what waits, so all of it was told by then.
  talk(here, &mut daemon, Some(&json!({})), |line| {
    for fact in line.get("open").and_then(Value::as_array).into_iter().flatten() {
      if let Ok(fact) = Told::deserialize(fact) {
        acts.push((fact.mind.clone(), fact.word(1), format!("{}{}", fact.word(0), fact.row)));
      }
    }
    for (mind, waits) in line.get("waits").and_then(Value::as_object).into_iter().flatten() {
      prompts.extend(waits.as_object().into_iter().flatten().filter(|(name, _)| *name != "room").map(|(name, _)| (mind.clone(), name.clone())));
    }
    Ok(line.get("config").is_some())
  })?;
  acts.retain(|(mind, by, _)| !prompts.iter().any(|(of, name)| of == mind && name == by));
  let all: Vec<(String, String)> = prompts.into_iter().chain(acts.into_iter().map(|(mind, _, name)| (mind, name))).collect();
  for (at, (mind, name)) in all.iter().enumerate() {
    let got = talk(here, &mut daemon, Some(&json!({"key": key(), "to": mind, "stop": name})), |line| Ok(line.get("kept").is_some()));
    // A run ends once its task is stopped, and all that was left of it ends with it.
    if at > 0 && got.is_err() && !served(here)? {
      break;
    }
    got?;
  }
  let names: Vec<&str> = all.iter().map(|(_, name)| name.as_str()).collect();
  writeln!(io::stdout(), "{}", if names.is_empty() { "nothing goes on there".to_owned() } else { format!("stopped {}", names.join(", ")) }).map_err(|why| Fault::File("stdout".to_owned(), why))
}

/// Give one task to a session of its own in this folder, and print its answer. What happens goes to stderr. A question to a person ends
/// it, since nobody is there. Nothing of it runs once this returns, and when this process is killed, its daemon stops each job and ends.
pub(crate) fn run(model: Option<&str>, text: &str) -> Result<()> {
  let mut key = key();
  key.truncate(8);
  let here = Here::new(Path::new("."), Some(&key), model)?;
  note(&format!("the session is {}. Reach it with furb --in {key}", here.session.display()))?;
  let mut daemon = Daemon::default();
  let got = answered(&here, &mut daemon, text);
  daemon.end().map_err(Fault::at(&here.session))?;
  env::current_exe().and_then(|furb| job::stop_all(&here.session.join("jobs"), &Keeper(furb))).map_err(Fault::at(&here.session))?;
  writeln!(io::stdout(), "{}", got?).map_err(|why| Fault::File("stdout".to_owned(), why))
}

fn answered(here: &Here, daemon: &mut Daemon, text: &str) -> Result<String> {
  let event = json!({"key": key(), "to": "", "prompt": text});
  let (mut look, mut end) = (Look::default(), None);
  talk(here, daemon, Some(&event), |line| {
    end = look.at(line)?;
    Ok(end.is_some())
  })?;
  end.unwrap_or_else(|| Err("the daemon told no end".to_owned())).map_err(Fault::Refused)
}

/// What a run reads along with its task.
#[derive(Default)]
struct Look {
  /// The name of the task in the main mind.
  id: String,
  /// The last fact that was read, since a new daemon tells each one again.
  seen: i64,
  /// The last fault of an act, which says why a run cannot go on.
  fault: String,
}

#[derive(serde::Deserialize)]
struct Told {
  n: i64,
  #[serde(default)]
  row: i64,
  mind: String,
  cause: i64,
  said: Vec<Value>,
  cut: Option<String>,
}

impl Told {
  fn word(&self, at: usize) -> String {
    self.said.get(at).map_or_else(String::new, |one| one.as_str().map_or_else(|| one.to_string(), str::to_owned))
  }
}

impl Look {
  /// Read one line of the door: print what it says happened, and give the answer, or why there is none.
  fn at(&mut self, line: &Value) -> io::Result<Option<Result<String, String>>> {
    if let Some(row) = line.get("row").and_then(Value::as_i64) {
      self.id = format!("prompt{row}");
    }
    if let Some(why) = line.pointer("/halted/0") {
      return Ok(Some(Err(format!("a mind cannot go on: {why}"))));
    }
    let Some(Ok(fact)) = line.get("fact").map(Told::deserialize) else { return Ok(None) };
    if fact.n <= self.seen {
      return Ok(None);
    }
    self.seen = fact.n;
    let (kind, act) = (fact.word(0), fact.cause > 0);
    if act && kind == "prompt" && fact.word(2).starts_with('@') {
      let after = if self.fault.is_empty() { String::new() } else { format!("\nThe last fault: {}", self.fault) };
      return Ok(Some(Err(format!("it asks a person, and nobody is there: {}{after}", fact.word(4)))));
    }
    if fact.mind == MAIN && stopped(&fact.said, &self.id) {
      return Ok(Some(Err(STOPPED.to_owned())));
    }
    if act && kind == "close" && fact.mind == MAIN && fact.word(2) == self.id {
      return Ok(Some(Ok(fact.word(3))));
    }
    if let Some(told) = self.happened(&fact, &kind, act) {
      let head = told.get(..told.floor_char_boundary(4000)).unwrap_or_default();
      let mind = if fact.mind == MAIN { String::new() } else { format!("[{}] ", fact.mind) };
      writeln!(io::stderr(), "{mind}{head}{}", if head.len() < told.len() { " [...]" } else { "" })?;
    }
    Ok(None)
  }

  /// What a fact says to who looks on, when it says something.
  fn happened(&mut self, fact: &Told, kind: &str, act: bool) -> Option<String> {
    if let Some(why) = &fact.cut {
      return Some(format!("a step was undone: {why}"));
    }
    match (act, kind) {
      (true, "bash") => Some(format!("$ {}", fact.word(2))),
      (true, "read" | "write" | "close" | "stop") => Some(format!("{kind} {}", fact.word(2))),
      (true, "tell") => Some(fact.word(4)),
      (false, "done") => {
        let name = fact.word(1);
        if let Some(why) = fact.said.get(3).and_then(Value::as_str) {
          self.fault = format!("{name}: {why}");
          return Some(self.fault.clone());
        }
        let got = fact.said.get(2)?;
        let (first, second) = (got.get(0)?, got.get(1)?);
        if name.starts_with("reply") {
          first.as_str().map(str::to_owned)
        } else {
          name.starts_with("bash").then(|| format!("{name} exit {first}\n{}", second.as_str().unwrap_or_default()))
        }
      }
      _ => None,
    }
  }
}
