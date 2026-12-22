//! job: a command, or the program of a kit, which outlives the daemon. A job is a folder, and a keeper of its own runs it: this same
//! program, started as `furb keep <folder>`. The keeper holds the lock of the folder as long as it lives, claims the job in one step
//! before it starts the command, and puts the end into its place whole. So whoever gets the lock knows all: an end says how it went,
//! a claim with no end says that it was cut, and a folder with neither never ran.
use crate::files::replace;
use compio::{process::{Child, Command}, runtime::spawn_blocking, signal::unix, time::{sleep, timeout}};
use futures_util::{FutureExt as _, poll, select_biased};
use puns::{Pun, num::{i32le, u32le}};
use rustix::{io::Errno, process::{Pid, Signal, kill_process, kill_process_group, setsid, test_kill_process_group}};
use serde::{Deserialize, Serialize};
use std::{env, fs, future::pending, io::{self, Read as _, Seek as _, SeekFrom, Write as _}, os::unix::{fs::FileExt as _, process::ExitStatusExt as _}, path::{Path, PathBuf}, pin::pin, process, time::Duration};

const TERM: i32 = 15;
/// What a command gets to end itself after it was told to.
const GRACE: Duration = Duration::from_secs(2);
/// More of an output than this enters no mind.
const MOST: u64 = 1 << 20;

#[derive(Debug, Serialize, Deserialize)]
pub(crate) struct Spec {
  pub(crate) program: Vec<String>,
  pub(crate) cwd: PathBuf,
  pub(crate) env: Vec<(String, String)>,
  pub(crate) timeout: Option<f64>,
  /// Whether what it writes to stderr stands in a file of its own.
  pub(crate) apart: bool,
}

#[derive(Pun, Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub(crate) enum How {
  Ended = 0,
  Late = 1,
  Stopped = 2,
  Failed = 3,
}

/// The first version of the file `end`.
#[derive(Pun, Clone, Copy, Debug)]
#[repr(C)]
pub(crate) struct End {
  pub(crate) how: How,
  /// Whether something of the job still ran after its command had ended.
  pub(crate) left: bool,
  pub(crate) code: i32le,
}

/// The first version of the file `claim`.
#[derive(Pun, Clone, Copy, Debug)]
#[repr(C)]
struct Claim {
  keeper: u32le,
  group: u32le,
}

enum Fate {
  Never,
  Ended(End),
  Cut,
}

/// Make the folder of a job whole, or leave the one that stands.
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

fn lock(folder: &Path) -> io::Result<fs::File> {
  fs::OpenOptions::new().read(true).write(true).create(true).truncate(false).open(folder.join("lock"))
}

/// Start the keeper, unless one runs or ran. It gets the lock as its stdin, so no moment exists at which nobody holds it.
#[expect(clippy::disallowed_methods, reason = "the keeper is waited for by a thread of the pool, after it gave back the lock")]
fn start(folder: &Path) -> io::Result<Option<process::Child>> {
  let lock = lock(folder)?;
  match lock.try_lock() {
    Ok(()) => {}
    Err(fs::TryLockError::WouldBlock) => return Ok(None),
    Err(fs::TryLockError::Error(why)) => return Err(why),
  }
  if folder.join("claim").exists() {
    return Ok(None);
  }
  let log = fs::OpenOptions::new().append(true).create(true).open(folder.join("keeper"))?;
  process::Command::new(env::current_exe()?).arg("keep").arg(folder).stdin(lock).stdout(process::Stdio::null()).stderr(log).spawn().map(Some)
}

/// Wait until nobody holds the lock, then read what became of the job.
fn watch(folder: &Path, keeper: Option<process::Child>) -> io::Result<Fate> {
  lock(folder)?.lock()?;
  if let Some(mut keeper) = keeper {
    keeper.wait()?;
  }
  match fs::read(folder.join("end")) {
    Ok(bytes) => puns::from_bytes::<End>(&bytes).map(|end| Fate::Ended(*end)).map_err(|why| io::Error::other(format!("the file end: {why:?}"))),
    Err(why) if why.kind() == io::ErrorKind::NotFound => Ok(if folder.join("claim").exists() { Fate::Cut } else { Fate::Never }),
    Err(why) => Err(why),
  }
}

/// Run a job to its end, whoever started it.
pub(crate) async fn end(folder: PathBuf) -> Result<End, String> {
  for _ in 0..3 {
    let place = folder.clone();
    let fate = spawn_blocking(move || start(&place).and_then(|keeper| watch(&place, keeper))).await.map_err(|why| format!("{why:?}"))?;
    match fate.map_err(|why| format!("{}: {why}", folder.display()))? {
      Fate::Ended(end) => return Ok(end),
      Fate::Cut => return Err("it was cut from outside while it ran, so a part of it may be done".to_owned()),
      Fate::Never => {}
    }
  }
  Err(format!("its keeper does not start: {}", output(&folder.join("keeper"))))
}

/// Tell a job to end. The mark stands before the signal, so a keeper that has not begun yet reads it.
pub(crate) fn stop(folder: &Path) -> io::Result<()> {
  if !folder.exists() || folder.join("end").exists() {
    return Ok(());
  }
  replace(&folder.join("stop"), b"")?;
  let Ok(bytes) = fs::read(folder.join("claim")) else { return Ok(()) };
  let held = matches!(lock(folder)?.try_lock(), Err(fs::TryLockError::WouldBlock));
  if held && let Ok(claim) = puns::from_bytes::<Claim>(&bytes) && let Some(keeper) = pid(claim.keeper.get()) {
    kill_process(keeper, Signal::TERM)?;
  }
  Ok(())
}

