//! talk: the commands that speak to a session: one line goes there, and what comes of it is printed.
use crate::{Here, fault::{Fault, Result}};
use furb_machine::job::{self, Keeper};
use furb_protocol::{Daemon, MAIN, key, talk};
use serde::Deserialize as _;
use serde_json::{Value, json};
use std::{env, io::{self, Write as _}, path::Path};

fn note(text: &str) -> Result<()> {
  writeln!(io::stderr(), "furb: {text}").map_err(|why| Fault::File("stderr".to_owned(), why))
}

/// Whether this line says that the main mind went back to before a task, so nobody works on it any more.
fn left(line: &Value, task: &str) -> bool {
  let number = |at: &str| line.pointer(at).and_then(Value::as_i64);
  let word = |at: &str, sought: &str| line.pointer(at).is_some_and(|word| word == sought);
  let (Some(to), Some(row), Ok(asked)) = (number("/fact/said/1"), number("/fact/row"), task.trim_start_matches("prompt").parse::<i64>()) else { return false };
  word("/fact/said/0", "back") && word("/fact/mind", MAIN) && number("/fact/cause") == Some(0) && line.pointer("/fact/cut").is_none_or(Value::is_null) && to <= asked && asked < row
}

/// Why a task that was left has no answer.
const LEFT: &str = "the main mind went back to before this task, so nobody works on it";

/// Ask the main mind, and print its answer.
pub(crate) fn ask(here: &Here, text: &str) -> Result<()> {
  let (mut id, mut gone) = (String::new(), false);
  talk(&here.site, &mut Daemon::default(), Some(&json!({"key": key(), "to": "", "prompt": text})), |line| {
    if let Some(row) = line.get("row").and_then(Value::as_i64) {
      id = format!("prompt{row}");
    }
    gone = left(line, &id);
    if gone {
      return Ok(true);
    }
    let Some([Value::String(kind), _, Value::String(name), value]) = line.pointer("/fact/said").and_then(Value::as_array).map(Vec::as_slice) else { return Ok(false) };
    // Each mind counts its own rows, so another one can have a prompt of the same name.
    if kind != "close" || *name != id || line.pointer("/fact/mind").is_none_or(|mind| mind != MAIN) {
      return Ok(false);
    }
    writeln!(io::stdout(), "{}", value.as_str().map_or_else(|| value.to_string(), str::to_owned))?;
    Ok(true)
  })?;
  if gone { Err(Fault::Refused(LEFT.to_owned())) } else { Ok(()) }
}

/// Say something in the room, or give a command and print its answer.
pub(crate) fn say(here: &Here, text: &str) -> Result<()> {
  if !text.starts_with('/') {
    return Ok(talk(&here.site, &mut Daemon::default(), Some(&json!({"key": key(), "to": "", "say": text})), |line| Ok(line.get("kept").is_some()))?);
  }
  let mut id = String::new();
  Ok(talk(&here.site, &mut Daemon::default(), Some(&json!({"key": key(), "to": "", "command": text})), |line| {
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
  Ok(talk(&here.site, &mut Daemon::default(), None, |line| writeln!(io::stdout(), "{line}").map(|()| false))?)
}

/// Give one task to a session of its own in this folder, and print its answer. What happens goes to stderr. A question to a person ends
/// it, since nobody is there. Nothing of it runs once this returns, and when this process is killed, its daemon stops each job and ends.
pub(crate) fn run(model: Option<&str>, text: &str) -> Result<()> {
  let mut key = key();
  key.truncate(8);
  let here = Here::new(Path::new("."), Some(&key), model)?;
  note(&format!("the session is {}", here.site.session.display()))?;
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
    if left(line, &self.id) {
      return Ok(Some(Err(LEFT.to_owned())));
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
