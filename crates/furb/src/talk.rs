//! talk: the commands that speak to a session: one line goes there, and what comes of it is printed.
use crate::{Here, print};
use furb_machine::{Fault, Result, homed, job, now};
use furb_protocol::{BY, Daemon, MAIN, key, talk};
use furb_session::Build;
use serde_json::{Value, json};
use std::{collections::BTreeSet, env, fs, io::{self, IsTerminal as _, Write as _}, path::Path, sync::mpsc::{self, RecvTimeoutError}, thread, time::Duration};

/// Says a line on stderr. A terminal gets `~` for the home, since a person reads there, and a pipe gets each path whole, since a program does.
pub(crate) fn tell(text: &str) -> io::Result<()> {
  let mut to = io::stderr();
  let home = env::home_dir().filter(|_| to.is_terminal());
  writeln!(to, "{}", home.map_or_else(|| text.to_owned(), |home| homed(&home, text)))
}

pub(crate) fn note(text: &str) -> Result<()> {
  tell(&format!("furb: {text}")).map_err(Fault::at("stderr"))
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
  got.flatten().map_err(Fault::at("the input"))
}

/// Say on stderr where words went that begin with a name, since it is not always where the person meant.
fn went(text: &str, line: &Value) -> io::Result<()> {
  if !text.starts_with('@') || line.get("kept").is_none() {
    return Ok(());
  }
  let agent = line.get("agent").map_or_default(plain);
  let named = |name: &str| text.strip_prefix(name).is_some_and(|rest| rest.starts_with([' ', '\n', '\t', ',', ':']));
  let told = match line.get("for").and_then(Value::as_str) {
    Some(people) => format!("it went to {people}"),
    None if named(&format!("@{agent}")) => format!("it went to {agent}"),
    None => format!("it went whole to {agent}: a name in front leads only to an agent or a person who is here, with words behind it"),
  };
  tell(&format!("furb: {told}"))
}

/// A word of a JSON value for a person: a text as it stands, and all else as JSON.
fn plain(value: &Value) -> String {
  value.as_str().map_or_else(|| value.to_string(), str::to_owned)
}

/// The agent whose command this program is. One of another home means nothing in this one, so a check that an agent starts there speaks as a person.
fn by(here: &Here) -> Option<String> {
  let lives = |session: &str| here.shipped.home.join("sessions").join(session).is_dir();
  env::var(BY).ok().filter(|by| by.split_once('@').is_some_and(|(_, session)| lives(session)))
}

/// Ask the main agent, and give its answer. All that is told on the way goes to `look`, which says why nobody should wait any longer.
fn asked(here: &Here, daemon: &mut Daemon, (key, text): (String, &str), mut look: impl FnMut(&Value) -> io::Result<Option<String>>) -> Result<String> {
  let mut end = Ok(String::new());
  let by = by(here);
  talk(&here.site, daemon, Some(&json!({"key": key, "ask": text, "by": by})), |line| {
    let said = |at: usize| line.pointer(&format!("/entry/said/{at}")).and_then(Value::as_str);
    if said(0) == Some("say") && by.is_some() && said(2) == by.as_deref() {
      tell(&format!("{}: {}", line.pointer("/entry/agent").map_or_default(plain), said(4).unwrap_or_default()))?;
    }
    if line.get("answered").is_some() {
      end = Ok(line.get("value").map_or_default(plain));
      return Ok(true);
    }
    went(text, line)?;
    let why = look(line)?;
    let ends = why.is_some();
    end = why.map_or(Ok(String::new()), |why| Err(Fault(why)));
    Ok(ends)
  })?;
  end
}

/// Ask the main agent, and print its answer. A question that comes again with the same `named` is the first one, so its work is done once.
pub(crate) fn ask(here: &Here, named: Option<String>, text: &str) -> Result<()> {
  print(&asked(here, &mut here.daemon(), (named.unwrap_or_else(key), text), |_| Ok(None))?)
}

/// Say something in the room, or give a command and print its answer. It counts once for each `named`, as in [`ask`].
pub(crate) fn say(here: &Here, named: Option<String>, text: &str) -> Result<()> {
  let kind = if text.starts_with('/') { "command" } else { "say" };
  told(here, &mut here.daemon(), &json!({"key": named.unwrap_or_else(key), kind: text, "by": by(here)}))
}

