//! talk: the commands that speak to a session: one line goes there, and what comes of it is printed.
use crate::{Here, fault::{Fault, Result}};
use furb_machine::job::{self, Supervisor};
use furb_protocol::{Daemon, MAIN, key, talk};
use serde::Deserialize as _;
use serde_json::{Value, json};
use std::{env, io::{self, IsTerminal as _, Write as _}, path::Path, sync::mpsc::{self, RecvTimeoutError}, thread, time::Duration};

pub(crate) fn note(text: &str) -> Result<()> {
  writeln!(io::stderr(), "furb: {text}").map_err(|why| Fault::File("stderr".to_owned(), why))
}

/// All that comes by a pipe or from a file, and nothing from a terminal. A pipe that stays open is said, since this process then waits.
#[expect(clippy::disallowed_methods, reason = "nothing else can end a wait for a pipe, and this process has nothing else to do")]
pub(crate) fn piped() -> Result<String> {
  if io::stdin().is_terminal() {
    return Ok(String::new());
  }
  let (gives, takes) = mpsc::channel();
  thread::spawn(move || gives.send(io::read_to_string(io::stdin())));
  let got = match takes.recv_timeout(Duration::from_secs(2)) {
    Err(RecvTimeoutError::Timeout) => {
      note("it waits for the end of its input: </dev/null gives it none")?;
      takes.recv().map_err(io::Error::other)
    }
    got => got.map_err(io::Error::other),
  };
  got.flatten().map_err(|why| Fault::File("the input".to_owned(), why))
}

/// Whether this line says that the main agent went back to before a task, so nobody works on it any more.
fn left(line: &Value, task: &str) -> bool {
  let number = |at: &str| line.pointer(at).and_then(Value::as_i64);
  let word = |at: &str, sought: &str| line.pointer(at).is_some_and(|word| word == sought);
  let (Some(to), Some(row), Ok(asked)) = (number("/entry/said/1"), number("/entry/row"), task.trim_start_matches("ask").parse::<i64>()) else { return false };
  word("/entry/said/0", "back") && word("/entry/agent", MAIN) && number("/entry/cause") == Some(0) && line.pointer("/entry/cut").is_none_or(Value::is_null) && to <= asked && asked < row
}

/// Why a task that was left has no answer.
const LEFT: &str = "the main agent went back to before this task, so nobody works on it";

const STOPPED: &str = "it was stopped, so no answer comes";

/// Whether these words stop a request: those of a person name it first, and those of an agent after what did it.
fn stopped(said: &[Value], id: &str) -> bool {
  matches!(said, [Value::String(kind), .., Value::String(name)] if kind == "stop" && name == id)
}

/// Ask the main agent, and print its answer, or end with why it cannot give one.
pub(crate) fn ask(here: &Here, text: &str) -> Result<()> {
  let (mut id, mut refused) = (String::new(), Ok(()));
  talk(&here.site, &mut Daemon::default(), Some(&json!({"key": key(), "to": "", "ask": text})), |line| {
    if let Some(row) = line.get("row").and_then(Value::as_i64) {
      id = format!("ask{row}");
    }
    if left(line, &id) {
      refused = Err(Fault::Refused(LEFT.to_owned()));
      return Ok(true);
    }
    let said = line.pointer("/entry/said").and_then(Value::as_array).map(Vec::as_slice);
    let main = line.pointer("/entry/agent").is_some_and(|agent| agent == MAIN);
    if main && said.is_some_and(|said| stopped(said, &id)) {
      refused = Err(Fault::Refused(STOPPED.to_owned()));
      return Ok(true);
    }
    let Some([Value::String(kind), _, Value::String(name), value, why @ ..]) = said else { return Ok(false) };
    // Each agent counts its own rows, so another one can have an ask of the same name.
    if kind != "answer" || *name != id || !main {
      return Ok(false);
    }
    if let Some(Value::String(why)) = why.first() {
      refused = Err(Fault::Refused(why.clone()));
      return Ok(true);
    }
    writeln!(io::stdout(), "{}", value.as_str().map_or_else(|| value.to_string(), str::to_owned))?;
    Ok(true)
  })?;
  refused
}

