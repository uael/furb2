//! work: what an agent waits for or computes. Each piece is a future of the loop, and what blocks runs on another thread.
use crate::{Fault, Result, build, call, look};
use compio::runtime::spawn_blocking;
use furb_agent::{Interpreter, Sandbox, Start, Stopped};
use furb_config::{Config, Shipped, Wish};
use furb_log::{PAGE, Pages, Past, Step};
use furb_machine::{files::{self, Basis, Change, Got, Outcome, Places, Wanted}, job::{self, End, How, Output, Spec}};
use serde_json::{Value, json, value::RawValue};
use std::{fs, hash::{DefaultHasher, Hasher as _}, path::{Path, PathBuf}, rc::Rc, sync::Arc};

/// What an agent waits for.
pub(crate) enum Task {
  Open(Box<Snapshot>),
  Step { sandbox: Box<Sandbox>, step: Step },
  Lay { call: String, folder: PathBuf, made: Made, work: Work },
  Job { call: String, folder: PathBuf, work: Work },
  Read { call: String, places: Arc<Places>, path: String, cwd: String },
  Files { call: String, places: Arc<Places>, wanted: Wanted },
  Plan { call: String, real: PathBuf, new: call::Write, basis: Basis, was: Option<(PathBuf, Option<String>, String)> },
  Make { call: String, change: Change },
  Set { call: String, config: Arc<Config>, shipped: Shipped, places: Arc<Places>, wish: Wish },
  Cost { call: String, told: String, config: Arc<Config>, places: Arc<Places>, model: String },
}

/// What a job is for, which says how its end is read.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum Work {
  Command,
  Reply,
  /// A process of furb itself, which tells one line of JSON. Its folder goes with its end.
  Trial,
}

/// What ended.
pub(crate) enum Done {
  Opened(Result<Opened>),
  Stepped { sandbox: Box<Sandbox>, step: Step, said: Result<(), Stopped> },
  Laid { call: String, got: Outcome<()>, work: Work },
  Ended { call: String, got: Outcome<Got> },
  Planned { call: String, change: Change },
}

/// What a sandbox opens from: its saved pages over the snapshot that its texts gave, and the events since.
pub(crate) struct Snapshot {
  pub(crate) base: PathBuf,
  pub(crate) texts: String,
  pub(crate) interpreter: Rc<Interpreter>,
  pub(crate) pages: Pages,
  pub(crate) size: usize,
  /// When the next timer in these pages is due.
  pub(crate) clock: Option<f64>,
  pub(crate) chance: i64,
  pub(crate) past: Vec<Past>,
}

/// A sandbox at its last event.
pub(crate) struct Opened {
  pub(crate) sandbox: Box<Sandbox>,
  pub(crate) prints: Vec<u64>,
  pub(crate) clock: Option<f64>,
}

