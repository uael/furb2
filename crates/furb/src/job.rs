//! job: a command, or the program of a kit, which outlives the daemon. A job is a folder, and a keeper of its own runs it: this same
//! program, started as `furb keep <folder>`. The keeper holds the lock of the folder as long as it lives, claims the job before it starts
//! the command, and puts the end into its place whole. So whoever gets the lock knows all: a folder with no claim never ran, and a claim
//! with no end says that its keeper was killed. Another keeper then takes its place, with the same limit and the same stop: each process
//! of the command holds the file `alive`, so that keeper knows whether something still runs, and it starts nothing again.
use crate::files::replace;
use compio::{process::{Child, Command}, runtime::spawn_blocking, signal::unix, time::{sleep, timeout}};
use futures_util::{FutureExt as _, poll, select_biased};
use puns::{Pun, num::{i32le, u32le}};
use rustix::{io::{Errno, FdFlags, fcntl_setfd}, process::{Pid, Signal, getpgid, getsid, kill_process, kill_process_group, setsid, test_kill_process_group}};
use serde::{Deserialize, Serialize};
use std::{env, fs, future::pending, io::{self, Read as _, Seek as _, SeekFrom, Write as _}, os::unix::{fs::FileExt as _, process::ExitStatusExt as _}, path::{Path, PathBuf}, pin::pin, process, time::Duration};

const TERM: i32 = 15;
/// What a command gets to end itself after it was told to.
const GRACE: Duration = Duration::from_secs(2);
/// How often a keeper looks at a command that is no child of its own.
const LOOK: Duration = Duration::from_millis(50);
/// So many keepers of one job may be killed before its end is given up.
const KEEPERS: u8 = 5;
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
  /// It ended after its keeper was killed, so nobody has its exit code.
  Lost = 4,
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

fn lock(folder: &Path, name: &str) -> io::Result<fs::File> {
  fs::OpenOptions::new().read(true).write(true).create(true).truncate(false).open(folder.join(name))
}

/// Whether nobody holds a lock.
fn free(folder: &Path, name: &str) -> io::Result<bool> {
  match lock(folder, name)?.try_lock() {
    Ok(()) => Ok(true),
    Err(fs::TryLockError::WouldBlock) => Ok(false),
    Err(fs::TryLockError::Error(why)) => Err(why),
  }
}

/// Start a keeper, unless one runs or the job has its end. It gets the lock as its stdin, so no moment exists at which nobody holds it.
#[expect(clippy::disallowed_methods, reason = "the keeper is waited for by a thread of the pool, after it gave back the lock")]
fn start(folder: &Path) -> io::Result<Option<process::Child>> {
  let lock = lock(folder, "lock")?;
  match lock.try_lock() {
    Ok(()) => {}
    Err(fs::TryLockError::WouldBlock) => return Ok(None),
    Err(fs::TryLockError::Error(why)) => return Err(why),
  }
  if folder.join("end").exists() {
    return Ok(None);
  }
  let log = fs::OpenOptions::new().append(true).create(true).open(folder.join("keeper"))?;
  process::Command::new(env::current_exe()?).arg("keep").arg(folder).stdin(lock).stdout(process::Stdio::null()).stderr(log).spawn().map(Some)
}

/// Wait until nobody holds the lock, then read the end, which no keeper that was killed has written.
fn watch(folder: &Path, keeper: Option<process::Child>) -> io::Result<Option<End>> {
  lock(folder, "lock")?.lock()?;
  if let Some(mut keeper) = keeper {
    keeper.wait()?;
  }
  match fs::read(folder.join("end")) {
    Ok(bytes) => puns::from_bytes::<End>(&bytes).map(|end| Some(*end)).map_err(|why| io::Error::other(format!("the file end: {why:?}"))),
    Err(why) if why.kind() == io::ErrorKind::NotFound => Ok(None),
    Err(why) => Err(why),
  }
}

/// Run a job to its end, whoever started it.
pub(crate) async fn end(folder: PathBuf) -> Result<End, String> {
  for _ in 0..KEEPERS {
    let place = folder.clone();
    let end = spawn_blocking(move || start(&place).and_then(|keeper| watch(&place, keeper))).await.map_err(|why| format!("{why:?}"))?;
    if let Some(end) = end.map_err(|why| format!("{}: {why}", folder.display()))? {
      return Ok(end);
    }
  }
  Err(format!("{KEEPERS} keepers of it ended before it did, so a part of it may still run: {}\n{}", folder.display(), output(&folder.join("keeper"))))
}