/// Say something in the room, or give a command and print its answer.
pub(crate) fn say(here: &Here, text: &str) -> Result<()> {
  if !text.starts_with('/') {
    return Ok(talk(&here.site, &mut Daemon::of(&here.site), Some(&json!({"key": key(), "to": "", "say": text})), |line| Ok(line.get("kept").is_some()))?);
  }
  let mut id = String::new();
  Ok(talk(&here.site, &mut Daemon::of(&here.site), Some(&json!({"key": key(), "to": "", "command": text})), |line| {
    if line.get("kept").is_some() && let Some(done) = line.get("text").and_then(Value::as_str) {
      return writeln!(io::stdout(), "{done}").map(|()| true);
    }
    if let Some(row) = line.get("row").and_then(Value::as_i64) {
      id = format!("command{row}");
    }
    let Some([Value::String(kind), Value::String(by), _, Value::String(about), Value::String(text)]) = line.pointer("/entry/said").and_then(Value::as_array).map(Vec::as_slice) else { return Ok(false) };
    if kind != "say" || *by != id || *about != id {
      return Ok(false);
    }
    writeln!(io::stdout(), "{text}")?;
    Ok(true)
  })?)
}

/// Print each entry as it comes.
pub(crate) fn watch(here: &Here) -> Result<()> {
  Ok(talk(&here.site, &mut Daemon::of(&here.site), None, |line| writeln!(io::stdout(), "{line}").map(|()| false))?)
}

