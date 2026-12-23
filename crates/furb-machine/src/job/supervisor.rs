//! The supervisor: the whole life of the process that runs one command and writes down how it ended.

use crate::{files::{replace, room}, held, job::{End, How, Spec, folder::{GROUP, SUPERVISOR, open, pid}}};
use compio::{process::{Child, Command}, signal::unix, time::{sleep, timeout}};
use futures_util::{FutureExt as _, future::FusedFuture, poll, select_biased};
use rustix::{io::{Errno, FdFlags, fcntl_setfd}, process::{Signal, getpgid, kill_process_group, setsid, test_kill_process_group}};
use std::{fs::{self, File}, future::pending, io::{self, Write as _}, os::unix::{fs::{FileExt as _, MetadataExt as _}, process::ExitStatusExt as _}};
use std::{path::Path, pin::pin, process, time::Duration};

const TERM: i32 = 15;
/// What a command gets to end itself after it was told to.
const GRACE: Duration = Duration::from_secs(2);
/// How often a supervisor looks at a command that is no child of its own.
const LOOK: Duration = Duration::from_millis(50);
/// How often it looks at the folder of its job and at what the command wrote there.
const WATCH: Duration = Duration::from_millis(250);
/// More than this no command may write to its output.
const MOST: u64 = 1 << 30;
/// With less room than this on the disk, a command that wrote more than `KEPT` is what fills it.
const ROOM: u64 = 128 << 20;
const KEPT: u64 = 16 << 20;

/// A claim that stands already is that of a supervisor that was killed.
pub(crate) async fn keep(folder: &Path) -> io::Result<()> {
  setsid()?;
  let mut told = pin!(unix::signal(TERM).fuse());
  if poll!(told.as_mut()).is_ready() {
    return Err(io::Error::other("no signal can be heard"));
  }
  let began = folder.join("claim").exists();
  let claim = fs::OpenOptions::new().read(true).write(true).create(true).truncate(false).open(folder.join("claim"))?;
  roomy(|| claim.write_all_at(&process::id().to_le_bytes(), SUPERVISOR)).await?;
  let spec: Spec = serde_json::from_slice(&fs::read(folder.join("job.json"))?)?;
  let told = harmed(folder, &claim, told);
  let end = if began {
    adopted(folder, &claim, &spec, told).await?
  } else if folder.join("stop").exists() {
    End { how: How::Stopped, left: false, code: 0.into() }
  } else {
    let (alive, mut out) = (open(folder, "alive")?, open(folder, "out")?);
    alive.lock()?;
    fcntl_setfd(&alive, FdFlags::empty())?;
    match spawned(folder, &spec, &out, claim.try_clone()?) {
      Err(why) => {
        writeln!(out, "{}: {why}", spec.program.first().map_or("", String::as_str))?;
        End { how: How::Failed, left: false, code: 127.into() }
      }
      Ok(child) => {
        let (how, status) = bounded(&claim, spec.timeout, told, child.wait()).await?;
        let left = pid(&claim, GROUP).is_some_and(|group| test_kill_process_group(group).is_ok());
        End { how, left, code: status.code().unwrap_or_else(|| 128 + status.signal().unwrap_or(0)).into() }
      }
    }
  };
  close(folder, &claim, end).await
}

/// Write down how the command ended, for whoever still holds its folder.
async fn close(folder: &Path, claim: &File, end: End) -> io::Result<()> {
  if end.how == How::Full {
    for path in ["out", "err"].map(|name| folder.join(name)) {
      if fs::metadata(&path).is_ok_and(|one| one.len() > KEPT) {
        fs::OpenOptions::new().write(true).open(&path)?.set_len(KEPT)?;
      }
    }
  }
  if gone(folder, claim)? {
    return Ok(());
  }
  roomy(|| replace(&folder.join("end"), puns::as_bytes(&end))).await
}

/// Do it once the disk has room for it.
async fn roomy(work: impl Fn() -> io::Result<()>) -> io::Result<()> {
  loop {
    match work() {
      Err(why) if why.kind() == io::ErrorKind::StorageFull => sleep(GRACE).await,
      got => return got,
    }
  }
}

/// Whether the folder of the job no longer holds the claim of this supervisor.
fn gone(folder: &Path, claim: &File) -> io::Result<bool> {
  let own = claim.metadata()?;
  Ok(fs::metadata(folder.join("claim")).map_or(true, |now| (now.dev(), now.ino()) != (own.dev(), own.ino())))
}