/// Tell a job to end. The mark stands before the signal, so a keeper that has not begun yet reads it.
pub(crate) fn stop(folder: &Path) -> io::Result<()> {
  if !folder.exists() || folder.join("end").exists() {
    return Ok(());
  }
  replace(&folder.join("stop"), b"")?;
  let Ok(bytes) = fs::read(folder.join("claim")) else { return Ok(()) };
  if !free(folder, "lock")? && let Ok(claim) = puns::from_bytes::<Claim>(&bytes) && let Some(keeper) = pid(claim.keeper.get()) {
    // A claim of a keeper that was killed stands until the next one wrote its own, and that one reads the mark after it.
    match kill_process(keeper, Signal::TERM) {
      Ok(()) | Err(Errno::SRCH) => {}
      Err(why) => return Err(why.into()),
    }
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
    watch(folder, start(folder)?)?;  // a keeper that was killed gets one more, which reads the stop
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

/// The keeper itself: the whole life of one process. A claim that stands already is that of a keeper that was killed.
pub(crate) async fn keep(folder: &Path) -> io::Result<()> {
  setsid()?;
  let mut told = pin!(unix::signal(TERM).fuse());
  if poll!(told.as_mut()).is_ready() {
    return Err(io::Error::other("no signal can be heard"));
  }
  let old = fs::read(folder.join("claim")).ok();
  let was = old.as_ref().and_then(|bytes| puns::from_bytes::<Claim>(bytes).ok());
  let group = match was.map(|was| (was.group.get(), pid(was.keeper.get()))) {
    Some((0, Some(keeper))) => led(keeper).await?.map_or(0, |group| group.as_raw_nonzero().get().unsigned_abs()),
    Some((group, _)) => group,
    None => 0,
  };
  let claim = fs::OpenOptions::new().write(true).create(true).truncate(false).open(folder.join("claim"))?;
  let mut said = Claim { keeper: process::id().into(), group: group.into() };
  claim.write_all_at(puns::as_bytes(&said), 0)?;
  let spec: Spec = serde_json::from_slice(&fs::read(folder.join("job.json"))?)?;
  let out = fs::OpenOptions::new().append(true).create(true).open(folder.join("out"))?;
  let stopped = folder.join("stop").exists();
  let told = async { if stopped { Ok(()) } else { told.await } };
  let end = if old.is_some() {
    adopted(folder, &spec, pid(group), told).await?
  } else if stopped {
    End { how: How::Stopped, left: false, code: 0.into() }
  } else {
    let alive = lock(folder, "alive")?;
    alive.lock()?;
    fcntl_setfd(&alive, FdFlags::empty())?;
    match spawned(folder, &spec, &out) {
      Err(why) => {
        writeln!(&out, "{}: {why}", spec.program.first().map_or("", String::as_str))?;
        End { how: How::Failed, left: false, code: 127.into() }
      }
      Ok(child) => {
        said.group = child.id().into();
        claim.write_all_at(puns::as_bytes(&said), 0)?;
        let group = pid(child.id()).ok_or_else(|| io::Error::other("a command with no id"))?;
        let (how, status) = bounded(Some(group), spec.timeout, told, child.wait()).await?;
        End { how, left: test_kill_process_group(group).is_ok(), code: status.code().unwrap_or_else(|| 128 + status.signal().unwrap_or(0)).into() }
      }
    }
  };
  replace(&folder.join("end"), puns::as_bytes(&end))
}

/// The group of the command that a keeper began and was killed before it wrote that down. A keeper leads a session with nothing in it but
/// what it began, and no process gets its id while one of them lives.
async fn led(keeper: Pid) -> io::Result<Option<Pid>> {
  let mut list = Command::new("ps");
  let Ok(_) = list.args(["-A", "-o", "pid="]).stdout(process::Stdio::piped());
  let listed = list.output().await?;
  if !listed.status.success() {
    return Err(io::Error::other("ps lists no process, so the command of a keeper that was killed is not found"));
  }
  let all = String::from_utf8_lossy(&listed.stdout);
  let own = all.split_whitespace().filter_map(|one| pid(one.parse().ok()?)).filter(|one| getsid(Some(*one)) == Ok(keeper));
  // A command that is only being started stands in the group of its keeper for a moment, and leads its own after that.
  Ok(own.filter_map(|one| getpgid(Some(one)).ok().map(|group| if group == keeper { one } else { group })).min_by_key(|group| group.as_raw_nonzero()))
}

/// Bring a command to its end whose keeper was killed. With no group nothing of it can be told to end, and its own end is awaited.
async fn adopted(folder: &Path, spec: &Spec, group: Option<Pid>, told: impl Future<Output = io::Result<()>>) -> io::Result<End> {
  let ran = lock(folder, "alive")?.metadata()?.modified()?.elapsed().unwrap_or_default().as_secs_f64();
  let limit = group.and(spec.timeout).map(|most| most - ran);
  let told = async { if group.is_some() { told.await } else { pending().await } };
  let (how, ()) = bounded(group, limit, told, async {
    while !free(folder, "alive")? && group.is_none_or(|group| getpgid(Some(group)) == Ok(group)) {
      sleep(LOOK).await;
    }
    Ok(())
  }).await?;
  Ok(End { how: if how == How::Ended { How::Lost } else { how }, left: !free(folder, "alive")?, code: 0.into() })
}

/// Wait for the end of a command, and bring it about once it is told to end or runs past its limit.
async fn bounded<T>(group: Option<Pid>, limit: Option<f64>, told: impl Future<Output = io::Result<()>>, wait: impl Future<Output = io::Result<T>>) -> io::Result<(How, T)> {
  let (mut wait, mut told) = (pin!(wait.fuse()), pin!(told.fuse()));
  let mut late = pin!(async { if let Some(most) = limit { sleep(Duration::from_secs_f64(most.clamp(0.0, 1e9))).await } else { pending().await } }.fuse());
  let how = select_biased! {
    got = wait => return Ok((How::Ended, got?)),
    () = late => How::Late,
    heard = told => {
      heard?;
      How::Stopped
    }
  };
  signalled(group, Signal::TERM)?;
  let ended = timeout(GRACE, wait.as_mut()).await;
  signalled(group, Signal::KILL)?;
  Ok((how, if let Ok(got) = ended { got? } else { wait.await? }))
}

/// Signal what lives of a group. That nothing lives is no fault.
fn signalled(group: Option<Pid>, signal: Signal) -> io::Result<()> {
  match group.map_or(Ok(()), |group| kill_process_group(group, signal)) {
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
