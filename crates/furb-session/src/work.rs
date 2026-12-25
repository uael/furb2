//! work: what an agent waits for or computes. Each piece is a future of the loop, and what blocks runs on another thread.
use crate::{crash, disk::note, Fault, Result, build, call, far, look};
use compio::runtime::spawn_blocking;
use foldhash::quality::FixedState;
use furb_agent::{Interpreter, Sandbox, Start, Stopped};
use furb_log::{Damage, Log, Memory, PAGE, Past, Spare, Step};
use furb_machine::{files::{self, Basis, Change, FRONT, Got, Kept, Outcome}, job::{self, End, How, Output, Spec}, now};
use memmap2::MmapMut;
use rustix::param::page_size;
use serde_json::{Value, json, value::RawValue};
use std::{cell::Cell, fs, hash::{BuildHasher as _, Hasher as _}, io, iter, os::unix::fs::FileExt as _, path::{Path, PathBuf}, rc::Rc};

/// What an agent waits for.
pub(crate) enum Task {
  Open(Box<Snapshot>),
  Step { sandbox: Box<Sandbox>, step: Step },
  /// Find what changed in the memory since these prints, for a save. The agent lends its memory for that long.
  Copy { sandbox: Box<Sandbox>, prints: Vec<u64>, row: i64, at: f64, by: String },
  /// What changed in the memory since the last save, for the file beside this log.
  Save { log: PathBuf, memory: Memory },
  Lay { call: String, folder: PathBuf, made: Made, work: Work },
  Job { call: String, folder: PathBuf, work: Work },
  /// What holds up the thread that does it, and gives the end of a call.
  Apart { call: String, work: Box<dyn FnOnce() -> Outcome<Got> + Send> },
  /// A line for an agent of another session.
  Far { call: String, session: String, line: Value, way: far::Way },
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
}

/// The end of a [`Task`], with all that it took along.
pub(crate) enum Done {
  Opened(Result<Opened>),
  Stepped { sandbox: Box<Sandbox>, step: Step, said: Result<(), Stopped> },
  /// The sandbox again, with the prints of its pages now and what a save writes. With an error it is lost.
  Copied(Outcome<(Box<Sandbox>, Vec<u64>, Memory)>),
  Saved(Outcome<()>),
  Laid { call: String, got: Outcome<()>, work: Work },
  Ended { call: String, got: Outcome<Got> },
  /// The last line that came of one for another session.
  Told { call: String, line: Value },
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
  /// How far the play of the past is, for its agent to tell.
  pub(crate) plays: Plays,
}

/// How far a play is, in hundredths, and 0 while there is nothing to tell.
#[expect(clippy::disallowed_types, reason = "the play writes it and its agent reads it meanwhile, both on the thread of the loop")]
pub(crate) type Plays = Rc<Cell<usize>>;

/// A sandbox at its last event, the prints of the pages that stand on the disk, when its next timer is due, and how many events no saved
/// memory held.
pub(crate) type Opened = (Box<Sandbox>, Vec<u64>, Option<f64>, u64);

/// Makes a text on the thread that lays it: the history of a reply comes from the log, whose pages can be cold.
pub(crate) type Lays = Box<dyn FnOnce() -> Outcome<Vec<u8>> + Send>;