/// Stop all that goes on in a session. What was done stays, and so does the session.
pub(crate) fn stop(here: &Here) -> Result<()> {
  told(here, &mut Daemon::new(false), &json!({"key": key(), "stop": ""}))
}

/// Say an event, and print what comes of it: the text that comes with the receipt, or the answer of a command.
fn told(here: &Here, daemon: &mut Daemon, event: &Value) -> Result<()> {
  let (mut id, mut end) = (Value::Null, Ok(None));
  talk(&here.site, daemon, Some(event), |line| {
    if line.get("kept").is_some() {
      went(event.get("say").and_then(Value::as_str).unwrap_or_default(), line)?;
      id = format!("command{}", line.get("row").unwrap_or_default()).into();
      end = Ok(line.get("text").map(plain));
      return Ok(line.get("text").is_some() || event.get("command").is_none());
    }
    let word = |at: &str| line.pointer(at).unwrap_or_default();
    // Each agent counts its own rows, so another one can have a command of the same name.
    let ours = word("/entry/agent") == MAIN && word("/entry/said/0") == "say" && *word("/entry/said/1") == id && *word("/entry/said/3") == id;
    // A daemon of an older build says no last line, so the entry counts too.
    let (text, failed) = if ours {
      (word("/entry/said/4"), *word("/entry/said/5") == true)
    } else if line.get("answered").is_some() {
      (word("/value"), false)
    } else if line.get("ended").is_some() {
      (word("/why"), true)
    } else {
      return Ok(false);
    };
    end = if failed { Err(Fault(plain(text))) } else { Ok(Some(plain(text))) };
    Ok(true)
  })?;
  end?.map_or(Ok(()), |text| print(&text))
}

/// Print each entry as it comes.
pub(crate) fn watch(here: &Here) -> Result<()> {
  talk(&here.site, &mut here.daemon(), None, |line| writeln!(io::stdout(), "{line}").map(|()| false))
}

/// Gives the session to the furb that worked before this one. An open window can start a daemon at any moment, and that one reads the same note.
pub(crate) fn rollback(here: &Here) -> Result<()> {
  let (home, place) = (&here.shipped.home, &here.site.session);
  let program = env::current_exe().map_err(Fault::at("furb"))?;
  let Some(root) = Build::before(home, &here.shipped.root)? else {
    return Err(Fault(format!("no furb from before this one stands in {}. furb keeps the last two there that opened a session well, and none of those that are built in their repository", home.display())));
  };
  let begun = now();
  // The daemon that goes can write its own note once more until it is gone.
  for _ in 0..3 {
    Build::roll(place, &root, &program)?;
    here.site.end()?;
    if Build::rolled(home, place).as_ref() == Some(&root) {
      break;
    }
  }
  // Its first agent reads that it went back, so it goes on, and one that cannot says why.
  talk(&here.site, &mut here.daemon(), None, |line| Ok(line.pointer("/entry/said/4").is_some_and(|text| text == Build::ROLLED) && line.pointer("/entry/at").and_then(Value::as_f64) >= Some(begun)))?;
  let name = place.file_name().unwrap_or_default().display();
  print(&format!("{name} goes on with the furb before this one, and nothing of it is lost. A newer build is tried by itself, and `furb --in {name} restart` tries this one again"))
}

/// Give one task to a session of its own in this folder, and print its answer. What happens goes to stderr. A question to a person ends
/// it, since nobody is there. Nothing of it runs once this returns, or stderr says what could not be ended, and when this process is killed, its daemon stops each job and ends.
pub(crate) fn run(model: Option<&str>, text: &str) -> Result<()> {
  let task = key();
  let id = task.get(..8).unwrap_or(&task).to_owned();
  let here = Here::new(Path::new("."), Some(&id))?;
  if let Some(model) = model {
    here.set("session", "model", model)?;
  }
  let (place, mut daemon, mut fault) = (here.site.session.clone(), Daemon::new(true), String::new());
  let mut kits = BTreeSet::new();
  note(&format!("the session is {}. Reach it with furb --in {id}", place.display()))?;
  if let Some((_, why)) = here.config().waits() {
    note(&why)?;
  }
  // The answer was paid for, so it is given first, and it counts also when a part of the end fails. A script that reads 1 would pay again.
  let given = asked(&here, &mut daemon, (task, text), |line| happened(line, &mut fault, &mut kits)).and_then(|got| print(&got));
  if let Err(why) = daemon.end().and(stop_jobs(&place)) {
    note(&format!("something that this run began may still go on: {why}"))?;
  }
  given
}

