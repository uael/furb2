//! crash: what a machine that went down has cut, and what people read of a start that repaired something. A kill of furb alone cuts nothing.
use crate::session::Session;
use furb_log::kind;
use furb_machine::{job::peak, now};
use rustix::time::{ClockId, clock_gettime};
use serde_json::Value;
use std::{fs, path::Path, time::{Duration, UNIX_EPOCH}};

/// The clock that runs since the machine started, also while it sleeps.
const UP: ClockId = cfg_select! {
  target_os = "linux" => { ClockId::Boottime }
  _ => { ClockId::Monotonic }
};
/// So many commands that were cut are named to people.
const NAMED: usize = 6;

/// How long ago the job of this folder was made, when the machine went down since. Its file `claim` is no sign: who takes a job over writes it anew.
pub(crate) fn cut(folder: &Path) -> Option<f64> { before(&folder.join("job.json")) }

/// How long ago this file was written, when the machine went down since.
pub(crate) fn before(path: &Path) -> Option<f64> {
  let began = fs::metadata(path).ok()?.modified().ok()?.duration_since(UNIX_EPOCH).ok()?.as_secs_f64();
  let (up, ago) = (Duration::try_from(clock_gettime(UP)).ok()?.as_secs_f64(), now() - began);
  (ago > up).then_some(ago)
}

/// Whether a command that was cut can be what brought the machine down, in words for the agent that ran it.
pub(crate) fn held(folder: &Path) -> String {
  match peak(folder) {
    Some(most) => format!("It held up to {:.1} GB of the {:.1} GB of memory of this machine. When that is much, it can be what brought the machine down: then run it in smaller parts, and not beside another such one.", most.held, most.machine),
    None => "Nobody saw it hold more than 0.3 GB of memory, so its memory is hardly what brought the machine down.".to_owned(),
  }
}

/// So many seconds, in words.
pub(crate) fn span(seconds: f64) -> String {
  let minutes = Duration::try_from_secs_f64(seconds).unwrap_or_default().as_secs() / 60;
  match (minutes / 60, minutes % 60) {
    (0, 0) => "less than a minute".to_owned(),
    (0, minutes) => format!("{minutes} min"),
    (hours, minutes) => format!("{hours} h {minutes} min"),
  }
}

/// What people read of an agent whose log was `lost`: from what it goes on, what they said since, and where the lost one stands.
fn lost_of(session: &Session, lost: &str) -> String {
  let (log, name) = (session.log.path(), &session.name);
  let words = fs::read_to_string(log.with_file_name("words.jsonl")).unwrap_or_default();
  let new = |one: &Value| one.get("key").and_then(Value::as_str).is_some_and(|key| matches!(session.log.place(key, |_, _| ()), Ok(None)));
  let speaks = |one: &Value| matches!(one.pointer("/said/0").and_then(Value::as_str), Some("ask" | "message"));
  // The newest stand at the end, and the copy holds each one from some place back.
  let after = words.lines().rev().filter_map(|line| serde_json::from_str(line).ok()).take_while(new).filter(speaks).count();
  let from = if session.row == 0 { "begins anew, since no copy of it can be read".to_owned() } else { format!("goes on from a copy of {} ago", span(now() - session.at)) };
  format!("The log of {name} was damaged or gone, and {name} {from}. Messages of people that came after it, which {name} reads first: {after}. What stood in its place is {} now.", log.with_file_name(lost).display())
}

/// What people read once of a start, with what tells it from any other one: which commands the machine cut as it went down, and which logs came
/// back from a copy. Nothing when all goes on.
pub(crate) fn told<'a>(agents: impl Iterator<Item = &'a Session>) -> Option<(String, String)> {
  let (mut marks, mut last, mut cuts, mut back) = (Vec::new(), 0.0_f64, Vec::new(), Vec::new());
  for session in agents {
    last = last.max(session.at);
    if let Some(lost) = session.lost_log() {
      marks.push(format!("{} {lost}", session.id));
      back.push(lost_of(session, lost));
    }
    for (call, said) in session.open.iter().filter(|(call, said)| kind(said) == "bash" && session.job(call).join("claim").exists() && !session.job(call).join("end").exists() && cut(&session.job(call)).is_some()) {
      let words: Vec<Value> = serde_json::from_str(said).unwrap_or_default();
      // One that no ask made is of a kit, which does its work again by itself.
      let Some([_, Value::String(_), Value::String(command)]) = words.first_chunk() else { continue };
      marks.push(format!("{} {call}", session.id));
      cuts.push(format!("{call} of {} (`{}`)", session.name, command.trim_start().lines().next().unwrap_or_default().chars().take(50).collect::<String>()));
    }
  }
  let more = cuts.len().saturating_sub(NAMED);
  let mut text = Vec::new();
  if !cuts.is_empty() {
    let count = cuts.len();
    cuts.truncate(NAMED);
    let more = if more > 0 { format!(", and {more} more") } else { String::new() };
    text.push(format!("The machine went down, and this session with it, for {}. That cut what ran as a command, {count} in all: {}{more}. Each agent reads which of its own were cut, and all else goes on.", span(now() - last), cuts.join(", ")));
  }
  text.append(&mut back);
  (!text.is_empty()).then(|| (marks.join(" "), text.join(" ")))
}
