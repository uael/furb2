//! work: what an agent waits for or computes. Each piece is a future of the loop, and what blocks runs on another thread.
use crate::{crash, disk::note, Fault, Result, build, call, look};
use compio::runtime::spawn_blocking;
use foldhash::quality::FixedState;
use furb_agent::{Interpreter, Sandbox, Start, Stopped};
use furb_log::{Damage, Log, Memory, PAGE, Spare, Step};
use furb_machine::{files::{self, Basis, Change, Got, Outcome}, job::{self, End, How, Output, Spec}};
use serde_json::{Value, json, value::RawValue};
use std::{fs, hash::{BuildHasher as _, Hasher as _}, path::{Path, PathBuf}, rc::Rc};

/// What an agent waits for.
pub(crate) enum Task {
  Open(Box<Snapshot>),
  Step { sandbox: Box<Sandbox>, step: Step },
  /// What changed in the memory since the last save, for the file beside this log.
  Save { log: PathBuf, memory: Memory },
  Lay { call: String, folder: PathBuf, made: Made, work: Work },
  Job { call: String, folder: PathBuf, work: Work },
  /// What holds up the thread that does it, and gives the end of a call.
  Apart { call: String, work: Box<dyn FnOnce() -> Outcome<Got> + Send> },
  Plan { call: String, real: PathBuf, new: call::Write, basis: Basis, was: Option<(PathBuf, Option<String>, String, String)> },
  Spare(Spare),
  /// The folders of jobs whose end the log holds leave the disk.
  Clear(Vec<PathBuf>),
}

/// What a job is for, which says how its end is read.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum Work {
  Command,
  Reply,
  /// A process of furb itself, which tells one line of JSON. Its folder goes with its end.
  Trial,
}

/// The end of a [`Task`], with all that it took along.
pub(crate) enum Done {
  Opened(Result<Opened>),
  Stepped { sandbox: Box<Sandbox>, step: Step, said: Result<(), Stopped> },
  /// With the room that it took, until its owner has that again.
  Saved { got: Outcome<()>, bytes: Option<Vec<u8>> },
  Laid { call: String, got: Outcome<()>, work: Work },
  Ended { call: String, got: Outcome<Got> },
  Planned { call: String, change: Change },
  /// A spare was read whole, with what is wrong in the log that it came from.
  Spared(Outcome<Option<Damage>>),
  Cleared,
}

/// What a sandbox opens from: the memory beside its log over the snapshot that its texts gave, and the events since.
pub(crate) struct Snapshot {
  pub(crate) base: PathBuf,
  pub(crate) life: furb_log::Life,
  pub(crate) interpreter: Rc<Interpreter>,
  pub(crate) log: PathBuf,
  /// The row of the event before which it opens, or none for the last moment.
  pub(crate) before: Option<i64>,
  /// Whether a save is on its way, so that soon another memory stands there than the one that it opens from.
  pub(crate) saves: bool,
}

/// A sandbox at its last event, the prints of the pages that stand on the disk, when its next timer is due, and how many events no saved
/// memory held.
pub(crate) type Opened = (Box<Sandbox>, Vec<u64>, Option<f64>, u32);

/// The folder of a job that does not stand yet.
pub(crate) struct Made {
  pub(crate) spec: Spec,
  pub(crate) files: Vec<(&'static str, Vec<u8>)>,
  /// The folder for what is temporary, which a command of the agent gets as TMPDIR.
  pub(crate) scratch: Option<PathBuf>,
}

/// A mark of each page, by which a save finds those that changed.
pub(crate) fn prints(memory: &[u8]) -> Vec<u64> {
  // The thread that serves the session reads the whole memory here, and the hash of std took nine tenths of it with 50 agents at work.
  let state = FixedState::with_seed(0);
  memory.chunks(PAGE).map(|page| {
    let mut print = state.build_hasher();
    print.write(page);
    print.finish()
  }).collect()
}

pub(crate) fn ended(value: Value) -> Got {
  Got { value, seen: Vec::new() }
}

/// What tells whether a page changed: how this std hashes, and one number for all pages of a memory.
pub(crate) fn sum(prints: &[u64]) -> [u64; 2] {
  [[1].as_slice(), prints].map(|all| {
    let mut one = FixedState::with_seed(0).build_hasher();
    for print in all {
      one.write_u64(*print);
    }
    one.finish()
  })
}

/// Whether a file with this note held other pages when it was saved. One of an older furb, or of another std, says nothing of them.
fn damaged(note: &str, prints: &[u64]) -> bool {
  let [by, own] = sum(prints).map(|sum| format!("{sum:x}"));
  note.split(' ').nth(3).and_then(|told| told.split_once('.')).is_some_and(|(was, all)| was == by && all != own)
}

/// Run on another thread what blocks.
pub(crate) async fn apart<T: Send + 'static>(work: impl FnOnce() -> Outcome<T> + Send + 'static) -> Outcome<T> {
  spawn_blocking(work).await.unwrap_or_else(|why| Err(format!("furb itself failed: {why:?}")))
}