/// Stop all that goes on in a session: each request, and each call that belongs to none. What was done stays, and so does the session.
pub(crate) fn stop(here: &Here) -> Result<()> {
  let mut daemon = Daemon::running();
  let (mut asks, mut calls) = (Vec::new(), Vec::new());
  // The settings come after what is open and what waits, so all of it was told by then.
  talk(&here.site, &mut daemon, Some(&json!({})), |line| {
    for entry in line.get("open").and_then(Value::as_array).into_iter().flatten() {
      if let Ok(entry) = Told::deserialize(entry) {
        calls.push((entry.agent.clone(), entry.word(1), format!("{}{}", entry.word(0), entry.row)));
      }
    }
    for (agent, waits) in line.get("waits").and_then(Value::as_object).into_iter().flatten() {
      asks.extend(waits.as_object().into_iter().flatten().filter(|(name, _)| *name != "room").map(|(name, _)| (agent.clone(), name.clone())));
    }
    Ok(line.get("config").is_some())
  })?;
  calls.retain(|(agent, by, _)| !asks.iter().any(|(of, name)| of == agent && name == by));
  let all: Vec<(String, String)> = asks.into_iter().chain(calls.into_iter().map(|(agent, _, name)| (agent, name))).collect();
  for (at, (agent, name)) in all.iter().enumerate() {
    let got = talk(&here.site, &mut daemon, Some(&json!({"key": key(), "to": agent, "stop": name})), |line| Ok(line.get("kept").is_some()));
    // A run ends once its task is stopped, and all that was left of it ends with it.
    if at > 0 && got.is_err() && here.site.lock()?.is_some() {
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
  note(&format!("the session is {}. Reach it with furb --in {key}", here.site.session.display()))?;
  let mut daemon = Daemon::default();
  let got = answered(&here, &mut daemon, text);
  daemon.end().map_err(Fault::at(&here.site.session))?;
  env::current_exe().and_then(|furb| job::stop_all(&here.site.session.join("jobs"), &Supervisor(furb))).map_err(Fault::at(&here.site.session))?;
  writeln!(io::stdout(), "{}", got?).map_err(|why| Fault::File("stdout".to_owned(), why))
}

fn answered(here: &Here, daemon: &mut Daemon, text: &str) -> Result<String> {
  let event = json!({"key": key(), "to": "", "ask": text});
  let (mut look, mut end) = (Look::default(), None);
  talk(&here.site, daemon, Some(&event), |line| {
    end = look.at(line)?;
    Ok(end.is_some())
  })?;
  end.unwrap_or_else(|| Err("the daemon told no end".to_owned())).map_err(Fault::Refused)
}

/// What a run reads along with its task.
#[derive(Default)]
struct Look {
  /// The name of the task in the main agent.
  id: String,
  /// The last entry that was read, since a new daemon tells each one again.
  seen: i64,
  /// The last fault of a call, which says why a run cannot go on.
  fault: String,
}

#[derive(serde::Deserialize)]
struct Told {
  n: i64,
  #[serde(default)]
  row: i64,
  agent: String,
  cause: i64,
  said: Vec<Value>,
  undone: Option<String>,
}

impl Told {
  fn word(&self, at: usize) -> String {
    self.said.get(at).map_or_else(String::new, |one| one.as_str().map_or_else(|| one.to_string(), str::to_owned))
  }
}

impl Look {
  /// Read one line of the socket: print what it says happened, and give the answer, or why there is none.
  fn at(&mut self, line: &Value) -> io::Result<Option<Result<String, String>>> {
    if let Some(row) = line.get("row").and_then(Value::as_i64) {
      self.id = format!("ask{row}");
    }
    if let Some(why) = line.pointer("/halted/0") {
      return Ok(Some(Err(format!("an agent cannot go on: {why}"))));
    }
    let Some(Ok(entry)) = line.get("entry").map(Told::deserialize) else { return Ok(None) };
    if entry.n <= self.seen {
      return Ok(None);
    }
    self.seen = entry.n;
    let (kind, call) = (entry.word(0), entry.cause > 0);
    if call && kind == "ask" && entry.word(2).starts_with('@') {
      let after = if self.fault.is_empty() { String::new() } else { format!("\nThe last fault: {}", self.fault) };
      return Ok(Some(Err(format!("it asks a person, and nobody is there: {}{after}", entry.word(4)))));
    }
    if left(line, &self.id) {
      return Ok(Some(Err(LEFT.to_owned())));
    }
    if entry.agent == MAIN && stopped(&entry.said, &self.id) {
      return Ok(Some(Err(STOPPED.to_owned())));
    }
    if call && kind == "answer" && entry.agent == MAIN && entry.word(2) == self.id {
      return Ok(Some(entry.said.get(4).and_then(Value::as_str).map_or_else(|| Ok(entry.word(3)), |why| Err(why.to_owned()))));
    }
    if let Some(told) = self.happened(&entry, &kind, call) {
      let head = told.get(..told.floor_char_boundary(4000)).unwrap_or_default();
      let agent = if entry.agent == MAIN { String::new() } else { format!("[{}] ", entry.agent) };
      writeln!(io::stderr(), "{agent}{head}{}", if head.len() < told.len() { " [...]" } else { "" })?;
    }
    Ok(None)
  }

  /// What an entry says to who looks on, when it says something.
  fn happened(&mut self, entry: &Told, kind: &str, call: bool) -> Option<String> {
    if let Some(why) = &entry.undone {
      return Some(format!("a step was undone: {why}"));
    }
    match (call, kind) {
      (true, "bash") => Some(format!("$ {}", entry.word(2))),
      (true, "read" | "write" | "answer" | "stop") => Some(format!("{kind} {}", entry.word(2))),
      (true, "say") => Some(entry.word(4)),
      (false, "done") => {
        let name = entry.word(1);
        if let Some(why) = entry.said.get(3).and_then(Value::as_str) {
          self.fault = format!("{name}: {why}");
          return Some(self.fault.clone());
        }
        let got = entry.said.get(2)?;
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