/// Ready once the command must end: a stop was told, or something happened to the folder or the disk.
async fn harmed(folder: &Path, claim: &File, mut told: impl FusedFuture<Output = io::Result<()>> + Unpin) -> io::Result<How> {
  while !folder.join("stop").exists() && !gone(folder, claim)? {
    let wrote: u64 = ["out", "err"].iter().filter_map(|name| fs::metadata(folder.join(name)).ok()).map(|one| one.len()).sum();
    if wrote > MOST || wrote > KEPT && room(folder)? < ROOM {
      return Ok(How::Full);
    }
    let mut look = pin!(sleep(WATCH).fuse());
    select_biased! {
      heard = told => return heard.map(|()| How::Stopped),
      () = look => {}
    }
  }
  Ok(How::Stopped)
}

/// Bring a command to its end whose supervisor was killed.
async fn adopted(folder: &Path, claim: &File, spec: &Spec, told: impl Future<Output = io::Result<How>>) -> io::Result<End> {
  let alive = folder.join("alive");
  let ran = fs::metadata(&alive).and_then(|one| one.modified()).map_or(0.0, |at| at.elapsed().unwrap_or_default().as_secs_f64());
  let free = || held(&alive).map(|lock| lock.is_some());
  let (how, ()) = bounded(claim, spec.timeout.map(|most| most - ran), told, async {
    while !free()? && pid(claim, GROUP).is_none_or(|group| getpgid(Some(group)) == Ok(group)) {
      sleep(LOOK).await;
    }
    Ok(())
  }).await?;
  Ok(End { how: if how == How::Ended { How::Lost } else { how }, left: !free()?, code: 0.into() })
}

/// Wait for the end of a command, and bring it about once it is told to end or runs past its limit.
async fn bounded<T>(
  claim: &File, limit: Option<f64>, told: impl Future<Output = io::Result<How>>, wait: impl Future<Output = io::Result<T>>,
) -> io::Result<(How, T)> {
  let (mut wait, mut told) = (pin!(wait.fuse()), pin!(told.fuse()));
  let mut late = pin!(async {
    if let Some(most) = limit { sleep(Duration::from_secs_f64(most.clamp(0.0, 1e9))).await } else { pending().await }
  }.fuse());
  let how = select_biased! {
    got = wait => return Ok((How::Ended, got?)),
    () = late => How::Late,
    heard = told => heard?,
  };
  signalled(claim, Signal::TERM)?;
  let ended = timeout(GRACE, wait.as_mut()).await;
  signalled(claim, Signal::KILL)?;
  Ok((how, if let Ok(got) = ended { got? } else { wait.await? }))
}

/// Signal what lives of a command. That nothing lives is no fault.
fn signalled(claim: &File, signal: Signal) -> io::Result<()> {
  match pid(claim, GROUP).map_or(Ok(()), |group| kill_process_group(group, signal)) {
    Ok(()) | Err(Errno::SRCH | Errno::PERM) => Ok(()),
    Err(why) => Err(why.into()),
  }
}

/// Starts the command. It writes its own id into the claim before its program begins, so no kill leaves a command that nobody can find.
fn spawned(folder: &Path, spec: &Spec, out: &File, claim: File) -> io::Result<Child> {
  let [program, words @ ..] = spec.program.as_slice() else { return Err(io::Error::other("no program is named")) };
  let mut command = Command::new(program);
  command.args(words).current_dir(&spec.cwd).envs(spec.env.iter().map(|(k, v)| (k, v))).process_group(0);
  let said = if spec.apart { open(folder, "err")? } else { out.try_clone()? };
  let given = File::open(folder.join("stdin"));
  let Ok(_) = command.stdin(given.map_or_else(|_| process::Stdio::null(), process::Stdio::from));
  let Ok(_) = command.stdout(out.try_clone()?);
  let Ok(_) = command.stderr(said);
  let own = move || claim.write_all_at(&process::id().to_le_bytes(), GROUP);
  #[expect(unsafe_code, reason = "no safe call does anything between the birth of a process and its program")]
  // SAFETY: it asks for its id and writes four bytes, two system calls that take no lock and no memory.
  unsafe { command.pre_exec(own) };
  command.spawn()
}