/// The folder of a job that does not stand yet.
pub(crate) struct Made {
  pub(crate) spec: Spec,
  /// The file that its program reads.
  pub(crate) file: (&'static str, Lays),
  /// The folder for what is temporary, which a command of the agent gets as TMPDIR, and that of its session as `FURB_SESSION`.
  pub(crate) scratch: Option<PathBuf>,
}

/// A mark of a page, by which a save finds those that changed. The hash of std took nine tenths of the time of a save with 50 agents at work.
fn print(page: &[u8]) -> u64 {
  let mut print = FixedState::with_seed(0).build_hasher();
  print.write(page);
  print.finish()
}

/// The pages of a memory after this step that differ from those of `before`, with the prints of all. `before` is of what this memory held since its
/// file was mapped, so only what was written since is read.
fn copied(whole: &[u8], before: &[u64], (row, at): (i64, f64), by: String) -> io::Result<(Vec<u64>, Memory)> {
  let own = files::written(whole, PAGE).into_iter().zip(before.iter().map(Some).chain(iter::repeat(None)));
  let new: Vec<u64> = whole.chunks(PAGE).zip(own).map(|(page, own)| if let (false, Some(old)) = own { *old } else { print(page) }).collect();
  let places = whole_pages(&new, before, page_size().div_ceil(PAGE));
  // No `Vec`: macOS counts a large buffer that was freed as the process's own for good, 145 MB of them after 20 agents.
  let mut bytes = MmapMut::map_anon(places.len() * PAGE)?;
  for (page, to) in places.iter().filter_map(|at| whole.chunks(PAGE).nth(*at)).zip(bytes.chunks_mut(PAGE)) {
    to.copy_from_slice(page);
  }
  let sum = sum(&new);
  Ok((new, Memory { row, at, by, size: whole.len(), sum, places, bytes }))
}

/// The places where the prints differ, with each other place of the same `part`, a page of the machine. A write of less than one reads the rest
/// from the disk first, 16 KB for each 4 KB on macOS.
fn whole_pages(new: &[u64], before: &[u64], part: usize) -> Vec<usize> {
  (0..new.len()).filter(|at| (at - at % part..).take(part).any(|at| before.get(at) != new.get(at))).collect()
}

/// The [`print`] of each page of a memory that stands in a file.
fn printed(file: &Kept) -> io::Result<Vec<u64>> {
  let (mut own, mut part) = (Vec::with_capacity(file.size().div_ceil(PAGE)), vec![0; PAGE << 8]);
  for at in (0..file.size()).step_by(part.len()) {
    part.truncate(file.size().saturating_sub(at));
    file.file().read_exact_at(&mut part, (FRONT + at) as u64)?;
    own.extend(part.chunks(PAGE).map(print));
  }
  Ok(own)
}

pub(crate) fn ended(value: Value) -> Got {
  Got { value, seen: Vec::new() }
}

/// What tells whether a page changed: how this std hashes, and one number for all pages of a memory.
fn sum(prints: &[u64]) -> [u64; 2] {
  [[1].as_slice(), prints].map(|all| {
    let mut one = FixedState::with_seed(0).build_hasher();
    for print in all {
      one.write_u64(*print);
    }
    one.finish()
  })
}

/// Whether a file with this note held the pages of these prints when it was saved. One of an older furb, or of another std, says nothing of them.
fn holds(note: &str, prints: &[u64]) -> Option<bool> {
  let [by, own] = sum(prints).map(|sum| format!("{sum:x}"));
  let (was, all) = note.split(' ').nth(3)?.split_once('.')?;
  (was == by).then_some(all == own)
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
    Task::Copy { sandbox, prints, row, at, by } => Done::Copied(apart(move || {
      let (prints, memory) = copied(sandbox.memory(), &prints, (row, at), by).map_err(|why| why.to_string())?;
      Ok((sandbox, prints, memory))
    }).await),
    Task::Save { log, memory } => Done::Saved(apart(move || memory.save(&log).map_err(|why| why.to_string())).await),
    Task::Lay { call, folder, made, work } => {
      let got = apart(move || {
        let Made { mut spec, file: (name, text), scratch } = made;
        if let Some(scratch) = scratch {
          fs::create_dir_all(&scratch).map_err(|why| format!("{}: {why}", scratch.display()))?;
          spec.env.push(("TMPDIR".to_owned(), scratch.display().to_string()));
          spec.env.extend(scratch.ancestors().nth(2).map(|session| ("FURB_SESSION".to_owned(), session.display().to_string())));
        }
        // The same ask would only meet it again, so the people are asked at once.
        if work == Work::Reply && let Some(why) = look::lacks(&spec.program) {
          return Err(why);
        }
        spec.env.extend(build::path().map(|path| ("PATH".to_owned(), path)));
        job::make(&folder, &spec, &[(name, &text()?)]).map_err(|why| format!("{}: {why}", folder.display()))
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
    Task::Far { call, session, line, way } => Done::Told { line: far::says(&session, &line, way).await, call },
    Task::Plan { call, real, new, basis, was } => {
      let planned = apart(move || {
        if let Some((path, before, after, mark)) = was && files::stands(&path, before.as_deref(), &after, &mark)? {
          return Ok(Err(Got { value: json!({"before": before}), seen: vec![(path.display().to_string(), after)] }));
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

/// What the disk holds of an agent: its saved memory with the prints of its pages, and the events since.
type Stood = (Option<(Kept, Vec<u64>)>, Vec<Past>);

/// Finds that, or the whole past when the memory cannot be used. It reads all of that memory, which can have hundreds of MB, so another thread than
/// that of the session does it. The sandbox maps the same file and finds it read: else each page waits for the disk on the loop, and each key with it.
fn stood(log: &Path, by: &str, before: Option<i64>) -> Outcome<Stood> {
  let load = |by| Memory::load(log, by, before).map_err(|why| why.to_string());
  let (saved, past) = load(by)?;
  let Some(file) = saved else { return Ok((None, past)) };
  match printed(&file) {
    Ok(own) if holds(file.note(), &own) != Some(false) => Ok((Some((file, own)), past)),
    got => {
      let why = got.err().map_or_else(|| "damaged".to_owned(), |why| format!("not to be read ({why})"));
      note(&format!("the memory that is saved beside {} is {why}, so its agent plays all of its past again", log.display()));
      // No interpreter has this name, so the log alone counts.
      Ok((None, load("")?.1))
    }
  }
}

/// A sandbox from its saved memory, brought to its last event. Each call of the past must come out as the log holds it.
pub(crate) async fn opened(from: Snapshot) -> Result<Opened> {
  let Snapshot { base, life, interpreter, log, before, saves, plays } = from;
  let mut clock = life.clock.filter(|_| before.is_none());
  let by = interpreter.name().to_owned();
  let (saved, past) = apart({
    let log = log.clone();
    move || stood(&log, &by, before)
  }).await.map_err(Fault)?;
  let memory = saved.as_ref().map(|(file, _)| file);
  let mut sandbox = Box::new(interpreter.open(&Start { memory, snapshot: &base, texts: &life.texts, chance: life.chance }).await?);
  let mut own = saved.map_or_else(Vec::new, |(_, own)| own);
  // A save takes the pages that differ from the file, and each one when that file is not surely this memory.
  if saves {
    own.clear();
  }
  let (mut played, began, all) = (0, now(), past.len());
  for (n, event) in past.into_iter().enumerate() {
    plays.set(if now() - began >= 1.0 { (n * 100 / all).max(1) } else { 0 });
    let stuck = |what| Fault(format!("row {0} of its past {what}. /back {0} goes on from before it, and what came since is set aside", event.row));
    sandbox.step(event.at, event.row, event.said.as_bytes()).await.map_err(|why| stuck(format!("does not run again: {why:?}")))?;
    let said = sandbox.said().map_err(|why| Fault(format!("{why:?}")))?;
    let calls: Vec<&RawValue> = serde_json::from_str(said.calls.get())?;
    if !calls.iter().map(|call| call.get()).eq(event.calls.iter().map(String::as_str)) {
      let now: Vec<&str> = calls.iter().map(|call| call.get()).collect();
      return Err(stuck(format!("gives other calls now: [{}] and not [{}]", now.join(", "), event.calls.join(", "))));
    }
    clock = said.clock;
    played += sandbox.spent();
  }
  // A moment of before is no place to save: the agent goes on from it only by its next event.
  Ok((sandbox, own, clock, if before.is_none() { played } else { 0 }))
}

/// Why a program gave nothing, by what it wrote to stderr. A line that begins with `note: ` is for who repairs the program: it stays in the file and is no reason.
fn reason(err: &str) -> Option<String> {
  let why: Vec<&str> = err.lines().filter(|line| !line.starts_with("note: ")).collect();
  Some(why.join("\n")).filter(|why| !why.trim().is_empty())
}

/// What the program that asks a model told, once it ended well. One whose supervisor was killed has no exit code, and its answer may still stand whole.
fn answered(folder: &Path, end: End) -> Outcome<Value> {
  if end.how == How::Stopped {
    return furb_protocol::spent(&fs::read_to_string(folder.join("out")).unwrap_or_default()).ok_or_else(|| "it was stopped".to_owned());
  }
  if end.how != How::Lost && (end.how != How::Ended || end.code.get() != 0) {
    return Err(reason(&job::output(&folder.join("err")).text).unwrap_or_else(|| format!("the program that asks the model ended with code {} and gave no reason", end.code.get())));
  }
  furb_protocol::replied(&fs::read_to_string(folder.join("out")).map_err(|why| why.to_string())?)
}

async fn worked(folder: PathBuf, work: Work) -> Outcome<Got> {
  let supervisor = build::supervisor()?;
  let end = job::run(&folder, &supervisor).await?;
  apart(move || {
    // Its own program set this limit, so it may go on, with the code by which the command `timeout` says the same.
    let code = if end.how == How::Late { 124 } else { end.code.get() };
    if work == Work::Reply {
      return answered(&folder, end).map(ended);
    }
    let place = folder.join("out");
    let Output { text: mut out, cut } = job::output(&place);
    // What furb says of a command stands beside its output, which a program can read as data.
    let left = end.left.then_some("a part of it still runs after its end");
    if let Some(told) = left && !matches!(end.how, How::Ended | How::Failed | How::Late) {
      out.extend(["\n[", told, "]"]);
    }
    match end.how {
      How::Ended | How::Failed | How::Late if let Some(told) = left => Ok(ended(json!([code, out, if cut { place } else { PathBuf::new() }, told]))),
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

#[cfg(test)]
mod tests {
  use super::*;
  use compio::runtime::Runtime;
  use furb_machine::files::digest;
  use std::{env, process};

  /// One part of a page of the machine is never written alone, and a page where nothing changed is not written.
  #[test]
  fn a_save_writes_whole_pages_of_the_machine() {
    let before = [0; 12];
    let mut new = before.to_vec();
    new[6] = 1;
    assert_eq!(whole_pages(&new, &before, 4), [4, 5, 6, 7]);
    assert_eq!(whole_pages(&new, &before, 1), [6]);
    new.extend([0, 0]);
    assert_eq!(whole_pages(&new, &before, 4), [4, 5, 6, 7, 12, 13], "a memory that grew ends within a page");
  }

  /// Who goes back deletes a file only when the end of its write says that nothing stood there, and after a kill nothing else tells it.
  #[test]
  fn a_write_that_stood_before_a_kill_says_what_it_replaced() {
    let path = env::temp_dir().join(format!("furb-{}-planned", process::id()));
    files::replace(&path, b"new").unwrap();
    for before in [None, Some(digest(b"old"))] {
      let new: call::Write = serde_json::from_str(r#"["write", null, "p", "new", ".", null]"#).unwrap();
      let was = Some((path.clone(), before.clone(), digest(b"new"), "one".to_owned()));
      let done = Runtime::new().unwrap().block_on(run(Task::Plan { call: "write1".to_owned(), real: path.clone(), new, basis: Basis::Seen(before.clone()), was }));
      let Done::Ended { got: Ok(got), .. } = done else { panic!("the text stands, so the write has ended") };
      assert_eq!(got.value, json!({"before": before}));
    }
    fs::remove_file(&path).unwrap();
  }
}
