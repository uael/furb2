//! talk: the commands that speak to a session: one line goes there, and what comes of it is printed.
use crate::{Here, fault::{Fault, Result}};
use furb_machine::job::{self, Keeper};
use furb_protocol::{Daemon, MAIN, key, talk};
use serde::Deserialize as _;
use serde_json::{Value, json};
use std::{env, io::{self, Write as _}, path::Path};

pub(crate) fn note(text: &str) -> Result<()> {
  writeln!(io::stderr(), "furb: {text}").map_err(|why| Fault::File("stderr".to_owned(), why))
}

const STOPPED: &str = "it was stopped, so no answer comes";

/// Whether these words stop a request: those of a person name it first, and those of a mind after what did it.
fn stopped(said: &[Value], id: &str) -> bool {
  matches!(said, [Value::String(kind), .., Value::String(name)] if kind == "stop" && name == id)
}

/// Ask the main mind, and print its answer.
pub(crate) fn ask(here: &Here, text: &str) -> Result<()> {
  let mut id = String::new();
  Ok(talk(&here.site, &mut Daemon::default(), Some(&json!({"key": key(), "to": "", "prompt": text})), |line| {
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
  })?)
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
    let Some([Value::String(kind), Value::String(by), _, Value::String(about), Value::String(text)]) = line.pointer("/fact/said").and_then(Value::as_array).map(Vec::as_slice) else { return Ok(false) };
    if kind != "tell" || *by != id || *about != id {
      return Ok(false);
    }
    writeln!(io::stdout(), "{text}")?;
    Ok(true)
  })?)
}

/// Print each fact as it comes.
pub(crate) fn watch(here: &Here) -> Result<()> {
  Ok(talk(&here.site, &mut Daemon::of(&here.site), None, |line| writeln!(io::stdout(), "{line}").map(|()| false))?)
}

/// Stop all that goes on in a session: each request, and each act that belongs to none. What was done stays, and so does the session.
pub(crate) fn stop(here: &Here) -> Result<()> {
  let mut daemon = Daemon::running();
  let (mut prompts, mut acts) = (Vec::new(), Vec::new());
  // The settings come after what is open and what waits, so all of it was told by then.
  talk(&here.site, &mut daemon, Some(&json!({})), |line| {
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
    let got = talk(&here.site, &mut daemon, Some(&json!({"key": key(), "to": mind, "stop": name})), |line| Ok(line.get("kept").is_some()));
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
  env::current_exe().and_then(|furb| job::stop_all(&here.site.session.join("jobs"), &Keeper(furb))).map_err(Fault::at(&here.site.session))?;
  writeln!(io::stdout(), "{}", got?).map_err(|why| Fault::File("stdout".to_owned(), why))
}

fn answered(here: &Here, daemon: &mut Daemon, text: &str) -> Result<String> {
  let event = json!({"key": key(), "to": "", "prompt": text});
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
