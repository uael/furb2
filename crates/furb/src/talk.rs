//! talk: a session from a command line. It starts the daemon when none runs, and connects again when that one is killed.
use crate::{Here, fault::{Fault, Result}, session::MAIN};
use serde_json::{Value, json};
use std::{env, fs, hash::{BuildHasher as _, Hasher as _, RandomState}, io::{self, BufRead as _, BufReader, Write as _}, os::unix::{net::UnixStream, process::CommandExt as _}, process, thread, time::Duration};

const TRIES: u32 = 600;

/// Start the daemon of a session. It leads a group of its own, so it outlives this process.
#[expect(clippy::disallowed_methods, reason = "nothing here waits for the daemon")]
pub(crate) fn start(here: &Here) -> Result<process::Child> {
  let path = here.session.join("daemon.log");
  let log = fs::OpenOptions::new().append(true).create(true).open(&path).map_err(Fault::at(&path))?;
  let program = env::current_exe().map_err(Fault::at(&path))?;
  process::Command::new(&program).arg("serve").arg(&here.folder).process_group(0).stdin(process::Stdio::null()).stdout(process::Stdio::null()).stderr(log).spawn().map_err(Fault::at(&program))
}

#[expect(clippy::disallowed_methods, reason = "this process serves one person and has nothing else to do while it waits")]
fn join(here: &Here) -> Result<UnixStream> {
  let mut started = false;
  for _ in 0..TRIES {
    if let Ok(stream) = UnixStream::connect(here.door()) {
      return Ok(stream);
    }
    if !started {
      start(here)?;
      started = true;
    }
    thread::sleep(Duration::from_millis(50));
  }
  Err(Fault::Refused(format!("the daemon does not answer: read {}", here.session.join("daemon.log").display())))
}

/// Say one event, and give each fact from its own row on to `each` until that one is content. With no event it gives all facts. A lost
/// connection is made again, and the key of the event lets the door know it again.
fn talk(here: &Here, event: Option<&Value>, mut each: impl FnMut(&Value) -> io::Result<bool>) -> Result<()> {
  let who = env::var("USER").unwrap_or_else(|_| "somebody".to_owned());
  let mut from = 0;
  loop {
    let mut stream = join(here)?;
    let said = event.map_or_else(|| format!("{}\n", json!({"who": who, "facts": from})), |event| format!("{}\n{event}\n", json!({"who": who})));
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

/// A key that no other message has.
fn key() -> String {
  format!("{:016x}", RandomState::new().build_hasher().finish())
}

/// Ask the main mind, and print its answer.
pub(crate) fn ask(here: &Here, text: &str) -> Result<()> {
  let mut id = String::new();
  talk(here, Some(&json!({"key": key(), "to": "", "prompt": text})), |line| {
    if let Some(row) = line.get("row").and_then(Value::as_i64) {
      id = format!("prompt{row}");
    }
    let Some([Value::String(kind), _, Value::String(name), value]) = line.pointer("/fact/said").and_then(Value::as_array).map(Vec::as_slice) else { return Ok(false) };
    if kind != "close" || *name != id {
      return Ok(false);
    }
    writeln!(io::stdout(), "{}", value.as_str().map_or_else(|| value.to_string(), str::to_owned))?;
    Ok(true)
  })
}

/// Say something in the room, or give a command and print its answer.
pub(crate) fn say(here: &Here, text: &str) -> Result<()> {
  if !text.starts_with('/') {
    return talk(here, Some(&json!({"key": key(), "to": "", "say": text})), |line| Ok(line.get("kept").is_some()));
  }
  let mut id = String::new();
  talk(here, Some(&json!({"key": key(), "to": "", "command": text})), |line| {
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
  talk(here, None, |line| writeln!(io::stdout(), "{line}").map(|()| false))
}
