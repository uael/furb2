//! The folder of a job, for those who start it, wait for it and stop it. These files stand beside the ones of the contract:
//!
//! | File | What it says |
//! |---|---|
//! | `job.json` | The `Spec` |
//! | `lock` | Whoever holds its lock is the supervisor, so a free lock says that none lives |
//! | `claim` | A supervisor began: its id, and then that of the command. A folder without this file never ran anything |
//! | `alive` | Each process of the command holds its lock, so a free one says that nothing of it runs |
//! | `stop` | The job must end. It is empty |
//! | `supervisor` | What a supervisor wrote to stderr |
//! | `end` | An `End`: the job is over. A free `lock` with no `end` says that the supervisor was killed |

use crate::{files::replace, held, job::{End, Supervisor, Spec, output::output}};
use compio::runtime::spawn_blocking;
use rustix::{io::Errno, process::{Pid, Signal, kill_process}};
use std::{fs::{self, File}, io::{self, Write as _}, os::unix::fs::FileExt as _, path::Path, process};

/// So many supervisors of one job may be killed before its end is given up.
const SUPERVISORS: u8 = 5;

/// Where a claim holds the id of the supervisor, and where that of the command, which leads the process group of all that it starts.
pub(crate) const SUPERVISOR: u64 = 0;
pub(crate) const GROUP: u64 = 4;

/// An id out of a claim, or nothing as long as it was not written.
pub(crate) fn pid(claim: &File, at: u64) -> Option<Pid> {
  let mut bytes = [0; 4];
  claim.read_exact_at(&mut bytes, at).ok()?;
  Pid::from_raw(i32::from_le_bytes(bytes))
}

pub(crate) fn open(folder: &Path, name: &str) -> io::Result<File> {
  fs::OpenOptions::new().append(true).create(true).open(folder.join(name))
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
    let end = spawn_blocking(move || waited(&place, &supervisor)).await.map_err(|why| format!("{why:?}"))?;
    if let Some(end) = end.map_err(|why| format!("{}: {why}", folder.display()))? {
      return Ok(end);
    }
  }
  let said = output(&folder.join("supervisor")).text;
  Err(format!("{SUPERVISORS} supervisors of it ended before it did, so a part of it may still run: {}\n{said}", folder.display()))
}

pub(crate) fn stop(folder: &Path) -> io::Result<()> {
  if !folder.exists() || folder.join("end").exists() {
    return Ok(());
  }
  // The mark stands before the signal, so a supervisor that has not begun yet reads it.
  replace(&folder.join("stop"), b"")?;
  let Ok(claim) = File::open(folder.join("claim")) else { return Ok(()) };
  // A claim of a supervisor that was killed stands until the next one wrote its own, and that one reads the mark after it.
  if held(&folder.join("lock"))?.is_none() && let Some(supervisor) = pid(&claim, SUPERVISOR) {
    match kill_process(supervisor, Signal::TERM) {
      Ok(()) | Err(Errno::SRCH) => {}
      Err(why) => return Err(why.into()),
    }
  }
  Ok(())
}

pub(crate) fn clear(folder: &Path) -> io::Result<()> {
  // Both locks are held until the folder is gone, so no supervisor begins in it meanwhile.
  let (lock, alive) = (held(&folder.join("lock"))?, held(&folder.join("alive"))?);
  if lock.is_some() && alive.is_some() { fs::remove_dir_all(folder) } else { Ok(()) }
}

pub(crate) fn stop_all(jobs: &Path, supervisor: &Supervisor) -> io::Result<()> {
  if !jobs.exists() {
    return Ok(());
  }
  let at = |folder: &Path, why: &io::Error| io::Error::new(why.kind(), format!("{}: {why}", folder.display()));
  let folders = fs::read_dir(jobs)?.map(|one| one.map(|one| one.path())).collect::<io::Result<Vec<_>>>()?;
  let (mut asked, mut got) = (Vec::with_capacity(folders.len()), Ok(()));
  for folder in folders {
    match stop(&folder) {
      Ok(()) => asked.push(folder),
      // It runs on, so nobody waits for it here.
      Err(why) => got = got.and(Err(at(&folder, &why))),
    }
  }
  for folder in asked {
    // A job whose supervisor was killed gets one more, which reads the stop.
    got = got.and(waited(&folder, supervisor).map(drop).map_err(|why| at(&folder, &why)));
  }
  got
}

/// A folder that a kill left half removed gives no end. Nothing of its job runs then, since the removal began after the end.
pub(crate) fn remove(folder: &Path, supervisor: &Supervisor) -> io::Result<()> {
  if !folder.exists() {
    return Ok(());
  }
  stop(folder)?;
  waited(folder, supervisor)?;
  fs::remove_dir_all(folder)
}

/// Starts a supervisor, unless one runs or the job is over, and waits until none runs. It gives nothing when that one was killed.
#[expect(clippy::disallowed_methods, reason = "this waits for the supervisor on a thread of the pool, after it gave back the lock")]
fn waited(folder: &Path, supervisor: &Supervisor) -> io::Result<Option<End>> {
  let mut own = None;
  if let Some(lock) = held(&folder.join("lock"))? && !folder.join("end").exists() {
    let log = open(folder, "supervisor")?;
    // It gets the lock as its stdin, so no moment exists at which nobody holds it.
    own = Some(process::Command::new(&supervisor.0).arg("keep").arg(folder).stdin(lock).stdout(process::Stdio::null()).stderr(log).spawn()?);
  }
  open(folder, "lock")?.lock()?;
  if let Some(mut own) = own {
    own.wait()?;
  }
  match fs::read(folder.join("end")) {
    Ok(bytes) => Ok(Some(*puns::from_bytes::<End>(&bytes).map_err(|why| io::Error::other(format!("the file end: {why:?}")))?)),
    Err(why) if why.kind() == io::ErrorKind::NotFound => Ok(None),
    Err(why) => Err(why),
  }
}