/// Tell each job under a folder to end, and wait until nothing of one runs. What a command left behind when it ended is no job.
pub(crate) fn quit(jobs: &Path) -> io::Result<()> {
  if !jobs.exists() {
    return Ok(());
  }
  let folders = fs::read_dir(jobs)?.map(|one| one.map(|one| one.path())).collect::<io::Result<Vec<_>>>()?;
  for folder in &folders {
    stop(folder)?;
  }
  for folder in &folders {
    lock(folder)?.lock()?;
  }
  Ok(())
}

/// What a job wrote. A long text gives its start, its end and its place.
pub(crate) fn output(path: &Path) -> String {
  let read = || -> io::Result<String> {
    let mut file = fs::File::open(path)?;
    let size = file.metadata()?.len();
    let mut bytes = Vec::new();
    if size <= MOST {
      file.read_to_end(&mut bytes)?;
      return Ok(String::from_utf8_lossy(&bytes).into_owned());
    }
    (&file).take(MOST / 2).read_to_end(&mut bytes)?;
    write!(bytes, "\n[{} bytes left out: all of it stands in {}]\n", size - MOST, path.display())?;
    file.seek(SeekFrom::Start(size - MOST / 2))?;
    file.take(MOST / 2).read_to_end(&mut bytes)?;
    Ok(String::from_utf8_lossy(&bytes).into_owned())
  };
  read().unwrap_or_else(|why| format!("[{}: {why}]", path.display()))
}

/// What a job wrote after a place, up to its last whole character, with the place after that.
pub(crate) fn more(path: &Path, from: u64) -> Option<(String, u64)> {
  let mut bytes = vec![0; 64 << 10];
  let size = fs::File::open(path).ok()?.read_at(&mut bytes, from).ok()?;
  bytes.truncate(size);
  if let Err(why) = str::from_utf8(&bytes) && why.error_len().is_none() {
    bytes.truncate(why.valid_up_to());
  }
  let upto = from + u64::try_from(bytes.len()).ok()?;
  (upto > from).then(|| (String::from_utf8_lossy(&bytes).into_owned(), upto))
}

fn pid(raw: u32) -> Option<Pid> {
  i32::try_from(raw).ok().and_then(Pid::from_raw)
}

/// The keeper itself: the whole life of one process.
pub(crate) async fn keep(folder: &Path) -> io::Result<()> {
  setsid()?;
  let mut told = pin!(unix::signal(TERM).fuse());
  if poll!(told.as_mut()).is_ready() {
    return Err(io::Error::other("no signal can be heard"));
  }
  let claim = fs::OpenOptions::new().write(true).create_new(true).open(folder.join("claim"))?;
  let mut said = Claim { keeper: process::id().into(), group: 0.into() };
  claim.write_all_at(puns::as_bytes(&said), 0)?;
  let spec: Spec = serde_json::from_slice(&fs::read(folder.join("job.json"))?)?;
  let out = fs::OpenOptions::new().append(true).create(true).open(folder.join("out"))?;
  let end = if folder.join("stop").exists() {
    End { how: How::Stopped, left: false, code: 0.into() }
  } else {
    match spawned(folder, &spec, &out) {
      Err(why) => {
        writeln!(&out, "{}: {why}", spec.program.first().map_or("", String::as_str))?;
        End { how: How::Failed, left: false, code: 127.into() }
      }
      Ok(child) => {
        said.group = child.id().into();
        claim.write_all_at(puns::as_bytes(&said), 0)?;
        let group = pid(child.id()).ok_or_else(|| io::Error::other("a command with no id"))?;
        let mut wait = pin!(child.wait().fuse());
        let mut late = pin!(async { if let Some(most) = spec.timeout { sleep(Duration::from_secs_f64(most.clamp(0.0, 1e9))).await } else { pending().await } }.fuse());
        let (how, status) = select_biased! {
          status = wait => (How::Ended, Some(status?)),
          () = late => (How::Late, None),
          _ = told => (How::Stopped, None),
        };
        let status = if let Some(status) = status { status } else {
          signalled(group, Signal::TERM)?;
          let ended = timeout(GRACE, wait.as_mut()).await;
          signalled(group, Signal::KILL)?;
          if let Ok(status) = ended { status? } else { wait.await? }
        };
        let left = test_kill_process_group(group).is_ok();
        End { how, left, code: status.code().unwrap_or_else(|| 128 + status.signal().unwrap_or(0)).into() }
      }
    }
  };
  replace(&folder.join("end"), puns::as_bytes(&end))
}

/// Signal what lives of a group. That nothing lives is no fault.
fn signalled(group: Pid, signal: Signal) -> io::Result<()> {
  match kill_process_group(group, signal) {
    Ok(()) | Err(Errno::SRCH | Errno::PERM) => Ok(()),
    Err(why) => Err(why.into()),
  }
}

fn spawned(folder: &Path, spec: &Spec, out: &fs::File) -> io::Result<Child> {
  let [program, words @ ..] = spec.program.as_slice() else { return Err(io::Error::other("no program is named")) };
  let mut command = Command::new(program);
  command.args(words).current_dir(&spec.cwd).envs(spec.env.iter().map(|(k, v)| (k, v))).process_group(0);
  let said = if spec.apart { fs::OpenOptions::new().append(true).create(true).open(folder.join("err"))? } else { out.try_clone()? };
  let given = fs::File::open(folder.join("stdin"));
  let Ok(_) = command.stdin(given.map_or_else(|_| process::Stdio::null(), process::Stdio::from));
  let Ok(_) = command.stdout(out.try_clone()?);
  let Ok(_) = command.stderr(said);
  command.spawn()
}