/// The folder of a job that does not stand yet.
pub(crate) struct Made {
  pub(crate) spec: Spec,
  pub(crate) files: Vec<(&'static str, Vec<u8>)>,
  /// The folder for what is temporary, which a command of the agent gets as TMPDIR.
  pub(crate) scratch: Option<PathBuf>,
}

/// A mark of each page, by which a save finds those that changed.
pub(crate) fn prints(memory: &[u8]) -> Vec<u64> {
  memory.chunks(PAGE).map(|page| {
    let mut print = DefaultHasher::new();
    print.write(page);
    print.finish()
  }).collect()
}

fn ended(value: Value) -> Got {
  Got { value, seen: Vec::new() }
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
    Task::Lay { call, folder, made, work } => {
      let got = apart(move || {
        let Made { mut spec, files, scratch } = made;
        if let Some(scratch) = scratch {
          fs::create_dir_all(&scratch).map_err(|why| format!("{}: {why}", scratch.display()))?;
          spec.env.push(("TMPDIR".to_owned(), scratch.display().to_string()));
        }
        let files: Vec<(&str, &[u8])> = files.iter().map(|(name, text)| (*name, text.as_slice())).collect();
        job::make(&folder, &spec, &files).map_err(|why| format!("{}: {why}", folder.display()))
      }).await;
      Done::Laid { call, got, work }
    }
    Task::Job { call, folder, work } => Done::Ended { got: worked(folder, work).await, call },
    Task::Read { call, places, path, cwd } => Done::Ended { call, got: apart(move || files::read(&places, &path, &cwd)).await },
    Task::Files { call, places, wanted } => Done::Ended { call, got: apart(move || Ok(files::find(&places, &wanted))).await },
    Task::Plan { call, real, new, basis, was } => {
      let planned = apart(move || {
        if let Some((path, before, after)) = was && files::stands(&path, before.as_deref(), &after)? {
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
    Task::Make { call, change } => Done::Ended { call, got: apart(move || change.make()).await },
    Task::Set { call, config, shipped, places, wish } => Done::Ended { call, got: apart(move || config.set(&shipped, &places, &wish).map(|told| ended(json!(told)))).await },
    Task::Cost { call, told, config, places, model } => Done::Ended { call, got: apart(move || Ok(ended(json!(format!("{told}\n{}", look::who(&places, &config, &model)).trim_end())))).await },
  }
}

/// A sandbox from its saved pages, brought to its last event. Each call of the past must come out as the log holds it.
pub(crate) async fn opened(from: Snapshot) -> Result<Opened> {
  let Snapshot { base, texts, interpreter, pages, size, mut clock, chance, past } = from;
  let mut sandbox = Box::new(interpreter.open(&Start { snapshot: &base, texts: &texts, size, chance }).await?);
  for (at, page) in pages.at.iter().zip(pages.data.chunks(PAGE)) {
    sandbox.put(at * PAGE, page)?;
  }
  drop(pages);
  let prints = prints(sandbox.memory());
  for event in past {
    let stuck = |what| Fault::Refused(format!("row {0} of its past {what}. /back {0} goes on from before it, and what came since is set aside", event.row));
    sandbox.step(event.at, event.row, event.said.as_bytes()).await.map_err(|why| stuck(format!("does not run again: {why:?}")))?;
    let said = sandbox.said().map_err(|why| Fault::Refused(format!("{why:?}")))?;
    let calls: Vec<&RawValue> = serde_json::from_str(said.calls.get())?;
    if !calls.iter().map(|call| call.get()).eq(event.calls.iter().map(String::as_str)) {
      let now: Vec<&str> = calls.iter().map(|call| call.get()).collect();
      return Err(stuck(format!("gives other calls now: [{}] and not [{}]", now.join(", "), event.calls.join(", "))));
    }
    clock = said.clock;
  }
  Ok(Opened { sandbox, prints, clock })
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
    let why = reason(&job::output(&folder.join("err")).text).unwrap_or_else(|| format!("{what} ended with code {} and gave no reason", end.code.get()));
    return Err(if end.how == How::Late { format!("it ran longer than its limit and was ended. {why}") } else { why });
  }
  let out = fs::read_to_string(folder.join("out")).map_err(|why| why.to_string())?;
  if work == Work::Reply { furb_protocol::replied(&out) } else { serde_json::from_str(&out).map_err(|why| why.to_string()) }
}

async fn worked(folder: PathBuf, work: Work) -> Outcome<Got> {
  let supervisor = build::supervisor()?;
  let end = job::run(&folder, &supervisor).await?;
  apart(move || {
    let code = end.code.get();
    if work != Work::Command {
      let got = answered(&folder, work, end);
      if work == Work::Trial {
        job::remove(&folder, &supervisor).map_err(|why| format!("{}: {why}", folder.display()))?;
      }
      return got.map(ended);
    }
    let place = folder.join("out");
    let Output { text: out, cut } = job::output(&place);
    let more = if end.left { "\n[a part of it still runs after its end]" } else { "" };
    match end.how {
      How::Ended | How::Failed if cut => Ok(ended(json!([code, out + more, place]))),
      How::Ended | How::Failed => Ok(ended(json!([code, out + more]))),
      How::Full => Err(format!("it was ended, since it wrote more than 1 GB or left the disk with no room. Let it write less, or to a file. It began with:\n{out}")),
      How::Lost => Err(format!("the process that kept it was killed from outside, so nobody has its exit code. It may have been cut, or never have begun. It runs no more. It wrote:\n{out}{more}")),
      How::Late => Err(format!("it ran longer than its limit and was ended. It wrote:\n{out}")),
      How::Stopped => Err(format!("it was stopped. It wrote:\n{out}")),
    }
  }).await
}