pub(crate) async fn run(task: Task) -> Done {
  match task {
    Task::Open(from) => Done::Opened(opened(*from).await),
    Task::Step { mut sandbox, step } => {
      let said = sandbox.step(step.at, step.row, step.event.said.as_bytes()).await;
      Done::Stepped { sandbox, step, said }
    }
    Task::Save { log, memory } => {
      let (got, bytes) = apart(move || Ok((memory.save(&log).map_err(|why| why.to_string()), memory.bytes))).await.unwrap_or_else(|why| (Err(why), Vec::new()));
      Done::Saved { got, bytes: Some(bytes) }
    }
    Task::Lay { call, folder, made, work } => {
      let got = apart(move || {
        let Made { mut spec, files, scratch } = made;
        if let Some(scratch) = scratch {
          fs::create_dir_all(&scratch).map_err(|why| format!("{}: {why}", scratch.display()))?;
          spec.env.push(("TMPDIR".to_owned(), scratch.display().to_string()));
        }
        // The same ask would only meet it again, so the people are asked at once.
        if work == Work::Reply && let Some(why) = look::lacks(&spec.program) {
          return Err(why);
        }
        spec.env.extend(build::path().map(|path| ("PATH".to_owned(), path)));
        let files: Vec<(&str, &[u8])> = files.iter().map(|(name, text)| (*name, text.as_slice())).collect();
        job::make(&folder, &spec, &files).map_err(|why| format!("{}: {why}", folder.display()))
      }).await;
      Done::Laid { call, got, work }
    }
    Task::Spare(spare) => Done::Spared(apart(move || Log::prove(&spare).map_err(|why| why.to_string())).await),
    Task::Clear(old) => {
      let stays = |folder: &PathBuf| job::clear(folder).err().map(|why| format!("{} stays until the next look: {why}", folder.display()));
      if let Err(why) = apart(move || old.iter().filter_map(stays).reduce(|all, one| format!("{all}\n{one}")).map_or(Ok(()), Err)).await {
        note(&why);
      }
      Done::Cleared
    }
    Task::Job { call, folder, work } => Done::Ended { got: worked(folder, work).await, call },
    Task::Apart { call, work } => Done::Ended { call, got: apart(work).await },
    Task::Plan { call, real, new, basis, was } => {
      let planned = apart(move || {
        if let Some((path, before, after, mark)) = was && files::stands(&path, before.as_deref(), &after, &mark)? {
          return Ok(Err(Got { value: json!(true), seen: vec![(path.display().to_string(), after)] }));
        }
        files::plan(real, &new.path, new.text, &basis).map(Ok)
      }).await;
      match planned {
        Ok(Ok(change)) => Done::Planned { call, change },
        Ok(Err(got)) => Done::Ended { call, got: Ok(got) },
        Err(why) => Done::Ended { call, got: Err(why) },
      }
    }
  }
}

/// A sandbox from its saved memory, brought to its last event. Each call of the past must come out as the log holds it.
pub(crate) async fn opened(from: Snapshot) -> Result<Opened> {
  let Snapshot { base, life, interpreter, log, before, saves } = from;
  let mut clock = life.clock.filter(|_| before.is_none());
  let by = interpreter.name().to_owned();
  let load = |by: String| {
    let log = log.clone();
    apart(move || Memory::load(&log, &by, before).map_err(|why| why.to_string()))
  };
  let (saved, mut past) = load(by).await.map_err(Fault)?;
  let mut sandbox = Box::new(interpreter.open(&Start { memory: saved.as_ref(), snapshot: &base, texts: &life.texts, chance: life.chance }).await?);
  let mut own = if saved.is_some() { prints(sandbox.memory()) } else { Vec::new() };
  if saved.is_some_and(|file| damaged(file.note(), &own)) {
    note(&format!("the memory that is saved beside {} is damaged, so its agent plays all of its past again", log.display()));
    // No interpreter has this name, so the log alone counts.
    past = load(String::new()).await.map_err(Fault)?.1;
    sandbox = Box::new(interpreter.open(&Start { memory: None, snapshot: &base, texts: &life.texts, chance: life.chance }).await?);
    own.clear();
  }
  // A save takes the pages that differ from the file, and each one when that file is not surely this memory.
  if saves {
    own.clear();
  }
  // A moment of before is no place to save: the agent goes on from it only by its next event.
  let played = if before.is_none() { u32::try_from(past.len()).unwrap_or(u32::MAX) } else { 0 };
  for event in past {
    let stuck = |what| Fault(format!("row {0} of its past {what}. /back {0} goes on from before it, and what came since is set aside", event.row));
    sandbox.step(event.at, event.row, event.said.as_bytes()).await.map_err(|why| stuck(format!("does not run again: {why:?}")))?;
    let said = sandbox.said().map_err(|why| Fault(format!("{why:?}")))?;
    let calls: Vec<&RawValue> = serde_json::from_str(said.calls.get())?;
    if !calls.iter().map(|call| call.get()).eq(event.calls.iter().map(String::as_str)) {
      let now: Vec<&str> = calls.iter().map(|call| call.get()).collect();
      return Err(stuck(format!("gives other calls now: [{}] and not [{}]", now.join(", "), event.calls.join(", "))));
    }
    clock = said.clock;
  }
  Ok((sandbox, own, clock, played))
}

