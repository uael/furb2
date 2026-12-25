//! talk: the commands that speak to a session: one line goes there, and what comes of it is printed.
use crate::{Here, print};
use furb_config::Wish;
use furb_machine::{Fault, Result, homed, job, now};
use furb_protocol::{BY, Daemon, MAIN, key, talk};
use furb_session::Build;
use serde_json::{Value, json};
use std::{collections::BTreeSet, env, fs, io::{self, IsTerminal as _, Write as _}, path::Path, sync::mpsc::{self, RecvTimeoutError}, thread, time::Duration};

/// Says a line on stderr. A terminal gets `~` for the home, since a person reads there, and a pipe gets each path whole, since a program does.
pub(crate) fn tell(text: &str) -> io::Result<()> {
  furb_window::gives_back();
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

/// Say on stderr where words went that begin with a name, or that went by none to an agent with another name than `main`: it is not always where the person meant.
fn went(event: &Value, line: &Value) -> io::Result<()> {
  let text = ["say", "ask", "command"].iter().find_map(|word| event.get(*word)?.as_str()).unwrap_or_default();
  let agent = line.get("agent").map_or_default(plain);
  if text.is_empty() || line.get("kept").is_none() || !text.starts_with('@') && agent == MAIN {
    return Ok(());
  }
  let named = |name: &str| text.strip_prefix(name).is_some_and(|rest| rest.starts_with([' ', '\n', '\t', ',', ':']));
  let told = match line.get("for").and_then(Value::as_str) {
    Some(people) => format!("it went to {people}"),
    None if !text.starts_with('@') || named(&format!("@{agent}")) => format!("it went to {agent}"),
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

/// Say each word of a provider that waits, as for a host that is down, and give how often it has asked by then.
fn waits(line: &Value) -> io::Result<u64> {
  let word = |at: &str| line.pointer(at).and_then(Value::as_str).unwrap_or_default();
  let mut tries = 0;
  if word("/flow/1").starts_with("reply") {
    for said in word("/flow/2").lines().filter_map(|line| serde_json::from_str::<Value>(line).ok()) {
      if let Some(why) = said.get("waits").and_then(Value::as_str) {
        tell(&format!("furb: {why}"))?;
        tries = said.get("tries").and_then(Value::as_u64).unwrap_or_default();
      }
    }
  }
  Ok(tries)
}

/// Say one event, and give what ends it: the answer, what a look found, or the words of a receipt. All that comes before goes to `look`, whose error
/// ends the wait.
fn said(daemon: &mut Daemon<'_>, event: &Value, mut look: impl FnMut(&Value) -> Result<()>) -> Result<String> {
  let last = if event.get("look").is_some() { "seen" } else if event.get("ask").or_else(|| event.get("command")).is_some() { "answered" } else { "kept" };
  let mut end = String::new();
  talk(daemon, Some(event), Some(0), |line| {
    for one in line.pointer("/config/wrong").and_then(Value::as_array).into_iter().flatten() {
      let word = |name: &str| one.get(name).map_or_default(plain);
      tell(&format!("furb: {}:{}: {} {}", word("file"), word("line"), word("key"), word("why")))?;
    }
    went(event, line)?;
    look(line)?;
    let told = ["value", "past", "text"].iter().find_map(|word| line.get(*word));
    let over = line.get(last).is_some() || line.get("kept").is_some() && told.is_some();
    if over {
      end = told.map_or_default(plain);
    }
    Ok(over)
  })?;
  Ok(end)
}

/// What a person asks, with a name that makes it count once and the type of its answer, which is a text when he names none.
fn question(here: &Here, named: Option<String>, kind: Option<&str>, text: &str) -> Value {
  json!({"key": named.unwrap_or_else(key), "ask": text, "answer_type": kind.unwrap_or("str"), "by": by(here)})
}

/// Ask an agent, and print its answer. A question that comes again with the same `named` is the first one, so its work is done once.
pub(crate) fn ask(here: &Here, named: Option<String>, kind: Option<&str>, text: &str) -> Result<()> {
  let me = by(here);
  let given = said(&mut here.daemon(), &question(here, named, kind, text), |line| {
    let word = |at: &str| line.pointer(at).and_then(Value::as_str);
    // An agent that asks for another one hears here what is said to it before the answer.
    if me.is_some() && word("/entry/said/0") == Some("say") && word("/entry/said/2") == me.as_deref() {
      tell(&format!("{}: {}", word("/entry/agent").unwrap_or_default(), word("/entry/said/4").unwrap_or_default()))?;
    }
    Ok(waits(line).map(drop)?)
  })?;
  print(&given)
}

/// Print all that the model of an agent read and wrote, or what one of its calls gave, such as the output of a command. One that is still open gives its own words.
pub(crate) fn log(here: &Here, agent: &str, call: Option<&str>) -> Result<()> {
  let row: i64 = call.map_or(Ok(0), |call| call.trim_start_matches(char::is_alphabetic).parse()).map_err(|_why| Fault("a call is named as the log names it, such as bash12".to_owned()))?;
  print(said(&mut here.daemon(), &json!({"look": key(), "to": agent, "past": row}), |_| Ok(()))?.trim_end())
}

/// Say something in the room, or give a command, and print what comes of it. It counts once for each `named`, as in [`ask`].
pub(crate) fn say(here: &Here, named: Option<String>, text: &str) -> Result<()> {
  let kind = if text.starts_with('/') { "command" } else { "say" };
  let told = said(&mut here.daemon(), &json!({"key": named.unwrap_or_else(key), kind: text, "by": by(here)}), |_| Ok(()))?;
  if told.is_empty() { Ok(()) } else { print(&told) }
}

/// Stop all that goes on in a session. What was done stays, and so does the session.
pub(crate) fn stop(here: &Here) -> Result<()> {
  print(&said(&mut Daemon::new(&here.site, false), &json!({"key": key(), "stop": ""}), |_| Ok(()))?)
}

/// Print each entry as it comes, once, from the first one on or with the `last` before now.
pub(crate) fn watch(here: &Here, last: Option<u32>) -> Result<()> {
  talk(&mut here.daemon(), None, last, |line| {
    writeln!(io::stdout(), "{line}")?;
    Ok(false)
  })
}

/// Gives the session to the furb that worked before this one. An open window can start a daemon at any moment, and that one reads the same note.
pub(crate) fn rollback(here: &Here) -> Result<()> {
  let place = &here.site.session;
  let begun = now();
  // The daemon that goes can write its own note once more until it is gone.
  for _ in 0..3 {
    let Some(program) = Build::roll(place)? else { return Err(Fault("no furb from before this one stands here any more, and no session here ran on one".to_owned())) };
    here.site.end()?;
    if Build::rolled(place).is_some_and(|(furb, _)| furb == program) {
      break;
    }
  }
  // Its first agent reads that it went back, so it goes on, and one that cannot says why.
  talk(&mut here.daemon(), None, None, |line| match line.pointer("/halted/0") {
    Some(why) => Err(Fault(format!("an agent cannot go on: {why}"))),
    // A furb with other words for it tells those of this one as the reason.
    None => Ok(line.pointer("/entry/said/4").and_then(Value::as_str).is_some_and(|text| text.contains(Build::ROLLED))
      && line.pointer("/entry/at").and_then(Value::as_f64) >= Some(begun)),
  })?;
  let name = place.file_name().unwrap_or_default().display();
  print(&format!("{name} goes on with the furb before this one, and nothing of it is lost. A newer one comes by itself, and `furb --in {name} restart` tries this one again"))
}

/// So often a provider asks in vain before a run ends, which is some three minutes for a host that is down.
const TRIES: u64 = 8;

/// Give one task to a session of its own in this folder, and print its answer. What happens goes to stderr. A question to a person is asked at
/// the terminal, and in a run that has none its agent reads that nobody is there. Nothing of it runs once this returns, or stderr says what could not be ended, and when this process is killed, its daemon stops each job and ends.
pub(crate) fn run(model: Option<&str>, kind: Option<&str>, text: &str) -> Result<()> {
  let task = key();
  let id = task.get(..8).unwrap_or(&task).to_owned();
  let here = Here::new(Path::new("."), Some(&id))?;
  if let Some(model) = model {
    here.config().set(&Wish { key: "model".to_owned(), value: model.into(), place: "session".to_owned() }).map_err(Fault)?;
  }
  let (place, mut daemon, mut fault) = (here.site.session.clone(), Daemon::new(&here.site, true), String::new());
  let mut known = BTreeSet::new();
  note(&format!("the session is {}. Reach it with furb --in {id}", place.display()))?;
  if let Some((_, why)) = here.config().waits() {
    note(&why)?;
  }
  // The answer was paid for, so it is given first, and it counts also when a part of the end fails. A script that reads 1 would pay again.
  let given = said(&mut daemon, &question(&here, Some(task), kind, text), |line| {
    if waits(line)? >= TRIES {
      return Err(Fault(format!("the model answered none of {TRIES} tries, so this run ends. Nothing of it is lost: furb --in {id} goes on with it")));
    }
    happened(&here, line, &mut fault, &mut known)
  }).and_then(|got| print(&got));
  if let Err(why) = daemon.end().and(stop_jobs(&place)) {
    note(&format!("something that this run began may still go on: {why}"))?;
  }
  given
}

/// End the daemon of a session, and let the next one go on with it.
pub(crate) fn restart(here: &Here) -> Result<()> {
  Build::again(&here.site.session)?;
  let (ended, name) = (here.site.end()?, here.site.session.file_name().unwrap_or_default().display());
  talk(&mut here.daemon(), None, None, |_| Ok(true))?;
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

/// Put a question to the person at this terminal, and give his answer to the agent that asked, or say to it that nobody is there.
fn answers(here: &Here, person: bool, [agent, name, kind, text]: [&str; 4]) -> io::Result<()> {
  let form = if kind == "str" { String::new() } else { format!("\n[{kind}]") };
  tell(&format!("{agent} asks: {text}{form}"))?;
  loop {
    write!(io::stderr(), "{}", if person { "> " } else { "nobody is there to answer, so it decides by itself\n" })?;
    let mut typed = String::new();
    let alone = !person || io::stdin().read_line(&mut typed)? == 0;
    let why = alone.then_some("nobody is there to answer. Decide by yourself, and say in your answer what you chose and why");
    let typed = typed.trim();
    let value = if kind == "str" { typed.into() } else { serde_json::from_str(typed).unwrap_or_else(|_| Value::from(typed)) };
    let given = said(&mut Daemon::new(&here.site, false), &json!({"key": key(), "to": agent, "answer": name, "value": value, "why": why}), |_| Ok(()));
    let Err(why) = given else { return Ok(()) };
    tell(&format!("furb: {why}"))?;
    // Another value helps only where this one is of a wrong type. Somebody else can have answered it meanwhile, and a question that comes again holds up the run.
    if !why.0.contains(&format!(" is no {kind}")) {
      return Ok(());
    }
  }
}

/// Print what a line says happened, and say why a run cannot go on. `fault` keeps the last fault of a call, and `known` the questions
/// that were shown and the calls that kits made for themselves: their work is told only when it could not be done.
fn happened(here: &Here, line: &Value, fault: &mut String, known: &mut BTreeSet<String>) -> Result<()> {
  if let Some(why) = line.pointer("/halted/0") {
    return Err(Fault(format!("an agent cannot go on: {why}")));
  }
  // A question that came while the link was cut stands only among what is open.
  for one in line.get("open").and_then(Value::as_array).into_iter().flatten().filter(|one| one.pointer("/said/0") == Some(&json!("ask"))) {
    happened(here, &json!({"entry": one}), fault, known)?;
  }
  let Some(entry) = line.get("entry") else { return Ok(()) };
  let at = |place: &str| entry.pointer(place).unwrap_or_default();
  let word = |place: &str| plain(at(place));
  let (kind, name, call) = (word("/said/0"), word("/said/1"), at("/cause").as_i64() > Some(0));
  if call && at("/said/1").is_null() && !matches!(kind.as_str(), "ask" | "say") {
    known.insert(format!("{kind}{}", word("/row")));
    return Ok(());
  }
  if !call && known.remove(&name) && !at("/said/3").is_string() {
    return Ok(());
  }
  let told = match (call, kind.as_str()) {
    _ if at("/undone").is_string() => format!("a step was undone: {}", word("/undone")),
    // An ask that only says how an agent stands, such as that it plans, waits for nobody when it says that the work goes on.
    (true, "ask") if word("/said/2").starts_with('@') && *at("/said/5/0/goes") != true => {
      let (agent, ask, text) = (word("/agent"), format!("ask{}", word("/row")), word("/said/4"));
      let person = io::stdin().is_terminal() && io::stderr().is_terminal();
      // After a cut link main gives its last rows once more, with what was shown.
      if !known.insert(format!("{agent} {ask}")) {
        return Ok(());
      }
      // Who cannot go on, also after some such answers that brought nothing new, or waits for a person has nothing to decide by himself.
      if person || !at("/said/5/0/state").is_string() && !text.contains(" cannot go on: ") {
        return Ok(answers(here, person, [&agent, &ask, &word("/said/3"), &text])?);
      }
      let after = if fault.is_empty() { String::new() } else { format!("\nThe last fault: {fault}") };
      return Err(Fault(format!("it asks a person, and nobody is there: {text}{after}")));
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
    _ => return Ok(()),
  };
  let (head, agent) = (told.get(..told.floor_char_boundary(4000)).unwrap_or_default(), word("/agent"));
  let (agent, more) = (if agent == MAIN { String::new() } else { format!("[{agent}] ") }, if head.len() < told.len() { " [...]" } else { "" });
  Ok(tell(&format!("{agent}{head}{more}"))?)
}