/// End the daemon of a session, and let the next one go on with it.
pub(crate) fn restart(here: &Here) -> Result<()> {
  Build::again(&here.site.session)?;
  let (ended, name) = (here.site.end()?, here.site.session.file_name().unwrap_or_default().display());
  talk(&here.site, &mut here.daemon(), None, |_| Ok(true))?;
  print(&if ended { format!("the daemon of {name} was ended, and the session goes on") } else { format!("no daemon of {name} ran, and the session goes on") })
}

/// End each job that an agent of a session still has. One that cannot be ended keeps no other running, and the first fault is told.
pub(crate) fn stop_jobs(session: &Path) -> io::Result<()> {
  let supervisor = furb_session::supervisor().map_err(io::Error::other)?;
  let mut got = Ok(());
  for agent in fs::read_dir(session)? {
    let agent = agent?.path();
    let jobs = agent.join("jobs");
    // A link is a name that an agent had before, and its folder of now stands here too.
    if jobs.is_dir() && !agent.is_symlink() {
      got = got.and(job::stop_all(&jobs, &supervisor));
    }
  }
  got
}

/// Print what a line says happened, and say why a run cannot go on. `fault` keeps the last fault of a call, and `kits` the calls that kits
/// made for themselves: their work is told only when it could not be done.
fn happened(line: &Value, fault: &mut String, kits: &mut BTreeSet<String>) -> io::Result<Option<String>> {
  if let Some(why) = line.pointer("/halted/0") {
    return Ok(Some(format!("an agent cannot go on: {why}")));
  }
  let Some(entry) = line.get("entry") else { return Ok(None) };
  let at = |place: &str| entry.pointer(place).unwrap_or_default();
  let word = |place: &str| plain(at(place));
  let (kind, name, call) = (word("/said/0"), word("/said/1"), at("/cause").as_i64() > Some(0));
  if call && at("/said/1").is_null() && !matches!(kind.as_str(), "ask" | "say") {
    kits.insert(format!("{kind}{}", word("/row")));
    return Ok(None);
  }
  if !call && kits.remove(&name) && !at("/said/3").is_string() {
    return Ok(None);
  }
  let told = match (call, kind.as_str()) {
    _ if at("/undone").is_string() => format!("a step was undone: {}", word("/undone")),
    // An ask that only says how an agent stands, such as that it plans, waits for nobody when it says that the work goes on.
    (true, "ask") if word("/said/2").starts_with('@') && *at("/said/5/0/goes") != true => {
      let after = if fault.is_empty() { String::new() } else { format!("\nThe last fault: {fault}") };
      return Ok(Some(format!("it asks a person, and nobody is there: {}{after}", word("/said/4"))));
    }
    (true, "bash") => format!("$ {}", word("/said/2")),
    (true, "read" | "write" | "answer" | "stop") => format!("{kind} {}", word("/said/2")),
    (true, "say") => word("/said/4"),
    (false, "done") if at("/said/3").is_string() => {
      *fault = format!("{name}: {}", word("/said/3"));
      fault.clone()
    }
    (false, "done") if name.starts_with("reply") => word("/said/2/0"),
    (false, "done") if name.starts_with("bash") => format!("{name} exit {}\n{}", word("/said/2/0"), word("/said/2/1")),
    _ => return Ok(None),
  };
  let (head, agent) = (told.get(..told.floor_char_boundary(4000)).unwrap_or_default(), word("/agent"));
  let (agent, more) = (if agent == MAIN { String::new() } else { format!("[{agent}] ") }, if head.len() < told.len() { " [...]" } else { "" });
  tell(&format!("{agent}{head}{more}")).map(|()| None)
}