/// Why a program gave nothing, by what it wrote to stderr. A line that begins with `note: ` is for who repairs the program: it stays in the file and is no reason.
fn reason(err: &str) -> Option<String> {
  let why: Vec<&str> = err.lines().filter(|line| !line.starts_with("note: ")).collect();
  Some(why.join("\n")).filter(|why| !why.trim().is_empty())
}

/// What a program of furb or of a kit told, once it ended well. One whose supervisor was killed has no exit code, and its answer may still stand whole.
fn answered(folder: &Path, work: Work, end: End) -> Outcome<Value> {
  if end.how == How::Stopped {
    let spent = if work == Work::Reply { furb_protocol::spent(&fs::read_to_string(folder.join("out")).unwrap_or_default()) } else { None };
    return spent.ok_or_else(|| "it was stopped".to_owned());
  }
  if end.how != How::Lost && (end.how != How::Ended || end.code.get() != 0) {
    let what = if work == Work::Reply { "the program that asks the model" } else { "it" };
    let err = job::output(&folder.join("err")).text;
    let far = || err.lines().rev().find_map(|line| line.strip_prefix("note: ")).filter(|_| work == Work::Trial).map(str::to_owned);
    return Err(match reason(&err) {
      Some(why) if end.how == How::Late => [Some(why), far()].into_iter().flatten().collect::<Vec<_>>().join("\n"),
      why => why.or_else(far).unwrap_or_else(|| format!("{what} ended with code {} and gave no reason", end.code.get())),
    });
  }
  let out = fs::read_to_string(folder.join("out")).map_err(|why| why.to_string())?;
  if work == Work::Reply { furb_protocol::replied(&out) } else { serde_json::from_str(&out).map_err(|why| why.to_string()) }
}

async fn worked(folder: PathBuf, work: Work) -> Outcome<Got> {
  let supervisor = build::supervisor()?;
  let end = job::run(&folder, &supervisor).await?;
  apart(move || {
    // Its own program set this limit, so it may go on, with the code by which the command `timeout` says the same.
    let code = if end.how == How::Late { 124 } else { end.code.get() };
    if work != Work::Command {
      let got = answered(&folder, work, end);
      if work == Work::Trial {
        job::remove(&folder, &supervisor).map_err(|why| format!("{}: {why}", folder.display()))?;
      }
      return got.map(ended);
    }
    let place = folder.join("out");
    let Output { text: mut out, cut } = job::output(&place);
    if end.left {
      out.push_str("\n[a part of it still runs after its end]");
    }
    match end.how {
      How::Ended | How::Failed | How::Late if cut => Ok(ended(json!([code, out, place]))),
      How::Ended | How::Failed | How::Late => Ok(ended(json!([code, out]))),
      How::Full => Err(format!("it was ended, since it wrote more than 1 GB or left the disk with no room. Let it write less, or to a file. It began with:\n{out}")),
      How::Memory => Err(format!("it was ended for the memory that it held, as its last line says. Let it do less at once, or in parts. A person can raise the setting `memory`. It wrote:\n{out}")),
      How::Lost if let Some(ago) = crash::cut(&folder) => Err(format!("the machine went down while it ran, so it was cut and runs no more. It began {} ago. Look what of it was done before you run it again. {} It wrote:\n{out}", crash::span(ago), crash::held(&folder))),
      How::Lost => Err(format!("the process that kept it was killed from outside, so nobody has its exit code. It may have been cut, or never have begun. It runs no more. It wrote:\n{out}")),
      How::Stopped => Err(format!("it was stopped. It wrote:\n{out}")),
    }
  }).await
}
