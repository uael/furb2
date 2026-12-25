//! One session at work: its Python and its log, on one thread at a time.
//!
//! A step is all or nothing. The Python hears an event, what the engine leaves to the host within the same moment follows at once, and then the log takes all of
//! it in one commit. When that fails, the Python is thrown away with it, and the next try begins from the log.

use crate::{site::{Info, Site}, stand::Stand, view};
use furb_agent::{Sandbox, Said, Start};
use furb_log::{Entry, Fault, Log, Result, Step};
use furb_machine::{files::{Kind, digest, keep, kept}, now};
use furb_protocol::Row;
use serde_json::{Value, json};
use std::{collections::VecDeque, fs, mem};

/// The saved memory of a session, beside its log. It is a cache: without it the past is played from its begin.
const HEAP: Kind = Kind { name: "heap", version: 1 };
/// So many instructions a play takes about a second. What is worth less is not saved.
const WORTH: u64 = 1_500_000_000;

/// What came for a session.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Came {
  /// What names it for who brought it. It counts once.
  pub(crate) key: Option<String>,
  pub(crate) said: Vec<Value>,
}

impl Came {
  pub(crate) fn new(said: Value) -> Self { Self { key: None, said: if let Value::Array(said) = said { said } else { vec![said] } } }
  pub(crate) fn keyed(key: String, said: Value) -> Self { Self { key: Some(key), ..Self::new(said) } }
  fn kind(&self) -> &str { self.said.first().and_then(Value::as_str).unwrap_or_default() }
  fn text(&self, at: usize) -> &str { self.said.get(at).and_then(Value::as_str).unwrap_or_default() }
}

/// The living part of a session.
pub(crate) struct Body {
  sandbox: Sandbox,
  log: Log,
  /// The row where its memory began.
  born: i64,
  /// The instructions since the memory was saved.
  spent: u64,
  /// The time of its last event, which never goes back.
  now: f64,
}

/// What a step gives.
#[derive(Default)]
pub(crate) struct Stepped {
  pub(crate) stand: Stand,
  /// What a face draws of it.
  pub(crate) rows: Vec<Row>,
  /// The key and the row of what has its place in the log, and whether it had it before.
  pub(crate) kept: Vec<(String, i64, bool)>,
  /// The calls that others have to hear.
  pub(crate) todo: Vec<Entry>,
  /// What has no place in the log, since it could not be written.
  pub(crate) unheard: Vec<Came>,
  /// The last `commands` of its engine, when they changed or the session was opened.
  pub(crate) commands: Option<Value>,
  /// Why it cannot go on.
  pub(crate) halted: Option<String>,
}

/// Lets a session hear what came. Without a body it is opened first, and one that has no log is born.
pub(crate) fn step(site: &Site, info: &Info, body: Option<Body>, stand: Stand, came: Vec<Came>) -> (Option<Body>, Stepped) {
  let mut gives = Stepped { stand, ..Stepped::default() };
  let mut queue = VecDeque::from(came);
  match hears(site, info, body, &mut gives, &mut queue) {
    Ok(body) => (Some(body), gives),
    Err(why) => {
      gives.halted = Some(why.0);
      gives.unheard = queue.into();
      (None, gives)
    }
  }
}

