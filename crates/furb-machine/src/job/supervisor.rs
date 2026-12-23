//! The supervisor: the whole life of the process that runs one command and writes down how it ended.

use crate::{files::{replace, room}, job::{End, How, Spec, folder::{Claim, Ending, free, lock, pid}}};
use compio::{process::{Child, Command}, signal::unix, time::{sleep, timeout}};
use futures_util::{FutureExt as _, poll, select_biased};
use rustix::{io::{Errno, FdFlags, fcntl_setfd}, process::{Pid, Signal, getpgid, getsid, kill_process_group, setsid, test_kill_process_group}};
use std::{fs, future::pending, io::{self, Write as _}, os::unix::{fs::{FileExt as _, MetadataExt as _}, process::ExitStatusExt as _}, path::Path, pin::pin, process, time::Duration};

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
  let old = fs::read(folder.join("claim")).ok();
  let was = old.as_ref().and_then(|bytes| puns::from_bytes::<Claim>(bytes).ok());
  let group = match was.map(|was| (was.group.get(), pid(was.supervisor.get()))) {
    Some((0, Some(supervisor))) => led(supervisor).await?.map_or(0, |group| group.as_raw_nonzero().get().unsigned_abs()),
    Some((group, _)) => group,
    None => 0,
  };
  let claim = fs::OpenOptions::new().write(true).create(true).truncate(false).open(folder.join("claim"))?;
  let mut said = Claim { supervisor: process::id().into(), group: group.into() };
  roomy(|| claim.write_all_at(puns::as_bytes(&said), 0)).await?;
  let spec: Spec = serde_json::from_slice(&fs::read(folder.join("job.json"))?)?;
  let out = fs::OpenOptions::new().append(true).create(true).open(folder.join("out"))?;
  let stopped = folder.join("stop").exists();
  let mut away = pin!(harmed(folder, &claim).fuse());
  let told = async {
    if stopped {
      return Ok(How::Stopped);
    }
    select_biased! {
      heard = told => heard.map(|()| How::Stopped),
      how = away => how,
    }
  };
  let end = if old.is_some() {
    adopted(folder, &spec, pid(group), told).await?
  } else if stopped {
    End { how: How::Stopped, left: false, code: 0 }
  } else {
    let alive = lock(folder, "alive")?;
    alive.lock()?;
    fcntl_setfd(&alive, FdFlags::empty())?;
    match spawned(folder, &spec, &out) {
      Err(why) => {
        writeln!(&out, "{}: {why}", spec.program.first().map_or("", String::as_str))?;
        End { how: How::Failed, left: false, code: 127 }
      }
      Ok(child) => {
        said.group = child.id().into();
        claim.write_all_at(puns::as_bytes(&said), 0)?;
        let group = pid(child.id()).ok_or_else(|| io::Error::other("a command with no id"))?;
        let (how, status) = bounded(Some(group), spec.timeout, told, child.wait()).await?;
        End { how, left: test_kill_process_group(group).is_ok(), code: status.code().unwrap_or_else(|| 128 + status.signal().unwrap_or(0)) }
      }
    }
  };
  close(folder, &claim, end).await
}

/// Write down how the command ended, for whoever still holds its folder.
async fn close(folder: &Path, claim: &fs::File, end: End) -> io::Result<()> {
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
  roomy(|| replace(&folder.join("end"), puns::as_bytes(&Ending::from(end)))).await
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
fn gone(folder: &Path, claim: &fs::File) -> io::Result<bool> {
  let own = claim.metadata()?;
  Ok(fs::metadata(folder.join("claim")).map_or(true, |now| (now.dev(), now.ino()) != (own.dev(), own.ino())))
}

/// Ready once the command must end for what happened to the folder or the disk.
async fn harmed(folder: &Path, claim: &fs::File) -> io::Result<How> {
  loop {
    sleep(WATCH).await;
    if gone(folder, claim)? {
      return Ok(How::Stopped);
    }
    let wrote: u64 = ["out", "err"].iter().filter_map(|name| fs::metadata(folder.join(name)).ok()).map(|one| one.len()).sum();
    if wrote > MOST || wrote > KEPT && room(folder)? < ROOM {
      return Ok(How::Full);
    }
  }
}

/// The group of the command that a supervisor began and was killed before it wrote that down. A supervisor leads a session with nothing in it but
/// what it began, and no process gets its id while one of them lives.
async fn led(supervisor: Pid) -> io::Result<Option<Pid>> {
  let mut list = Command::new("ps");
  let Ok(_) = list.args(["-A", "-o", "pid="]).stdout(process::Stdio::piped());
  let listed = list.output().await?;
  if !listed.status.success() {
    return Err(io::Error::other("ps lists no process, so the command of a supervisor that was killed is not found"));
  }
  let all = String::from_utf8_lossy(&listed.stdout);
  let own = all.split_whitespace().filter_map(|one| pid(one.parse().ok()?)).filter(|one| getsid(Some(*one)) == Ok(supervisor));
  // A command that is only being started stands in the group of its supervisor for a moment, and leads its own after that.
  Ok(own.filter_map(|one| getpgid(Some(one)).ok().map(|group| if group == supervisor { one } else { group })).min_by_key(|group| group.as_raw_nonzero()))
}

/// Bring a command to its end whose supervisor was killed. With no group nothing of it can be told to end, and its own end is awaited.
async fn adopted(folder: &Path, spec: &Spec, group: Option<Pid>, told: impl Future<Output = io::Result<How>>) -> io::Result<End> {
  let ran = lock(folder, "alive")?.metadata()?.modified()?.elapsed().unwrap_or_default().as_secs_f64();
  let limit = group.and(spec.timeout).map(|most| most - ran);
  let told = async { if group.is_some() { told.await } else { pending().await } };
  let (how, ()) = bounded(group, limit, told, async {
    while !free(folder, "alive")? && group.is_none_or(|group| getpgid(Some(group)) == Ok(group)) {
      sleep(LOOK).await;
    }
    Ok(())
  }).await?;
  Ok(End { how: if how == How::Ended { How::Lost } else { how }, left: !free(folder, "alive")?, code: 0 })
}

/// Wait for the end of a command, and bring it about once it is told to end or runs past its limit.
async fn bounded<T>(group: Option<Pid>, limit: Option<f64>, told: impl Future<Output = io::Result<How>>, wait: impl Future<Output = io::Result<T>>) -> io::Result<(How, T)> {
  let (mut wait, mut told) = (pin!(wait.fuse()), pin!(told.fuse()));
  let mut late = pin!(async { if let Some(most) = limit { sleep(Duration::from_secs_f64(most.clamp(0.0, 1e9))).await } else { pending().await } }.fuse());
  let how = select_biased! {
    got = wait => return Ok((How::Ended, got?)),
    () = late => How::Late,
    heard = told => heard?,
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
