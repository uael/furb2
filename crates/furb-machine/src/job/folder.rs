//! The folder of a job, for those who start it, wait for it and stop it. These files stand beside the ones of the contract:
//!
//! | File | What it says |
//! |---|---|
//! | `job.json` | The `Spec` |
//! | `lock` | Whoever holds its lock is the supervisor, so a free lock says that none lives |
//! | `claim` | A `Claim`: a supervisor began. It stands before the command starts, so a folder without it never ran anything |
//! | `alive` | Each process of the command holds its lock, so a free one says that nothing of it runs |
//! | `stop` | The job must end. It is empty |
//! | `supervisor` | What a supervisor wrote to stderr |
//! | `end` | An `Ending`: the job is over. A free `lock` with no `end` says that the supervisor was killed |

use crate::{files::replace, job::{End, How, Supervisor, Spec, output::output}};
use compio::runtime::spawn_blocking;
use puns::{Pun, num::{i32le, u32le}};
use rustix::{io::Errno, process::{Pid, Signal, kill_process}};
use std::{fs, io::{self, Write as _}, path::Path, process};

/// So many keepers of one job may be killed before its end is given up.
const SUPERVISORS: u8 = 5;

/// The first version of the file `claim`.
#[derive(Pun, Clone, Copy, Debug)]
#[repr(C)]
pub(crate) struct Claim {
  pub(crate) supervisor: u32le,
  /// The process group of the command, or 0 as long as none was written down.
  pub(crate) group: u32le,
}

/// The first version of the file `end`.
#[derive(Pun, Clone, Copy, Debug)]
#[repr(C)]
pub(crate) struct Ending {
  how: How,
  left: bool,
  code: i32le,
}

impl From<End> for Ending {
  fn from(End { how, left, code }: End) -> Self {
    Self { how, left, code: code.into() }
  }
}

pub(crate) fn make(folder: &Path, spec: &Spec, files: &[(&str, &[u8])]) -> io::Result<()> {
  if folder.exists() {
    return Ok(());
  }
  let new = folder.with_added_extension("new");
  if new.exists() {
    fs::remove_dir_all(&new)?;
  }
  fs::create_dir_all(&new)?;
  let spec = serde_json::to_vec(spec)?;
  for (name, text) in files.iter().copied().chain([("job.json", spec.as_slice())]) {
    fs::OpenOptions::new().write(true).create_new(true).open(new.join(name))?.write_all(text)?;
  }
  fs::rename(new, folder)
}

pub(crate) async fn run(folder: &Path, supervisor: &Supervisor) -> Result<End, String> {
  for _ in 0..SUPERVISORS {
    let (place, supervisor) = (folder.to_path_buf(), supervisor.clone());
    let end = spawn_blocking(move || start(&place, &supervisor).and_then(|started| watch(&place, started))).await.map_err(|why| format!("{why:?}"))?;
    if let Some(end) = end.map_err(|why| format!("{}: {why}", folder.display()))? {
      return Ok(end);
    }
  }
  Err(format!("{SUPERVISORS} keepers of it ended before it did, so a part of it may still run: {}\n{}", folder.display(), output(&folder.join("supervisor")).text))
}

pub(crate) fn stop(folder: &Path) -> io::Result<()> {
  if !folder.exists() || folder.join("end").exists() {
    return Ok(());
  }
  // The mark stands before the signal, so a supervisor that has not begun yet reads it.
  replace(&folder.join("stop"), b"")?;
  let Ok(bytes) = fs::read(folder.join("claim")) else { return Ok(()) };
  if !free(folder, "lock")? && let Ok(claim) = puns::from_bytes::<Claim>(&bytes) && let Some(supervisor) = pid(claim.supervisor.get()) {
    // A claim of a supervisor that was killed stands until the next one wrote its own, and that one reads the mark after it.
    match kill_process(supervisor, Signal::TERM) {
      Ok(()) | Err(Errno::SRCH) => {}
      Err(why) => return Err(why.into()),
    }
  }
  Ok(())
}

pub(crate) fn stop_all(jobs: &Path, supervisor: &Supervisor) -> io::Result<()> {
  if !jobs.exists() {
    return Ok(());
  }
  let folders = fs::read_dir(jobs)?.map(|one| one.map(|one| one.path())).collect::<io::Result<Vec<_>>>()?;
  for folder in &folders {
    stop(folder)?;
  }
  for folder in &folders {
    watch(folder, start(folder, supervisor)?)?;  // a supervisor that was killed gets one more, which reads the stop
  }
  Ok(())
}

/// A folder that a kill left half removed gives no end. Nothing of its job runs then, since the removal began after the end.
pub(crate) fn clear(folder: &Path, supervisor: &Supervisor) -> io::Result<()> {
  if !folder.exists() {
    return Ok(());
  }
  stop(folder)?;
  watch(folder, start(folder, supervisor)?)?;
  fs::remove_dir_all(folder)
}

/// Start a supervisor, unless one runs or the job has its end. It gets the lock as its stdin, so no moment exists at which nobody holds it.
#[expect(clippy::disallowed_methods, reason = "the supervisor is waited for by a thread of the pool, after it gave back the lock")]
fn start(folder: &Path, supervisor: &Supervisor) -> io::Result<Option<process::Child>> {
  let lock = lock(folder, "lock")?;
  match lock.try_lock() {
    Ok(()) => {}
    Err(fs::TryLockError::WouldBlock) => return Ok(None),
    Err(fs::TryLockError::Error(why)) => return Err(why),
  }
  if folder.join("end").exists() {
    return Ok(None);
  }
  let log = fs::OpenOptions::new().append(true).create(true).open(folder.join("supervisor"))?;
  process::Command::new(&supervisor.0).arg("keep").arg(folder).stdin(lock).stdout(process::Stdio::null()).stderr(log).spawn().map(Some)
}

/// Wait until nobody holds the lock, then read the end, which no supervisor that was killed has written.
fn watch(folder: &Path, started: Option<process::Child>) -> io::Result<Option<End>> {
  lock(folder, "lock")?.lock()?;
  if let Some(mut supervisor) = started {
    supervisor.wait()?;
  }
  match fs::read(folder.join("end")) {
    Ok(bytes) => {
      let end = puns::from_bytes::<Ending>(&bytes).map_err(|why| io::Error::other(format!("the file end: {why:?}")))?;
      Ok(Some(End { how: end.how, left: end.left, code: end.code.get() }))
    }
    Err(why) if why.kind() == io::ErrorKind::NotFound => Ok(None),
    Err(why) => Err(why),
  }
}

pub(crate) fn lock(folder: &Path, name: &str) -> io::Result<fs::File> {
  fs::OpenOptions::new().read(true).write(true).create(true).truncate(false).open(folder.join(name))
}

/// Whether nobody holds a lock.
pub(crate) fn free(folder: &Path, name: &str) -> io::Result<bool> {
  match lock(folder, name)?.try_lock() {
    Ok(()) => Ok(true),
    Err(fs::TryLockError::WouldBlock) => Ok(false),
    Err(fs::TryLockError::Error(why)) => Err(why),
  }
}

pub(crate) fn pid(raw: u32) -> Option<Pid> {
  i32::try_from(raw).ok().and_then(Pid::from_raw)
}