fn hears(site: &Site, info: &Info, body: Option<Body>, gives: &mut Stepped, queue: &mut VecDeque<Came>) -> Result<Body> {
  let mut body = match body {
    Some(body) => body,
    None => open(site, info, gives, queue)?,
  };
  let (mut steps, mut stand, mut taken) = (Vec::<Step>::new(), gives.stand.clone(), Vec::new());
  while let Some(came) = queue.pop_front() {
    // What ended is over: a job that was stopped can still say something.
    if matches!(came.kind(), "done" | "wrote") && !furb_log::row_of(came.text(1)).is_some_and(|row| stand.open.contains_key(&row)) {
      gives.kept.extend(came.key.map(|key| (key, 0, true)));
      continue;
    }
    if let Some(key) = &came.key && let Some(old) = body.log.holds(key)? {
      gives.kept.push((key.clone(), old.row, true));
      continue;
    }
    taken.push(came.clone());
    let row = stand.row + 1;
    body.now = now().max(body.now);
    if came.kind() == "born" {
      body.sandbox = fresh(site, &body.log, &came.said)?;
      (body.born, body.spent) = (row, 0);
    }
    let heard = if matches!(came.kind(), "born" | "back") { Ok(Said { me: Value::Null, ..Said::default() }) } else { body.sandbox.step(body.now, row, &heard(&came.said)) };
    let said = match heard {
      Ok(said) => said,
      Err(why) => {
        // What held so far holds. The Python is taken from there, and hears why this event has no place.
        taken.pop();
        commit(&mut body, gives, &mut steps, &stand, &mut taken)?;
        let why = why.to_string();
        if came.key.as_deref() == Some("blamed") {
          return Err(Fault(format!("it cannot hear {}: {why}", came.kind())));
        }
        body = opened(site, info, body.log)?;
        blame(&came, &stand, &why, queue);
        continue;
      }
    };
    body.spent += body.sandbox.spent();
    let event = Entry { row, at: body.now, cause: row, key: came.key.clone().filter(|key| key != "blamed"), by: None, line: None, said: came.said };
    let calls: Vec<Entry> = (row + 1..).zip(&said.calls).map(|(n, call)| entry(n, row, body.now, call)).collect();
    let step = Step { event, calls };
    stand.hears(&step, &said);
    follows(site, info, &body, &mut stand, &step, queue)?;
    steps.push(step);
  }
  commit(&mut body, gives, &mut steps, &stand, &mut taken).inspect_err(|_| taken.drain(..).rev().for_each(|came| queue.push_front(came)))?;
  Ok(body)
}

/// An event as the agent hears it. What a reply used stands in the log alone.
fn heard(said: &[Value]) -> Value {
  let mut said = said.to_vec();
  if let [kind, name, used, ..] = said.as_mut_slice() && kind == "done" && name.as_str().is_some_and(|name| name.starts_with("reply")) {
    *used = Value::Null;
  }
  Value::Array(said)
}

/// A call as the engine says it: its kind, the program with its line, and its words.
fn entry(row: i64, cause: i64, at: f64, call: &[Value]) -> Entry {
  let by = call.get(1).and_then(Value::as_str).unwrap_or_default();
  let (by, line) = by.rsplit_once(':').and_then(|(by, line)| Some((by, Some(line.parse().ok()?)))).unwrap_or((by, None));
  Entry { row, at, cause, key: None, by: Some(by.to_owned()), line, said: call.iter().take(1).chain(call.iter().skip(2)).cloned().collect() }
}

/// Brings all steps into the log at once, and tells what came of them.
fn commit(body: &mut Body, gives: &mut Stepped, steps: &mut Vec<Step>, stand: &Stand, taken: &mut Vec<Came>) -> Result<()> {
  if steps.is_empty() {
    return Ok(());
  }
  // What reaches out must not be forgotten by a machine that goes down: its row would name something else then.
  let out = steps.iter().flat_map(|step| &step.calls).any(|call| stand.open.contains_key(&call.row) || stand.outbox.contains(&call.row));
  body.log.record(steps, &serde_json::to_string(stand)?, out || steps.iter().any(|step| step.event.key.is_some()))?;
  taken.clear();
  gives.stand = stand.clone();
  for step in mem::take(steps) {
    if let Some(key) = &step.event.key {
      gives.kept.push((key.clone(), step.event.row, false));
    }
    let log = &body.log;
    gives.rows.extend([&step.event].into_iter().chain(&step.calls).filter_map(|one| view::row(one, false, |call| log.entry(call).ok().flatten())));
    gives.commands = step.calls.iter().rfind(|call| call.kind() == "commands").and_then(|call| call.said.get(1).cloned()).or(gives.commands.take());
    gives.todo.extend(step.calls.into_iter().filter(|call| stand.outbox.contains(&call.row)));
  }
  Ok(())
}

