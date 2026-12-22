//! talk: a session from a command line. It starts the daemon when none runs, and connects again when that one is killed.
use crate::{Here, fault::{Fault, Result}};
use serde_json::{Value, json};
use std::{env, fs, io::{self, BufRead as _, BufReader, Write as _}, os::unix::{net::UnixStream, process::CommandExt as _}, process, thread, time::Duration};

/// The model of a new session, when nobody names one.
const MODEL: &str = "haiku";
const TRIES: u32 = 600;

/// Start the daemon of a session. It leads a group of its own, so it outlives this process.
#[expect(clippy::disallowed_methods, reason = "nothing here waits for the daemon")]
pub(crate) fn start(here: &Here) -> Result<process::Child> {
  let path = here.session.join("daemon.log");
  let log = fs::OpenOptions::new().append(true).create(true).open(&path).map_err(Fault::at(&path))?;
  let model = env::var("FURB_MODEL").unwrap_or_else(|_| MODEL.to_owned());
  let program = env::current_exe().map_err(Fault::at(&path))?;
  process::Command::new(&program).arg("serve").arg(&here.folder).arg(model).process_group(0).stdin(process::Stdio::null()).stdout(process::Stdio::null()).stderr(log).spawn().map_err(Fault::at(&program))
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

/// Say one event, and give each fact after it to `each` until that one is content. A lost connection is made again.
fn talk(here: &Here, event: Option<&Value>, mut each: impl FnMut(&Value) -> io::Result<bool>) -> Result<()> {
  let who = env::var("USER").unwrap_or_else(|_| "somebody".to_owned());
  let (mut from, mut kept) = (if event.is_some() { i64::MAX } else { 0 }, event.is_none());
  loop {
    let mut stream = join(here)?;
    let mut said = format!("{}\n", json!({"who": who, "facts": if from == i64::MAX { 0 } else { from }}));
    if let Some(event) = event.filter(|_| !kept) {
      said += &format!("{event}\n");
    }
    if stream.write_all(said.as_bytes()).is_err() {
      continue;
    }
    for line in BufReader::new(stream).lines() {
      let Ok(line) = line else { break };
      let line: Value = serde_json::from_str(&line)?;
      if let Some(why) = line.get("why").and_then(Value::as_str) {
        return Err(Fault::Refused(why.to_owned()));
      }
      kept |= line.get("kept").is_some();
      if let Some(fact) = line.get("fact") {
        from = fact.get("n").and_then(Value::as_i64).unwrap_or(from);
      }
      if each(&line).map_err(|why| Fault::File("the terminal".to_owned(), why))? {
        return Ok(());
      }
    }
  }
}

fn key() -> String {
  format!("{}-{}", process::id(), env::var("FURB_KEY").unwrap_or_default())
}

/// Ask the main mind, and print its answer.
pub(crate) fn ask(here: &Here, text: &str) -> Result<()> {
  let mut id = None;
  talk(here, Some(&json!({"key": key(), "to": "", "prompt": text})), |line| {
    let Some(said) = line.pointer("/fact/said").and_then(Value::as_array) else { return Ok(false) };
    match said.as_slice() {
      [Value::String(kind), Value::String(name), _, Value::String(asked), ..] if kind == "prompt" && asked == text => id = Some(name.clone()),
      [Value::String(kind), _, Value::String(name), value] if kind == "close" && id.as_ref() == Some(name) => {
        writeln!(io::stdout(), "{}", value.as_str().map_or_else(|| value.to_string(), str::to_owned))?;
        return Ok(true);
      }
      _ => {}
    }
    Ok(false)
  })
}

/// Say something in the room.
pub(crate) fn say(here: &Here, text: &str) -> Result<()> {
  talk(here, Some(&json!({"key": key(), "to": "", "say": text})), |line| Ok(line.get("kept").is_some()))
}

/// Print each fact as it comes.
pub(crate) fn watch(here: &Here) -> Result<()> {
  talk(here, None, |line| writeln!(io::stdout(), "{line}").map(|()| false))
}