/// What the engine leaves to the host and what needs nothing from outside, so it follows in the same moment.
fn follows(site: &Site, info: &Info, body: &Body, stand: &mut Stand, step: &Step, queue: &mut VecDeque<Came>) -> Result<()> {
  let mut next = Vec::new();
  for call in &step.calls {
    let name = call.name();
    match call.kind() {
      "run" => next.extend([Came::new(json!(["wrote", name, call.text(1)])), Came::new(json!(["done", name, null, null]))]),
      "ask" if call.text(1) == stand.name => next.push(Came::new(json!(["say", name, call.text(3), call.text(2)]))),
      "answer" if furb_log::row_of(call.text(1)).is_some_and(|row| stand.open.contains_key(&row) && call.text(1) == format!("ask{row}")) => {
        stand.outbox.remove(&call.row);
        next.push(Came::new(json!(["done", call.text(1), call.said.get(2), call.said.get(3)])));
      }
      "kit" => {
        let told = match site.kit(info, call.text(1)) {
          Ok(load) => {
            stand.kits.insert(call.text(1).to_owned());
            next.push(Came::new(json!(["set", load])));
            json!(["done", name, format!("{} is on", call.text(1)), null])
          }
          Err(why) => json!(["done", name, null, why.0]),
        };
        next.push(Came::new(told));
      }
      "write" if call.text(1).starts_with("furb://__main__/") => {
        let (path, text) = (json!(call.text(1)), json!(call.text(2)));
        next.extend([Came::new(json!(["set", format!("define({path}, {text}, names)")])), Came::new(json!(["done", name, [path, text], null]))]);
      }
      "begin" => next.extend(beginning(site, info, &body.log, stand, call.said.get(1..).unwrap_or_default())?),
      _ => {}
    }
  }
  next.into_iter().rev().for_each(|came| queue.push_front(came));
  Ok(())
}

/// What a new memory hears first, with the newest engine and kits.
fn beginning(site: &Site, info: &Info, log: &Log, stand: &Stand, state: &[Value]) -> Result<Vec<Came>> {
  let [kernel, engine] = site.texts()?;
  let born = json!(["born", log.keep(&kernel)?, log.keep(&engine)?, site.interpreter.name(), info.chance()]);
  let mut all = vec![Came::new(born), Came::new(json!(["set", format!("me.name, me.model, me.cwd = {}, {}, '.'", json!(info.name), json!(info.model))]))];
  all.extend(site.kits_on(info, &stand.kits).into_iter().map(|load| Came::new(json!(["set", load]))));
  all.push(Came::new(json!(["begin"].into_iter().map(Value::from).chain(state.iter().cloned()).collect::<Vec<_>>())));
  Ok(all)
}

/// An event that no step could hear is told, and what it was for is stopped.
fn blame(came: &Came, stand: &Stand, why: &str, queue: &mut VecDeque<Came>) {
  let program = |name: &str| furb_log::row_of(name).and_then(|row| stand.open.get(&row)).map(|open| open.by.clone());
  let (what, stops) = match came.kind() {
    "set" => ("furb could not put something in place".to_owned(), None),
    "wrote" => (format!("{} was stopped", came.text(1)), Some(came.text(1).to_owned())),
    "done" => (format!("the end of {} could not be heard", came.text(1)), Some(program(came.text(1)).unwrap_or_default())),
    kind => (format!("furb could not hear {kind}"), Some(String::new())),
  };
  queue.push_front(Came::keyed("blamed".to_owned(), json!(["say", "furb", format!("{what}: {why}")])));
  if let Some(name) = stops {
    queue.push_front(Came::keyed("blamed".to_owned(), json!(["run", format!("stop({})", json!(name))])));
  }
}

/// Opens the session, or lets it be born.
fn open(site: &Site, info: &Info, gives: &mut Stepped, queue: &mut VecDeque<Came>) -> Result<Body> {
  let folder = site.folder(&info.id);
  fs::create_dir_all(folder.join("tmp")).map_err(Fault::at(&folder))?;
  site.index()?.busy(&info.id, true)?;
  let log = Log::open(&folder.join("log"))?;
  if let Some(stands) = log.stands()? {
    gives.stand = serde_json::from_str(&stands)?;
    for row in &gives.stand.outbox {
      gives.todo.extend(log.entry(*row)?);
    }
    gives.commands = log.entry(gives.stand.commands)?.and_then(|one| one.said.get(1).cloned());
    return opened(site, info, log);
  }
  let first = beginning(site, info, &log, &gives.stand, &[])?;
  let sandbox = fresh(site, &log, &first.first().map_or_default(|born| born.said.clone()))?;
  first.into_iter().rev().for_each(|came| queue.push_front(came));
  Ok(Body { sandbox, log, born: 1, spent: 0, now: now() })
}

/// A memory that has heard nothing, of the texts that a row `born` names.
fn fresh(site: &Site, log: &Log, born: &[Value]) -> Result<Sandbox> {
  let text = |at: usize| born.get(at).and_then(Value::as_str).unwrap_or_default();
  let (kernel, engine) = (log.text(text(1))?, log.text(text(2))?);
  let snapshot = site.cache().join(format!("{}.{}", digest(format!("{kernel}\0{engine}").as_bytes()), site.interpreter.name()));
  site.interpreter.open(&Start { memory: None, snapshot: &snapshot, kernel: &kernel, engine: &engine, chance: born.get(4).and_then(Value::as_i64).unwrap_or(0) })
}

/// The Python of a log at its last row: its saved memory, then each event since, played again.
fn opened(site: &Site, info: &Info, log: Log) -> Result<Body> {
  let last = log.last()?;
  let (Some(born), events) = log.past(last)? else { return Err(Fault(format!("{} has no begin", log.path().display()))) };
  let heap = site.folder(&info.id).join("heap");
  let by = site.interpreter.name();
  // A memory that somebody else spoiled, or of a moment that is no more in the past, counts for nothing.
  let saved = kept(&heap, HEAP).ok().flatten().and_then(|file| {
    let mut words = file.note().split(' ');
    let (of, row): (i64, i64) = (words.next()?.parse().ok()?, words.next()?.parse().ok()?);
    (words.next() == Some(by) && of == born.row && events.iter().any(|one| one.row == row)).then_some((row, file))
  });
  let from = saved.as_ref().map_or(0, |(row, _)| *row);
  let mut body = Body { sandbox: match &saved {
    Some((_, memory)) => site.interpreter.open(&Start { memory: Some(memory), snapshot: &heap, kernel: "", engine: "", chance: born.said.get(4).and_then(Value::as_i64).unwrap_or(0) })?,
    None => fresh(site, &log, &born.said)?,
  }, log, born: born.row, spent: 0, now: now() };
  for event in events.into_iter().filter(|one| one.row > from && one.kind() != "back") {
    let (row, kinds) = (event.row, body.log.calls(event.row)?);
    let said = body.sandbox.step(event.at, row, &heard(&event.said)).map_err(|why| Fault(format!("row {row} of its past does not play: {why}")))?;
    if !said.calls.iter().map(|call| call.first().and_then(Value::as_str).unwrap_or_default()).eq(kinds.iter().map(String::as_str)) {
      return Err(Fault(format!("row {row} of its past plays otherwise than it was")));
    }
    body.spent += body.sandbox.spent();
    body.now = event.at.max(body.now);
  }
  Ok(body)
}

/// Lets the living part go. Its memory is saved when to play it again would take long.
pub(crate) fn rest(site: &Site, info: &Info, body: Body, stand: &Stand) -> Result<()> {
  if body.spent > WORTH {
    let note = format!("{} {} {}", body.born, body.log.past(stand.row)?.1.last().map_or(0, |one| one.row), site.interpreter.name());
    let heap = site.folder(&info.id).join("heap");
    keep(&heap, HEAP, &note, body.sandbox.memory()).map_err(Fault::at(&heap))?;
  }
  drop(body);
  site.index()?.rests(info, stand)
}
